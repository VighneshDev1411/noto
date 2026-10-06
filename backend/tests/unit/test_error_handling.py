from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from httpx import ASGITransport, AsyncClient

from src.api.middleware import UnhandledErrorMiddleware
from src.services.events import EventSubscriber

ORIGIN = "https://web.example.com"


def _build_app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(UnhandledErrorMiddleware)
    app.add_middleware(CORSMiddleware, allow_origins=[ORIGIN], allow_methods=["*"], allow_headers=["*"])

    @app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("boom")

    @app.get("/ok")
    async def ok() -> dict[str, str]:
        return {"status": "ok"}

    return app


async def test_unhandled_error_returns_json_500_with_cors_headers() -> None:
    transport = ASGITransport(app=_build_app(), raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/boom", headers={"Origin": ORIGIN})

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    assert response.headers["access-control-allow-origin"] == ORIGIN


async def test_successful_request_passes_through() -> None:
    transport = ASGITransport(app=_build_app())
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/ok", headers={"Origin": ORIGIN})

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


class _FakePubSub:
    def __init__(self, messages: list[dict[str, Any] | None]) -> None:
        self._messages = messages
        self.closed = False

    async def subscribe(self, channel: str) -> None:
        return None

    async def unsubscribe(self, channel: str) -> None:
        return None

    async def get_message(self, ignore_subscribe_messages: bool, timeout: float) -> dict[str, Any] | None:
        if not self._messages:
            raise ConnectionError("redis gone")
        return self._messages.pop(0)

    async def aclose(self) -> None:
        self.closed = True


async def test_subscriber_yields_heartbeats_and_events(monkeypatch: pytest.MonkeyPatch) -> None:
    pubsub = _FakePubSub([None, {"type": "message", "data": b'{"event": "review_started", "data": {}}'}])
    subscriber = EventSubscriber("redis://localhost:6379")
    monkeypatch.setattr(subscriber._redis, "pubsub", lambda: pubsub)

    received: list[dict[str, Any] | None] = []
    stream = subscriber.subscribe("user-1", heartbeat_seconds=0.01)
    with pytest.raises(ConnectionError):
        async for item in stream:
            received.append(item)

    assert received == [None, {"event": "review_started", "data": {}}]
    assert pubsub.closed
    await subscriber.close()
