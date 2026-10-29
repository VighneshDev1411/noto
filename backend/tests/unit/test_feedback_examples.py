import uuid
from unittest.mock import AsyncMock, MagicMock

from src.services.feedback_examples import FeedbackExampleService


def _make_few_shot_row(file_path: str, severity: str, category: str, body: str) -> MagicMock:
    row = MagicMock()
    row.file_path = file_path
    row.line_number = 10
    row.severity = severity
    row.category = category
    row.body = body
    row.signal = "accepted"
    return row


def _make_negative_row(file_path: str, body: str, category: str) -> MagicMock:
    row = MagicMock()
    row.file_path = file_path
    row.body = body
    row.category = category
    return row


class TestGetFewShotExamples:
    async def test_returns_examples(self) -> None:
        svc = FeedbackExampleService()
        repo_id = uuid.uuid4()

        mock_result = MagicMock()
        mock_result.all = MagicMock(
            return_value=[
                _make_few_shot_row("auth.py", "critical", "security", "SQL injection via f-string"),
            ]
        )
        db = MagicMock()
        db.execute = AsyncMock(return_value=mock_result)

        examples = await svc.get_few_shot_examples(db, repo_id, "security")
        assert len(examples) == 1
        assert examples[0].file_path == "auth.py"
        assert examples[0].severity == "critical"

    async def test_returns_empty_on_exception(self) -> None:
        svc = FeedbackExampleService()
        db = MagicMock()
        db.execute = AsyncMock(side_effect=Exception("db error"))

        examples = await svc.get_few_shot_examples(db, uuid.uuid4(), "bug")
        assert examples == []

    async def test_truncates_long_body(self) -> None:
        svc = FeedbackExampleService()

        long_body = "x" * 1000
        mock_result = MagicMock()
        mock_result.all = MagicMock(
            return_value=[
                _make_few_shot_row("x.py", "high", "bug", long_body),
            ]
        )
        db = MagicMock()
        db.execute = AsyncMock(return_value=mock_result)

        examples = await svc.get_few_shot_examples(db, uuid.uuid4(), "bug")
        assert len(examples[0].body) == 500


class TestGetNegativeExamples:
    async def test_returns_negatives(self) -> None:
        svc = FeedbackExampleService()

        mock_result = MagicMock()
        mock_result.all = MagicMock(
            return_value=[
                _make_negative_row("utils.py", "Flagged unused import but it's a type annotation", "style"),
            ]
        )
        db = MagicMock()
        db.execute = AsyncMock(return_value=mock_result)

        negatives = await svc.get_negative_examples(db, uuid.uuid4(), "style")
        assert len(negatives) == 1
        assert negatives[0].category == "style"

    async def test_returns_empty_on_exception(self) -> None:
        svc = FeedbackExampleService()
        db = MagicMock()
        db.execute = AsyncMock(side_effect=Exception("timeout"))

        negatives = await svc.get_negative_examples(db, uuid.uuid4(), "security")
        assert negatives == []


class TestComputeAccuracyMetrics:
    async def test_computes_rates(self) -> None:
        svc = FeedbackExampleService()

        call_count = 0

        async def mock_execute(stmt: object) -> MagicMock:
            nonlocal call_count
            call_count += 1
            result = MagicMock()
            if call_count == 1:
                row1 = MagicMock(signal="accepted", cnt=6)
                row2 = MagicMock(signal="false_positive", cnt=2)
                row3 = MagicMock(signal="dismissed", cnt=2)
                result.all = MagicMock(return_value=[row1, row2, row3])
            elif call_count == 2:
                row = MagicMock(category="security", signal="accepted", cnt=4)
                result.all = MagicMock(return_value=[row])
            elif call_count == 3 or call_count == 4:
                result.all = MagicMock(return_value=[])
            return result

        db = MagicMock()
        db.execute = AsyncMock(side_effect=mock_execute)

        metrics = await svc.compute_accuracy_metrics(db, uuid.uuid4(), days=90)
        assert metrics.overall_acceptance_rate == 0.6
        assert metrics.overall_false_positive_rate == 0.2

    async def test_handles_zero_feedback(self) -> None:
        svc = FeedbackExampleService()

        async def mock_execute(stmt: object) -> MagicMock:
            result = MagicMock()
            result.all = MagicMock(return_value=[])
            return result

        db = MagicMock()
        db.execute = AsyncMock(side_effect=mock_execute)

        metrics = await svc.compute_accuracy_metrics(db, uuid.uuid4())
        assert metrics.overall_acceptance_rate == 0.0
        assert metrics.overall_false_positive_rate == 0.0
        assert metrics.by_category == []
