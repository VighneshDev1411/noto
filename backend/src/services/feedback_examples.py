import uuid

import structlog
from sqlalchemy import ColumnElement, func, select, text, true
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.repository import Repository
from src.models.review import ReviewComment, ReviewFeedback
from src.schemas.accuracy import (
    AccuracyMetrics,
    AccuracyPoint,
    CategoryAccuracy,
    FalsePositivePattern,
    FewShotExample,
    NegativeExample,
)

logger = structlog.get_logger()


class FeedbackExampleService:
    async def get_few_shot_examples(
        self,
        db: AsyncSession,
        repository_id: uuid.UUID,
        domain: str,
        limit: int = 5,
    ) -> list[FewShotExample]:
        try:
            result = await db.execute(
                select(
                    ReviewComment.file_path,
                    ReviewComment.line_number,
                    ReviewComment.severity,
                    ReviewComment.category,
                    ReviewComment.body,
                    ReviewFeedback.signal,
                )
                .join(ReviewFeedback, ReviewFeedback.review_comment_id == ReviewComment.id)
                .where(
                    ReviewFeedback.repository_id == repository_id,
                    ReviewFeedback.signal.in_(["accepted", "fixed"]),
                    ReviewComment.category == domain,
                )
                .order_by(ReviewFeedback.created_at.desc())
                .limit(limit)
            )
            return [
                FewShotExample(
                    file_path=row.file_path,
                    line_number=row.line_number,
                    severity=row.severity,
                    category=row.category,
                    body=row.body[:500],
                    signal=row.signal,
                )
                for row in result.all()
            ]
        except Exception:
            logger.warning("get_few_shot_examples_failed", domain=domain)
            return []

    async def get_negative_examples(
        self,
        db: AsyncSession,
        repository_id: uuid.UUID,
        domain: str,
        limit: int = 3,
    ) -> list[NegativeExample]:
        try:
            result = await db.execute(
                select(
                    ReviewComment.file_path,
                    ReviewComment.body,
                    ReviewComment.category,
                )
                .join(ReviewFeedback, ReviewFeedback.review_comment_id == ReviewComment.id)
                .where(
                    ReviewFeedback.repository_id == repository_id,
                    ReviewFeedback.signal == "false_positive",
                    ReviewComment.category == domain,
                )
                .order_by(ReviewFeedback.created_at.desc())
                .limit(limit)
            )
            return [
                NegativeExample(
                    file_path=row.file_path,
                    body=row.body[:500],
                    category=row.category,
                )
                for row in result.all()
            ]
        except Exception:
            logger.warning("get_negative_examples_failed", domain=domain)
            return []

    async def compute_accuracy_metrics(
        self,
        db: AsyncSession,
        repository_id: uuid.UUID | None = None,
        days: int = 90,
        owner_id: uuid.UUID | None = None,
    ) -> AccuracyMetrics:
        repo_filter: ColumnElement[bool]
        if repository_id:
            repo_filter = ReviewFeedback.repository_id == repository_id
        elif owner_id:
            repo_filter = ReviewFeedback.repository_id.in_(select(Repository.id).where(Repository.user_id == owner_id))
        else:
            repo_filter = true()
        date_filter = ReviewFeedback.created_at >= func.now() - text(f"interval '{days} days'")

        signal_result = await db.execute(
            select(
                ReviewFeedback.signal,
                func.count().label("cnt"),
            )
            .where(repo_filter, date_filter)
            .group_by(ReviewFeedback.signal)
        )
        signal_counts: dict[str, int] = {}
        for row in signal_result.all():
            signal_counts[row.signal] = row.cnt

        total = sum(signal_counts.values())
        accepted = signal_counts.get("accepted", 0) + signal_counts.get("fixed", 0)
        false_pos = signal_counts.get("false_positive", 0)
        overall_acceptance = accepted / total if total > 0 else 0.0
        overall_fp_rate = false_pos / total if total > 0 else 0.0

        cat_result = await db.execute(
            select(
                ReviewComment.category,
                ReviewFeedback.signal,
                func.count().label("cnt"),
            )
            .join(ReviewFeedback, ReviewFeedback.review_comment_id == ReviewComment.id)
            .where(repo_filter, date_filter)
            .group_by(ReviewComment.category, ReviewFeedback.signal)
        )

        cat_data: dict[str, dict[str, int]] = {}
        for cat_row in cat_result.all():
            cat_data.setdefault(cat_row.category, {})[cat_row.signal] = cat_row.cnt

        by_category = []
        for cat, signals in sorted(cat_data.items()):
            cat_accepted = signals.get("accepted", 0) + signals.get("fixed", 0)
            cat_fp = signals.get("false_positive", 0)
            cat_total = sum(signals.values())
            by_category.append(
                CategoryAccuracy(
                    category=cat,
                    accepted=cat_accepted,
                    false_positive=cat_fp,
                    total=cat_total,
                    acceptance_rate=cat_accepted / cat_total if cat_total > 0 else 0.0,
                )
            )

        trend_result = await db.execute(
            select(
                func.date_trunc("week", ReviewFeedback.created_at).label("week_start"),
                ReviewFeedback.signal,
                func.count().label("cnt"),
            )
            .where(repo_filter, date_filter)
            .group_by(text("week_start"), ReviewFeedback.signal)
            .order_by(text("week_start"))
        )

        week_data: dict[str, dict[str, int]] = {}
        for row in trend_result.all():
            week_key = str(row.week_start.date()) if row.week_start else "unknown"
            if week_key not in week_data:
                week_data[week_key] = {}
            week_data[week_key][row.signal] = row.cnt

        trend = []
        for week, signals in sorted(week_data.items()):
            w_accepted = signals.get("accepted", 0) + signals.get("fixed", 0)
            w_total = sum(signals.values())
            trend.append(
                AccuracyPoint(
                    week_start=week,
                    acceptance_rate=w_accepted / w_total if w_total > 0 else 0.0,
                    total_feedback=w_total,
                )
            )

        fp_result = await db.execute(
            select(
                ReviewComment.body,
                ReviewComment.category,
                func.count().label("cnt"),
            )
            .join(ReviewFeedback, ReviewFeedback.review_comment_id == ReviewComment.id)
            .where(
                repo_filter,
                date_filter,
                ReviewFeedback.signal == "false_positive",
            )
            .group_by(ReviewComment.body, ReviewComment.category)
            .order_by(text("cnt DESC"))
            .limit(10)
        )

        top_fp = [
            FalsePositivePattern(
                pattern_text=row.body[:200],
                count=row.cnt,
                category=row.category,
            )
            for row in fp_result.all()
        ]

        return AccuracyMetrics(
            overall_acceptance_rate=round(overall_acceptance, 4),
            overall_false_positive_rate=round(overall_fp_rate, 4),
            by_category=by_category,
            trend=trend,
            top_false_positive_patterns=top_fp,
        )
