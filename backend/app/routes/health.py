"""Health and system status endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Request

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def get_health(request: Request) -> dict:
    """Return backend, SQS, S3, and consumer connectivity status."""
    ctx = request.app.state.ctx
    consumer_status = ctx.consumer.get_status()
    return {
        "status": "healthy",
        "service": ctx.settings.app_name,
        "version": ctx.settings.app_version,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "aws_mode": "floci" if ctx.use_floci else "simulation",
        "floci_detail": ctx.floci_status_detail,
        "sqs": {
            "mode": ctx.sqs_gateway.backend_mode,
            "label": ctx.sqs_gateway.backend_label,
            "is_simulated": ctx.sqs_gateway.is_simulated,
            "queue_name": ctx.sqs_gateway.queue_name,
        },
        "s3": {
            "mode": ctx.s3_gateway.backend_mode,
            "label": ctx.s3_gateway.backend_label,
            "is_simulated": ctx.s3_gateway.is_simulated,
            "bucket_name": ctx.s3_gateway.bucket_name,
        },
        "consumer_status": consumer_status.status,
    }
