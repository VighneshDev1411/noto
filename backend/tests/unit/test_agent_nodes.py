import json
from unittest.mock import AsyncMock, MagicMock

from src.schemas.github import PullRequest
from src.services.agent.nodes.planner import planner_node
from src.services.agent.nodes.rag import rag_node
from src.services.agent.nodes.specialists import _run_specialist
from src.services.agent.state import AgentState


def _make_pr() -> PullRequest:
    return PullRequest(
        number=1,
        title="Add user authentication",
        body="Adds JWT-based auth to the login endpoint",
        state="open",
        head_sha="abc123",
        head_ref="feat/auth",
        base_sha="def456",
        base_ref="main",
        additions=50,
        deletions=5,
        changed_files=3,
        user_login="developer",
    )


def _make_state(pr: PullRequest | None = None, rag_context: str = "") -> AgentState:
    return AgentState(
        pr=pr or _make_pr(),
        diff_files=[],
        repository_id=None,
        rag_context=rag_context,
        rag_pattern_ids=[],
        active_domains=[],
        planner_reasoning="",
        specialist_results=[],
        final_findings=[],
        final_summary="",
        judge_scores=[],
        original_finding_count=0,
        filtered_finding_count=0,
        total_input_tokens=0,
        total_output_tokens=0,
        total_cost_usd=0.0,
    )


def _make_config(client: object = None, rag_service: object = None, db: object = None) -> dict:
    return {"configurable": {"anthropic_client": client, "rag_service": rag_service, "db": db}}


def _make_text_response(text: str) -> MagicMock:
    block = MagicMock()
    block.type = "text"
    block.text = text
    resp = MagicMock()
    resp.content = [block]
    resp.usage.input_tokens = 10
    resp.usage.output_tokens = 20
    return resp


def _make_tool_response(findings: list[dict]) -> MagicMock:
    blocks = []
    for f in findings:
        block = MagicMock()
        block.type = "tool_use"
        block.name = "post_review_comment"
        block.input = f
        blocks.append(block)
    resp = MagicMock()
    resp.content = blocks
    resp.usage.input_tokens = 100
    resp.usage.output_tokens = 200
    return resp


class TestPlannerNode:
    async def test_selects_security_for_auth_diff(self) -> None:
        client = MagicMock()
        client.messages.create = AsyncMock(
            return_value=_make_text_response(
                json.dumps({"active_domains": ["security", "bug"], "reasoning": "auth code touched"})
            )
        )
        state = _make_state()
        result = await planner_node(state, _make_config(client=client))
        assert "security" in result["active_domains"]
        assert "bug" in result["active_domains"]
        assert result["total_input_tokens"] == 10
        assert result["total_output_tokens"] == 20

    async def test_falls_back_to_all_domains_on_bad_json(self) -> None:
        client = MagicMock()
        client.messages.create = AsyncMock(return_value=_make_text_response("not valid json"))
        state = _make_state()
        result = await planner_node(state, _make_config(client=client))
        assert set(result["active_domains"]) == {"security", "bug", "style", "performance"}

    async def test_falls_back_to_all_domains_on_empty_domains(self) -> None:
        client = MagicMock()
        client.messages.create = AsyncMock(return_value=_make_text_response(json.dumps({"active_domains": [], "reasoning": ""})))
        state = _make_state()
        result = await planner_node(state, _make_config(client=client))
        assert set(result["active_domains"]) == {"security", "bug", "style", "performance"}

    async def test_falls_back_on_client_exception(self) -> None:
        client = MagicMock()
        client.messages.create = AsyncMock(side_effect=Exception("api error"))
        state = _make_state()
        result = await planner_node(state, _make_config(client=client))
        assert set(result["active_domains"]) == {"security", "bug", "style", "performance"}
        assert result["total_cost_usd"] == 0.0

    async def test_no_client_falls_back(self) -> None:
        state = _make_state()
        result = await planner_node(state, _make_config(client=None))
        assert set(result["active_domains"]) == {"security", "bug", "style", "performance"}


class TestRagNode:
    async def test_returns_context_from_rag_service(self) -> None:
        mock_result = MagicMock()
        mock_result.id = "uuid-1"
        mock_result.domain = "security"
        mock_result.severity = "high"
        mock_result.pattern_text = "SQL injection via string formatting"

        mock_rag = MagicMock()
        mock_rag.retrieve_patterns = AsyncMock(return_value=[mock_result])
        mock_db = MagicMock()

        state = _make_state()
        result = await rag_node(state, _make_config(rag_service=mock_rag, db=mock_db))

        assert "security" in result["rag_context"]
        assert "SQL injection" in result["rag_context"]
        assert result["rag_pattern_ids"] == ["uuid-1"]

    async def test_returns_empty_on_exception(self) -> None:
        mock_rag = MagicMock()
        mock_rag.retrieve_patterns = AsyncMock(side_effect=Exception("voyage timeout"))
        mock_db = MagicMock()

        state = _make_state()
        result = await rag_node(state, _make_config(rag_service=mock_rag, db=mock_db))
        assert result["rag_context"] == ""
        assert result["rag_pattern_ids"] == []

    async def test_returns_empty_when_no_rag_service(self) -> None:
        state = _make_state()
        result = await rag_node(state, _make_config(rag_service=None, db=None))
        assert result["rag_context"] == ""


class TestSpecialistNode:
    async def test_parses_tool_calls_into_findings(self) -> None:
        client = MagicMock()
        client.messages.create = AsyncMock(
            return_value=_make_tool_response(
                [
                    {
                        "file_path": "src/auth.py",
                        "line_number": 42,
                        "severity": "critical",
                        "category": "security",
                        "body": "SQL injection via string formatting",
                    }
                ]
            )
        )
        state = _make_state()
        result = await _run_specialist(state, "security", client)

        assert len(result["specialist_results"]) == 1
        specialist = result["specialist_results"][0]
        assert specialist["domain"] == "security"
        assert len(specialist["findings"]) == 1
        assert specialist["findings"][0].severity == "critical"

    async def test_keeps_model_category_and_falls_back_to_domain(self) -> None:
        client = MagicMock()
        client.messages.create = AsyncMock(
            return_value=_make_tool_response(
                [
                    {"file_path": "page.jsx", "line_number": 219, "severity": "medium", "category": "bug", "body": "garbled"},
                    {"file_path": "page.jsx", "line_number": 425, "severity": "low", "category": "other", "body": "dup"},
                ]
            )
        )
        result = await _run_specialist(_make_state(), "style", client)
        categories = [f.category for f in result["specialist_results"][0]["findings"]]
        assert categories == ["bug", "style"]

    async def test_skips_invalid_tool_calls(self) -> None:
        client = MagicMock()
        client.messages.create = AsyncMock(
            return_value=_make_tool_response(
                [
                    {"file_path": "", "line_number": 0, "severity": "high", "category": "bug", "body": "issue"},
                    {"file_path": "src/x.py", "line_number": -1, "severity": "high", "category": "bug", "body": ""},
                ]
            )
        )
        state = _make_state()
        result = await _run_specialist(state, "bug", client)
        assert result["specialist_results"][0]["findings"] == []

    async def test_returns_empty_findings_on_exception(self) -> None:
        client = MagicMock()
        client.messages.create = AsyncMock(side_effect=Exception("rate limit"))
        state = _make_state()
        result = await _run_specialist(state, "performance", client)
        assert result["specialist_results"][0]["findings"] == []
        assert result["total_cost_usd"] == 0.0

    async def test_accumulates_token_costs(self) -> None:
        client = MagicMock()
        client.messages.create = AsyncMock(return_value=_make_tool_response([]))
        state = _make_state()
        result = await _run_specialist(state, "style", client)
        assert result["total_input_tokens"] == 100
        assert result["total_output_tokens"] == 200
        assert result["total_cost_usd"] > 0
