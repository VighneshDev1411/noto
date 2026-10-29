import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from src.models.repository import Repository
from src.models.review import Review, ReviewComment, ReviewFeedback, ReviewJob
from src.models.user import User
from src.services.seed_fixtures import FEEDBACK_SIGNALS, SeedReview, build_raw_diff, build_spans

DEMO_REPOS = [
    ("acme-corp", "payments-api"),
    ("acme-corp", "web-dashboard"),
    ("acme-corp", "auth-service"),
]


DEMO_REVIEWS: list[SeedReview] = [
    {
        "repo_idx": 0,
        "pr_number": 142,
        "days_ago": 0,
        "summary": "SQL injection in payment lookup endpoint. Bare `except` swallows Stripe errors silently. Missing input validation on `amount_cents` allows negative charges.",
        "status": "completed",
        "cost_usd": 0.0087,
        "input_tokens": 4200,
        "output_tokens": 1850,
        "duration_ms": 8420,
        "original_finding_count": 5,
        "filtered_finding_count": 3,
        "comments": [
            {
                "file_path": "src/api/payments.py",
                "line_number": 23,
                "severity": "critical",
                "category": "security",
                "body": '**SQL Injection** — user-supplied `order_id` is interpolated directly into the query string via f-string. Use parameterized queries.\n\n```suggestion\ncursor.execute("SELECT * FROM payments WHERE order_id = %s", (order_id,))\n```',
                "confidence_score": 95,
            },
            {
                "file_path": "src/api/payments.py",
                "line_number": 45,
                "severity": "high",
                "category": "error-handling",
                "body": '**Bare `except` clause** — catches all exceptions including `KeyboardInterrupt` and `SystemExit`. This silently swallows Stripe API errors, making failed charges invisible.\n\n```suggestion\nexcept stripe.error.StripeError as e:\n    logger.error("charge_failed", error=str(e))\n    return False\n```',
                "confidence_score": 92,
            },
            {
                "file_path": "src/services/charge.py",
                "line_number": 12,
                "severity": "medium",
                "category": "bug",
                "body": "**Missing input validation** — `amount_cents` is not validated. Negative values or zero would create invalid Stripe charges. Add a guard clause before calling the API.",
                "confidence_score": 78,
            },
        ],
    },
    {
        "repo_idx": 1,
        "pr_number": 87,
        "days_ago": 1,
        "summary": "N+1 query in dashboard endpoint fetches user preferences in a loop. React key uses array index instead of stable ID. Missing loading state causes layout shift.",
        "status": "completed",
        "cost_usd": 0.0064,
        "input_tokens": 3100,
        "output_tokens": 1420,
        "duration_ms": 6310,
        "original_finding_count": 4,
        "filtered_finding_count": 3,
        "comments": [
            {
                "file_path": "src/api/dashboard.py",
                "line_number": 34,
                "severity": "high",
                "category": "performance",
                "body": "**N+1 query** — iterating over users and calling `get_preferences(user.id)` inside the loop issues one query per user. Use `selectinload` or a single JOIN to batch-load preferences.",
                "confidence_score": 94,
            },
            {
                "file_path": "components/UserList.tsx",
                "line_number": 18,
                "severity": "medium",
                "category": "bug",
                "body": "**Unstable React key** — using array index as `key` prop causes incorrect reconciliation when the list is reordered or filtered. Use `user.id` as the key instead.",
                "confidence_score": 88,
            },
            {
                "file_path": "components/Dashboard.tsx",
                "line_number": 42,
                "severity": "low",
                "category": "ux",
                "body": "**Layout shift** — no skeleton/loading state while data fetches. The container jumps from 0-height to full content, causing cumulative layout shift. Add a loading placeholder.",
                "confidence_score": 72,
            },
        ],
    },
    {
        "repo_idx": 2,
        "pr_number": 31,
        "days_ago": 3,
        "summary": "JWT tokens stored in localStorage are vulnerable to XSS. Refresh token rotation not implemented — compromised tokens remain valid indefinitely. Missing CSRF protection on auth endpoints.",
        "status": "completed",
        "cost_usd": 0.0095,
        "input_tokens": 4800,
        "output_tokens": 2100,
        "duration_ms": 11200,
        "original_finding_count": 6,
        "filtered_finding_count": 4,
        "comments": [
            {
                "file_path": "src/auth/token.py",
                "line_number": 15,
                "severity": "critical",
                "category": "security",
                "body": "**XSS token theft** — storing JWT in `localStorage` exposes it to any XSS attack. Move to `httpOnly` cookies with `Secure` and `SameSite=Strict` flags.",
                "confidence_score": 96,
            },
            {
                "file_path": "src/auth/token.py",
                "line_number": 38,
                "severity": "high",
                "category": "security",
                "body": "**No refresh token rotation** — once issued, a refresh token stays valid until expiry. If compromised, an attacker has persistent access. Implement one-time-use rotation.",
                "confidence_score": 91,
            },
            {
                "file_path": "src/auth/middleware.py",
                "line_number": 22,
                "severity": "high",
                "category": "security",
                "body": "**Missing CSRF protection** — state-changing auth endpoints accept requests without CSRF tokens. Add `SameSite` cookie attribute and a CSRF token header check.",
                "confidence_score": 85,
            },
            {
                "file_path": "src/auth/middleware.py",
                "line_number": 50,
                "severity": "medium",
                "category": "error-handling",
                "body": "**Timing attack on token comparison** — using `==` for token comparison leaks timing information. Use `hmac.compare_digest` for constant-time comparison.",
                "confidence_score": 80,
            },
        ],
    },
    {
        "repo_idx": 0,
        "pr_number": 138,
        "days_ago": 5,
        "summary": "Hardcoded database credentials in config file. Connection pool exhaustion under load due to missing pool size limits. Unencrypted PII logged in debug output.",
        "status": "completed",
        "cost_usd": 0.0073,
        "input_tokens": 3600,
        "output_tokens": 1600,
        "duration_ms": 7850,
        "original_finding_count": 4,
        "filtered_finding_count": 3,
        "comments": [
            {
                "file_path": "config/database.py",
                "line_number": 8,
                "severity": "critical",
                "category": "security",
                "body": "**Hardcoded credentials** — database password is committed in plaintext. Move to environment variables or a secrets manager.",
                "confidence_score": 98,
            },
            {
                "file_path": "src/database/pool.py",
                "line_number": 15,
                "severity": "high",
                "category": "performance",
                "body": "**Unbounded connection pool** — no `max_size` set on the connection pool. Under load, this exhausts database connections and crashes the service. Set `pool_size` and `max_overflow`.",
                "confidence_score": 87,
            },
            {
                "file_path": "src/api/users.py",
                "line_number": 67,
                "severity": "high",
                "category": "security",
                "body": "**PII in logs** — user email and phone number logged at DEBUG level. This violates data retention policies and leaks PII to log aggregators. Mask sensitive fields before logging.",
                "confidence_score": 90,
            },
        ],
    },
    {
        "repo_idx": 1,
        "pr_number": 82,
        "days_ago": 8,
        "summary": "Memory leak from unclosed WebSocket connections. Missing rate limiting on public API endpoints. Inefficient re-renders due to inline object creation in JSX props.",
        "status": "completed",
        "cost_usd": 0.0058,
        "input_tokens": 2900,
        "output_tokens": 1300,
        "duration_ms": 5900,
        "original_finding_count": 3,
        "filtered_finding_count": 3,
        "comments": [
            {
                "file_path": "src/realtime/ws.py",
                "line_number": 28,
                "severity": "high",
                "category": "bug",
                "body": "**Memory leak** — WebSocket connections are not cleaned up on client disconnect. The connection set grows unboundedly. Add cleanup in the `on_disconnect` handler.",
                "confidence_score": 91,
            },
            {
                "file_path": "src/api/public.py",
                "line_number": 10,
                "severity": "medium",
                "category": "security",
                "body": "**No rate limiting** — public endpoints have no throttling. An attacker can overwhelm the service with requests. Add rate limiting middleware (e.g., `slowapi`).",
                "confidence_score": 82,
            },
            {
                "file_path": "components/Chart.tsx",
                "line_number": 35,
                "severity": "low",
                "category": "performance",
                "body": "**Unnecessary re-renders** — inline object `style={{ padding: 16 }}` creates a new reference every render, causing child components to re-render. Extract to a constant or use `useMemo`.",
                "confidence_score": 70,
            },
        ],
    },
    {
        "repo_idx": 2,
        "pr_number": 28,
        "days_ago": 11,
        "summary": "Race condition in session invalidation allows concurrent requests to bypass logout. Password reset tokens have no expiry. Missing audit logging for privilege escalation actions.",
        "status": "completed",
        "cost_usd": 0.0081,
        "input_tokens": 4100,
        "output_tokens": 1800,
        "duration_ms": 9300,
        "original_finding_count": 4,
        "filtered_finding_count": 3,
        "comments": [
            {
                "file_path": "src/auth/session.py",
                "line_number": 42,
                "severity": "high",
                "category": "bug",
                "body": "**Race condition** — session invalidation is not atomic. Concurrent requests can read the session before it's deleted, bypassing logout. Use a transaction or atomic delete.",
                "confidence_score": 88,
            },
            {
                "file_path": "src/auth/reset.py",
                "line_number": 19,
                "severity": "critical",
                "category": "security",
                "body": "**Password reset tokens never expire** — tokens have no TTL. A leaked reset link remains valid forever. Add a 15-minute expiry.",
                "confidence_score": 95,
            },
            {
                "file_path": "src/auth/admin.py",
                "line_number": 55,
                "severity": "medium",
                "category": "security",
                "body": "**No audit logging** — role changes and privilege escalations are not logged. Add structured audit events for compliance and incident response.",
                "confidence_score": 83,
            },
        ],
    },
]


async def seed_guest_data(db: AsyncSession, user: User) -> None:
    now = datetime.now(UTC)

    tag = str(user.id).split("-")[0]
    repos: list[Repository] = []
    for owner, name in DEMO_REPOS:
        repo = Repository(
            user_id=user.id,
            github_owner=owner,
            github_repo=f"{name}-{tag}",
            webhook_secret=f"demo-{uuid.uuid4().hex[:8]}",
            is_active=True,
        )
        db.add(repo)
        repos.append(repo)
    await db.flush()

    seeded_comments: list[tuple[Review, ReviewComment]] = []
    for review_data in DEMO_REVIEWS:
        repo = repos[review_data["repo_idx"]]
        created_at = now - timedelta(days=review_data["days_ago"], hours=3, minutes=17)

        job = ReviewJob(
            repository_id=repo.id,
            pr_number=review_data["pr_number"],
            pr_action="opened",
            status="completed",
            payload={"demo": True},
        )
        db.add(job)
        await db.flush()

        review = Review(
            job_id=job.id,
            repository_id=repo.id,
            pr_number=review_data["pr_number"],
            summary=review_data["summary"],
            status=review_data["status"],
            cost_usd=review_data["cost_usd"],
            input_tokens=review_data["input_tokens"],
            output_tokens=review_data["output_tokens"],
            duration_ms=review_data["duration_ms"],
            head_sha=uuid.uuid4().hex[:40],
            original_finding_count=review_data["original_finding_count"],
            filtered_finding_count=review_data["filtered_finding_count"],
            input_snapshot={
                "pr_title": review_data["summary"].split(".")[0],
                "pr_body": "",
                "raw_diff": build_raw_diff(review_data["comments"]),
            },
        )
        db.add(review)
        await db.flush()

        review.created_at = created_at

        db.add_all(
            build_spans(
                review_id=review.id,
                started_at=created_at,
                duration_ms=review_data["duration_ms"],
                input_tokens=review_data["input_tokens"],
                output_tokens=review_data["output_tokens"],
                cost_usd=review_data["cost_usd"],
                finding_counts=(
                    review_data["original_finding_count"],
                    review_data["filtered_finding_count"],
                ),
            )
        )

        for comment_data in review_data["comments"]:
            comment = ReviewComment(
                review_id=review.id,
                file_path=comment_data["file_path"],
                line_number=comment_data["line_number"],
                body=comment_data["body"],
                severity=comment_data["severity"],
                category=comment_data["category"],
                confidence_score=comment_data["confidence_score"],
            )
            db.add(comment)
            seeded_comments.append((review, comment))

    await db.flush()

    for index, (signal, (review, comment)) in enumerate(
        zip(FEEDBACK_SIGNALS, seeded_comments[len(DEMO_REVIEWS[0]["comments"]) :], strict=False)
    ):
        feedback = ReviewFeedback(
            review_comment_id=comment.id,
            review_id=review.id,
            repository_id=review.repository_id,
            github_comment_id=0,
            signal=signal,
            feedback_text=None,
            developer_login="demo-engineer",
            created_at=now - timedelta(days=index * 1.6, hours=2),
        )
        db.add(feedback)

    await db.flush()
