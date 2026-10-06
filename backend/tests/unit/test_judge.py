from unittest.mock import AsyncMock, MagicMock

import pytest

from src.schemas.review import ReviewFinding
from src.services.agent.nodes.judge import _extract_hunk_context, judge_node
from src.services.agent.state import AgentState


def _make_finding(file_path: str, line_number: int, severity: str = "high", category: str = "bug") -> ReviewFinding:
    return ReviewFinding(
        file_path=file_path,
        line_number=line_number,
        severity=severity,
        category=category,
        body=f"{severity} issue at {file_path}:{line_number}",
    )


def _make_state(findings: list[ReviewFinding]) -> AgentState:
    return AgentState(
        pr=MagicMock(title="Test PR", number=1, additions=10, deletions=2, changed_files=1),
        diff_files=[],
        repository_id=None,
        rag_context="",
        rag_pattern_ids=[],
        active_domains=[],
        planner_reasoning="",
        specialist_results=[],
        final_findings=findings,
        final_summary="",
        judge_scores=[],
        original_finding_count=0,
        filtered_finding_count=0,
        total_input_tokens=0,
        total_output_tokens=0,
        total_cost_usd=0.0,
    )


def _make_config(client: object = None) -> dict:
    return {"configurable": {"anthropic_client": client}}


def _make_judge_response(scores: list[dict]) -> MagicMock:
    block = MagicMock()
    block.type = "tool_use"
    block.name = "score_findings"
    block.input = {"scores": scores}
    resp = MagicMock()
    resp.content = [block]
    resp.usage.input_tokens = 50
    resp.usage.output_tokens = 80
    return resp


class TestJudgeNode:
    async def test_filters_low_confidence_findings(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from src.config import settings

        monkeypatch.setattr(settings, "AGENT_JUDGE_ENABLED", True)
        monkeypatch.setattr(settings, "AGENT_JUDGE_THRESHOLD", 40)

        findings = [
            _make_finding("auth.py", 10, "critical"),
            _make_finding("utils.py", 20, "low"),
        ]
        client = MagicMock()
        client.messages.create = AsyncMock(
            return_value=_make_judge_response(
                [
                    {"finding_index": 0, "confidence": 85, "reasoning": "valid SQL injection"},
                    {"finding_index": 1, "confidence": 20, "reasoning": "stylistic nitpick"},
                ]
            )
        )

        state = _make_state(findings)
        result = await judge_node(state, _make_config(client=client))

        assert result["original_finding_count"] == 2
        assert result["filtered_finding_count"] == 1
        assert len(result["final_findings"]) == 1
        assert result["final_findings"][0].confidence_score == 85

    async def test_applies_severity_and_category_corrections(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from src.config import settings

        monkeypatch.setattr(settings, "AGENT_JUDGE_ENABLED", True)
        monkeypatch.setattr(settings, "AGENT_JUDGE_THRESHOLD", 40)

        findings = [
            _make_finding("page.jsx", 425, "medium", "style"),
            _make_finding("page.jsx", 219, "low", "style"),
        ]
        client = MagicMock()
        client.messages.create = AsyncMock(
            return_value=_make_judge_response(
                [
                    {"finding_index": 0, "confidence": 82},
                    {
                        "finding_index": 1,
                        "confidence": 88,
                        "severity": "medium",
                        "category": "bug",
                        "reasoning": "garbled user-visible text is a bug",
                    },
                ]
            )
        )

        result = await judge_node(_make_state(findings), _make_config(client=client))

        regraded = next(f for f in result["final_findings"] if f.line_number == 219)
        assert (regraded.severity, regraded.category) == ("medium", "bug")
        untouched = next(f for f in result["final_findings"] if f.line_number == 425)
        assert (untouched.severity, untouched.category) == ("medium", "style")
        score = next(s for s in result["judge_scores"] if s["finding_index"] == 1)
        assert score["severity_from"] == "low"
        assert score["category_from"] == "style"

    async def test_sorts_by_corrected_severity_and_ignores_invalid_labels(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from src.config import settings

        monkeypatch.setattr(settings, "AGENT_JUDGE_ENABLED", True)
        monkeypatch.setattr(settings, "AGENT_JUDGE_THRESHOLD", 40)

        findings = [
            _make_finding("a.py", 1, "high"),
            _make_finding("b.py", 2, "low"),
            _make_finding("c.py", 3, "medium"),
        ]
        client = MagicMock()
        client.messages.create = AsyncMock(
            return_value=_make_judge_response(
                [
                    {"finding_index": 0, "confidence": 90},
                    {"finding_index": 1, "confidence": 90, "severity": "critical"},
                    {"finding_index": 2, "confidence": 90, "severity": "urgent", "category": "nonsense"},
                ]
            )
        )

        result = await judge_node(_make_state(findings), _make_config(client=client))

        assert [(f.file_path, f.severity) for f in result["final_findings"]] == [
            ("b.py", "critical"),
            ("a.py", "high"),
            ("c.py", "medium"),
        ]
        assert result["final_findings"][2].category == "bug"

    async def test_passes_through_when_disabled(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from src.config import settings

        monkeypatch.setattr(settings, "AGENT_JUDGE_ENABLED", False)

        findings = [_make_finding("x.py", 1)]
        state = _make_state(findings)
        result = await judge_node(state, _make_config(client=MagicMock()))

        assert len(result["final_findings"]) == 1
        assert result["filtered_finding_count"] == 0
        assert result["total_cost_usd"] == 0.0

    async def test_passes_through_with_no_client(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from src.config import settings

        monkeypatch.setattr(settings, "AGENT_JUDGE_ENABLED", True)

        findings = [_make_finding("x.py", 1)]
        state = _make_state(findings)
        result = await judge_node(state, _make_config(client=None))

        assert len(result["final_findings"]) == 1
        assert result["filtered_finding_count"] == 0

    async def test_handles_empty_findings(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from src.config import settings

        monkeypatch.setattr(settings, "AGENT_JUDGE_ENABLED", True)

        state = _make_state([])
        result = await judge_node(state, _make_config(client=MagicMock()))
        assert result["final_findings"] == []
        assert result["original_finding_count"] == 0

    async def test_keeps_all_above_threshold(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from src.config import settings

        monkeypatch.setattr(settings, "AGENT_JUDGE_ENABLED", True)
        monkeypatch.setattr(settings, "AGENT_JUDGE_THRESHOLD", 40)

        findings = [_make_finding("a.py", 1), _make_finding("b.py", 2)]
        client = MagicMock()
        client.messages.create = AsyncMock(
            return_value=_make_judge_response(
                [
                    {"finding_index": 0, "confidence": 90},
                    {"finding_index": 1, "confidence": 75},
                ]
            )
        )

        state = _make_state(findings)
        result = await judge_node(state, _make_config(client=client))

        assert len(result["final_findings"]) == 2
        assert result["filtered_finding_count"] == 0

    async def test_falls_back_on_api_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from src.config import settings

        monkeypatch.setattr(settings, "AGENT_JUDGE_ENABLED", True)

        findings = [_make_finding("x.py", 1)]
        client = MagicMock()
        client.messages.create = AsyncMock(side_effect=Exception("api timeout"))

        state = _make_state(findings)
        result = await judge_node(state, _make_config(client=client))

        assert len(result["final_findings"]) == 1
        assert result["filtered_finding_count"] == 0

    async def test_accumulates_judge_costs(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from src.config import settings

        monkeypatch.setattr(settings, "AGENT_JUDGE_ENABLED", True)
        monkeypatch.setattr(settings, "AGENT_JUDGE_THRESHOLD", 40)

        findings = [_make_finding("a.py", 1)]
        client = MagicMock()
        client.messages.create = AsyncMock(return_value=_make_judge_response([{"finding_index": 0, "confidence": 90}]))

        state = _make_state(findings)
        result = await judge_node(state, _make_config(client=client))

        assert result["total_input_tokens"] == 50
        assert result["total_output_tokens"] == 80
        assert result["total_cost_usd"] > 0


class TestExtractHunkContext:
    def test_returns_empty_for_missing_file(self) -> None:
        assert _extract_hunk_context([], "missing.py", 10) == ""

    def test_returns_hunk_lines_for_matching_file(self) -> None:
        hunk = MagicMock()
        hunk.new_start = 1
        hunk.new_count = 10
        line = MagicMock()
        line.content = "def foo():"
        hunk.lines = [line]

        diff_file = MagicMock()
        diff_file.path = "foo.py"
        diff_file.hunks = [hunk]

        result = _extract_hunk_context([diff_file], "foo.py", 5)
        assert "def foo():" in result
