from eval.matcher import match_findings
from eval.schemas import ExpectedFinding
from src.schemas.review import ReviewFinding


def _exp(
    file: str = "a.py", line: int = 10, severity: str = "high", category: str = "security", tolerance: int = 2
) -> ExpectedFinding:
    return ExpectedFinding(
        file_path=file,
        line_number=line,
        severity=severity,  # type: ignore[arg-type]
        category=category,  # type: ignore[arg-type]
        line_tolerance=tolerance,
    )


def _act(file: str = "a.py", line: int = 10, severity: str = "high", category: str = "security") -> ReviewFinding:
    return ReviewFinding(file_path=file, line_number=line, severity=severity, category=category, body="x")


class TestMatcher:
    def test_exact_match_is_true_positive(self) -> None:
        matches = match_findings([_exp()], [_act()])
        assert len(matches) == 1
        assert matches[0].match_type == "true_positive"
        assert matches[0].line_delta == 0
        assert matches[0].severity_match is True

    def test_line_within_tolerance_matches(self) -> None:
        matches = match_findings([_exp(line=10, tolerance=2)], [_act(line=12)])
        assert matches[0].match_type == "true_positive"
        assert matches[0].line_delta == 2

    def test_line_outside_tolerance_is_false_negative_and_false_positive(self) -> None:
        matches = match_findings([_exp(line=10, tolerance=1)], [_act(line=15)])
        kinds = sorted(m.match_type for m in matches)
        assert kinds == ["false_negative", "false_positive"]

    def test_different_file_does_not_match(self) -> None:
        matches = match_findings([_exp(file="a.py")], [_act(file="b.py")])
        kinds = sorted(m.match_type for m in matches)
        assert kinds == ["false_negative", "false_positive"]

    def test_different_category_does_not_match(self) -> None:
        matches = match_findings([_exp(category="security")], [_act(category="style")])
        kinds = sorted(m.match_type for m in matches)
        assert kinds == ["false_negative", "false_positive"]

    def test_severity_close_within_one_level(self) -> None:
        matches = match_findings([_exp(severity="high")], [_act(severity="medium")])
        assert matches[0].match_type == "true_positive"
        assert matches[0].severity_match is True

    def test_severity_far_still_matches_but_flagged(self) -> None:
        matches = match_findings([_exp(severity="critical")], [_act(severity="low")])
        assert matches[0].match_type == "true_positive"
        assert matches[0].severity_match is False

    def test_benign_fixture_predictions_all_false_positive(self) -> None:
        matches = match_findings([], [_act(), _act(line=20)])
        assert all(m.match_type == "false_positive" for m in matches)
        assert len(matches) == 2

    def test_each_expected_matches_at_most_one_actual(self) -> None:
        expected = [_exp(line=10)]
        actual = [_act(line=10), _act(line=11)]
        matches = match_findings(expected, actual)
        tps = [m for m in matches if m.match_type == "true_positive"]
        fps = [m for m in matches if m.match_type == "false_positive"]
        assert len(tps) == 1
        assert len(fps) == 1

    def test_greedy_picks_nearest_line(self) -> None:
        expected = [_exp(line=10, tolerance=5)]
        actual = [_act(line=14), _act(line=11)]
        matches = match_findings(expected, actual)
        tp = next(m for m in matches if m.match_type == "true_positive")
        assert tp.actual is not None
        assert tp.actual.line_number == 11
