import uuid

from sqlalchemy import BigInteger, Boolean, ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin, UUIDMixin


class Repository(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "repositories"
    __table_args__ = (UniqueConstraint("github_owner", "github_repo", name="uq_repo_owner_name"),)

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    github_owner: Mapped[str] = mapped_column(String(256), nullable=False)
    github_repo: Mapped[str] = mapped_column(String(256), nullable=False)
    webhook_secret: Mapped[str] = mapped_column(String(256), nullable=False)
    github_webhook_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user: Mapped["User"] = relationship(back_populates="repositories")  # type: ignore[name-defined]  # noqa: F821
    review_jobs: Mapped[list["ReviewJob"]] = relationship(back_populates="repository", cascade="all, delete-orphan")  # type: ignore[name-defined]  # noqa: F821
    reviews: Mapped[list["Review"]] = relationship(back_populates="repository", cascade="all, delete-orphan")  # type: ignore[name-defined]  # noqa: F821
