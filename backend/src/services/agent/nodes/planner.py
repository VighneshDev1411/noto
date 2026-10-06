import json

import structlog
from langchain_core.runnables import RunnableConfig

from src.config import settings
from src.observability import node_span
from src.observability.tracing import trim_payload
from src.services.agent.prompts.planner import SYSTEM_PROMPT, build_prompt
from src.services.agent.state import AgentState

logger = structlog.get_logger()

_ALL_DOMAINS = ["security", "bug", "style", "performance"]
_PLAN_SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {
        "active_domains": {"type": "array", "items": {"type": "string", "enum": _ALL_DOMAINS}},
        "reasoning": {"type": "string"},
    },
    "required": ["active_domains", "reasoning"],
    "additionalProperties": False,
}
_INPUT_COST = 1.0
_OUTPUT_COST = 5.0


def _diff_summary(state: AgentState) -> str:
    lines: list[str] = []
    for df in state["diff_files"]:
        lines.append(f"File: {df.path} ({df.status})")
        for hunk in df.hunks[:2]:
            for line in hunk.lines[:20]:
                lines.append(line.content)
    return "\n".join(lines)[:3000]


async def planner_node(state: AgentState, config: RunnableConfig) -> dict[str, object]:
    cfg = config.get("configurable", {})
    client = cfg.get("anthropic_client")
    review_id = cfg.get("review_id")

    async with node_span("planner", review_id=review_id) as span:
        span.set_attribute("noto.input.diff_files", len(state["diff_files"]))
        span.set_attribute("noto.input.preview", trim_payload(_diff_summary(state)))

        if client is None:
            result: dict[str, object] = {
                "active_domains": _ALL_DOMAINS,
                "planner_reasoning": "no client",
                "total_input_tokens": 0,
                "total_output_tokens": 0,
                "total_cost_usd": 0.0,
            }
            span.set_attribute("noto.output.preview", "no client (fallback)")
            return result

        user_content = build_prompt(
            pr_title=state["pr"].title,
            pr_body=state["pr"].body,
            diff_summary=_diff_summary(state),
            rag_context=state["rag_context"],
        )

        try:
            response = await client.messages.create(
                model=settings.AGENT_PLANNER_MODEL,
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_content}],
                output_config={"format": {"type": "json_schema", "schema": _PLAN_SCHEMA}},
            )
            raw = next((block.text for block in response.content if block.type == "text"), "{}")
            data = json.loads(raw)
            domains = [d for d in data.get("active_domains", []) if d in _ALL_DOMAINS]
            if not domains:
                domains = _ALL_DOMAINS
            reasoning = str(data.get("reasoning", ""))
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            cost = (input_tokens * _INPUT_COST + output_tokens * _OUTPUT_COST) / 1_000_000
            logger.info("planner_selected_domains", domains=domains)
            span.set_attribute("noto.tokens.input", input_tokens)
            span.set_attribute("noto.tokens.output", output_tokens)
            span.set_attribute("noto.cost_usd", cost)
            span.set_attribute("noto.output.preview", trim_payload(f"domains={domains}\nreasoning={reasoning}"))
            return {
                "active_domains": domains,
                "planner_reasoning": reasoning,
                "total_input_tokens": input_tokens,
                "total_output_tokens": output_tokens,
                "total_cost_usd": cost,
            }
        except Exception:
            logger.warning("planner_node_failed_falling_back")
            span.set_attribute("noto.output.preview", "fallback (exception)")
            return {
                "active_domains": _ALL_DOMAINS,
                "planner_reasoning": "fallback",
                "total_input_tokens": 0,
                "total_output_tokens": 0,
                "total_cost_usd": 0.0,
            }
