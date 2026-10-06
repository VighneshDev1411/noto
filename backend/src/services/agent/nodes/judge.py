from typing import TYPE_CHECKING, Any

import structlog
from langchain_core.runnables import RunnableConfig

from src.config import settings
from src.observability import node_span
from src.observability.tracing import trim_payload
from src.services.agent.nodes.merge import SEVERITY_ORDER, sort_by_severity
from src.services.agent.prompts.judge import SYSTEM_PROMPT
from src.services.agent.state import AgentState
from src.utils.diff_parser import DiffFile

if TYPE_CHECKING:
    from src.schemas.review import ReviewFinding

logger = structlog.get_logger()

_INPUT_COST = 2.0
_OUTPUT_COST = 10.0
_CATEGORIES = ["security", "bug", "style", "performance"]

JUDGE_TOOL: list[dict[str, Any]] = [
    {
        "name": "score_findings",
        "description": (
            "Score each finding with a confidence value 0-100 indicating whether it is valid and actionable, "
            "and correct its severity or category when the original label is wrong."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "scores": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "finding_index": {
                                "type": "integer",
                                "description": "Zero-based index of the finding being scored.",
                            },
                            "confidence": {
                                "type": "integer",
                                "minimum": 0,
                                "maximum": 100,
                                "description": "Confidence score 0-100.",
                            },
                            "severity": {
                                "type": "string",
                                "enum": list(SEVERITY_ORDER),
                                "description": "Corrected severity. Set only when the original severity is wrong.",
                            },
                            "category": {
                                "type": "string",
                                "enum": _CATEGORIES,
                                "description": "Corrected category. Set only when the original category is wrong.",
                            },
                            "reasoning": {
                                "type": "string",
                                "description": "Brief explanation for the score and any correction.",
                            },
                        },
                        "required": ["finding_index", "confidence"],
                    },
                }
            },
            "required": ["scores"],
        },
    }
]


def _extract_hunk_context(diff_files: list[DiffFile], file_path: str, line_number: int) -> str:
    target = next((f for f in diff_files if f.path == file_path), None)
    if target is None:
        return ""
    for hunk in target.hunks:
        hunk_end = hunk.new_start + hunk.new_count
        if hunk.new_start <= line_number <= hunk_end:
            return "\n".join(line.content for line in hunk.lines)
    if target.hunks:
        return "\n".join(line.content for line in target.hunks[0].lines[:30])
    return ""


def _describe_score(score: dict[str, object]) -> str:
    parts = [f"#{score['finding_index']} conf={score['confidence']}"]
    if "severity_from" in score:
        parts.append(f"severity {score['severity_from']}->{score['severity']}")
    if "category_from" in score:
        parts.append(f"category {score['category_from']}->{score['category']}")
    return " ".join(parts) + f" — {score['reasoning']}"


def _build_judge_prompt(state: AgentState) -> str:
    parts: list[str] = []
    parts.append(f"PR: {state['pr'].title} (#{state['pr'].number})")
    parts.append(f"Changes: +{state['pr'].additions} -{state['pr'].deletions} across {state['pr'].changed_files} files\n")
    parts.append("## Findings to judge:\n")

    for i, finding in enumerate(state["final_findings"]):
        context = _extract_hunk_context(state["diff_files"], finding.file_path, finding.line_number)
        parts.append(f"### Finding {i}: [{finding.severity}/{finding.category}] {finding.file_path}:{finding.line_number}")
        parts.append(finding.body[:500])
        if context:
            parts.append(f"\nRelevant code:\n```\n{context[:2000]}\n```")
        parts.append("")

    return "\n".join(parts)


async def judge_node(state: AgentState, config: RunnableConfig) -> dict[str, object]:
    cfg = config.get("configurable", {})
    review_id = cfg.get("review_id")
    findings = state["final_findings"]

    async with node_span("judge", review_id=review_id) as span:
        span.set_attribute("noto.input.findings", len(findings))

        if not settings.AGENT_JUDGE_ENABLED or not findings:
            span.set_attribute("noto.output.preview", "skipped (judge disabled or no findings)")
            return {
                "final_findings": findings,
                "judge_scores": [],
                "original_finding_count": len(findings),
                "filtered_finding_count": 0,
                "total_input_tokens": 0,
                "total_output_tokens": 0,
                "total_cost_usd": 0.0,
            }

        client = cfg.get("anthropic_client")
        if client is None:
            span.set_attribute("noto.output.preview", "skipped (no client)")
            return {
                "final_findings": findings,
                "judge_scores": [],
                "original_finding_count": len(findings),
                "filtered_finding_count": 0,
                "total_input_tokens": 0,
                "total_output_tokens": 0,
                "total_cost_usd": 0.0,
            }

        prompt = _build_judge_prompt(state)
        threshold = settings.AGENT_JUDGE_THRESHOLD
        span.set_attribute("noto.input.preview", trim_payload(prompt))

        try:
            response = await client.messages.create(
                model=settings.AGENT_JUDGE_MODEL,
                max_tokens=16000,
                system=SYSTEM_PROMPT,
                tools=JUDGE_TOOL,
                messages=[{"role": "user", "content": prompt}],
            )

            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            cost = (input_tokens * _INPUT_COST + output_tokens * _OUTPUT_COST) / 1_000_000

            scores: list[dict[str, object]] = []
            score_map: dict[int, int] = {}
            regraded = 0

            for block in response.content:
                if block.type == "tool_use" and block.name == "score_findings":
                    raw_scores = block.input.get("scores", [])
                    for entry in raw_scores:
                        idx = int(entry.get("finding_index", -1))
                        if not 0 <= idx < len(findings):
                            continue
                        confidence = int(entry.get("confidence", 0))
                        score: dict[str, object] = {
                            "finding_index": idx,
                            "confidence": confidence,
                            "reasoning": str(entry.get("reasoning", "")),
                        }
                        finding = findings[idx]
                        new_severity = entry.get("severity")
                        if new_severity in SEVERITY_ORDER and new_severity != finding.severity:
                            score["severity_from"] = finding.severity
                            score["severity"] = new_severity
                            finding.severity = new_severity
                        new_category = entry.get("category")
                        if new_category in _CATEGORIES and new_category != finding.category:
                            score["category_from"] = finding.category
                            score["category"] = new_category
                            finding.category = new_category
                        if "severity_from" in score or "category_from" in score:
                            regraded += 1
                        score_map[idx] = confidence
                        scores.append(score)

            filtered: list[ReviewFinding] = []
            for i, finding in enumerate(findings):
                confidence = score_map.get(i, 100)
                finding.confidence_score = confidence
                if confidence >= threshold:
                    filtered.append(finding)
            filtered = sort_by_severity(filtered)

            filtered_count = len(findings) - len(filtered)

            logger.info(
                "judge_complete",
                original=len(findings),
                kept=len(filtered),
                filtered=filtered_count,
                regraded=regraded,
                threshold=threshold,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
            )

            span.set_attribute("noto.tokens.input", input_tokens)
            span.set_attribute("noto.tokens.output", output_tokens)
            span.set_attribute("noto.cost_usd", cost)
            span.set_attribute("noto.judge.kept", len(filtered))
            span.set_attribute("noto.judge.filtered", filtered_count)
            span.set_attribute("noto.judge.regraded", regraded)
            span.set_attribute("noto.judge.threshold", threshold)
            span.set_attribute(
                "noto.output.preview",
                trim_payload("\n".join(_describe_score(s) for s in scores)),
            )

            return {
                "final_findings": filtered,
                "judge_scores": scores,
                "original_finding_count": len(findings),
                "filtered_finding_count": filtered_count,
                "total_input_tokens": input_tokens,
                "total_output_tokens": output_tokens,
                "total_cost_usd": cost,
            }

        except Exception:
            logger.warning("judge_node_failed")
            span.set_attribute("noto.output.preview", "error (fallback)")
            return {
                "final_findings": findings,
                "judge_scores": [],
                "original_finding_count": len(findings),
                "filtered_finding_count": 0,
                "total_input_tokens": 0,
                "total_output_tokens": 0,
                "total_cost_usd": 0.0,
            }
