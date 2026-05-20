from typing import Any

import structlog
from langchain_core.runnables import RunnableConfig

from src.observability import node_span
from src.observability.tracing import trim_payload
from src.services.agent.state import AgentState

logger = structlog.get_logger()

_MAX_CONTEXT_CHARS = 2000


def _format_rag_context(results: list[Any]) -> str:
    if not results:
        return ""
    lines: list[str] = []
    for r in results:
        lines.append(f"[{r.domain}/{r.severity}] {r.pattern_text[:300]}")
    return "\n".join(lines)[:_MAX_CONTEXT_CHARS]


async def rag_node(state: AgentState, config: RunnableConfig) -> dict[str, object]:
    cfg = config.get("configurable", {})
    rag_service = cfg.get("rag_service")
    db = cfg.get("db")
    review_id = cfg.get("review_id")

    async with node_span("rag", review_id=review_id) as span:
        span.set_attribute("noto.input.diff_files", len(state["diff_files"]))

        if rag_service is None or db is None:
            span.set_attribute("noto.output.preview", "skipped (no rag/db)")
            return {"rag_context": "", "rag_pattern_ids": []}

        try:
            results = await rag_service.retrieve_patterns(db=db, diff_files=state["diff_files"])
            context = _format_rag_context(results)
            pattern_ids = [r.id for r in results]
            logger.info("rag_retrieved", count=len(results))
            span.set_attribute("noto.rag.patterns", len(results))
            span.set_attribute("noto.output.preview", trim_payload(context) if context else "(no patterns)")
            return {"rag_context": context, "rag_pattern_ids": pattern_ids}
        except Exception:
            logger.warning("rag_node_failed")
            span.set_attribute("noto.output.preview", "error (fallback)")
            return {"rag_context": "", "rag_pattern_ids": []}
