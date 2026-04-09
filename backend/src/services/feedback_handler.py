import re

import structlog
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.review import Review, ReviewComment, ReviewFeedback
from src.schemas.webhook import PRReviewCommentPayload

logger = structlog.get_logger()

_FALSE_POSITIVE_RE = re.compile(
    r"\b(false.?positive|fp|wrong|not.?applicable|not.?relevant|incorrect|doesn.?t.?apply)\b",
    re.IGNORECASE,
)
_FIXED_RE = re.compile(r"\b(fixed|done|resolved|addressed|corrected)\b", re.IGNORECASE)
_ACCEPTED_RE = re.compile(r"\b(agree|agreed|will.?fix|thanks|noted|good.?catch|understood)\b", re.IGNORECASE)


def classify_signal(body: str) -> str:
    if _FALSE_POSITIVE_RE.search(body):
        return "false_positive"
    if _FIXED_RE.search(body):
        return "fixed"
    if _ACCEPTED_RE.search(body):
        return "accepted"
    return "dismissed"


async def handle_review_comment_feedback(
    db: AsyncSession,
    payload: PRReviewCommentPayload,
) -> bool:
    if payload.action != "created" or payload.comment.in_reply_to_id is None:
        return False

    result = await db.execute(select(ReviewComment).where(ReviewComment.github_comment_id == payload.comment.in_reply_to_id))
    review_comment = result.scalar_one_or_none()
    if review_comment is None:
        return False

    review_result = await db.execute(select(Review).where(Review.id == review_comment.review_id))
    review = review_result.scalar_one_or_none()
    if review is None:
        return False

    signal = classify_signal(payload.comment.body)

    db.add(
        ReviewFeedback(
            review_comment_id=review_comment.id,
            review_id=review.id,
            repository_id=review.repository_id,
            github_comment_id=payload.comment.id,
            signal=signal,
            feedback_text=payload.comment.body[:2000] if payload.comment.body else None,
            developer_login=payload.comment.user.login,
        )
    )

    if signal in ("false_positive", "dismissed"):
        await _suppress_similar_patterns(db, review_comment, review.repository_id)

    await db.flush()
    logger.info(
        "feedback_recorded", signal=signal, developer=payload.comment.user.login, review_comment_id=str(review_comment.id)
    )
    return True


async def _suppress_similar_patterns(db: AsyncSession, review_comment: ReviewComment, repository_id: object) -> None:
    try:
        await db.execute(
            text(
                """
                UPDATE agent_knowledge
                SET suppressed = TRUE
                WHERE repository_id = :repo_id
                AND domain = :domain
                AND suppressed = FALSE
                AND pattern_text ILIKE :pattern
                """
            ),
            {
                "repo_id": str(repository_id),
                "domain": review_comment.category,
                "pattern": f"%{review_comment.body[:80]}%",
            },
        )
    except Exception:
        logger.warning("suppress_pattern_failed")
