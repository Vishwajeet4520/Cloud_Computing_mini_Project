"""Queue status, consumer control, simulation reset, and archive endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request

from ..models.analytics import (
    ArchiveStatsResponse,
    ConsumerStatusResponse,
    QueueStatusResponse,
)

queue_router = APIRouter(prefix="/api/queue", tags=["queue"])
consumer_router = APIRouter(prefix="/api/consumer", tags=["consumer"])
simulation_router = APIRouter(prefix="/api/simulation", tags=["simulation"])
archive_router = APIRouter(prefix="/api/archive", tags=["archive"])


@queue_router.get("/status", response_model=QueueStatusResponse)
def get_queue_status(request: Request) -> QueueStatusResponse:
    ctx = request.app.state.ctx
    metrics = ctx.sqs_gateway.get_metrics()
    return QueueStatusResponse(
        queue_name=ctx.sqs_gateway.queue_name,
        queue_url=ctx.sqs_gateway.queue_url,
        backend_mode=ctx.sqs_gateway.backend_mode,
        backend_label=ctx.sqs_gateway.backend_label,
        is_simulated=ctx.sqs_gateway.is_simulated,
        approximate_messages_available=metrics.approximate_available,
        approximate_messages_in_flight=metrics.approximate_in_flight,
        total_enqueued=metrics.total_enqueued,
        total_deleted=metrics.total_deleted,
    )


@consumer_router.post("/pause", response_model=ConsumerStatusResponse)
def pause_consumer(request: Request) -> ConsumerStatusResponse:
    ctx = request.app.state.ctx
    ctx.consumer.pause()
    return ctx.consumer.get_status()


@consumer_router.post("/resume", response_model=ConsumerStatusResponse)
def resume_consumer(request: Request) -> ConsumerStatusResponse:
    ctx = request.app.state.ctx
    ctx.consumer.resume()
    return ctx.consumer.get_status()


@consumer_router.get("/status", response_model=ConsumerStatusResponse)
def get_consumer_status(request: Request) -> ConsumerStatusResponse:
    ctx = request.app.state.ctx
    return ctx.consumer.get_status()


@simulation_router.post("/reset")
def reset_simulation(request: Request) -> dict:
    """Pause briefly, purge SQS queue, clear archive storage, reset analytics & resume."""
    ctx = request.app.state.ctx
    was_paused = ctx.consumer.is_paused()
    ctx.consumer.pause()
    ctx.sqs_gateway.purge()
    ctx.archive_service.clear()
    ctx.analytics_store.reset()
    ctx.consumer.reset_metrics()
    if not was_paused:
        ctx.consumer.resume()

    return {
        "status": "reset_complete",
        "consumer_status": ctx.consumer.get_status().status,
        "queue_pending": ctx.sqs_gateway.get_metrics().approximate_available,
        "archived_events": ctx.archive_service.get_stats()["total_archived_events"],
    }


@archive_router.get("/stats", response_model=ArchiveStatsResponse)
def get_archive_stats(request: Request) -> ArchiveStatsResponse:
    ctx = request.app.state.ctx
    stats = ctx.archive_service.get_stats()
    return ArchiveStatsResponse(**stats)
