from datetime import UTC, datetime

import structlog
from sqlalchemy import select

from src.config import settings
from src.database import async_session_factory
from src.models.repository import Repository
from src.models.review import ReviewJob
from src.services.claude import ClaudeService
from src.services.github import GitHubService
from src.services.rag import RAGService
from src.services.reviewer import ReviewerService

logger = structlog.get_logger()


async def review_pr(ctx: dict, job_id: str) -> dict:  # type: ignore[type-arg]
    log = logger.bind(job_id=job_id)
    log.info("review_job_started")

    async with async_session_factory() as db:
        result = await db.execute(select(ReviewJob).where(ReviewJob.id == job_id))
        job = result.scalar_one_or_none()

        if job is None:
            log.error("review_job_not_found")
            return {"status": "error", "reason": "job not found"}

        repo_result = await db.execute(select(Repository).where(Repository.id == job.repository_id))
        repository = repo_result.scalar_one_or_none()

        if repository is None:
            log.error("repository_not_found", repository_id=str(job.repository_id))
            return {"status": "error", "reason": "repository not found"}

        job.status = "processing"
        job.started_at = datetime.now(UTC)  # type: ignore[assignment]
        await db.commit()

        try:
            import anthropic

            github = GitHubService()
            claude = ClaudeService()
            rag = RAGService() if settings.AGENT_ENABLED else None
            anthropic_client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
            reviewer = ReviewerService(github=github, claude=claude, rag=rag, anthropic_client=anthropic_client)

            review = await reviewer.review_pr(db=db, job=job, repository=repository)
            await db.commit()

            job.status = "completed"
            job.completed_at = datetime.now(UTC)  # type: ignore[assignment]
            await db.commit()

            log.info("review_job_completed", review_id=str(review.id))
            return {"status": "completed", "job_id": job_id, "review_id": str(review.id)}

        except Exception as e:
            await db.rollback()

            async with async_session_factory() as error_db:
                err_result = await error_db.execute(select(ReviewJob).where(ReviewJob.id == job_id))
                err_job = err_result.scalar_one_or_none()
                if err_job:
                    err_job.status = "failed"
                    err_job.error_message = str(e)
                    err_job.completed_at = datetime.now(UTC)  # type: ignore[assignment]
                    await error_db.commit()

            log.error("review_job_failed", error=str(e))
            raise
