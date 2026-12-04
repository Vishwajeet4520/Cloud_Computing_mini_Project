"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    """Centralized settings for the streaming analytics backend."""

    app_name: str = os.getenv("APP_NAME", "StreamPulse Analytics API")
    app_version: str = "1.0.0"

    # Cloud / Emulation mode: "auto" (use Floci if reachable, else simulation),
    # "floci" (require Floci), or "simulation" (local in-memory SQS + local S3 folder).
    aws_mode: str = os.getenv("AWS_MODE", "auto").lower()
    floci_endpoint_url: str = os.getenv("AWS_ENDPOINT_URL", "http://localhost:4566")
    aws_region: str = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    aws_access_key_id: str = os.getenv("AWS_ACCESS_KEY_ID", "test")
    aws_secret_access_key: str = os.getenv("AWS_SECRET_ACCESS_KEY", "test")

    sqs_queue_name: str = os.getenv("SQS_QUEUE_NAME", "viewer-activity-events")
    s3_archive_bucket: str = os.getenv("S3_ARCHIVE_BUCKET", "streaming-analytics-archive")

    # Consumer worker settings
    consumer_batch_size: int = int(os.getenv("CONSUMER_BATCH_SIZE", "10"))
    consumer_poll_interval_seconds: float = float(
        os.getenv("CONSUMER_POLL_INTERVAL_SECONDS", "0.75")
    )
    consumer_batch_delay_seconds: float = float(
        os.getenv("CONSUMER_BATCH_DELAY_SECONDS", "0.25")
    )

    # Local archive directory (used in simulation mode and for diagnostics)
    local_archive_dir: Path = Path(
        os.getenv("LOCAL_ARCHIVE_DIR", str(PROJECT_ROOT / "data" / "archives"))
    )

    # CORS origins for Vite dev server
    cors_origins: tuple[str, ...] = (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    )


settings = Settings()
