"""Boto3 client factory and connectivity probing for Floci local AWS emulator."""

from __future__ import annotations

import logging
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from ..config import Settings

logger = logging.getLogger("streampulse.cloud")


def create_boto3_client(service_name: str, settings: Settings) -> Any:
    """Create a Boto3 client pointed at the Floci local AWS endpoint with dummy creds."""
    boto_config = Config(
        connect_timeout=2,
        read_timeout=4,
        retries={"max_attempts": 1},
        s3={"addressing_style": "path"},
    )
    return boto3.client(
        service_name,
        endpoint_url=settings.floci_endpoint_url,
        region_name=settings.aws_region,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
        config=boto_config,
    )


def check_floci_available(settings: Settings) -> tuple[bool, str]:
    """Verify whether Floci is reachable and supports SQS + S3 operations."""
    try:
        sqs = create_boto3_client("sqs", settings)
        s3 = create_boto3_client("s3", settings)
        sqs.list_queues()
        s3.list_buckets()
        return True, f"Connected to Floci at {settings.floci_endpoint_url}"
    except (BotoCoreError, ClientError, Exception) as exc:
        logger.warning("Floci unavailable at %s: %s", settings.floci_endpoint_url, exc)
        return False, f"Floci unreachable at {settings.floci_endpoint_url}: {exc}"
