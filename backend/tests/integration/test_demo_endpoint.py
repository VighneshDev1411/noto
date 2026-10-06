from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.v1 import demo
from src.config import settings
from src.models.user import User
from src.schemas.review import ReviewFinding, ReviewResult
from src.services.auth import create_access_token


class _FakeAgent:
    def __init__(self, rag_service: Any) -> None:
        self.rag_service = rag_service

    async def run_review(self, **kwargs: Any) -> ReviewResult:
        return ReviewResult(
            findings=[
                ReviewFinding(
                    file_path="src/payments.py",
                    line_number=12,
                    severity="critical",
                    category="security",
                    body="SQL injection",
                    confidence_score=90,
                )
            ],
            summary="One critical issue.",
            input_tokens=100,
            output_tokens=50,
            cost_usd=0.001,
            original_finding_count=1,
            filtered_finding_count=1,
        )


class _FailingPublisher:
    def __init__(self, redis_url: str) -> None:
        return None

    async def publish(self, user_id: str, event_type: str, data: dict[str, object]) -> None:
        raise ConnectionError("redis unavailable")

    async def close(self) -> None:
        return None


async def test_demo_run_returns_review_with_comments_when_redis_is_down(
    client: AsyncClient, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "AGENT_ENABLED", True)
    monkeypatch.setattr(demo, "AgentService", _FakeAgent)
    monkeypatch.setattr(demo, "RAGService", lambda: None)
    monkeypatch.setattr(demo, "EventPublisher", _FailingPublisher)

    users = [User(email="first@example.com", is_guest=False), User(email="second@example.com", is_guest=False)]
    db_session.add_all(users)
    await db_session.commit()

    for user in [*users, *users]:
        token = create_access_token(str(user.id))
        response = await client.post("/api/v1/demo/run", headers={"Authorization": f"Bearer {token}"})

        assert response.status_code == 201, response.text
        body = response.json()
        assert body["status"] == "completed"
        assert body["summary"] == "One critical issue."
        assert [c["file_path"] for c in body["comments"]] == ["src/payments.py"]
