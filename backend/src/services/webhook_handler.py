import structlog
from arq import ArqRedis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.repository import Repository
from src.models.review import ReviewJob
from src.schemas.webhook import PullRequestWebhookPayload
from src.utils.security import verify_webhook_signature

logger = structlog.get_logger()

ALLOWED_ACTIONS = {"opened", "synchronize", "reopened"}


class WebhookValidationError(Exception):
    pass


async def handle_pull_request_webhook(
    db: AsyncSession,
    payload_bytes: bytes,
    signature: str,
    delivery_id: str,
    payload: PullRequestWebhookPayload,
    redis: ArqRedis | None = None,
) -> ReviewJob | None:
    if payload.action not in ALLOWED_ACTIONS:
        logger.info("ignoring_webhook_action", action=payload.action, pr=payload.number)
        return None

    result = await db.execute(
        select(Repository).where(
            Repository.github_owner == payload.github_owner,
            Repository.github_repo == payload.github_repo,
            Repository.is_active.is_(True),
        )
    )
    repository = result.scalar_one_or_none()

    if repository is None:
        logger.warning("repository_not_found", owner=payload.github_owner, repo=payload.github_repo)
        return None

    if not verify_webhook_signature(payload_bytes, signature, repository.webhook_secret):
        raise WebhookValidationError("Invalid webhook signature")

    existing = await db.execute(
        select(ReviewJob).where(
            ReviewJob.repository_id == repository.id,
            ReviewJob.pr_number == payload.number,
            ReviewJob.pr_action == payload.action,
            ReviewJob.status.in_(["pending", "processing"]),
        )
    )
    if existing.scalar_one_or_none() is not None:
        logger.info("duplicate_webhook", delivery_id=delivery_id, pr=payload.number)
        return None

    job = ReviewJob(
        repository_id=repository.id,
        pr_number=payload.number,
        pr_action=payload.action,
        status="pending",
        payload=payload.model_dump(),
    )
    db.add(job)
    await db.flush()

    logger.info("review_job_created", job_id=str(job.id), pr=payload.number, action=payload.action)

    if redis is not None:
        await redis.enqueue_job("review_pr", str(job.id))
        logger.info("review_job_enqueued", job_id=str(job.id))

    return job
