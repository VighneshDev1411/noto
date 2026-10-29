import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin, UUIDMixin


class ReviewJob(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "review_jobs"

    repository_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    pr_number: Mapped[int] = mapped_column(Integer, nullable=False)
    pr_action: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    payload: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    repository: Mapped["Repository"] = relationship(back_populates="review_jobs")  # type: ignore[name-defined]  # noqa: F821
    reviews: Mapped[list["Review"]] = relationship(back_populates="job", cascade="all, delete-orphan")


class Review(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "reviews"

    job_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("review_jobs.id", ondelete="CASCADE"), nullable=True)
    repository_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    pr_number: Mapped[int] = mapped_column(Integer, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    github_review_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    cost_usd: Mapped[float | None] = mapped_column(Numeric(10, 6), nullable=True)
    input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    head_sha: Mapped[str | None] = mapped_column(String(40), nullable=True)
    original_finding_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    filtered_finding_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    input_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    job: Mapped["ReviewJob"] = relationship(back_populates="reviews")
    repository: Mapped["Repository"] = relationship(back_populates="reviews")  # type: ignore[name-defined]  # noqa: F821
    comments: Mapped[list["ReviewComment"]] = relationship(back_populates="review", cascade="all, delete-orphan")
    auto_fix_prs: Mapped[list["AutoFixPR"]] = relationship(back_populates="review", cascade="all, delete-orphan")  # type: ignore[name-defined]  # noqa: F821


class ReviewComment(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "review_comments"

    review_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    side: Mapped[str] = mapped_column(String(8), nullable=False, default="RIGHT")
    body: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    github_comment_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    confidence_score: Mapped[int | None] = mapped_column(Integer, nullable=True)

    review: Mapped["Review"] = relationship(back_populates="comments")
    feedback: Mapped[list["ReviewFeedback"]] = relationship(back_populates="review_comment", cascade="all, delete-orphan")


class ReviewFeedback(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "review_feedback"

    review_comment_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("review_comments.id", ondelete="SET NULL"), nullable=True
    )
    review_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False)
    repository_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    github_comment_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    signal: Mapped[str] = mapped_column(String(32), nullable=False)
    feedback_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    developer_login: Mapped[str] = mapped_column(String(256), nullable=False)

    review_comment: Mapped["ReviewComment | None"] = relationship(back_populates="feedback")
