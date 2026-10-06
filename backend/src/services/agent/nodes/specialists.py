from typing import Any

import structlog
from langchain_core.runnables import RunnableConfig

from src.config import settings
from src.observability import node_span
from src.observability.tracing import trim_payload
from src.schemas.review import ReviewFinding
from src.services.agent.prompts import bug, performance, security, style
from src.services.agent.state import AgentState, SpecialistResult
from src.services.claude import REVIEW_TOOLS
from src.utils.diff_parser import DiffFile, FileStatus

logger = structlog.get_logger()

_INPUT_COST = 2.0
_OUTPUT_COST = 10.0
_CATEGORIES = {"security", "bug", "style", "performance"}

_DOMAIN_PROMPTS: dict[str, str] = {
    "security": security.SYSTEM_PROMPT,
    "bug": bug.SYSTEM_PROMPT,
    "style": style.SYSTEM_PROMPT,
    "performance": performance.SYSTEM_PROMPT,
}


def _format_diff(diff_files: list[DiffFile]) -> str:
    parts: list[str] = []
    for df in diff_files:
        if df.is_binary or df.status == FileStatus.DELETED:
            continue
        parts.append(f"### {df.path}")
        for hunk in df.hunks:
            parts.append(f"@@ -{hunk.old_start},{hunk.old_count} +{hunk.new_start},{hunk.new_count} @@")
            for line in hunk.lines:
                parts.append(line.content)
    return "\n".join(parts)


def _parse_findings(response: Any, domain: str) -> list[ReviewFinding]:
    findings: list[ReviewFinding] = []
    for block in response.content:
        if block.type != "tool_use" or block.name not in ("post_review_comment", "suggest_code_fix"):
            continue
        data = block.input
        file_path = str(data.get("file_path", "")).strip()
        raw_line = data.get("line_number", 0)
        line_number = int(raw_line) if isinstance(raw_line, (int, float, str)) else 0
        body = str(data.get("body", "")).strip()
        if not file_path or line_number <= 0 or not body:
            continue
        if block.name == "suggest_code_fix":
            suggested_code = str(data.get("suggested_code", "")).strip()
            if suggested_code:
                body = f"{body}\n\n```suggestion\n{suggested_code}\n```"
        category = str(data.get("category", ""))
        if category not in _CATEGORIES:
            category = domain
        findings.append(
            ReviewFinding(
                file_path=file_path,
                line_number=line_number,
                severity=str(data.get("severity", "low")),
                category=category,
                body=body,
            )
        )
    return findings


def _extract_summary(response: Any) -> str:
    for block in response.content:
        if block.type == "text":
            text: str = block.text
            if text.strip():
                return text.strip()[:500]
    return ""


async def _run_specialist(state: AgentState, domain: str, client: Any, config: RunnableConfig | None = None) -> dict[str, object]:
    cfg = config.get("configurable", {}) if config else {}
    review_id = cfg.get("review_id")
    async with node_span(f"{domain}_specialist", review_id=review_id) as span:
        return await _specialist_body(state, domain, client, config, span)


async def _specialist_body(
    state: AgentState, domain: str, client: Any, config: RunnableConfig | None, span: Any
) -> dict[str, object]:
    system_prompt = _DOMAIN_PROMPTS[domain]
    pr = state["pr"]
    diff_text = _format_diff(state["diff_files"])
    rag_context = state["rag_context"]

    user_parts = [
        f"PR: {pr.title} (#{pr.number})",
        f"Author: {pr.user_login}",
        f"+{pr.additions} -{pr.deletions} across {pr.changed_files} files",
    ]
    if rag_context:
        user_parts.append(f"Relevant past patterns:\n{rag_context}")

    cfg = config or {}
    feedback_svc = cfg.get("configurable", {}).get("feedback_example_service")
    db = cfg.get("configurable", {}).get("db")
    repository_id = state.get("repository_id")
    if feedback_svc and db and repository_id:
        try:
            examples = await feedback_svc.get_few_shot_examples(db, repository_id, domain)
            negatives = await feedback_svc.get_negative_examples(db, repository_id, domain)
            if examples:
                user_parts.append("## Good examples from past reviews (accepted by developers):")
                for ex in examples:
                    user_parts.append(f"- [{ex.severity}/{ex.category}] {ex.file_path}:{ex.line_number} — {ex.body[:300]}")
            if negatives:
                user_parts.append("## DO NOT flag patterns like these (marked as false positives):")
                for neg in negatives:
                    user_parts.append(f"- {neg.body[:300]}")
        except Exception:
            logger.warning("feedback_injection_failed", domain=domain)

    user_parts.append(f"Diff:\n{diff_text[:60_000]}")
    user_content = "\n\n".join(user_parts)
    span.set_attribute("noto.input.preview", trim_payload(user_content))

    try:
        response = await client.messages.create(
            model=settings.AGENT_SPECIALIST_MODEL,
            max_tokens=settings.CLAUDE_MAX_TOKENS,
            output_config={"effort": "medium"},
            system=system_prompt,
            tools=REVIEW_TOOLS,
            messages=[{"role": "user", "content": user_content}],
        )
        findings = _parse_findings(response, domain)
        summary = _extract_summary(response)
        input_tokens = response.usage.input_tokens
        output_tokens = response.usage.output_tokens
        cost = (input_tokens * _INPUT_COST + output_tokens * _OUTPUT_COST) / 1_000_000
        logger.info("specialist_complete", domain=domain, findings=len(findings))

        span.set_attribute("noto.tokens.input", input_tokens)
        span.set_attribute("noto.tokens.output", output_tokens)
        span.set_attribute("noto.cost_usd", cost)
        span.set_attribute("noto.specialist.findings", len(findings))
        output_preview = (
            "\n".join(f"[{f.severity}] {f.file_path}:{f.line_number} — {f.body[:200]}" for f in findings) or "(no findings)"
        )
        if summary:
            output_preview = f"{summary[:500]}\n\n{output_preview}"
        span.set_attribute("noto.output.preview", trim_payload(output_preview))

        result: SpecialistResult = {
            "domain": domain,
            "findings": findings,
            "summary": summary,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
        }
        return {
            "specialist_results": [result],
            "total_input_tokens": input_tokens,
            "total_output_tokens": output_tokens,
            "total_cost_usd": cost,
        }
    except Exception:
        logger.warning("specialist_node_failed", domain=domain)
        span.set_attribute("noto.output.preview", "error (fallback)")
        result = {
            "domain": domain,
            "findings": [],
            "summary": "",
            "input_tokens": 0,
            "output_tokens": 0,
        }
        return {
            "specialist_results": [result],
            "total_input_tokens": 0,
            "total_output_tokens": 0,
            "total_cost_usd": 0.0,
        }


async def security_specialist(state: AgentState, config: RunnableConfig) -> dict[str, object]:
    client = config.get("configurable", {}).get("anthropic_client")
    return await _run_specialist(state, "security", client, config)


async def bug_specialist(state: AgentState, config: RunnableConfig) -> dict[str, object]:
    client = config.get("configurable", {}).get("anthropic_client")
    return await _run_specialist(state, "bug", client, config)


async def style_specialist(state: AgentState, config: RunnableConfig) -> dict[str, object]:
    client = config.get("configurable", {}).get("anthropic_client")
    return await _run_specialist(state, "style", client, config)


async def performance_specialist(state: AgentState, config: RunnableConfig) -> dict[str, object]:
    client = config.get("configurable", {}).get("anthropic_client")
    return await _run_specialist(state, "performance", client, config)
