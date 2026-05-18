import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin, UUIDMixin


class EvalRun(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "eval_runs"

    suite_name: Mapped[str] = mapped_column(String(64), nullable=False)
    git_sha: Mapped[str | None] = mapped_column(String(64), nullable=True)
    model_specialist: Mapped[str] = mapped_column(String(128), nullable=False)
    model_planner: Mapped[str] = mapped_column(String(128), nullable=False)
    model_judge: Mapped[str | None] = mapped_column(String(128), nullable=True)
    settings_snapshot: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    total_cases: Mapped[int] = mapped_column(Integer, nullable=False)
    completed_cases: Mapped[int] = mapped_column(Integer, nullable=False)
    failed_cases: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    avg_precision: Mapped[float] = mapped_column(Float, nullable=False)
    avg_recall: Mapped[float] = mapped_column(Float, nullable=False)
    avg_f1: Mapped[float] = mapped_column(Float, nullable=False)
    false_positive_rate: Mapped[float] = mapped_column(Float, nullable=False)
    total_cost_usd: Mapped[float] = mapped_column(Numeric(12, 6), nullable=False)
    avg_cost_usd: Mapped[float] = mapped_column(Numeric(12, 6), nullable=False)
    p50_latency_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    p95_latency_ms: Mapped[int] = mapped_column(Integer, nullable=False)

    results: Mapped[list["EvalResult"]] = relationship(back_populates="run", cascade="all, delete-orphan")


class EvalResult(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "eval_results"

    run_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("eval_runs.id", ondelete="CASCADE"), nullable=False)
    fixture_id: Mapped[str] = mapped_column(String(256), nullable=False)
    true_positives: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    false_positives: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    false_negatives: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    precision_score: Mapped[float] = mapped_column(Float, nullable=False)
    recall_score: Mapped[float] = mapped_column(Float, nullable=False)
    f1_score: Mapped[float] = mapped_column(Float, nullable=False)
    cost_usd: Mapped[float] = mapped_column(Numeric(10, 6), nullable=False, default=0)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    matches: Mapped[list[dict[str, object]]] = mapped_column(JSON, nullable=False, default=list)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    errored: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    run: Mapped["EvalRun"] = relationship(back_populates="results")
