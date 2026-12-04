"""FastAPI entry point for the Real-Time Streaming Analytics Platform."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import Settings, settings
from .context import build_app_context
from .routes import (
    analytics_router,
    archive_router,
    consumer_router,
    events_router,
    health_router,
    queue_router,
    simulation_router,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)


def create_app(custom_settings: Settings | None = None, start_consumer: bool = True) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    active_settings = custom_settings or settings

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        ctx = build_app_context(active_settings)
        app.state.ctx = ctx
        if start_consumer:
            ctx.consumer.start()
        try:
            yield
        finally:
            ctx.consumer.stop()

    app = FastAPI(
        title=active_settings.app_name,
        version=active_settings.app_version,
        description=(
            "Real-Time Streaming Analytics backend ingesting synthetic viewer events "
            "through SQS (Floci or local simulation), processing in batches, and archiving to S3."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(active_settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(events_router)
    app.include_router(analytics_router)
    app.include_router(queue_router)
    app.include_router(consumer_router)
    app.include_router(simulation_router)
    app.include_router(archive_router)

    return app


app = create_app()
