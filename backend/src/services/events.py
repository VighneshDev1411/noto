import json
from collections.abc import AsyncIterator
from typing import Any

import structlog
from redis.asyncio import Redis

logger = structlog.get_logger()


class EventPublisher:
    def __init__(self, redis_url: str) -> None:
        self._redis = Redis.from_url(redis_url)

    async def publish(self, user_id: str, event_type: str, data: dict[str, object]) -> None:
        channel = f"user:{user_id}:events"
        payload = json.dumps({"event": event_type, "data": data})
        await self._redis.publish(channel, payload)

    async def close(self) -> None:
        await self._redis.aclose()


class EventSubscriber:
    def __init__(self, redis_url: str) -> None:
        self._redis = Redis.from_url(redis_url)

    async def subscribe(
        self, user_id: str, heartbeat_seconds: float = 15.0
    ) -> AsyncIterator[dict[str, Any] | None]:
        channel = f"user:{user_id}:events"
        pubsub = self._redis.pubsub()
        await pubsub.subscribe(channel)
        try:
            while True:
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=heartbeat_seconds)
                if message is None:
                    yield None
                elif message["type"] == "message":
                    yield json.loads(message["data"])
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.aclose()

    async def close(self) -> None:
        await self._redis.aclose()
