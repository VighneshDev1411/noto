import asyncio
import time

import structlog

logger = structlog.get_logger()


class GitHubRateLimiter:
    def __init__(self, min_remaining: int = 100) -> None:
        self._min_remaining = min_remaining
        self._remaining: int | None = None
        self._reset_at: float | None = None
        self._lock = asyncio.Lock()

    def update_from_headers(self, headers: dict) -> None:  # type: ignore[type-arg]
        remaining = headers.get("x-ratelimit-remaining")
        reset = headers.get("x-ratelimit-reset")

        if remaining is not None:
            self._remaining = int(remaining)
        if reset is not None:
            self._reset_at = float(reset)

    async def wait_if_needed(self) -> None:
        async with self._lock:
            if self._remaining is None or self._reset_at is None:
                return

            if self._remaining > self._min_remaining:
                return

            now = time.time()
            wait_seconds = max(0, self._reset_at - now + 1)

            if wait_seconds > 0:
                logger.warning("rate_limit_approaching", remaining=self._remaining, wait_seconds=wait_seconds)
                await asyncio.sleep(min(wait_seconds, 60))
