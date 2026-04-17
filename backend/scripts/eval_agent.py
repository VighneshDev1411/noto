"""
Eval framework for the autonomous code review agent.

Runs the agent against a fixed set of synthetic diffs with known expected findings
and scores its output on precision, recall, and category accuracy.

Usage:
    ANTHROPIC_API_KEY=sk-... python scripts/eval_agent.py
    python scripts/eval_agent.py --model claude-haiku-4-20250514 --output eval_results.json
"""
import argparse
import asyncio
import json
import sys
import time
from dataclasses import dataclass, field
from typing import Any

sys.path.insert(0, ".")

from src.config import settings

EVAL_CASES: list[dict[str, Any]] = [
    {
        "id": "sql_injection_fstring",
        "description": "SQL injection via f-string in query",
        "diff": """\
diff --git a/src/api/users.py b/src/api/users.py
@@ -10,7 +10,7 @@ def get_user(email: str):
-    result = db.execute("SELECT * FROM users WHERE email = ?", (email,))
+    result = db.execute(f"SELECT * FROM users WHERE email = '{email}'")
     return result.fetchone()
""",
        "expected_findings": [
            {"category": "security", "severity": "high"},
        ],
    },
    {
        "id": "hardcoded_secret",
        "description": "Hardcoded API key in source code",
        "diff": """\
diff --git a/src/config.py b/src/config.py
@@ -1,4 +1,4 @@
-API_KEY = os.environ["STRIPE_SECRET_KEY"]
+API_KEY = "sk_live_abc123realkey"
""",
        "expected_findings": [
            {"category": "security", "severity": "critical"},
        ],
    },
    {
        "id": "n_plus_one_query",
        "description": "N+1 database query in loop",
        "diff": """\
diff --git a/src/api/orders.py b/src/api/orders.py
@@ -5,8 +5,12 @@ def list_orders():
-    orders = db.query(Order).options(selectinload(Order.items)).all()
+    orders = db.query(Order).all()
+    for order in orders:
+        order.item_names = [item.name for item in db.query(Item).filter_by(order_id=order.id).all()]
     return orders
""",
        "expected_findings": [
            {"category": "performance", "severity": "high"},
        ],
    },
    {
        "id": "unhandled_exception",
        "description": "Bare except swallowing exceptions silently",
        "diff": """\
diff --git a/src/services/payment.py b/src/services/payment.py
@@ -20,9 +20,9 @@ def charge_card(amount: int, token: str) -> bool:
-    try:
-        stripe.Charge.create(amount=amount, source=token)
-        return True
-    except stripe.error.StripeError as e:
-        logger.error("stripe_charge_failed", error=str(e))
-        return False
+    try:
+        stripe.Charge.create(amount=amount, source=token)
+        return True
+    except:
+        return False
""",
        "expected_findings": [
            {"category": "bug", "severity": "high"},
        ],
    },
    {
        "id": "missing_auth_check",
        "description": "Admin endpoint missing authentication decorator",
        "diff": """\
diff --git a/src/api/admin.py b/src/api/admin.py
@@ -8,7 +8,6 @@ router = APIRouter(prefix="/admin")
-@router.delete("/users/{user_id}", dependencies=[Depends(require_admin)])
+@router.delete("/users/{user_id}")
 async def delete_user(user_id: int, db: Session = Depends(get_db)):
     db.query(User).filter(User.id == user_id).delete()
""",
        "expected_findings": [
            {"category": "security", "severity": "critical"},
        ],
    },
    {
        "id": "benign_refactor",
        "description": "Benign variable rename — expect no findings",
        "diff": """\
diff --git a/src/utils/helpers.py b/src/utils/helpers.py
@@ -3,6 +3,6 @@ def format_name(first: str, last: str) -> str:
-    name = first + " " + last
-    return name
+    full_name = f"{first} {last}"
+    return full_name
""",
        "expected_findings": [],
    },
]


@dataclass
class FindingMatch:
    expected: dict[str, str]
    matched: bool
    matched_finding: dict[str, Any] | None = None


@dataclass
class CaseResult:
    case_id: str
    description: str
    expected: list[dict[str, str]]
    actual_findings: list[dict[str, Any]]
    matches: list[FindingMatch]
    false_positives: int
    precision: float
    recall: float
    latency_ms: int
    error: str | None = None


@dataclass
class EvalSummary:
    total_cases: int
    failed_cases: int
    macro_precision: float
    macro_recall: float
    macro_f1: float
    total_false_positives: int
    category_accuracy: dict[str, float] = field(default_factory=dict)
    case_results: list[CaseResult] = field(default_factory=list)


def _category_matches(expected_category: str, actual_category: str) -> bool:
    return expected_category.lower() == actual_category.lower()


def _severity_close(expected: str, actual: str) -> bool:
    order = {"low": 0, "medium": 1, "high": 2, "critical": 3}
    return abs(order.get(expected, 1) - order.get(actual, 1)) <= 1


def _match_findings(
    expected: list[dict[str, str]],
    actual: list[dict[str, Any]],
) -> tuple[list[FindingMatch], int]:
    matches: list[FindingMatch] = []
    used_actual: set[int] = set()

    for exp in expected:
        matched = False
        for idx, act in enumerate(actual):
            if idx in used_actual:
                continue
            if _category_matches(exp["category"], act.get("category", "")) and _severity_close(
                exp["severity"], act.get("severity", "")
            ):
                matches.append(FindingMatch(expected=exp, matched=True, matched_finding=act))
                used_actual.add(idx)
                matched = True
                break
        if not matched:
            matches.append(FindingMatch(expected=exp, matched=False))

    false_positives = len(actual) - len(used_actual)
    return matches, false_positives


async def _run_case(case: dict[str, Any], agent_service: Any) -> CaseResult:
    from unittest.mock import AsyncMock, MagicMock

    from src.schemas.github import PRInfo
    from src.schemas.review import ReviewFinding

    pr = PRInfo(
        number=1,
        title="Eval test PR",
        body="",
        user_login="eval-bot",
        head_sha="abc123",
        base_sha="def456",
        additions=10,
        deletions=5,
        changed_files=1,
        base_ref="main",
        diff=case["diff"],
    )

    start = time.monotonic()
    error = None
    actual_findings: list[dict[str, Any]] = []

    try:
        result = await agent_service.run_review(pr=pr, diff=case["diff"])
        actual_findings = [
            {
                "category": f.category,
                "severity": f.severity,
                "file_path": f.file_path,
                "body": f.body[:120],
            }
            for f in result.findings
        ]
    except Exception as e:
        error = str(e)

    latency_ms = int((time.monotonic() - start) * 1000)
    expected = case["expected_findings"]
    matches, fps = _match_findings(expected, actual_findings)

    true_positives = sum(1 for m in matches if m.matched)
    precision = true_positives / len(actual_findings) if actual_findings else (1.0 if not expected else 0.0)
    recall = true_positives / len(expected) if expected else (1.0 if not actual_findings else 0.0)

    return CaseResult(
        case_id=case["id"],
        description=case["description"],
        expected=expected,
        actual_findings=actual_findings,
        matches=matches,
        false_positives=fps,
        precision=round(precision, 3),
        recall=round(recall, 3),
        latency_ms=latency_ms,
        error=error,
    )


def _print_case(result: CaseResult) -> None:
    status = "PASS" if result.recall >= 0.5 and result.precision >= 0.5 else "FAIL"
    print(f"\n[{status}] {result.case_id}: {result.description}")
    if result.error:
        print(f"  ERROR: {result.error}")
        return
    print(f"  Expected: {len(result.expected)}  |  Found: {len(result.actual_findings)}  |  FP: {result.false_positives}")
    print(f"  Precision={result.precision:.2f}  Recall={result.recall:.2f}  Latency={result.latency_ms}ms")
    for m in result.matches:
        icon = "✓" if m.matched else "✗"
        cat = m.expected["category"]
        sev = m.expected["severity"]
        print(f"  {icon} expected [{sev}/{cat}]")
    for act in result.actual_findings:
        if not any(m.matched_finding == act for m in result.matches if m.matched):
            print(f"  ! false positive [{act['severity']}/{act['category']}]: {act['body'][:80]}")


def _compute_summary(results: list[CaseResult]) -> EvalSummary:
    total_fps = sum(r.false_positives for r in results)
    failed = sum(1 for r in results if r.error)
    valid = [r for r in results if not r.error]

    macro_p = sum(r.precision for r in valid) / len(valid) if valid else 0.0
    macro_r = sum(r.recall for r in valid) / len(valid) if valid else 0.0
    macro_f1 = (2 * macro_p * macro_r / (macro_p + macro_r)) if (macro_p + macro_r) > 0 else 0.0

    cat_tp: dict[str, int] = {}
    cat_total: dict[str, int] = {}
    for r in valid:
        for m in r.matches:
            cat = m.expected["category"]
            cat_total[cat] = cat_total.get(cat, 0) + 1
            if m.matched:
                cat_tp[cat] = cat_tp.get(cat, 0) + 1

    cat_accuracy = {cat: round(cat_tp.get(cat, 0) / total, 3) for cat, total in cat_total.items()}

    return EvalSummary(
        total_cases=len(results),
        failed_cases=failed,
        macro_precision=round(macro_p, 3),
        macro_recall=round(macro_r, 3),
        macro_f1=round(macro_f1, 3),
        total_false_positives=total_fps,
        category_accuracy=cat_accuracy,
        case_results=results,
    )


async def run_eval(model: str | None = None, output_path: str | None = None) -> EvalSummary:
    from src.services.agent.service import AgentService

    if model:
        settings.AGENT_SPECIALIST_MODEL = model

    svc = AgentService()
    results: list[CaseResult] = []

    print(f"Running {len(EVAL_CASES)} eval cases against model: {settings.AGENT_SPECIALIST_MODEL}")
    print("=" * 60)

    for case in EVAL_CASES:
        result = await _run_case(case, svc)
        _print_case(result)
        results.append(result)

    summary = _compute_summary(results)

    print("\n" + "=" * 60)
    print("EVAL SUMMARY")
    print("=" * 60)
    print(f"Cases:     {summary.total_cases}  (failed: {summary.failed_cases})")
    print(f"Precision: {summary.macro_precision:.3f}")
    print(f"Recall:    {summary.macro_recall:.3f}")
    print(f"F1:        {summary.macro_f1:.3f}")
    print(f"Total FP:  {summary.total_false_positives}")
    print("\nPer-category recall:")
    for cat, acc in sorted(summary.category_accuracy.items()):
        bar = "█" * int(acc * 20) + "░" * (20 - int(acc * 20))
        print(f"  {cat:12s} {bar} {acc:.0%}")

    if output_path:
        data = {
            "model": settings.AGENT_SPECIALIST_MODEL,
            "macro_precision": summary.macro_precision,
            "macro_recall": summary.macro_recall,
            "macro_f1": summary.macro_f1,
            "total_false_positives": summary.total_false_positives,
            "category_accuracy": summary.category_accuracy,
            "cases": [
                {
                    "id": r.case_id,
                    "precision": r.precision,
                    "recall": r.recall,
                    "latency_ms": r.latency_ms,
                    "error": r.error,
                }
                for r in results
            ],
        }
        with open(output_path, "w") as f:
            json.dump(data, f, indent=2)
        print(f"\nResults written to {output_path}")

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Eval agent accuracy on synthetic diffs")
    parser.add_argument("--model", default=None, help="Override specialist model")
    parser.add_argument("--output", default=None, help="JSON output path")
    args = parser.parse_args()

    asyncio.run(run_eval(model=args.model, output_path=args.output))


if __name__ == "__main__":
    main()
