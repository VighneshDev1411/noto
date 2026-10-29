from fastapi import APIRouter

from src.api.v1.auth import router as auth_router
from src.api.v1.demo import router as demo_router
from src.api.v1.events import router as events_router
from src.api.v1.health import router as health_router
from src.api.v1.metrics import router as metrics_router
from src.api.v1.repositories import router as repositories_router
from src.api.v1.reviews import router as reviews_router
from src.api.v1.webhooks import router as webhooks_router

api_router = APIRouter()
api_router.include_router(health_router, prefix="/v1", tags=["health"])
api_router.include_router(auth_router, prefix="/v1", tags=["auth"])
api_router.include_router(webhooks_router, prefix="/v1", tags=["webhooks"])
api_router.include_router(reviews_router, prefix="/v1", tags=["reviews"])
api_router.include_router(repositories_router, prefix="/v1", tags=["repositories"])
api_router.include_router(metrics_router, prefix="/v1", tags=["metrics"])
api_router.include_router(events_router, prefix="/v1", tags=["events"])
api_router.include_router(demo_router, prefix="/v1", tags=["demo"])
