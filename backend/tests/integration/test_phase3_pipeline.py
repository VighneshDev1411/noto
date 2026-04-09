"""Integration tests for Phase 3 features end-to-end."""

from unittest.mock import AsyncMock, MagicMock

from src.schemas.github import PullRequest
from src.schemas.webhook import PRReviewCommentPayload
from src.services.agent.prompts.pr_summary import build_risk_context
from src.services.feedback_handler import classify_signal, handle_review_comment_feedback
from src.utils.diff_parser import DiffFile, DiffLine, FileStatus, Hunk, LineType


def _make_pr() -> PullRequest:
    return PullRequest(
        number=10,
        title="Fix SQL injection",
        body="Parameterize all raw queries",
        state="open",
        head_sha="abc123",
        head_ref="fix/sql",
        base_sha="def456",
        base_ref="main",
        additions=30,
        deletions=20,
        changed_files=3,
        user_login="dev",
    )


def _make_diff_files() -> list[DiffFile]:
    line = DiffLine(type=LineType.ADD, content="+result = db.execute(query)", new_line_number=5, position=1)
    hunk = Hunk(old_start=1, old_count=1, new_start=1, new_count=2, lines=[line])
    return [DiffFile(path="src/db.py", status=FileStatus.MODIFIED, hunks=[hunk])]


class TestFeedbackSignalClassification:
    def test_false_positive_variants(self) -> None:
        assert classify_signal("False Positive") == "false_positive"
        assert classify_signal("This is FP") == "false_positive"
        assert classify_signal("wrong finding") == "false_positive"

    def test_fixed_variants(self) -> None:
        assert classify_signal("Done") == "fixed"
        assert classify_signal("Fixed!") == "fixed"
        assert classify_signal("This has been resolved") == "fixed"

    def test_accepted_variants(self) -> None:
        assert classify_signal("Agree, will fix") == "accepted"
        assert classify_signal("Good catch!") == "accepted"
        assert classify_signal("Noted, thanks") == "accepted"

    def test_dismissed_fallback(self) -> None:
        assert classify_signal("OK") == "dismissed"
        assert classify_signal("") == "dismissed"


class TestFeedbackWebhookHandler:
    async def test_ignores_non_reply(self) -> None:
        payload = PRReviewCommentPayload.model_validate(
            {
                "action": "created",
                "comment": {"id": 1, "body": "some comment", "user": {"login": "dev"}, "in_reply_to_id": None},
                "pull_request": {"number": 1},
                "repository": {"full_name": "owner/repo", "name": "repo", "owner": {"login": "owner"}},
            }
        )
        db = MagicMock()
        result = await handle_review_comment_feedback(db=db, payload=payload)
        assert result is False

    async def test_ignores_unknown_comment(self) -> None:
        payload = PRReviewCommentPayload.model_validate(
            {
                "action": "created",
                "comment": {"id": 2, "body": "false positive", "user": {"login": "dev"}, "in_reply_to_id": 9999},
                "pull_request": {"number": 1},
                "repository": {"full_name": "owner/repo", "name": "repo", "owner": {"login": "owner"}},
            }
        )
        mock_result = MagicMock()
        mock_result.scalar_one_or_none = MagicMock(return_value=None)
        db = MagicMock()
        db.execute = AsyncMock(return_value=mock_result)

        result = await handle_review_comment_feedback(db=db, payload=payload)
        assert result is False


class TestPRSummaryRiskScoring:
    def test_high_risk_pr(self) -> None:
        pr_high = PullRequest(
            number=2,
            title="Mega refactor",
            body=None,
            state="open",
            head_sha="x",
            head_ref="feat",
            base_sha="y",
            base_ref="main",
            additions=800,
            deletions=400,
            changed_files=25,
            user_login="dev",
        )
        diff_files = [
            DiffFile(path="docker-compose.yml", status=FileStatus.MODIFIED, hunks=[]),
            DiffFile(path="alembic/versions/004.py", status=FileStatus.ADDED, hunks=[]),
        ]
        score, level = build_risk_context(pr_high, diff_files)
        assert level == "HIGH"

    def test_low_risk_pr_with_tests(self) -> None:
        pr_low = PullRequest(
            number=3,
            title="Add docstring",
            body=None,
            state="open",
            head_sha="x",
            head_ref="docs",
            base_sha="y",
            base_ref="main",
            additions=5,
            deletions=0,
            changed_files=1,
            user_login="dev",
        )
        diff_files = [
            DiffFile(path="tests/test_utils.py", status=FileStatus.MODIFIED, hunks=[]),
        ]
        score, level = build_risk_context(pr_low, diff_files)
        assert level == "LOW"
        assert score <= 30


class TestIncrementalReviewModel:
    def test_head_sha_on_review_model(self) -> None:
        from src.models.review import Review

        review = Review(
            job_id="00000000-0000-0000-0000-000000000001",
            repository_id="00000000-0000-0000-0000-000000000002",
            pr_number=5,
            summary="test",
            status="posted",
            head_sha="abc123def456",
        )
        assert review.head_sha == "abc123def456"

    def test_head_sha_nullable(self) -> None:
        from src.models.review import Review

        review = Review(
            job_id="00000000-0000-0000-0000-000000000001",
            repository_id="00000000-0000-0000-0000-000000000002",
            pr_number=5,
            summary="test",
            status="posted",
        )
        assert review.head_sha is None
