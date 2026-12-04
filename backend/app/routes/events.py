"""Synthetic viewer event ingestion endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request, status

from ..models.events import (
    GenerateBurstRequest,
    GenerateEventsRequest,
    GenerateEventsResponse,
)
from ..services.event_generator import generate_invalid_payloads, generate_viewer_events

router = APIRouter(prefix="/api/events", tags=["events"])


@router.post(
    "/generate",
    response_model=GenerateEventsResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_events(payload: GenerateEventsRequest, request: Request) -> GenerateEventsResponse:
    """Generate synthetic viewer activity events and publish them to SQS."""
    ctx = request.app.state.ctx
    events = generate_viewer_events(
        count=payload.count,
        video_id=payload.video_id,
        event_type=payload.event_type,
        device_type=payload.device_type,
    )
    serialized: list[dict | str] = [event.model_dump() for event in events]
    if payload.include_invalid_count > 0:
        serialized.extend(generate_invalid_payloads(payload.include_invalid_count))

    try:
        sent_count = ctx.sqs_gateway.send_events(serialized)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed publishing events to SQS: {exc}",
        ) from exc

    q_metrics = ctx.sqs_gateway.get_metrics()
    ctx.analytics_store.record_generated(
        count=sent_count, queue_backlog=q_metrics.approximate_available
    )

    return GenerateEventsResponse(
        requested_count=payload.count + payload.include_invalid_count,
        enqueued_count=sent_count,
        invalid_injected_count=payload.include_invalid_count,
        queue_backend=ctx.sqs_gateway.backend_label,
        event_ids=[e.event_id for e in events],
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@router.post(
    "/generate-burst",
    response_model=GenerateEventsResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_burst(payload: GenerateBurstRequest, request: Request) -> GenerateEventsResponse:
    """Generate a rapid traffic spike of viewer events into SQS."""
    ctx = request.app.state.ctx
    events = generate_viewer_events(count=payload.count)
    serialized: list[dict | str] = [event.model_dump() for event in events]
    if payload.include_invalid_count > 0:
        serialized.extend(generate_invalid_payloads(payload.include_invalid_count))

    try:
        sent_count = ctx.sqs_gateway.send_events(serialized)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed publishing burst events to SQS: {exc}",
        ) from exc

    q_metrics = ctx.sqs_gateway.get_metrics()
    ctx.analytics_store.record_generated(
        count=sent_count, queue_backlog=q_metrics.approximate_available
    )

    return GenerateEventsResponse(
        requested_count=payload.count + payload.include_invalid_count,
        enqueued_count=sent_count,
        invalid_injected_count=payload.include_invalid_count,
        queue_backend=ctx.sqs_gateway.backend_label,
        event_ids=[e.event_id for e in events],
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
