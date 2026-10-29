from datetime import UTC, datetime

import structlog
from sqlalchemy import select

from src.config import settings
from src.database import async_session_factory
from src.models.repository import Repository
from src.models.review import ReviewJob
from src.services.claude import ClaudeService
from src.services.email import EmailService
from src.services.events import EventPublisher
from src.services.github import GitHubService
from src.services.rag import RAGService
from src.services.reviewer import ReviewerService

logger = structlog.get_logger()


async def _publish_event(user_id: str, event_type: str, data: dict[str, object]) -> None:
    try:
        publisher = EventPublisher(settings.REDIS_URL)
        await publisher.publish(user_id, event_type, data)
        await publisher.close()
    except Exception:
        pass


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

        user_id = str(repository.user_id)

        job.status = "processing"
        job.started_at = datetime.now(UTC)
        await db.commit()

        await _publish_event(
            user_id,
            "review_started",
            {
                "job_id": job_id,
                "pr_number": job.pr_number,
                "repo": f"{repository.github_owner}/{repository.github_repo}",
            },
        )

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
            job.completed_at = datetime.now(UTC)
            await db.commit()

            log.info("review_job_completed", review_id=str(review.id))

            if settings.NOTIFICATIONS_ENABLED:
                try:
                    from sqlalchemy import select as sel

                    from src.models.user import User

                    user_result = await db.execute(sel(User).where(User.id == repository.user_id))
                    owner = user_result.scalar_one_or_none()
                    if owner and owner.email and not owner.is_guest:
                        severity_counts: dict[str, int] = {}
                        for c in review.comments:
                            severity_counts[c.severity] = severity_counts.get(c.severity, 0) + 1
                        pr_url = f"https://github.com/{repository.github_owner}/{repository.github_repo}/pull/{job.pr_number}"
                        email_svc = EmailService()
                        await email_svc.send_review_notification(
                            to_email=owner.email,
                            pr_title=f"PR #{job.pr_number}",
                            pr_number=job.pr_number,
                            repo_full_name=f"{repository.github_owner}/{repository.github_repo}",
                            findings_by_severity=severity_counts,
                            pr_url=pr_url,
                        )
                except Exception:
                    log.warning("email_notification_failed")

            await _publish_event(
                user_id,
                "review_completed",
                {
                    "job_id": job_id,
                    "review_id": str(review.id),
                    "pr_number": job.pr_number,
                    "repo": f"{repository.github_owner}/{repository.github_repo}",
                    "findings": len(review.comments) if review.comments else 0,
                },
            )

            return {"status": "completed", "job_id": job_id, "review_id": str(review.id)}

        except Exception as e:
            await db.rollback()

            async with async_session_factory() as error_db:
                err_result = await error_db.execute(select(ReviewJob).where(ReviewJob.id == job_id))
                err_job = err_result.scalar_one_or_none()
                if err_job:
                    err_job.status = "failed"
                    err_job.error_message = str(e)
                    err_job.completed_at = datetime.now(UTC)
                    await error_db.commit()

            log.error("review_job_failed", error=str(e))

            await _publish_event(
                user_id,
                "review_failed",
                {
                    "job_id": job_id,
                    "pr_number": job.pr_number,
                    "error": str(e)[:200],
                },
            )

            raise
