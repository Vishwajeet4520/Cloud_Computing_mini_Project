"""API router exports."""

from .analytics import router as analytics_router
from .events import router as events_router
from .health import router as health_router
from .operations import (
    archive_router,
    consumer_router,
    queue_router,
    simulation_router,
)

__all__ = [
    "analytics_router",
    "archive_router",
    "consumer_router",
    "events_router",
    "health_router",
    "queue_router",
    "simulation_router",
]
