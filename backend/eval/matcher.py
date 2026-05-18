from __future__ import annotations

from typing import TYPE_CHECKING

from eval.schemas import ExpectedFinding, FindingMatch

if TYPE_CHECKING:
    from src.schemas.review import ReviewFinding

_SEVERITY_ORDER = {"suggestion": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def _severity_close(expected: str, actual: str) -> bool:
    return abs(_SEVERITY_ORDER.get(expected, 2) - _SEVERITY_ORDER.get(actual, 2)) <= 1


def _category_match(expected: str, actual: str) -> bool:
    return expected.lower() == actual.lower()


def match_findings(
    expected: list[ExpectedFinding],
    actual: list[ReviewFinding],
) -> list[FindingMatch]:
    matches: list[FindingMatch] = []
    used_actual: set[int] = set()

    for exp in expected:
        best_idx: int | None = None
        best_delta: int | None = None

        for idx, act in enumerate(actual):
            if idx in used_actual:
                continue
            if act.file_path != exp.file_path:
                continue
            if not _category_match(exp.category, act.category):
                continue
            delta = abs(act.line_number - exp.line_number)
            if delta > exp.line_tolerance:
                continue
            if best_delta is None or delta < best_delta:
                best_delta = delta
                best_idx = idx

        if best_idx is not None:
            act = actual[best_idx]
            used_actual.add(best_idx)
            matches.append(
                FindingMatch(
                    match_type="true_positive",
                    expected=exp,
                    actual=act,
                    line_delta=best_delta,
                    category_match=True,
                    severity_match=_severity_close(exp.severity, act.severity),
                )
            )
        else:
            matches.append(
                FindingMatch(
                    match_type="false_negative",
                    expected=exp,
                    actual=None,
                )
            )

    for idx, act in enumerate(actual):
        if idx in used_actual:
            continue
        matches.append(
            FindingMatch(
                match_type="false_positive",
                expected=None,
                actual=act,
            )
        )

    return matches
