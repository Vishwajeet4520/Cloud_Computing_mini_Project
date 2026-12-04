"""Real-time analytics query endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request

from ..models.analytics import (
    EventTypeDistributionItem,
    OverviewAnalytics,
    TimelineBucket,
    VideoAnalyticsItem,
)

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview", response_model=OverviewAnalytics)
def get_overview(request: Request) -> OverviewAnalytics:
    ctx = request.app.state.ctx
    q_metrics = ctx.sqs_gateway.get_metrics()
    archive_stats = ctx.archive_service.get_stats()
    return ctx.analytics_store.get_overview(
        pending_in_queue=q_metrics.approximate_available,
        total_archived_override=archive_stats["total_archived_events"],
    )


@router.get("/videos", response_model=list[VideoAnalyticsItem])
def get_video_analytics(request: Request) -> list[VideoAnalyticsItem]:
    ctx = request.app.state.ctx
    return ctx.analytics_store.get_video_analytics()


@router.get("/event-types", response_model=list[EventTypeDistributionItem])
def get_event_types(request: Request) -> list[EventTypeDistributionItem]:
    ctx = request.app.state.ctx
    return ctx.analytics_store.get_event_type_distribution()


@router.get("/timeline", response_model=list[TimelineBucket])
def get_timeline(request: Request) -> list[TimelineBucket]:
    ctx = request.app.state.ctx
    return ctx.analytics_store.get_timeline()
