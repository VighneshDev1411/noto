from __future__ import annotations

from typing import TYPE_CHECKING

import anthropic
import structlog

from src.config import settings
from src.observability import flush_spans, record_run
from src.services.agent.graph import get_compiled_graph

if TYPE_CHECKING:
    import uuid

    from langchain_core.runnables import RunnableConfig
    from sqlalchemy.ext.asyncio import AsyncSession

    from src.schemas.github import PullRequest
    from src.schemas.review import ReviewResult
    from src.services.agent.state import AgentState
    from src.services.feedback_examples import FeedbackExampleService
    from src.services.rag import RAGService
    from src.utils.diff_parser import DiffFile

logger = structlog.get_logger()


class AgentService:
    def __init__(self, rag_service: RAGService) -> None:
        self._rag = rag_service
        self._anthropic = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        self._feedback_examples: FeedbackExampleService | None = None

    def _get_feedback_service(self) -> FeedbackExampleService:
        if self._feedback_examples is None:
            from src.services.feedback_examples import FeedbackExampleService

            self._feedback_examples = FeedbackExampleService()
        return self._feedback_examples

    async def run_review(
        self,
        pr: PullRequest,
        diff_files: list[DiffFile],
        db: AsyncSession | None = None,
        repository_id: uuid.UUID | None = None,
        review_id: uuid.UUID | None = None,
    ) -> ReviewResult:
        from src.schemas.review import ReviewResult

        initial_state: dict[str, object] = {
            "pr": pr,
            "diff_files": diff_files,
            "repository_id": repository_id,
            "rag_context": "",
            "rag_pattern_ids": [],
            "active_domains": [],
            "planner_reasoning": "",
            "specialist_results": [],
            "final_findings": [],
            "final_summary": "",
            "judge_scores": [],
            "original_finding_count": 0,
            "filtered_finding_count": 0,
            "total_input_tokens": 0,
            "total_output_tokens": 0,
            "total_cost_usd": 0.0,
        }

        config: RunnableConfig = {
            "configurable": {
                "anthropic_client": self._anthropic,
                "rag_service": self._rag,
                "db": db,
                "feedback_example_service": self._get_feedback_service(),
                "repository_id": repository_id,
                "review_id": review_id,
            }
        }

        graph = get_compiled_graph()
        async with record_run() as spans:
            final_state: AgentState = await graph.ainvoke(initial_state, config=config)  # type: ignore[assignment]

        if db is not None and review_id is not None and spans:
            await flush_spans(db, review_id, spans)

        logger.info(
            "agent_review_complete",
            findings=len(final_state["final_findings"]),
            original_findings=final_state["original_finding_count"],
            filtered_findings=final_state["filtered_finding_count"],
            input_tokens=final_state["total_input_tokens"],
            output_tokens=final_state["total_output_tokens"],
            cost_usd=final_state["total_cost_usd"],
        )

        return ReviewResult(
            findings=final_state["final_findings"],
            summary=final_state["final_summary"],
            input_tokens=final_state["total_input_tokens"],
            output_tokens=final_state["total_output_tokens"],
            cost_usd=final_state["total_cost_usd"],
            original_finding_count=final_state["original_finding_count"],
            filtered_finding_count=final_state["filtered_finding_count"],
        )
