import time

import pytest

from src.utils import rate_limiter as rl
from src.utils.rate_limiter import GitHubRateLimiter


async def test_no_wait_without_headers(monkeypatch: pytest.MonkeyPatch) -> None:
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(rl.asyncio, "sleep", fake_sleep)
    limiter = GitHubRateLimiter()

    await limiter.wait_if_needed()

    assert slept == []


async def test_no_wait_when_budget_remains(monkeypatch: pytest.MonkeyPatch) -> None:
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(rl.asyncio, "sleep", fake_sleep)
    limiter = GitHubRateLimiter(min_remaining=10)
    limiter.update_from_headers({"x-ratelimit-remaining": "500", "x-ratelimit-reset": str(time.time() + 30)})

    await limiter.wait_if_needed()

    assert slept == []


async def test_waits_until_reset_capped_at_a_minute(monkeypatch: pytest.MonkeyPatch) -> None:
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(rl.asyncio, "sleep", fake_sleep)
    limiter = GitHubRateLimiter(min_remaining=10)
    limiter.update_from_headers({"x-ratelimit-remaining": "3", "x-ratelimit-reset": str(time.time() + 600)})

    await limiter.wait_if_needed()

    assert slept == [60]
