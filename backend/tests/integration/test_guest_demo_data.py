import uuid
from datetime import UTC, datetime

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.review import Review
from src.services.github import GitHubService
from src.services.seed_fixtures import CODE, TRACE_NODES, build_raw_diff, build_spans
from src.utils.diff_parser import parse_diff


async def _guest_headers(client: AsyncClient) -> dict[str, str]:
    response = await client.post("/api/v1/auth/guest")
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def _first_review(client: AsyncClient, headers: dict[str, str]) -> dict[str, object]:
    response = await client.get("/api/v1/reviews", headers=headers)
    assert response.status_code == 200
    reviews = response.json()
    assert reviews
    return reviews[0]  # type: ignore[no-any-return]


def test_seed_diff_places_every_finding_on_an_added_line() -> None:
    for (path, line), _ in CODE.items():
        diff = build_raw_diff(
            [
                {
                    "file_path": path,
                    "line_number": line,
                    "severity": "high",
                    "category": "bug",
                    "body": "x",
                    "confidence_score": 90,
                }
            ]
        )
        files = parse_diff(diff)
        assert files[0].path == path
        added = [ln.new_line_number for hunk in files[0].hunks for ln in hunk.lines if ln.type.value == "add"]
        assert line in added


async def test_guest_review_diff_uses_snapshot(client: AsyncClient) -> None:
    headers = await _guest_headers(client)
    review = await _first_review(client, headers)

    response = await client.get(f"/api/v1/reviews/{review['id']}/diff", headers=headers)

    assert response.status_code == 200
    files = response.json()["files"]
    assert files
    assert sum(len(f["findings"]) for f in files) == len(review["comments"])  # type: ignore[arg-type]


async def test_guest_review_has_trace_spans(client: AsyncClient) -> None:
    headers = await _guest_headers(client)
    review = await _first_review(client, headers)

    response = await client.get(f"/api/v1/reviews/{review['id']}/trace", headers=headers)

    assert response.status_code == 200
    assert [s["node_name"] for s in response.json()["spans"]] == [n[0] for n in TRACE_NODES]


async def test_reviews_are_not_visible_to_other_users(client: AsyncClient) -> None:
    owner = await _guest_headers(client)
    review = await _first_review(client, owner)
    intruder = await _guest_headers(client)

    for path in ("", "/trace", "/diff", "/auto-fix"):
        response = await client.get(f"/api/v1/reviews/{review['id']}{path}", headers=intruder)
        assert response.status_code == 404, path


async def test_guest_can_submit_feedback(client: AsyncClient) -> None:
    headers = await _guest_headers(client)
    review = await _first_review(client, headers)
    comments = review["comments"]
    assert isinstance(comments, list)

    response = await client.post(
        f"/api/v1/reviews/{review['id']}/comments/{comments[-1]['id']}/feedback",
        json={"signal": "accepted"},
        headers=headers,
    )

    assert response.status_code == 204


def test_build_spans_scale_to_review_totals() -> None:
    review_id = uuid.uuid4()
    started = datetime.now(UTC)

    spans = build_spans(review_id, started, 10_000, 4000, 2000, 0.01, (5, 3))

    assert len(spans) == len(TRACE_NODES)
    assert all(s.review_id == review_id and s.started_at >= started for s in spans)
    assert len({s.otel_trace_id for s in spans}) == 1
    judge = next(s for s in spans if s.node_name == "judge")
    assert judge.attributes == {"noto.judge.kept": 3, "noto.judge.dropped": 2}
    assert sum(s.input_tokens for s in spans) <= 4000


async def test_diff_without_snapshot_reports_github_failure(
    client: AsyncClient, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = await _guest_headers(client)
    review = await _first_review(client, headers)
    stored = await db_session.get(Review, uuid.UUID(str(review["id"])))
    assert stored is not None
    stored.input_snapshot = None
    await db_session.commit()

    async def fail(*_: object) -> str:
        raise RuntimeError("github down")

    monkeypatch.setattr(GitHubService, "get_pull_request_diff", fail)

    response = await client.get(f"/api/v1/reviews/{review['id']}/diff", headers=headers)

    assert response.status_code == 502
