from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.schemas.github import PullRequest
from src.schemas.review import ReviewResult
from src.services.claude import ClaudeService
from src.utils.diff_parser import parse_diff

SAMPLE_DIFF = """diff --git a/app.py b/app.py
index abc..def 100644
--- a/app.py
+++ b/app.py
@@ -1,5 +1,6 @@
 import os
+import subprocess

 def run_command(user_input):
-    os.system(user_input)
+    subprocess.run(user_input, shell=True)
"""

SAMPLE_PR = PullRequest(
    number=42,
    title="Add subprocess support",
    body="Refactored command execution",
    state="open",
    head_sha="abc123",
    head_ref="feature/subprocess",
    base_sha="def456",
    base_ref="main",
    additions=2,
    deletions=1,
    changed_files=1,
    user_login="devuser",
)


def _make_tool_use_block(file_path: str, line_number: int, severity: str, category: str, body: str) -> MagicMock:
    block = MagicMock()
    block.type = "tool_use"
    block.name = "post_review_comment"
    block.input = {
        "file_path": file_path,
        "line_number": line_number,
        "severity": severity,
        "category": category,
        "body": body,
    }
    return block


def _make_text_block(text: str) -> MagicMock:
    block = MagicMock()
    block.type = "text"
    block.text = text
    return block


def _make_mock_response(content: list, input_tokens: int = 500, output_tokens: int = 200) -> MagicMock:
    usage = MagicMock()
    usage.input_tokens = input_tokens
    usage.output_tokens = output_tokens

    response = MagicMock()
    response.content = content
    response.usage = usage
    return response


class TestClaudeService:
    @pytest.fixture
    def service(self) -> ClaudeService:
        return ClaudeService()

    @pytest.fixture
    def diff_files(self):  # type: ignore[no-untyped-def]
        return parse_diff(SAMPLE_DIFF)

    async def test_review_returns_findings(self, service: ClaudeService, diff_files) -> None:  # type: ignore[no-untyped-def]
        tool_block = _make_tool_use_block(
            file_path="app.py",
            line_number=5,
            severity="critical",
            category="security",
            body="Using `shell=True` with user input is a command injection vulnerability.",
        )
        text_block = _make_text_block("This PR introduces a critical security issue.")
        mock_response = _make_mock_response([tool_block, text_block])

        with patch.object(service._client.messages, "create", new=AsyncMock(return_value=mock_response)):
            result = await service.review_diff(SAMPLE_PR, diff_files)

        assert isinstance(result, ReviewResult)
        assert len(result.findings) == 1
        assert result.findings[0].severity == "critical"
        assert result.findings[0].category == "security"
        assert result.findings[0].file_path == "app.py"
        assert result.findings[0].line_number == 5

    async def test_review_calculates_cost(self, service: ClaudeService, diff_files) -> None:  # type: ignore[no-untyped-def]
        mock_response = _make_mock_response([], input_tokens=1_000_000, output_tokens=1_000_000)

        with patch.object(service._client.messages, "create", new=AsyncMock(return_value=mock_response)):
            result = await service.review_diff(SAMPLE_PR, diff_files)

        assert abs(result.cost_usd - 18.0) < 0.001

    async def test_review_skips_invalid_tool_calls(self, service: ClaudeService, diff_files) -> None:  # type: ignore[no-untyped-def]
        bad_block = MagicMock()
        bad_block.type = "tool_use"
        bad_block.name = "post_review_comment"
        bad_block.input = {"invalid": "data"}

        good_block = _make_tool_use_block("app.py", 5, "high", "bug", "Real issue.")
        mock_response = _make_mock_response([bad_block, good_block])

        with patch.object(service._client.messages, "create", new=AsyncMock(return_value=mock_response)):
            result = await service.review_diff(SAMPLE_PR, diff_files)

        assert len(result.findings) == 1

    async def test_review_text_only_response(self, service: ClaudeService, diff_files) -> None:  # type: ignore[no-untyped-def]
        text_block = _make_text_block("No issues found. The code looks good.")
        mock_response = _make_mock_response([text_block])

        with patch.object(service._client.messages, "create", new=AsyncMock(return_value=mock_response)):
            result = await service.review_diff(SAMPLE_PR, diff_files)

        assert len(result.findings) == 0
        assert "No issues found" in result.summary

    async def test_review_multiple_findings(self, service: ClaudeService, diff_files) -> None:  # type: ignore[no-untyped-def]
        blocks = [
            _make_tool_use_block("app.py", 5, "critical", "security", "Command injection risk."),
            _make_tool_use_block("app.py", 2, "low", "style", "Unused import."),
        ]
        mock_response = _make_mock_response(blocks)

        with patch.object(service._client.messages, "create", new=AsyncMock(return_value=mock_response)):
            result = await service.review_diff(SAMPLE_PR, diff_files)

        assert len(result.findings) == 2
        severities = {f.severity for f in result.findings}
        assert "critical" in severities
        assert "low" in severities
