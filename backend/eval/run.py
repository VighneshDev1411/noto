from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from eval.persistence import persist_run, write_snapshot
from eval.runner import EvalRunner, load_fixtures
from src.config import settings

if TYPE_CHECKING:
    from eval.schemas import RunSummary

DEFAULT_SNAPSHOT_DIR = Path(__file__).parent / "snapshots" / "runs"


def _format_summary(summary: RunSummary, verbose: bool) -> str:
    lines: list[str] = []
    lines.append("=" * 72)
    lines.append(f"EVAL SUMMARY  suite={summary.suite_name}  run_id={summary.run_id}")
    lines.append("=" * 72)
    lines.append(f"Specialist model: {summary.model_specialist}")
    lines.append(f"Planner model:    {summary.model_planner}")
    if summary.model_judge:
        lines.append(f"Judge model:      {summary.model_judge}")
    if summary.git_sha:
        lines.append(f"Git SHA:          {summary.git_sha}")
    lines.append("")
    lines.append(f"Cases:            {summary.completed_cases}/{summary.total_cases}  (failed: {summary.failed_cases})")
    lines.append(f"Avg precision:    {summary.avg_precision:.3f}")
    lines.append(f"Avg recall:       {summary.avg_recall:.3f}")
    lines.append(f"Avg F1:           {summary.avg_f1:.3f}")
    lines.append(f"FP rate:          {summary.false_positive_rate:.3f}")
    lines.append(f"Total cost:       ${summary.total_cost_usd:.4f}")
    lines.append(f"Avg $/case:       ${summary.avg_cost_usd:.4f}")
    lines.append(f"p50 latency:      {summary.p50_latency_ms}ms")
    lines.append(f"p95 latency:      {summary.p95_latency_ms}ms")

    if verbose:
        lines.append("")
        lines.append("-" * 72)
        for case in summary.cases:
            status = "ERR" if case.error else "OK "
            lines.append(
                f"[{status}] {case.fixture_id:50s} "
                f"P={case.precision:.2f} R={case.recall:.2f} F1={case.f1:.2f} "
                f"tp={case.true_positives} fp={case.false_positives} fn={case.false_negatives} "
                f"${case.cost_usd:.4f} {case.duration_ms}ms"
            )
            if case.error:
                lines.append(f"     error: {case.error}")
    return "\n".join(lines)


async def _run(
    suite: str,
    name_filter: str | None,
    limit: int | None,
    specialist_model: str | None,
    planner_model: str | None,
    no_db: bool,
    output_path: Path | None,
    verbose: bool,
) -> int:
    if specialist_model:
        settings.AGENT_SPECIALIST_MODEL = specialist_model
    if planner_model:
        settings.AGENT_PLANNER_MODEL = planner_model

    fixtures = load_fixtures(suite, name_filter=name_filter, limit=limit)
    if not fixtures:
        print(f"No fixtures matched suite={suite} filter={name_filter}", file=sys.stderr)
        return 1

    runner = EvalRunner()
    summary = await runner.run_suite(suite, fixtures)

    print(_format_summary(summary, verbose=verbose))

    snapshot_path = output_path or (DEFAULT_SNAPSHOT_DIR / f"{datetime.now().strftime('%Y-%m-%dT%H-%M-%S')}_{suite}_run.json")
    write_snapshot(snapshot_path, summary)
    print(f"\nSnapshot written to {snapshot_path}")

    if not no_db:
        try:
            from src.database import async_session_factory

            async with async_session_factory() as session:
                run = await persist_run(session, summary)
            print(f"Persisted run id={run.id} to database")
        except Exception as exc:
            print(f"WARNING: DB persistence failed: {exc}", file=sys.stderr)

    return 2 if summary.failed_cases > 0 else 0


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m eval.run", description="Run agent eval suite")
    parser.add_argument("--suite", default="synthetic", choices=["v1", "synthetic", "oss"])
    parser.add_argument("--filter", dest="name_filter", default=None, help="Substring or 'synthetic/*' / 'oss/*'")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--specialist-model", default=None)
    parser.add_argument("--planner-model", default=None)
    parser.add_argument("--no-db", action="store_true", help="Skip database persistence")
    parser.add_argument("--output", type=Path, default=None, help="Snapshot output path")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    code = asyncio.run(
        _run(
            suite=args.suite,
            name_filter=args.name_filter,
            limit=args.limit,
            specialist_model=args.specialist_model,
            planner_model=args.planner_model,
            no_db=args.no_db,
            output_path=args.output,
            verbose=args.verbose,
        )
    )
    sys.exit(code)


if __name__ == "__main__":
    main()
