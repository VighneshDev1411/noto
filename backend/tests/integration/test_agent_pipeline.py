import json
from unittest.mock import AsyncMock, MagicMock, patch

from src.schemas.github import PullRequest
from src.schemas.review import ReviewResult
from src.services.agent.service import AgentService
from src.utils.diff_parser import DiffFile, DiffLine, FileStatus, Hunk, LineType


def _make_pr() -> PullRequest:
    return PullRequest(
        number=42,
        title="Refactor payment processing",
        body="Moves payment logic to a dedicated service",
        state="open",
        head_sha="deadbeef",
        head_ref="feat/payments",
        base_sha="cafebabe",
        base_ref="main",
        additions=120,
        deletions=30,
        changed_files=5,
        user_login="dev",
    )


def _make_diff_files() -> list[DiffFile]:
    line = DiffLine(type=LineType.ADD, content="+result = db.execute(query)", new_line_number=10, position=1)
    hunk = Hunk(old_start=1, old_count=1, new_start=1, new_count=2, lines=[line])
    return [DiffFile(path="src/payments.py", status=FileStatus.MODIFIED, hunks=[hunk])]


def _make_planner_response(domains: list[str]) -> MagicMock:
    block = MagicMock()
    block.type = "text"
    block.text = json.dumps({"active_domains": domains, "reasoning": "test"})
    resp = MagicMock()
    resp.content = [block]
    resp.usage.input_tokens = 10
    resp.usage.output_tokens = 10
    return resp


def _make_tool_response(file_path: str, line_num: int, severity: str, category: str) -> MagicMock:
    block = MagicMock()
    block.type = "tool_use"
    block.name = "post_review_comment"
    block.input = {
        "file_path": file_path,
        "line_number": line_num,
        "severity": severity,
        "category": category,
        "body": f"Test finding: {severity} {category}",
    }
    resp = MagicMock()
    resp.content = [block]
    resp.usage.input_tokens = 100
    resp.usage.output_tokens = 50
    return resp


def _make_summary_response(text: str) -> MagicMock:
    block = MagicMock()
    block.type = "text"
    block.text = text
    resp = MagicMock()
    resp.content = [block]
    resp.usage.input_tokens = 30
    resp.usage.output_tokens = 60
    return resp


class TestAgentPipelineIntegration:
    async def test_full_graph_returns_review_result(self) -> None:
        mock_rag = MagicMock()
        mock_rag.retrieve_patterns = AsyncMock(return_value=[])

        call_count = 0
        planner_called = False
        specialist_calls: list[str] = []

        async def mock_create(**kwargs: object) -> MagicMock:
            nonlocal call_count, planner_called
            call_count += 1
            tools = kwargs.get("tools")
            if tools is None:
                if not planner_called:
                    planner_called = True
                    return _make_planner_response(["security", "bug"])
                return _make_summary_response("Critical SQL injection detected.")
            domain = str(kwargs.get("system", ""))
            if "security" in domain:
                specialist_calls.append("security")
                return _make_tool_response("src/payments.py", 10, "critical", "security")
            specialist_calls.append("bug")
            return _make_tool_response("src/payments.py", 10, "high", "bug")

        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(side_effect=mock_create)

        with patch("anthropic.AsyncAnthropic") as mock_anthropic_cls:
            mock_anthropic_cls.return_value = mock_client
            svc = AgentService(rag_service=mock_rag)
            svc._anthropic = mock_client

            result = await svc.run_review(pr=_make_pr(), diff_files=_make_diff_files())

        assert isinstance(result, ReviewResult)
        assert result.input_tokens > 0
        assert result.output_tokens > 0
        assert result.cost_usd > 0.0

    async def test_full_graph_deduplicates_findings(self) -> None:
        mock_rag = MagicMock()
        mock_rag.retrieve_patterns = AsyncMock(return_value=[])

        planner_done = False

        async def mock_create(**kwargs: object) -> MagicMock:
            nonlocal planner_done
            tools = kwargs.get("tools")
            if tools is None:
                if not planner_done:
                    planner_done = True
                    return _make_planner_response(["security", "bug"])
                return _make_summary_response("Duplicate finding deduped correctly.")
            return _make_tool_response("src/payments.py", 10, "high", "security")

        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(side_effect=mock_create)

        with patch("anthropic.AsyncAnthropic") as mock_anthropic_cls:
            mock_anthropic_cls.return_value = mock_client
            svc = AgentService(rag_service=mock_rag)
            svc._anthropic = mock_client

            result = await svc.run_review(pr=_make_pr(), diff_files=_make_diff_files())

        assert len(result.findings) == 1
        assert result.findings[0].file_path == "src/payments.py"
        assert result.findings[0].line_number == 10

    async def test_rag_failure_does_not_block_review(self) -> None:
        mock_rag = MagicMock()
        mock_rag.retrieve_patterns = AsyncMock(side_effect=Exception("voyage down"))

        mock_db = MagicMock()

        planner_done = False

        async def mock_create(**kwargs: object) -> MagicMock:
            nonlocal planner_done
            tools = kwargs.get("tools")
            if tools is None:
                if not planner_done:
                    planner_done = True
                    return _make_planner_response(["bug"])
                return _make_summary_response("Review complete.")
            return _make_tool_response("src/x.py", 5, "medium", "bug")

        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(side_effect=mock_create)

        with patch("anthropic.AsyncAnthropic") as mock_anthropic_cls:
            mock_anthropic_cls.return_value = mock_client
            svc = AgentService(rag_service=mock_rag)
            svc._anthropic = mock_client

            result = await svc.run_review(pr=_make_pr(), diff_files=_make_diff_files(), db=mock_db)

        assert isinstance(result, ReviewResult)
        mock_rag.retrieve_patterns.assert_called_once()

    async def test_empty_diff_returns_empty_findings(self) -> None:
        mock_rag = MagicMock()
        mock_rag.retrieve_patterns = AsyncMock(return_value=[])

        planner_done = False

        async def mock_create(**kwargs: object) -> MagicMock:
            nonlocal planner_done
            tools = kwargs.get("tools")
            if tools is None:
                if not planner_done:
                    planner_done = True
                    return _make_planner_response(["style"])
                return _make_summary_response("No issues found.")
            block = MagicMock()
            block.type = "text"
            block.text = "LGTM"
            resp = MagicMock()
            resp.content = [block]
            resp.usage.input_tokens = 50
            resp.usage.output_tokens = 10
            return resp

        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(side_effect=mock_create)

        with patch("anthropic.AsyncAnthropic") as mock_anthropic_cls:
            mock_anthropic_cls.return_value = mock_client
            svc = AgentService(rag_service=mock_rag)
            svc._anthropic = mock_client

            result = await svc.run_review(pr=_make_pr(), diff_files=[])

        assert result.findings == []
        assert isinstance(result.summary, str)
