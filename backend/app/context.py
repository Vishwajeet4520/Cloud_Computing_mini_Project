"""Application dependency container wiring cloud gateways, analytics, and consumer."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from .cloud import S3Gateway, SQSGateway, check_floci_available
from .config import Settings
from .services import AnalyticsStore, ArchiveService
from .workers import SQSConsumerWorker

logger = logging.getLogger("streampulse.context")


@dataclass
class AppContext:
    settings: Settings
    use_floci: bool
    floci_status_detail: str
    sqs_gateway: SQSGateway
    s3_gateway: S3Gateway
    analytics_store: AnalyticsStore
    archive_service: ArchiveService
    consumer: SQSConsumerWorker


def build_app_context(settings: Settings) -> AppContext:
    """Initialize SQS/S3 gateways (Floci or simulation), store, and consumer."""
    if settings.aws_mode == "floci":
        ok, detail = check_floci_available(settings)
        if not ok:
            raise RuntimeError(f"AWS_MODE=floci requested but Floci is unavailable: {detail}")
        use_floci = True
        floci_detail = detail
    elif settings.aws_mode == "simulation":
        use_floci = False
        floci_detail = "Running in explicit local simulation mode (AWS_MODE=simulation)"
    else:
        use_floci, floci_detail = check_floci_available(settings)
        if not use_floci:
            floci_detail = (
                f"Floci unavailable at {settings.floci_endpoint_url}; "
                "using clearly labelled local simulation mode"
            )

    logger.info("Initializing gateways (use_floci=%s): %s", use_floci, floci_detail)
    sqs_gateway = SQSGateway(settings=settings, use_floci=use_floci)
    s3_gateway = S3Gateway(settings=settings, use_floci=use_floci)
    analytics_store = AnalyticsStore()
    archive_service = ArchiveService(s3_gateway=s3_gateway)
    consumer = SQSConsumerWorker(
        sqs_gateway=sqs_gateway,
        analytics_store=analytics_store,
        archive_service=archive_service,
        batch_size=settings.consumer_batch_size,
        poll_interval_seconds=settings.consumer_poll_interval_seconds,
        batch_delay_seconds=settings.consumer_batch_delay_seconds,
    )

    return AppContext(
        settings=settings,
        use_floci=use_floci,
        floci_status_detail=floci_detail,
        sqs_gateway=sqs_gateway,
        s3_gateway=s3_gateway,
        analytics_store=analytics_store,
        archive_service=archive_service,
        consumer=consumer,
    )
