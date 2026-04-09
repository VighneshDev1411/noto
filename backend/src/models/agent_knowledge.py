import uuid

from pgvector.sqlalchemy import Vector  # type: ignore[import-untyped]
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, TimestampMixin, UUIDMixin


class AgentKnowledge(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "agent_knowledge"

    repository_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("repositories.id", ondelete="SET NULL"), nullable=True)
    review_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("reviews.id", ondelete="SET NULL"), nullable=True)
    domain: Mapped[str] = mapped_column(String(32), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    pattern_text: Mapped[str] = mapped_column(Text(), nullable=False)
    file_extension: Mapped[str | None] = mapped_column(String(16), nullable=True)
    embedding: Mapped[list[float]] = mapped_column(Vector(1024), nullable=False)
    usage_count: Mapped[int] = mapped_column(Integer(), nullable=False, default=0)
    suppressed: Mapped[bool] = mapped_column(Boolean(), nullable=False, default=False)
