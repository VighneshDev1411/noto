from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from arq import create_pool
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.router import api_router
from src.config import settings
from src.workers.settings import parse_redis_url

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("starting_application")
    try:
        app.state.redis = await create_pool(parse_redis_url(settings.REDIS_URL))
    except Exception:
        app.state.redis = None
        logger.warning("redis_connection_failed")
    yield
    redis_pool = getattr(app.state, "redis", None)
    if redis_pool is not None:
        await redis_pool.close()
    logger.info("shutting_down_application")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Autonomous Code Review Agent",
        version="0.1.0",
        lifespan=lifespan,
    )

    origins = ["*"]
    if settings.ENVIRONMENT == "production" and settings.FRONTEND_URL:
        origins = [settings.FRONTEND_URL]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix="/api")

    return app


app = create_app()
