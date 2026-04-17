from unittest.mock import AsyncMock, MagicMock

from src.schemas.review import ReviewFinding
from src.services.agent.nodes.synthesizer import _deduplicate, synthesizer_node
from src.services.agent.state import AgentState, SpecialistResult


def _make_finding(file_path: str, line_number: int, severity: str, category: str = "bug") -> ReviewFinding:
    return ReviewFinding(
        file_path=file_path,
        line_number=line_number,
        severity=severity,
        category=category,
        body=f"{severity} issue at {file_path}:{line_number}",
    )


def _make_specialist_result(domain: str, findings: list[ReviewFinding]) -> SpecialistResult:
    return SpecialistResult(
        domain=domain,
        findings=findings,
        summary="",
        input_tokens=0,
        output_tokens=0,
    )


def _make_state(specialist_results: list[SpecialistResult]) -> AgentState:
    return AgentState(
        pr=MagicMock(),
        diff_files=[],
        repository_id=None,
        rag_context="",
        rag_pattern_ids=[],
        active_domains=[],
        planner_reasoning="",
        specialist_results=specialist_results,
        final_findings=[],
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


def _make_summary_response(text: str) -> MagicMock:
    block = MagicMock()
    block.type = "text"
    block.text = text
    resp = MagicMock()
    resp.content = [block]
    resp.usage.input_tokens = 50
    resp.usage.output_tokens = 100
    return resp


class TestDeduplicate:
    def test_deduplicates_same_line_keeps_higher_severity(self) -> None:
        results = [
            _make_specialist_result("bug", [_make_finding("auth.py", 5, "low")]),
            _make_specialist_result("security", [_make_finding("auth.py", 5, "critical")]),
        ]
        deduped = _deduplicate(results)
        assert len(deduped) == 1
        assert deduped[0].severity == "critical"

    def test_preserves_different_lines(self) -> None:
        results = [
            _make_specialist_result("bug", [_make_finding("auth.py", 5, "high")]),
            _make_specialist_result("security", [_make_finding("auth.py", 10, "critical")]),
        ]
        deduped = _deduplicate(results)
        assert len(deduped) == 2

    def test_sorts_by_severity(self) -> None:
        results = [
            _make_specialist_result(
                "mixed",
                [
                    _make_finding("a.py", 1, "suggestion"),
                    _make_finding("b.py", 2, "critical"),
                    _make_finding("c.py", 3, "medium"),
                    _make_finding("d.py", 4, "high"),
                ],
            )
        ]
        deduped = _deduplicate(results)
        severities = [f.severity for f in deduped]
        assert severities == ["critical", "high", "medium", "suggestion"]

    def test_empty_results(self) -> None:
        assert _deduplicate([]) == []

    def test_deduplicates_across_multiple_specialists(self) -> None:
        results = [
            _make_specialist_result("security", [_make_finding("x.py", 1, "high")]),
            _make_specialist_result("bug", [_make_finding("x.py", 1, "medium")]),
            _make_specialist_result("style", [_make_finding("x.py", 1, "low")]),
        ]
        deduped = _deduplicate(results)
        assert len(deduped) == 1
        assert deduped[0].severity == "high"


class TestSynthesizerNode:
    async def test_calls_claude_for_summary(self) -> None:
        client = MagicMock()
        client.messages.create = AsyncMock(return_value=_make_summary_response("Critical SQL injection found."))

        results = [_make_specialist_result("security", [_make_finding("db.py", 10, "critical")])]
        state = _make_state(results)
        result = await synthesizer_node(state, _make_config(client=client))

        assert result["final_summary"] == "Critical SQL injection found."
        assert len(result["final_findings"]) == 1

    async def test_no_client_produces_fallback_summary(self) -> None:
        results = [_make_specialist_result("bug", [_make_finding("x.py", 1, "high")])]
        state = _make_state(results)
        result = await synthesizer_node(state, _make_config(client=None))
        assert isinstance(result["final_summary"], str)
        assert len(result["final_summary"]) > 0

    async def test_empty_findings_produces_clean_summary(self) -> None:
        state = _make_state([])
        result = await synthesizer_node(state, _make_config(client=None))
        assert "No significant issues" in result["final_summary"]
        assert result["final_findings"] == []

    async def test_accumulates_synthesizer_tokens(self) -> None:
        client = MagicMock()
        client.messages.create = AsyncMock(return_value=_make_summary_response("Good PR."))
        results = [_make_specialist_result("style", [_make_finding("x.py", 1, "low")])]
        state = _make_state(results)
        result = await synthesizer_node(state, _make_config(client=client))
        assert result["total_input_tokens"] == 50
        assert result["total_output_tokens"] == 100
