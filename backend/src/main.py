import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from arq import create_pool
from arq.worker import Worker
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.middleware import UnhandledErrorMiddleware
from src.api.router import api_router
from src.config import settings
from src.observability import init_tracing
from src.workers.settings import WorkerSettings, parse_redis_url

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("starting_application")
    init_tracing()
    try:
        app.state.redis = await create_pool(parse_redis_url(settings.REDIS_URL))
    except Exception:
        app.state.redis = None
        logger.warning("redis_connection_failed")

    worker = None
    worker_task = None
    if app.state.redis is not None:
        try:
            worker = Worker(
                functions=WorkerSettings.functions,
                redis_settings=WorkerSettings.redis_settings,
                max_jobs=WorkerSettings.max_jobs,
                job_timeout=WorkerSettings.job_timeout,
                max_tries=WorkerSettings.max_tries,
                health_check_interval=WorkerSettings.health_check_interval,
            )
            worker_task = asyncio.create_task(worker.async_run())
            logger.info("embedded_worker_started")
        except Exception:
            logger.warning("embedded_worker_failed_to_start")

    yield

    if worker is not None:
        worker.handle_sig(0)
        if worker_task is not None:
            try:
                await asyncio.wait_for(worker_task, timeout=10)
            except (asyncio.TimeoutError, Exception):
                pass
        await worker.close()
        logger.info("embedded_worker_stopped")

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

    app.add_middleware(UnhandledErrorMiddleware)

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
