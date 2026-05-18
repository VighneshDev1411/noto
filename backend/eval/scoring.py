from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from eval.schemas import CaseResult, FindingMatch


def case_metrics(matches: list[FindingMatch]) -> tuple[int, int, int, float, float, float]:
    tp = sum(1 for m in matches if m.match_type == "true_positive")
    fp = sum(1 for m in matches if m.match_type == "false_positive")
    fn = sum(1 for m in matches if m.match_type == "false_negative")

    if tp + fp == 0 and tp + fn == 0:
        precision = 1.0
        recall = 1.0
    else:
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0

    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return tp, fp, fn, round(precision, 4), round(recall, 4), round(f1, 4)


def _percentile(values: list[int], pct: float) -> int:
    if not values:
        return 0
    sorted_vals = sorted(values)
    k = max(0, min(len(sorted_vals) - 1, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return sorted_vals[k]


def aggregate(cases: list[CaseResult]) -> dict[str, float | int]:
    valid = [c for c in cases if c.error is None]
    if not valid:
        return {
            "avg_precision": 0.0,
            "avg_recall": 0.0,
            "avg_f1": 0.0,
            "false_positive_rate": 0.0,
            "total_cost_usd": 0.0,
            "avg_cost_usd": 0.0,
            "p50_latency_ms": 0,
            "p95_latency_ms": 0,
        }

    total_fp = sum(c.false_positives for c in valid)
    total_predictions = sum(c.true_positives + c.false_positives for c in valid)
    fp_rate = total_fp / total_predictions if total_predictions > 0 else 0.0
    total_cost = sum(c.cost_usd for c in valid)
    latencies = [c.duration_ms for c in valid]

    return {
        "avg_precision": round(sum(c.precision for c in valid) / len(valid), 4),
        "avg_recall": round(sum(c.recall for c in valid) / len(valid), 4),
        "avg_f1": round(sum(c.f1 for c in valid) / len(valid), 4),
        "false_positive_rate": round(fp_rate, 4),
        "total_cost_usd": round(total_cost, 6),
        "avg_cost_usd": round(total_cost / len(valid), 6),
        "p50_latency_ms": _percentile(latencies, 50),
        "p95_latency_ms": _percentile(latencies, 95),
    }
