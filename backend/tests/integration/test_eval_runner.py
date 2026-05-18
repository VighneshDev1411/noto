from __future__ import annotations

import json
from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, MagicMock

import pytest

from eval.persistence import write_snapshot
from eval.runner import EvalRunner, load_fixtures
from src.schemas.review import ReviewFinding, ReviewResult

if TYPE_CHECKING:
    from pathlib import Path


def _fixture(tmp_path: Path, name: str, body: dict) -> Path:
    path = tmp_path / f"{name}.json"
    path.write_text(json.dumps(body))
    return path


class TestLoadFixtures:
    def test_load_synthetic_suite(self) -> None:
        fixtures = load_fixtures("synthetic")
        ids = {f.id for f in fixtures}
        assert "synthetic/sql_injection_fstring" in ids
        assert "synthetic/benign_refactor" in ids
        assert len(fixtures) >= 6

    def test_filter_by_substring(self) -> None:
        fixtures = load_fixtures("synthetic", name_filter="sql_injection")
        assert len(fixtures) == 1
        assert fixtures[0].id == "synthetic/sql_injection_fstring"

    def test_limit(self) -> None:
        fixtures = load_fixtures("synthetic", limit=2)
        assert len(fixtures) == 2


class TestEvalRunner:
    @pytest.fixture
    def mock_agent(self) -> MagicMock:
        agent = MagicMock()
        agent.run_review = AsyncMock(
            return_value=ReviewResult(
                findings=[
                    ReviewFinding(
                        file_path="src/api/users.py",
                        line_number=10,
                        severity="high",
                        category="security",
                        body="SQL injection via f-string",
                    )
                ],
                summary="Looks bad",
                input_tokens=100,
                output_tokens=50,
                cost_usd=0.01,
            )
        )
        return agent

    async def test_run_fixture_matches_expected(self, mock_agent: MagicMock) -> None:
        fixtures = load_fixtures("synthetic", name_filter="sql_injection")
        runner = EvalRunner(agent=mock_agent)
        case = await runner.run_fixture(fixtures[0])
        assert case.error is None
        assert case.true_positives == 1
        assert case.false_positives == 0
        assert case.precision == 1.0
        assert case.recall == 1.0
        assert case.f1 == 1.0
        assert case.cost_usd == 0.01

    async def test_run_fixture_handles_agent_exception(self) -> None:
        agent = MagicMock()
        agent.run_review = AsyncMock(side_effect=RuntimeError("api down"))
        runner = EvalRunner(agent=agent)
        fixtures = load_fixtures("synthetic", limit=1)
        case = await runner.run_fixture(fixtures[0])
        assert case.error == "api down"
        assert case.duration_ms >= 0

    async def test_run_suite_aggregates_metrics(self, mock_agent: MagicMock) -> None:
        runner = EvalRunner(agent=mock_agent)
        fixtures = load_fixtures("synthetic", name_filter="sql_injection")
        summary = await runner.run_suite("synthetic", fixtures)
        assert summary.total_cases == 1
        assert summary.completed_cases == 1
        assert summary.failed_cases == 0
        assert summary.avg_precision == 1.0
        assert summary.model_specialist


class TestSnapshot:
    def test_write_snapshot_creates_valid_json(self, tmp_path: Path) -> None:
        from datetime import UTC, datetime

        from eval.schemas import CaseResult, RunSummary

        summary = RunSummary(
            suite_name="test",
            model_specialist="model-a",
            model_planner="model-b",
            started_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
            total_cases=1,
            completed_cases=1,
            failed_cases=0,
            avg_precision=1.0,
            avg_recall=1.0,
            avg_f1=1.0,
            false_positive_rate=0.0,
            total_cost_usd=0.01,
            avg_cost_usd=0.01,
            p50_latency_ms=100,
            p95_latency_ms=200,
            cases=[
                CaseResult(
                    fixture_id="x",
                    matches=[],
                    true_positives=0,
                    false_positives=0,
                    false_negatives=0,
                    precision=1.0,
                    recall=1.0,
                    f1=1.0,
                    cost_usd=0.0,
                    duration_ms=0,
                    input_tokens=0,
                    output_tokens=0,
                )
            ],
        )

        path = tmp_path / "snap.json"
        write_snapshot(path, summary)
        assert path.exists()
        data = json.loads(path.read_text())
        assert data["suite_name"] == "test"
        assert data["avg_f1"] == 1.0
