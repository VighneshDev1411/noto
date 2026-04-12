import uuid

from sqlalchemy import JSON, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin, UUIDMixin


class AutoFixPR(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "auto_fix_prs"

    review_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False)
    repository_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    source_pr_number: Mapped[int] = mapped_column(Integer, nullable=False)
    fix_pr_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fix_branch: Mapped[str] = mapped_column(String(256), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    fix_pr_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    findings_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    applied_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    commit_shas: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=list)

    review: Mapped["Review"] = relationship(back_populates="auto_fix_prs")  # type: ignore[name-defined]  # noqa: F821
    repository: Mapped["Repository"] = relationship()  # type: ignore[name-defined]  # noqa: F821
