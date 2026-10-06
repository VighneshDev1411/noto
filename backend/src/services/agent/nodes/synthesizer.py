from typing import Any

import structlog
from langchain_core.runnables import RunnableConfig

from src.config import settings
from src.observability import node_span
from src.observability.tracing import trim_payload
from src.schemas.review import ReviewFinding
from src.services.agent.prompts.synthesizer import SYSTEM_PROMPT
from src.services.agent.state import AgentState, SpecialistResult

logger = structlog.get_logger()

_SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "suggestion": 4}
_INPUT_COST = 2.0
_OUTPUT_COST = 10.0


def _deduplicate(results: list[SpecialistResult]) -> list[ReviewFinding]:
    seen: dict[tuple[str, int], ReviewFinding] = {}
    for result in results:
        for finding in result["findings"]:
            key = (finding.file_path, finding.line_number)
            existing = seen.get(key)
            if existing is None:
                seen[key] = finding
            else:
                if _SEVERITY_ORDER.get(finding.severity, 99) < _SEVERITY_ORDER.get(existing.severity, 99):
                    seen[key] = finding
    return sorted(seen.values(), key=lambda f: _SEVERITY_ORDER.get(f.severity, 99))


def _build_findings_json(findings: list[ReviewFinding]) -> str:
    lines: list[str] = []
    for f in findings[:30]:
        lines.append(f"[{f.severity}/{f.category}] {f.file_path}:{f.line_number} — {f.body[:200]}")
    return "\n".join(lines)


async def _write_summary(findings: list[ReviewFinding], client: Any) -> tuple[str, int, int, float]:
    if not findings:
        return "No significant issues found in this pull request.", 0, 0, 0.0

    if client is None:
        critical = sum(1 for f in findings if f.severity == "critical")
        high = sum(1 for f in findings if f.severity == "high")
        return (
            f"Found {len(findings)} issues ({critical} critical, {high} high). Review comments posted inline.",
            0,
            0,
            0.0,
        )

    findings_text = _build_findings_json(findings)
    try:
        response = await client.messages.create(
            model=settings.AGENT_SYNTHESIZER_MODEL,
            max_tokens=4096,
            output_config={"effort": "low"},
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": f"Findings to summarize:\n{findings_text}"}],
        )
        summary = next((block.text.strip() for block in response.content if block.type == "text"), "")
        input_tokens = response.usage.input_tokens
        output_tokens = response.usage.output_tokens
        cost = (input_tokens * _INPUT_COST + output_tokens * _OUTPUT_COST) / 1_000_000
        return summary, input_tokens, output_tokens, cost
    except Exception:
        logger.warning("synthesizer_summary_failed")
        return f"Review complete. {len(findings)} findings posted as inline comments.", 0, 0, 0.0


async def synthesizer_node(state: AgentState, config: RunnableConfig) -> dict[str, object]:
    cfg = config.get("configurable", {})
    client = cfg.get("anthropic_client")
    review_id = cfg.get("review_id")
    async with node_span("synthesizer", review_id=review_id) as span:
        raw_total = sum(len(r["findings"]) for r in state["specialist_results"])
        span.set_attribute("noto.input.raw_findings", raw_total)
        span.set_attribute(
            "noto.input.preview",
            trim_payload(_build_findings_json([f for r in state["specialist_results"] for f in r["findings"]])),
        )
        deduped = _deduplicate(state["specialist_results"])
        summary, input_tokens, output_tokens, cost = await _write_summary(deduped, client)
        logger.info("synthesizer_complete", total_findings=len(deduped))
        span.set_attribute("noto.tokens.input", input_tokens)
        span.set_attribute("noto.tokens.output", output_tokens)
        span.set_attribute("noto.cost_usd", cost)
        span.set_attribute("noto.synthesizer.deduped_findings", len(deduped))
        span.set_attribute("noto.output.preview", trim_payload(summary))
        return {
            "final_findings": deduped,
            "final_summary": summary,
            "total_input_tokens": input_tokens,
            "total_output_tokens": output_tokens,
            "total_cost_usd": cost,
        }
