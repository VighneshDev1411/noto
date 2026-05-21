import contextlib
import time
import uuid

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_current_user
from src.config import settings
from src.database import get_db
from src.models.repository import Repository
from src.models.review import Review, ReviewComment, ReviewJob
from src.models.user import User
from src.schemas.github import PullRequest
from src.schemas.review import ReviewResponse
from src.services.agent.service import AgentService
from src.services.events import EventPublisher
from src.services.rag import RAGService
from src.utils.diff_parser import parse_diff

logger = structlog.get_logger()

router = APIRouter()

DEMO_DIFF = """\
diff --git a/src/api/users.py b/src/api/users.py
index a1b2c3d..e4f5a6b 100644
--- a/src/api/users.py
+++ b/src/api/users.py
@@ -1,12 +1,15 @@
+import os
 from flask import Flask, request, jsonify
 import sqlite3

 app = Flask(__name__)
-DB_PATH = os.environ["DATABASE_PATH"]
+DB_PATH = "/tmp/users.db"
+SECRET_KEY = "super_secret_key_1234"

 @app.route("/users")
 def get_users():
     email = request.args.get("email", "")
-    conn = sqlite3.connect(DB_PATH)
-    cursor = conn.execute("SELECT * FROM users WHERE email = ?", (email,))
+    conn = sqlite3.connect(DB_PATH)
+    cursor = conn.execute(f"SELECT * FROM users WHERE email = '{email}'")
     return jsonify([dict(r) for r in cursor.fetchall()])

diff --git a/src/services/payment.py b/src/services/payment.py
index b2c3d4e..f5a6b7c 100644
--- a/src/services/payment.py
+++ b/src/services/payment.py
@@ -10,11 +10,11 @@
 import stripe

 def charge_customer(amount_cents: int, token: str) -> bool:
-    try:
-        stripe.Charge.create(amount=amount_cents, currency="usd", source=token)
-        return True
-    except stripe.error.StripeError as e:
-        logger.error("charge_failed", error=str(e))
-        return False
+    try:
+        stripe.Charge.create(amount=amount_cents, currency="usd", source=token)
+        return True
+    except:
+        return False

diff --git a/src/api/products.py b/src/api/products.py
index c3d4e5f..a6b7c8d 100644
--- a/src/api/products.py
+++ b/src/api/products.py
@@ -5,8 +5,12 @@
 from models import Product, Review, db

 def get_products_with_reviews():
-    products = db.session.query(Product).options(selectinload(Product.reviews)).all()
+    products = db.session.query(Product).all()
+    result = []
+    for product in products:
+        reviews = db.session.query(Review).filter_by(product_id=product.id).all()
+        product.review_list = reviews
+        result.append(product)
-    return products
+    return result
"""

DEMO_PR = PullRequest(
    number=999,
    title="feat: user search, payment processing, product listing",
    body="Adds user search by email, Stripe payment integration, and product listing with reviews.",
    state="open",
    head_sha="demo" + uuid.uuid4().hex[:34],
    head_ref="feat/demo-branch",
    base_sha="base" + uuid.uuid4().hex[:34],
    base_ref="main",
    additions=18,
    deletions=12,
    changed_files=3,
    user_login="demo-engineer",
)


async def _get_or_create_demo_repo(db: AsyncSession, user: User) -> Repository:
    from sqlalchemy import select

    result = await db.execute(
        select(Repository).where(
            Repository.user_id == user.id,
            Repository.github_repo == "demo-repo",
        )
    )
    repo = result.scalar_one_or_none()
    if repo:
        return repo

    repo = Repository(
        user_id=user.id,
        github_owner="demo",
        github_repo="demo-repo",
        webhook_secret="demo-secret",
        is_active=True,
    )
    db.add(repo)
    await db.flush()
    return repo


@router.post("/demo/run", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def run_demo_review(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReviewResponse:
    if not settings.AGENT_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Agent is disabled — set AGENT_ENABLED=true",
        )

    publisher: EventPublisher | None = None
    try:
        publisher = EventPublisher(settings.REDIS_URL)
        await publisher.publish(
            str(current_user.id),
            "review_started",
            {"repo": "demo/demo-repo", "pr_number": DEMO_PR.number},
        )
    except Exception:
        logger.warning("demo_sse_publish_failed", event="review_started")

    start_ms = time.monotonic()

    try:
        repo = await _get_or_create_demo_repo(db, current_user)

        job = ReviewJob(
            repository_id=repo.id,
            pr_number=DEMO_PR.number,
            pr_action="opened",
            status="processing",
            payload={"demo": True},
        )
        db.add(job)
        await db.flush()

        diff_files = parse_diff(DEMO_DIFF)

        review = Review(
            job_id=job.id,
            repository_id=repo.id,
            pr_number=DEMO_PR.number,
            summary=None,
            status="running",
            cost_usd=0,
            input_tokens=0,
            output_tokens=0,
            duration_ms=0,
            head_sha=DEMO_PR.head_sha,
            input_snapshot={
                "pr_title": DEMO_PR.title,
                "pr_body": DEMO_PR.body or "",
                "raw_diff": DEMO_DIFF,
            },
        )
        db.add(review)
        await db.flush()

        rag = RAGService(db)
        agent = AgentService(rag_service=rag)
        result = await agent.run_review(
            pr=DEMO_PR,
            diff_files=diff_files,
            db=db,
            repository_id=repo.id,
            review_id=review.id,
        )

        duration_ms = int((time.monotonic() - start_ms) * 1000)

        review.summary = result.summary
        review.status = "completed"
        review.cost_usd = result.cost_usd
        review.input_tokens = result.input_tokens
        review.output_tokens = result.output_tokens
        review.duration_ms = duration_ms
        review.original_finding_count = result.original_finding_count
        review.filtered_finding_count = result.filtered_finding_count
        await db.flush()

        for finding in result.findings:
            comment = ReviewComment(
                review_id=review.id,
                file_path=finding.file_path,
                line_number=finding.line_number,
                body=finding.body,
                severity=finding.severity,
                category=finding.category,
                confidence_score=finding.confidence_score,
            )
            db.add(comment)

        job.status = "completed"
        await db.commit()
        await db.refresh(review)

        if publisher:
            try:
                await publisher.publish(
                    str(current_user.id),
                    "review_completed",
                    {"repo": "demo/demo-repo", "pr_number": DEMO_PR.number, "review_id": str(review.id)},
                )
            except Exception:
                logger.warning("demo_sse_publish_failed", event="review_completed")

        logger.info("demo_review_completed", findings=len(result.findings), cost=result.cost_usd)

        return ReviewResponse(
            id=review.id,
            pr_number=review.pr_number,
            repository_id=review.repository_id,
            status=review.status,
            summary=review.summary,
            cost_usd=float(review.cost_usd) if review.cost_usd else None,
            input_tokens=review.input_tokens,
            output_tokens=review.output_tokens,
            duration_ms=review.duration_ms,
            head_sha=review.head_sha,
            original_finding_count=review.original_finding_count or 0,
            filtered_finding_count=review.filtered_finding_count or 0,
            comments=[
                __import__("src.schemas.review", fromlist=["ReviewCommentResponse"]).ReviewCommentResponse(
                    id=c.id,
                    file_path=c.file_path,
                    line_number=c.line_number,
                    severity=c.severity,
                    category=c.category,
                    body=c.body,
                    confidence_score=c.confidence_score,
                )
                for c in review.comments
            ],
            created_at=review.created_at,
        )

    except Exception as e:
        if publisher:
            with contextlib.suppress(Exception):
                await publisher.publish(
                    str(current_user.id),
                    "review_failed",
                    {"repo": "demo/demo-repo", "pr_number": DEMO_PR.number},
                )
        logger.error("demo_review_failed", error=str(e))
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)) from e

    finally:
        if publisher:
            await publisher.close()
