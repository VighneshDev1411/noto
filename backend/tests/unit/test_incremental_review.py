from unittest.mock import AsyncMock, MagicMock

from src.services.github import GitHubService


class TestGetCompareDiff:
    async def test_returns_diff_text(self) -> None:
        svc = GitHubService(token="test-token")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = "diff --git a/file.py b/file.py\n+new line\n"
        mock_response.headers = {}

        svc._rate_limiter = MagicMock()
        svc._rate_limiter.wait_if_needed = AsyncMock()
        svc._rate_limiter.update_from_headers = MagicMock()

        mock_client = MagicMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client.is_closed = False
        svc._client = mock_client

        diff = await svc.get_compare_diff("owner", "repo", "oldsha", "newsha")
        assert "+new line" in diff
        mock_client.get.assert_called_once()
        call_args = mock_client.get.call_args
        assert "oldsha...newsha" in str(call_args)

    async def test_get_commits_returns_first_lines(self) -> None:
        svc = GitHubService(token="test-token")
        svc._rate_limiter = MagicMock()
        svc._rate_limiter.wait_if_needed = AsyncMock()
        svc._rate_limiter.update_from_headers = MagicMock()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {}
        mock_response.json = MagicMock(
            return_value=[
                {"commit": {"message": "feat: add feature\n\nBody text here"}},
                {"commit": {"message": "fix: bug fix"}},
            ]
        )

        mock_client = MagicMock()
        mock_client.request = AsyncMock(return_value=mock_response)
        mock_client.is_closed = False
        svc._client = mock_client

        commits = await svc.get_commits("owner", "repo", 1)
        assert commits == ["feat: add feature", "fix: bug fix"]


class TestPostIssueComment:
    async def test_posts_comment_returns_id(self) -> None:
        svc = GitHubService(token="test-token")
        svc._rate_limiter = MagicMock()
        svc._rate_limiter.wait_if_needed = AsyncMock()
        svc._rate_limiter.update_from_headers = MagicMock()

        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.json = MagicMock(return_value={"id": 42})
        mock_response.headers = {}

        mock_client = MagicMock()
        mock_client.request = AsyncMock(return_value=mock_response)
        mock_client.is_closed = False
        svc._client = mock_client

        comment_id = await svc.post_issue_comment("owner", "repo", 1, "## PR Summary\n\nRisk: LOW")
        assert comment_id == 42
