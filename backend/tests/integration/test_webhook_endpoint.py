import hashlib
import hmac
import json
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.repository import Repository
from src.models.user import User

WEBHOOK_SECRET = "test-webhook-secret"


def make_pr_payload(action: str = "opened", pr_number: int = 1, owner: str = "testowner", repo: str = "testrepo") -> dict:  # type: ignore[type-arg]
    return {
        "action": action,
        "number": pr_number,
        "pull_request": {
            "number": pr_number,
            "title": f"Test PR #{pr_number}",
            "head": {"sha": "abc123", "ref": "feature/test"},
            "additions": 10,
            "deletions": 5,
            "changed_files": 2,
        },
        "repository": {
            "full_name": f"{owner}/{repo}",
            "name": repo,
            "owner": {"login": owner},
        },
    }


def sign_payload(payload: bytes, secret: str) -> str:
    return "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()


@pytest.fixture
async def repo_with_user(db_session: AsyncSession) -> Repository:
    user = User(email="owner@example.com", password_hash="hash", is_guest=False)
    db_session.add(user)
    await db_session.flush()

    repo = Repository(
        user_id=user.id,
        github_owner="testowner",
        github_repo="testrepo",
        webhook_secret=WEBHOOK_SECRET,
        is_active=True,
    )
    db_session.add(repo)
    await db_session.flush()
    return repo


class TestGitHubWebhookEndpoint:
    async def test_ignores_non_pr_events(self, client: AsyncClient, repo_with_user: Repository) -> None:
        response = await client.post(
            "/api/v1/webhooks/github",
            content=b'{"action": "created"}',
            headers={"X-GitHub-Event": "push", "X-Hub-Signature-256": "sha256=dummy"},
        )
        assert response.status_code == 202
        assert response.json()["status"] == "ignored"

    async def test_rejects_invalid_signature(self, client: AsyncClient, repo_with_user: Repository) -> None:
        payload = json.dumps(make_pr_payload()).encode()
        response = await client.post(
            "/api/v1/webhooks/github",
            content=payload,
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": "sha256=invalidsignature",
                "X-GitHub-Delivery": str(uuid.uuid4()),
            },
        )
        assert response.status_code == 401

    async def test_accepts_valid_pr_webhook(self, client: AsyncClient, repo_with_user: Repository) -> None:
        payload = json.dumps(make_pr_payload(action="opened")).encode()
        sig = sign_payload(payload, WEBHOOK_SECRET)

        response = await client.post(
            "/api/v1/webhooks/github",
            content=payload,
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": sig,
                "X-GitHub-Delivery": str(uuid.uuid4()),
            },
        )
        assert response.status_code == 202
        data = response.json()
        assert data["status"] == "queued"
        assert "job_id" in data

    async def test_ignores_closed_pr_action(self, client: AsyncClient, repo_with_user: Repository) -> None:
        payload = json.dumps(make_pr_payload(action="closed")).encode()
        sig = sign_payload(payload, WEBHOOK_SECRET)

        response = await client.post(
            "/api/v1/webhooks/github",
            content=payload,
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": sig,
                "X-GitHub-Delivery": str(uuid.uuid4()),
            },
        )
        assert response.status_code == 202
        assert response.json()["status"] == "ignored"

    async def test_accepts_synchronize_action(self, client: AsyncClient, repo_with_user: Repository) -> None:
        payload = json.dumps(make_pr_payload(action="synchronize")).encode()
        sig = sign_payload(payload, WEBHOOK_SECRET)

        response = await client.post(
            "/api/v1/webhooks/github",
            content=payload,
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": sig,
                "X-GitHub-Delivery": str(uuid.uuid4()),
            },
        )
        assert response.status_code == 202
        assert response.json()["status"] == "queued"

    async def test_ignores_unknown_repo(self, client: AsyncClient) -> None:
        payload = json.dumps(make_pr_payload(owner="unknown", repo="unknown")).encode()
        sig = sign_payload(payload, WEBHOOK_SECRET)

        response = await client.post(
            "/api/v1/webhooks/github",
            content=payload,
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": sig,
                "X-GitHub-Delivery": str(uuid.uuid4()),
            },
        )
        assert response.status_code == 202
        assert response.json()["status"] == "ignored"

    async def test_rejects_malformed_payload(self, client: AsyncClient) -> None:
        response = await client.post(
            "/api/v1/webhooks/github",
            content=b"not-json",
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": "sha256=dummy",
            },
        )
        assert response.status_code == 400
