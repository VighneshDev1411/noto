from eval.matcher import match_findings
from eval.schemas import CaseResult, ExpectedFinding, FindingMatch
from eval.scoring import aggregate, case_metrics
from src.schemas.review import ReviewFinding


def _exp(line: int = 10) -> ExpectedFinding:
    return ExpectedFinding(file_path="a.py", line_number=line, severity="high", category="security")


def _act(line: int = 10) -> ReviewFinding:
    return ReviewFinding(file_path="a.py", line_number=line, severity="high", category="security", body="x")


def _make_case(matches: list[FindingMatch], **kw: object) -> CaseResult:
    tp, fp, fn, precision, recall, f1 = case_metrics(matches)
    return CaseResult(
        fixture_id=str(kw.get("fixture_id", "x")),
        matches=matches,
        true_positives=tp,
        false_positives=fp,
        false_negatives=fn,
        precision=precision,
        recall=recall,
        f1=f1,
        cost_usd=float(kw.get("cost_usd", 0.01)),  # type: ignore[arg-type]
        duration_ms=int(kw.get("duration_ms", 100)),  # type: ignore[arg-type]
        input_tokens=10,
        output_tokens=20,
    )


class TestCaseMetrics:
    def test_perfect_match_gives_f1_one(self) -> None:
        matches = match_findings([_exp()], [_act()])
        tp, fp, fn, p, r, f1 = case_metrics(matches)
        assert tp == 1
        assert fp == 0
        assert fn == 0
        assert p == 1.0
        assert r == 1.0
        assert f1 == 1.0

    def test_empty_expected_and_empty_actual_gives_perfect_score(self) -> None:
        tp, fp, fn, p, r, f1 = case_metrics([])
        assert (tp, fp, fn) == (0, 0, 0)
        assert p == 1.0 and r == 1.0 and f1 == 1.0

    def test_benign_with_predictions_gives_zero_precision(self) -> None:
        matches = match_findings([], [_act(), _act(line=20)])
        tp, fp, fn, p, r, f1 = case_metrics(matches)
        assert tp == 0
        assert fp == 2
        assert p == 0.0
        assert f1 == 0.0

    def test_missed_finding_gives_zero_recall(self) -> None:
        matches = match_findings([_exp()], [])
        tp, fp, fn, p, r, f1 = case_metrics(matches)
        assert fn == 1
        assert r == 0.0


class TestAggregate:
    def test_aggregate_empty_returns_zeros(self) -> None:
        agg = aggregate([])
        assert agg["avg_f1"] == 0.0
        assert agg["p95_latency_ms"] == 0

    def test_aggregate_excludes_errored_cases(self) -> None:
        ok = _make_case(match_findings([_exp()], [_act()]), cost_usd=0.05, duration_ms=200)
        bad = _make_case([], cost_usd=0.0, duration_ms=50)
        bad.error = "boom"
        agg = aggregate([ok, bad])
        assert agg["avg_precision"] == 1.0
        assert agg["total_cost_usd"] == 0.05

    def test_aggregate_computes_percentiles(self) -> None:
        cases = [_make_case(match_findings([_exp()], [_act()]), duration_ms=d) for d in [100, 200, 300, 400, 500]]
        agg = aggregate(cases)
        assert agg["p50_latency_ms"] in (300, 200)
        assert agg["p95_latency_ms"] == 500

    def test_false_positive_rate(self) -> None:
        matches = match_findings([], [_act(), _act(line=20)])
        case = _make_case(matches)
        agg = aggregate([case])
        assert agg["false_positive_rate"] == 1.0
