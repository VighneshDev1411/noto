import asyncio
import json
import uuid
from collections.abc import AsyncIterator

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.database import get_db
from src.models.user import User
from src.services.auth import decode_access_token
from src.services.events import EventSubscriber

logger = structlog.get_logger()

router = APIRouter()


async def get_user_from_token(
    token: str = Query(...),
    db: AsyncSession = Depends(get_db),
) -> User:
    payload = decode_access_token(token)
    raw_sub = payload.get("sub")
    if not raw_sub or not isinstance(raw_sub, str):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    result = await db.execute(select(User).where(User.id == uuid.UUID(raw_sub), User.is_active.is_(True)))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


@router.get("/events/stream")
async def event_stream(
    request: Request,
    current_user: User = Depends(get_user_from_token),
) -> StreamingResponse:
    async def generate() -> AsyncIterator[str]:
        subscriber = EventSubscriber(settings.REDIS_URL)
        yield ": connected\n\n"
        try:
            async for event in subscriber.subscribe(str(current_user.id)):
                if await request.is_disconnected():
                    break
                if event is None:
                    yield ": heartbeat\n\n"
                    continue
                event_type = event.get("event", "message")
                data = json.dumps(event.get("data", {}))
                yield f"event: {event_type}\ndata: {data}\n\n"
        except asyncio.CancelledError:
            pass
        except Exception:
            logger.exception("event_stream_failed", user_id=str(current_user.id))
            yield 'event: stream_error\ndata: {"detail": "Live updates unavailable"}\n\n'
        finally:
            await subscriber.close()

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
