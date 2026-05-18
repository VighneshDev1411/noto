from __future__ import annotations

import time
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import structlog

from eval.matcher import match_findings
from eval.schemas import CaseResult, Fixture, RunSummary
from eval.scoring import aggregate, case_metrics
from eval.stub_rag import NoOpRAGService
from src.config import settings
from src.schemas.github import PullRequest
from src.services.agent.service import AgentService
from src.services.rag import RAGService
from src.utils.diff_parser import parse_diff

logger = structlog.get_logger()

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_fixtures(suite: str, name_filter: str | None = None, limit: int | None = None) -> list[Fixture]:
    if suite == "v1":
        sources = ["synthetic", "oss"]
    elif suite == "synthetic":
        sources = ["synthetic"]
    elif suite == "oss":
        sources = ["oss"]
    else:
        raise ValueError(f"Unknown suite: {suite}")

    fixtures: list[Fixture] = []
    for source in sources:
        source_dir = FIXTURES_DIR / source
        if not source_dir.is_dir():
            continue
        for path in sorted(source_dir.glob("*.json")):
            fixture = Fixture.model_validate_json(path.read_text())
            fixtures.append(fixture)

    if name_filter:
        if name_filter.endswith("/*"):
            prefix = name_filter[:-2]
            fixtures = [f for f in fixtures if f.source == prefix]
        else:
            fixtures = [f for f in fixtures if name_filter in f.id]

    if limit is not None:
        fixtures = fixtures[:limit]

    return fixtures


def _pr_from_fixture(fixture: Fixture) -> PullRequest:
    diff_lines = fixture.diff.split("\n")
    additions = sum(1 for line in diff_lines if line.startswith("+") and not line.startswith("+++"))
    deletions = sum(1 for line in diff_lines if line.startswith("-") and not line.startswith("---"))
    changed = fixture.diff.count("diff --git")

    return PullRequest(
        number=fixture.pr_number or 1,
        title=fixture.pr_title,
        body=fixture.pr_body,
        state="open",
        head_sha="eval0000",
        head_ref="eval/branch",
        base_sha="eval0001",
        base_ref="main",
        additions=additions,
        deletions=deletions,
        changed_files=changed,
        user_login="eval-bot",
    )


class EvalRunner:
    def __init__(self, agent: AgentService | None = None) -> None:
        if agent is None:
            try:
                rag: RAGService | NoOpRAGService = RAGService() if settings.VOYAGE_API_KEY else NoOpRAGService()
            except Exception:
                rag = NoOpRAGService()
            agent = AgentService(rag_service=cast("RAGService", rag))
        self._agent = agent

    async def run_fixture(self, fixture: Fixture) -> CaseResult:
        pr = _pr_from_fixture(fixture)
        diff_files = parse_diff(fixture.diff)

        start = time.monotonic()
        error: str | None = None
        findings = []
        summary = ""
        cost = 0.0
        input_tokens = 0
        output_tokens = 0

        try:
            result = await self._agent.run_review(pr=pr, diff_files=diff_files, db=None, repository_id=None)
            findings = result.findings
            summary = result.summary
            cost = result.cost_usd
            input_tokens = result.input_tokens
            output_tokens = result.output_tokens
        except Exception as exc:
            error = str(exc)
            logger.warning("eval_case_failed", fixture_id=fixture.id, error=error)

        duration_ms = int((time.monotonic() - start) * 1000)
        matches = match_findings(fixture.expected_findings, findings)
        tp, fp, fn, precision, recall, f1 = case_metrics(matches)

        return CaseResult(
            fixture_id=fixture.id,
            matches=matches,
            true_positives=tp,
            false_positives=fp,
            false_negatives=fn,
            precision=precision,
            recall=recall,
            f1=f1,
            cost_usd=cost,
            duration_ms=duration_ms,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            summary=summary,
            error=error,
        )

    async def run_suite(self, suite: str, fixtures: list[Fixture]) -> RunSummary:
        started = datetime.now(UTC)
        cases: list[CaseResult] = []

        for i, fixture in enumerate(fixtures, start=1):
            logger.info("eval_case_start", fixture_id=fixture.id, idx=i, total=len(fixtures))
            case = await self.run_fixture(fixture)
            logger.info(
                "eval_case_done",
                fixture_id=fixture.id,
                precision=case.precision,
                recall=case.recall,
                f1=case.f1,
                cost_usd=case.cost_usd,
                duration_ms=case.duration_ms,
            )
            cases.append(case)

        completed = datetime.now(UTC)
        agg = aggregate(cases)

        return RunSummary(
            suite_name=suite,
            git_sha=_git_sha(),
            model_specialist=settings.AGENT_SPECIALIST_MODEL,
            model_planner=settings.AGENT_PLANNER_MODEL,
            model_judge=settings.AGENT_JUDGE_MODEL if settings.AGENT_JUDGE_ENABLED else None,
            settings_snapshot={
                "agent_specialist_model": settings.AGENT_SPECIALIST_MODEL,
                "agent_planner_model": settings.AGENT_PLANNER_MODEL,
                "agent_synthesizer_model": settings.AGENT_SYNTHESIZER_MODEL,
                "agent_judge_enabled": settings.AGENT_JUDGE_ENABLED,
                "agent_judge_threshold": settings.AGENT_JUDGE_THRESHOLD,
                "agent_rag_top_k": settings.AGENT_RAG_TOP_K,
            },
            started_at=started,
            completed_at=completed,
            total_cases=len(cases),
            completed_cases=sum(1 for c in cases if c.error is None),
            failed_cases=sum(1 for c in cases if c.error is not None),
            avg_precision=cast("float", agg["avg_precision"]),
            avg_recall=cast("float", agg["avg_recall"]),
            avg_f1=cast("float", agg["avg_f1"]),
            false_positive_rate=cast("float", agg["false_positive_rate"]),
            total_cost_usd=cast("float", agg["total_cost_usd"]),
            avg_cost_usd=cast("float", agg["avg_cost_usd"]),
            p50_latency_ms=cast("int", agg["p50_latency_ms"]),
            p95_latency_ms=cast("int", agg["p95_latency_ms"]),
            cases=cases,
        )


def _git_sha() -> str | None:
    try:
        import subprocess

        result = subprocess.run(  # noqa: S603
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        return result.stdout.strip() or None
    except Exception:
        return None
