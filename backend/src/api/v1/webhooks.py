import structlog
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.schemas.webhook import PRReviewCommentPayload, PullRequestWebhookPayload
from src.services.feedback_handler import handle_review_comment_feedback
from src.services.webhook_handler import WebhookValidationError, handle_pull_request_webhook

logger = structlog.get_logger()

router = APIRouter()


@router.post("/webhooks/github", status_code=status.HTTP_202_ACCEPTED)
async def github_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
    x_hub_signature_256: str = Header(default=""),
    x_github_event: str = Header(default=""),
    x_github_delivery: str = Header(default=""),
) -> dict[str, object]:
    payload_bytes = await request.body()

    if x_github_event == "pull_request_review_comment":
        try:
            payload = PRReviewCommentPayload.model_validate_json(payload_bytes)
        except Exception:
            return {"status": "ignored", "reason": "invalid payload"}
        recorded = await handle_review_comment_feedback(db=db, payload=payload)
        return {"status": "recorded" if recorded else "ignored"}

    if x_github_event != "pull_request":
        return {"status": "ignored", "reason": f"event type: {x_github_event}"}

    try:
        payload_pr = PullRequestWebhookPayload.model_validate_json(payload_bytes)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid payload") from e

    redis = getattr(request.app.state, "redis", None)

    try:
        job = await handle_pull_request_webhook(
            db=db,
            payload_bytes=payload_bytes,
            signature=x_hub_signature_256,
            delivery_id=x_github_delivery,
            payload=payload_pr,
            redis=redis,
        )
    except WebhookValidationError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)) from e

    if job is None:
        return {"status": "ignored"}

    return {"status": "queued", "job_id": str(job.id)}
