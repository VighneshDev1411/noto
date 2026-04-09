from unittest.mock import AsyncMock, MagicMock

from src.schemas.webhook import PRReviewCommentPayload
from src.services.feedback_handler import classify_signal, handle_review_comment_feedback


def _make_payload(
    action: str = "created",
    body: str = "false positive",
    in_reply_to_id: int | None = 999,
    comment_id: int = 111,
    user: str = "dev",
    pr_number: int = 42,
) -> PRReviewCommentPayload:
    return PRReviewCommentPayload.model_validate(
        {
            "action": action,
            "comment": {
                "id": comment_id,
                "body": body,
                "user": {"login": user},
                "in_reply_to_id": in_reply_to_id,
            },
            "pull_request": {"number": pr_number},
            "repository": {"full_name": "owner/repo", "name": "repo", "owner": {"login": "owner"}},
        }
    )


class TestClassifySignal:
    def test_false_positive(self) -> None:
        assert classify_signal("this is a false positive") == "false_positive"

    def test_fp_abbreviation(self) -> None:
        assert classify_signal("fp, not applicable here") == "false_positive"

    def test_fixed(self) -> None:
        assert classify_signal("Fixed in the latest commit") == "fixed"

    def test_resolved(self) -> None:
        assert classify_signal("resolved, thanks") == "fixed"

    def test_accepted(self) -> None:
        assert classify_signal("good catch, will fix") == "accepted"

    def test_agree(self) -> None:
        assert classify_signal("agree, noted") == "accepted"

    def test_dismissed_fallback(self) -> None:
        assert classify_signal("I disagree with this review") == "dismissed"

    def test_empty_body(self) -> None:
        assert classify_signal("") == "dismissed"


class TestHandleReviewCommentFeedback:
    async def test_ignores_non_created_action(self) -> None:
        payload = _make_payload(action="deleted")
        db = MagicMock()
        result = await handle_review_comment_feedback(db=db, payload=payload)
        assert result is False

    async def test_ignores_top_level_comment(self) -> None:
        payload = _make_payload(in_reply_to_id=None)
        db = MagicMock()
        result = await handle_review_comment_feedback(db=db, payload=payload)
        assert result is False

    async def test_ignores_unknown_github_comment_id(self) -> None:
        payload = _make_payload(in_reply_to_id=999)

        mock_scalar = MagicMock()
        mock_scalar.scalar_one_or_none = MagicMock(return_value=None)
        db = MagicMock()
        db.execute = AsyncMock(return_value=mock_scalar)

        result = await handle_review_comment_feedback(db=db, payload=payload)
        assert result is False

    async def test_records_feedback_and_suppresses_on_false_positive(self) -> None:
        payload = _make_payload(body="wrong, false positive")

        review_comment = MagicMock()
        review_comment.id = "rc-uuid"
        review_comment.review_id = "rev-uuid"
        review_comment.category = "security"
        review_comment.body = "SQL injection risk"
        review_comment.github_comment_id = 999

        review = MagicMock()
        review.id = "rev-uuid"
        review.repository_id = "repo-uuid"

        call_count = 0

        async def mock_execute(stmt: object, params: object = None) -> MagicMock:
            nonlocal call_count
            call_count += 1
            result = MagicMock()
            if call_count == 1:
                result.scalar_one_or_none = MagicMock(return_value=review_comment)
            elif call_count == 2:
                result.scalar_one_or_none = MagicMock(return_value=review)
            else:
                result.scalar_one_or_none = MagicMock(return_value=None)
                result.fetchall = MagicMock(return_value=[])
            return result

        db = MagicMock()
        db.execute = AsyncMock(side_effect=mock_execute)
        db.add = MagicMock()
        db.flush = AsyncMock()

        result = await handle_review_comment_feedback(db=db, payload=payload)

        assert result is True
        db.add.assert_called_once()
        db.flush.assert_called_once()
