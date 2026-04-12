import structlog
from sqlalchemy import select

from src.database import async_session_factory
from src.models.autofix import AutoFixPR
from src.models.repository import Repository
from src.models.review import Review
from src.services.autofix import AutoFixService
from src.services.github import GitHubService

logger = structlog.get_logger()


async def create_autofix_pr(ctx: dict, autofix_id: str) -> dict:  # type: ignore[type-arg]
    log = logger.bind(autofix_id=autofix_id)
    log.info("autofix_task_started")

    async with async_session_factory() as db:
        result = await db.execute(select(AutoFixPR).where(AutoFixPR.id == autofix_id))
        autofix = result.scalar_one_or_none()

        if autofix is None:
            log.error("autofix_not_found")
            return {"status": "error", "reason": "autofix not found"}

        review_result = await db.execute(select(Review).where(Review.id == autofix.review_id))
        review = review_result.scalar_one_or_none()

        if review is None:
            log.error("review_not_found")
            return {"status": "error", "reason": "review not found"}

        repo_result = await db.execute(select(Repository).where(Repository.id == autofix.repository_id))
        repository = repo_result.scalar_one_or_none()

        if repository is None:
            log.error("repository_not_found")
            return {"status": "error", "reason": "repository not found"}

        github = GitHubService()
        service = AutoFixService(github=github)

        autofix = await service.create_fix_pr(
            db=db,
            autofix=autofix,
            review=review,
            repository=repository,
        )

        log.info("autofix_task_complete", status=autofix.status)
        return {"status": autofix.status, "autofix_id": autofix_id}
