"""Archive service storing processed event batches in S3 (or simulated S3)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from ..cloud.s3_client import S3Gateway
from ..models.events import ViewerEvent


class ArchiveService:
    """Archives processed ViewerEvent batches partitioned by UTC date."""

    def __init__(self, s3_gateway: S3Gateway) -> None:
        self._s3 = s3_gateway

    def archive_batch(self, events: list[ViewerEvent]) -> dict[str, Any] | None:
        """Persist a batch of validated events as a date-partitioned JSON file."""
        if not events:
            return None

        now = datetime.now(timezone.utc)
        date_partition = now.strftime("%Y-%m-%d")
        batch_id = f"{now.strftime('%H%M%S-%f')}-{uuid4().hex[:6]}"
        key = f"{date_partition}/events-batch-{batch_id}.json"

        payload = {
            "batch_id": batch_id,
            "archived_at": now.isoformat(),
            "date_partition": date_partition,
            "storage_mode": self._s3.backend_mode,
            "event_count": len(events),
            "events": [event.model_dump() for event in events],
        }
        return self._s3.put_archive_batch(
            key=key,
            date_partition=date_partition,
            payload=payload,
            event_count=len(events),
        )

    def get_stats(self) -> dict[str, Any]:
        return self._s3.get_stats()

    def clear(self) -> None:
        self._s3.clear()
