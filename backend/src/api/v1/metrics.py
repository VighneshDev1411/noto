import uuid
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import cast, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.types import Date

from src.api.deps import get_current_user
from src.database import get_db
from src.models.agent_knowledge import AgentKnowledge
from src.models.repository import Repository
from src.models.review import Review, ReviewComment, ReviewFeedback
from src.models.user import User
from src.schemas.accuracy import AccuracyMetrics
from src.services.feedback_examples import FeedbackExampleService

router = APIRouter()


@router.get("/metrics/overview")
async def get_overview(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    repo_ids_result = await db.execute(
        select(Repository.id).where(Repository.user_id == current_user.id)
    )
    repo_ids = [r for (r,) in repo_ids_result.all()]

    if not repo_ids:
        return {
            "total_reviews": 0,
            "avg_cost_usd": None,
            "avg_duration_ms": None,
            "total_findings": 0,
            "status_breakdown": {},
        }

    agg = await db.execute(
        select(
            func.count(Review.id).label("total"),
            func.avg(Review.cost_usd).label("avg_cost"),
            func.avg(Review.duration_ms).label("avg_duration"),
        ).where(Review.repository_id.in_(repo_ids))
    )
    row = agg.one()

    findings_result = await db.execute(
        select(func.count(ReviewComment.id)).where(
            ReviewComment.review_id.in_(
                select(Review.id).where(Review.repository_id.in_(repo_ids))
            )
        )
    )
    total_findings = findings_result.scalar() or 0

    status_result = await db.execute(
        select(Review.status, func.count(Review.id)).where(
            Review.repository_id.in_(repo_ids)
        ).group_by(Review.status)
    )
    status_breakdown = {s: c for s, c in status_result.all()}

    return {
        "total_reviews": row.total or 0,
        "avg_cost_usd": float(row.avg_cost) if row.avg_cost is not None else None,
        "avg_duration_ms": float(row.avg_duration) if row.avg_duration is not None else None,
        "total_findings": total_findings,
        "status_breakdown": status_breakdown,
    }


@router.get("/metrics/trends")
async def get_trends(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    days: int = 30,
) -> dict[str, object]:
    repo_ids_result = await db.execute(
        select(Repository.id).where(Repository.user_id == current_user.id)
    )
    repo_ids = [r for (r,) in repo_ids_result.all()]

    since = date.today() - timedelta(days=days)

    if not repo_ids:
        return {"reviews_per_day": [], "cost_per_day": [], "findings_per_day": []}

    reviews_result = await db.execute(
        select(
            cast(Review.created_at, Date).label("day"),
            func.count(Review.id).label("count"),
            func.coalesce(func.sum(Review.cost_usd), 0).label("cost"),
        )
        .where(Review.repository_id.in_(repo_ids), Review.created_at >= text(f"'{since}'"))
        .group_by(text("day"))
        .order_by(text("day"))
    )
    reviews_rows = reviews_result.all()

    findings_result = await db.execute(
        select(
            cast(ReviewComment.created_at, Date).label("day"),
            func.count(ReviewComment.id).label("count"),
        )
        .where(
            ReviewComment.review_id.in_(
                select(Review.id).where(
                    Review.repository_id.in_(repo_ids),
                    Review.created_at >= text(f"'{since}'"),
                )
            )
        )
        .group_by(text("day"))
        .order_by(text("day"))
    )
    findings_rows = findings_result.all()

    return {
        "reviews_per_day": [
            {"date": str(row.day), "count": row.count, "cost": float(row.cost)}
            for row in reviews_rows
        ],
        "findings_per_day": [
            {"date": str(row.day), "count": row.count}
            for row in findings_rows
        ],
    }


@router.get("/metrics/repositories")
async def get_repository_metrics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict[str, object]]:
    repo_result = await db.execute(
        select(Repository).where(Repository.user_id == current_user.id)
    )
    repos = repo_result.scalars().all()

    if not repos:
        return []

    repo_ids = [r.id for r in repos]

    agg_result = await db.execute(
        select(
            Review.repository_id,
            func.count(Review.id).label("review_count"),
            func.avg(Review.cost_usd).label("avg_cost"),
            func.max(Review.created_at).label("last_review_at"),
        )
        .where(Review.repository_id.in_(repo_ids))
        .group_by(Review.repository_id)
    )
    agg_map = {row.repository_id: row for row in agg_result.all()}

    findings_result = await db.execute(
        select(
            Review.repository_id,
            func.count(ReviewComment.id).label("total_findings"),
        )
        .join(ReviewComment, ReviewComment.review_id == Review.id)
        .where(Review.repository_id.in_(repo_ids))
        .group_by(Review.repository_id)
    )
    findings_map = {row.repository_id: row.total_findings for row in findings_result.all()}

    result = []
    for repo in repos:
        agg = agg_map.get(repo.id)
        result.append({
            "repository_id": str(repo.id),
            "github_owner": repo.github_owner,
            "github_repo": repo.github_repo,
            "review_count": agg.review_count if agg else 0,
            "avg_cost_usd": float(agg.avg_cost) if agg and agg.avg_cost else None,
            "total_findings": findings_map.get(repo.id, 0),
            "last_review_at": str(agg.last_review_at) if agg and agg.last_review_at else None,
        })

    return result


@router.get("/metrics/feedback")
async def get_feedback_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    repo_ids_result = await db.execute(
        select(Repository.id).where(Repository.user_id == current_user.id)
    )
    repo_ids = [r for (r,) in repo_ids_result.all()]

    if not repo_ids:
        return {"signal_breakdown": {}, "total_feedback": 0, "suppressed_patterns": 0}

    signal_result = await db.execute(
        select(ReviewFeedback.signal, func.count(ReviewFeedback.id))
        .where(ReviewFeedback.repository_id.in_(repo_ids))
        .group_by(ReviewFeedback.signal)
    )
    signal_breakdown = {s: c for s, c in signal_result.all()}
    total_feedback = sum(signal_breakdown.values())

    suppressed_result = await db.execute(
        select(func.count(AgentKnowledge.id)).where(
            AgentKnowledge.repository_id.in_(repo_ids),
            AgentKnowledge.suppressed.is_(True),
        )
    )
    suppressed_count = suppressed_result.scalar() or 0

    return {
        "signal_breakdown": signal_breakdown,
        "total_feedback": total_feedback,
        "suppressed_patterns": suppressed_count,
    }


@router.get("/metrics/accuracy")
async def get_accuracy(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    repo_id: str | None = Query(None),
    days: int = Query(90),
) -> AccuracyMetrics:
    repository_id: uuid.UUID | None = None
    if repo_id:
        repository_id = uuid.UUID(repo_id)
        repo_result = await db.execute(
            select(Repository.id).where(
                Repository.id == repository_id,
                Repository.user_id == current_user.id,
            )
        )
        if repo_result.scalar_one_or_none() is None:
            repository_id = None

    svc = FeedbackExampleService()
    return await svc.compute_accuracy_metrics(db=db, repository_id=repository_id, days=days)
