"""
Seed the database with demo data for showcasing the autonomous code review agent.
Run: python scripts/seed.py
"""
import asyncio
import random
import sys
import uuid
from datetime import UTC, datetime, timedelta

sys.path.insert(0, ".")

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.config import settings
from src.models.base import Base
from src.models.repository import Repository
from src.models.review import Review, ReviewComment, ReviewFeedback, ReviewJob
from src.models.user import User
from src.services.auth import hash_password

SECURITY_FINDINGS = [
    (
        "src/auth/token.py",
        12,
        "critical",
        "security",
        "JWT secret is hardcoded as a string literal. If this value is leaked in logs or version control, "
        "all tokens can be forged. Move to an environment variable and rotate immediately.\n\n"
        "```suggestion\nsecret = os.environ['JWT_SECRET_KEY']\n```",
        88,
    ),
    (
        "src/api/users.py",
        34,
        "high",
        "security",
        "SQL query built with f-string interpolation — vulnerable to SQL injection. "
        "Use parameterized queries or the ORM.\n\n"
        "```suggestion\nresult = db.execute(select(User).where(User.email == email))\n```",
        91,
    ),
    (
        "src/utils/file_upload.py",
        78,
        "high",
        "security",
        "File extension is validated client-side only. An attacker can upload arbitrary files by crafting "
        "a multipart request. Add server-side MIME type validation.",
        74,
    ),
    (
        "src/middleware/cors.py",
        5,
        "medium",
        "security",
        "CORS is configured with `allow_origins=['*']` which permits requests from any domain. "
        "Restrict to your known frontend origin in production.",
        82,
    ),
]

BUG_FINDINGS = [
    (
        "src/services/payment.py",
        102,
        "critical",
        "bug",
        "Unhandled `StipeError` (typo: should be `StripeError`) means payment failures silently swallow "
        "exceptions and return success to the caller. Fix the exception type and propagate the error.",
        96,
    ),
    (
        "src/workers/email.py",
        45,
        "high",
        "bug",
        "Race condition: the task reads `user.email` before the DB transaction commits. If the worker "
        "picks up the job immediately, it may read a `None` email. Use `SELECT FOR UPDATE` or defer "
        "the job until after commit.",
        79,
    ),
    (
        "src/models/order.py",
        67,
        "medium",
        "bug",
        "Integer overflow risk: `total_cents` is stored as a 32-bit int which overflows at ~$21M. "
        "Change to `BigInteger` for production safety.",
        83,
    ),
]

PERFORMANCE_FINDINGS = [
    (
        "src/api/products.py",
        88,
        "high",
        "performance",
        "N+1 query detected: for each product in the listing, a separate query fetches its images. "
        "Add `selectinload(Product.images)` to the initial query to fetch in one round-trip.",
        77,
    ),
    (
        "src/services/search.py",
        23,
        "medium",
        "performance",
        "Full-table scan on `orders` table — the `WHERE status = 'pending'` filter has no index. "
        "Add `CREATE INDEX idx_orders_status ON orders(status)` to keep response times sub-10ms at scale.",
        68,
    ),
]

STYLE_FINDINGS = [
    (
        "src/api/webhooks.py",
        156,
        "low",
        "style",
        "Function `process_webhook_event_from_github` is 180 lines. Extract sub-handlers per event type "
        "to improve testability and reduce cognitive load.",
        55,
    ),
]

ALL_FINDINGS = SECURITY_FINDINGS + BUG_FINDINGS + PERFORMANCE_FINDINGS + STYLE_FINDINGS

FEEDBACK_SCENARIOS = [
    ("accepted", "Good catch, will fix."),
    ("accepted", "Agree, this is a real issue."),
    ("fixed", "Fixed in 3fa2d1b."),
    ("fixed", "Resolved in the latest commit."),
    ("false_positive", "False positive — this is intentional by design."),
    ("dismissed", "Won't fix for now, noted."),
]

PR_SUMMARIES = [
    "Reviewed PR #42: auth refactor — 4 security findings, 2 bugs identified",
    "Reviewed PR #57: payment integration — 1 critical bug (unhandled exception), 2 performance issues",
    "Reviewed PR #61: search feature — N+1 query, missing index",
    "Reviewed PR #78: user profile endpoints — SQL injection risk, CORS misconfiguration",
    "Reviewed PR #85: background worker — race condition in email task",
]


async def seed(db: AsyncSession) -> None:
    demo_user = User(
        email="demo@noto.dev",
        password_hash=hash_password("Demo1234!"),
        is_guest=False,
        is_active=True,
    )
    db.add(demo_user)
    await db.flush()

    repo = Repository(
        user_id=demo_user.id,
        github_owner="acme-corp",
        github_repo="ecommerce-api",
        webhook_secret="demo-webhook-secret-" + uuid.uuid4().hex[:8],
        github_webhook_id=random.randint(100_000, 999_999),
        is_active=True,
    )
    db.add(repo)
    await db.flush()

    for pr_idx, pr_summary in enumerate(PR_SUMMARIES):
        pr_number = 42 + pr_idx * 10
        created_at = datetime.now(UTC) - timedelta(days=30 - pr_idx * 5)

        job = ReviewJob(
            repository_id=repo.id,
            pr_number=pr_number,
            pr_action="opened",
            status="completed",
            payload={
                "action": "opened",
                "number": pr_number,
                "pull_request": {
                    "title": pr_summary,
                    "head": {"sha": uuid.uuid4().hex[:40]},
                },
            },
        )
        db.add(job)
        await db.flush()

        selected = random.sample(ALL_FINDINGS, k=random.randint(3, 5))
        original_count = len(selected) + random.randint(1, 3)

        review = Review(
            job_id=job.id,
            repository_id=repo.id,
            pr_number=pr_number,
            summary=pr_summary,
            status="completed",
            github_review_id=random.randint(1_000_000, 9_999_999),
            cost_usd=round(random.uniform(0.002, 0.015), 6),
            input_tokens=random.randint(3000, 12000),
            output_tokens=random.randint(400, 1800),
            duration_ms=random.randint(4000, 18000),
            head_sha=uuid.uuid4().hex[:40],
            original_finding_count=original_count,
            filtered_finding_count=len(selected),
        )
        db.add(review)
        await db.flush()

        for file_path, line_number, severity, category, body, confidence in selected:
            comment = ReviewComment(
                review_id=review.id,
                file_path=file_path,
                line_number=line_number,
                severity=severity,
                category=category,
                body=body,
                confidence_score=confidence + random.randint(-5, 5),
                github_comment_id=random.randint(10_000_000, 99_999_999),
            )
            db.add(comment)
            await db.flush()

            if random.random() < 0.6:
                signal, text = random.choice(FEEDBACK_SCENARIOS)
                feedback = ReviewFeedback(
                    review_comment_id=comment.id,
                    review_id=review.id,
                    repository_id=repo.id,
                    github_comment_id=random.randint(10_000_000, 99_999_999),
                    signal=signal,
                    feedback_text=text,
                    developer_login=random.choice(["alice", "bob", "carol", "dave"]),
                )
                db.add(feedback)

    await db.commit()
    print(f"Seeded: user=demo@noto.dev  repo=acme-corp/ecommerce-api  PRs={len(PR_SUMMARIES)}")
    print("Login: demo@noto.dev / Demo1234!")


async def main() -> None:
    import ssl as _ssl

    url = str(settings.DATABASE_URL)
    connect_args: dict[str, object] = {}
    if "neon.tech" in url or "ssl=true" in url:
        connect_args["ssl"] = _ssl.create_default_context()
    url = url.replace("?ssl=true", "").replace("&ssl=true", "")

    engine = create_async_engine(url, echo=False, connect_args=connect_args)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        await seed(session)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
