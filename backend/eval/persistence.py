from __future__ import annotations

import json
from typing import TYPE_CHECKING

from src.models.eval import EvalResult, EvalRun

if TYPE_CHECKING:
    from pathlib import Path

    from sqlalchemy.ext.asyncio import AsyncSession

    from eval.schemas import RunSummary


async def persist_run(db: AsyncSession, summary: RunSummary) -> EvalRun:
    run = EvalRun(
        id=summary.run_id,
        suite_name=summary.suite_name,
        git_sha=summary.git_sha,
        model_specialist=summary.model_specialist,
        model_planner=summary.model_planner,
        model_judge=summary.model_judge,
        settings_snapshot=dict(summary.settings_snapshot),
        started_at=summary.started_at,
        completed_at=summary.completed_at,
        total_cases=summary.total_cases,
        completed_cases=summary.completed_cases,
        failed_cases=summary.failed_cases,
        avg_precision=summary.avg_precision,
        avg_recall=summary.avg_recall,
        avg_f1=summary.avg_f1,
        false_positive_rate=summary.false_positive_rate,
        total_cost_usd=summary.total_cost_usd,
        avg_cost_usd=summary.avg_cost_usd,
        p50_latency_ms=summary.p50_latency_ms,
        p95_latency_ms=summary.p95_latency_ms,
    )
    db.add(run)
    await db.flush()

    for case in summary.cases:
        result = EvalResult(
            run_id=run.id,
            fixture_id=case.fixture_id,
            true_positives=case.true_positives,
            false_positives=case.false_positives,
            false_negatives=case.false_negatives,
            precision_score=case.precision,
            recall_score=case.recall,
            f1_score=case.f1,
            cost_usd=case.cost_usd,
            duration_ms=case.duration_ms,
            input_tokens=case.input_tokens,
            output_tokens=case.output_tokens,
            matches=[m.model_dump(mode="json") for m in case.matches],
            summary=case.summary or None,
            error=case.error,
            errored=case.error is not None,
        )
        db.add(result)

    await db.commit()
    return run


def write_snapshot(path: Path, summary: RunSummary) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = summary.model_dump(mode="json")
    path.write_text(json.dumps(data, indent=2, sort_keys=True, default=str) + "\n")
