import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.services.autofix import AutoFixService, SuggestionInfo


def _make_comment(file_path: str, line_number: int, body: str) -> MagicMock:
    comment = MagicMock()
    comment.id = uuid.uuid4()
    comment.file_path = file_path
    comment.line_number = line_number
    comment.body = body
    return comment


class TestCollectSuggestions:
    def test_extracts_suggestion_blocks(self) -> None:
        github = MagicMock()
        svc = AutoFixService(github)
        comments = [
            _make_comment("auth.py", 10, "Issue:\n```suggestion\nfixed_line()\n```"),
            _make_comment("auth.py", 20, "Another:\n```suggestion\nother_fix()\n```"),
        ]
        result = svc._collect_suggestions(comments)
        assert "auth.py" in result
        assert len(result["auth.py"]) == 2
        assert result["auth.py"][0].line_number == 20
        assert result["auth.py"][1].line_number == 10

    def test_skips_comments_without_suggestion(self) -> None:
        github = MagicMock()
        svc = AutoFixService(github)
        comments = [
            _make_comment("auth.py", 10, "This is just a comment, no suggestion block"),
        ]
        result = svc._collect_suggestions(comments)
        assert result == {}

    def test_groups_by_file(self) -> None:
        github = MagicMock()
        svc = AutoFixService(github)
        comments = [
            _make_comment("a.py", 5, "```suggestion\nfix_a()\n```"),
            _make_comment("b.py", 10, "```suggestion\nfix_b()\n```"),
        ]
        result = svc._collect_suggestions(comments)
        assert len(result) == 2
        assert len(result["a.py"]) == 1
        assert len(result["b.py"]) == 1

    def test_sorts_descending_by_line_number(self) -> None:
        github = MagicMock()
        svc = AutoFixService(github)
        comments = [
            _make_comment("x.py", 5, "```suggestion\nline5()\n```"),
            _make_comment("x.py", 50, "```suggestion\nline50()\n```"),
            _make_comment("x.py", 20, "```suggestion\nline20()\n```"),
        ]
        result = svc._collect_suggestions(comments)
        lines = [s.line_number for s in result["x.py"]]
        assert lines == [50, 20, 5]


class TestApplyFileSuggestions:
    async def test_applies_single_suggestion(self) -> None:
        github = MagicMock()
        github.get_file_content_with_sha = AsyncMock(return_value=("line1\nline2\nline3", "sha123"))
        github.update_file = AsyncMock(return_value="commit_abc")

        svc = AutoFixService(github)
        suggestions = [SuggestionInfo(line_number=2, code="fixed_line2", comment_id=uuid.uuid4())]

        result = await svc._apply_file_suggestions("owner", "repo", "branch", "file.py", suggestions)

        assert result == "commit_abc"
        call_args = github.update_file.call_args
        assert "fixed_line2" in call_args.kwargs["content"]

    async def test_applies_multiple_suggestions_bottom_to_top(self) -> None:
        github = MagicMock()
        github.get_file_content_with_sha = AsyncMock(return_value=("a\nb\nc\nd\ne", "sha123"))
        github.update_file = AsyncMock(return_value="commit_xyz")

        svc = AutoFixService(github)
        suggestions = [
            SuggestionInfo(line_number=4, code="D_FIXED", comment_id=uuid.uuid4()),
            SuggestionInfo(line_number=2, code="B_FIXED", comment_id=uuid.uuid4()),
        ]

        await svc._apply_file_suggestions("owner", "repo", "branch", "file.py", suggestions)

        written_content = github.update_file.call_args.kwargs["content"]
        assert "B_FIXED" in written_content
        assert "D_FIXED" in written_content


class TestCreateFixPR:
    async def test_creates_branch_and_pr(self) -> None:
        github = MagicMock()
        github.get_pull_request = AsyncMock(return_value=MagicMock(head_sha="abc", base_ref="main"))
        github.create_branch = AsyncMock()
        github.get_file_content_with_sha = AsyncMock(return_value=("old_code\n", "sha1"))
        github.update_file = AsyncMock(return_value="commit1")
        github.create_pull_request = AsyncMock(return_value=(99, "https://github.com/o/r/pull/99"))

        svc = AutoFixService(github)

        review = MagicMock()
        review.id = uuid.uuid4()
        review.pr_number = 42
        comment = _make_comment("auth.py", 1, "Fix:\n```suggestion\nnew_code\n```")
        review.comments = [comment]

        autofix = MagicMock()
        autofix.id = uuid.uuid4()

        repository = MagicMock()
        repository.github_owner = "owner"
        repository.github_repo = "repo"

        mock_result = MagicMock()
        mock_result.scalar_one = MagicMock(return_value=review)
        db = MagicMock()
        db.execute = AsyncMock(return_value=mock_result)
        db.commit = AsyncMock()

        result = await svc.create_fix_pr(db, autofix, review, repository)

        assert result.status == "created"
        assert result.fix_pr_number == 99
        github.create_branch.assert_called_once()
        github.create_pull_request.assert_called_once()

    async def test_fails_when_no_suggestions(self) -> None:
        github = MagicMock()
        github.get_pull_request = AsyncMock(return_value=MagicMock(head_sha="abc", base_ref="main"))

        svc = AutoFixService(github)

        review = MagicMock()
        review.id = uuid.uuid4()
        review.pr_number = 42
        review.comments = [_make_comment("x.py", 1, "No suggestion block here")]

        mock_result = MagicMock()
        mock_result.scalar_one = MagicMock(return_value=review)
        db = MagicMock()
        db.execute = AsyncMock(return_value=mock_result)
        db.commit = AsyncMock()

        autofix = MagicMock()
        autofix.id = uuid.uuid4()

        repository = MagicMock()
        repository.github_owner = "owner"
        repository.github_repo = "repo"

        result = await svc.create_fix_pr(db, autofix, review, repository)
        assert result.status == "failed"
        assert "No suggestions" in result.error_message
