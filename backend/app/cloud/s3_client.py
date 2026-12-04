"""S3 gateway abstracting Floci (Boto3) vs clearly labelled local simulated S3."""

from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timezone
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from ..config import Settings
from .aws_client import create_boto3_client
from .simulator import SimulatedS3Client

logger = logging.getLogger("streampulse.s3")


class S3Gateway:
    """Stores and inspects date-partitioned JSON event archives."""

    def __init__(self, settings: Settings, use_floci: bool) -> None:
        self._settings = settings
        self._lock = threading.Lock()
        self.bucket_name = settings.s3_archive_bucket
        self.is_simulated = not use_floci
        self.backend_mode = "floci" if use_floci else "simulation"
        self.backend_label = (
            f"Floci Local S3 ({settings.floci_endpoint_url})"
            if use_floci
            else "Simulated Local S3 Storage (data/archives/simulated-s3)"
        )

        # In-memory index for fast stats without repeatedly parsing every S3 object
        self._file_index: list[dict[str, Any]] = []
        self._total_archived_events = 0

        if use_floci:
            self._client = create_boto3_client("s3", settings)
            self.storage_location = f"s3://{self.bucket_name} @ {settings.floci_endpoint_url}"
            self._ensure_floci_bucket()
        else:
            self._client = SimulatedS3Client(
                base_dir=settings.local_archive_dir,
                bucket_name=self.bucket_name,
            )
            self.storage_location = str(self._client.bucket_dir)
            self._client.ensure_bucket()
            self._bootstrap_simulated_index()

    def _ensure_floci_bucket(self) -> None:
        try:
            self._client.head_bucket(Bucket=self.bucket_name)
        except ClientError:
            self._client.create_bucket(Bucket=self.bucket_name)

    def _bootstrap_simulated_index(self) -> None:
        existing = self._client.list_objects()
        with self._lock:
            self._file_index.clear()
            self._total_archived_events = 0
            for item in existing:
                date_part = item["key"].split("/")[0] if "/" in item["key"] else "unknown"
                archived_at = datetime.fromtimestamp(
                    item["last_modified"], tz=timezone.utc
                ).isoformat()
                self._file_index.append(
                    {
                        "key": item["key"],
                        "date_partition": date_part,
                        "event_count": item["event_count"],
                        "size_bytes": item["size_bytes"],
                        "archived_at": archived_at,
                    }
                )
                self._total_archived_events += item["event_count"]

    def put_archive_batch(
        self, key: str, date_partition: str, payload: dict[str, Any], event_count: int
    ) -> dict[str, Any]:
        """Write a JSON archive batch object to Floci S3 or simulated local S3."""
        encoded = json.dumps(payload, indent=2).encode("utf-8")
        if self.is_simulated:
            self._client.put_object(Key=key, Body=encoded)
        else:
            self._client.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=encoded,
                ContentType="application/json",
            )

        record = {
            "key": key,
            "date_partition": date_partition,
            "event_count": event_count,
            "size_bytes": len(encoded),
            "archived_at": datetime.now(timezone.utc).isoformat(),
        }
        with self._lock:
            self._file_index.append(record)
            self._total_archived_events += event_count
        return record

    def get_stats(self) -> dict[str, Any]:
        """Return archive summary statistics."""
        with self._lock:
            partitions: dict[str, int] = {}
            for item in self._file_index:
                part = item["date_partition"]
                partitions[part] = partitions.get(part, 0) + item["event_count"]

            recent = list(reversed(self._file_index[-15:]))
            return {
                "bucket_name": self.bucket_name,
                "backend_mode": self.backend_mode,
                "backend_label": self.backend_label,
                "is_simulated": self.is_simulated,
                "storage_location": self.storage_location,
                "total_archived_events": self._total_archived_events,
                "total_archive_files": len(self._file_index),
                "date_partitions": partitions,
                "recent_files": recent,
            }

    def clear(self) -> None:
        """Delete all archived objects for simulation reset."""
        try:
            if self.is_simulated:
                self._client.clear_bucket()
            else:
                paginator = self._client.get_paginator("list_objects_v2")
                for page in paginator.paginate(Bucket=self.bucket_name):
                    objects = page.get("Contents", [])
                    if objects:
                        self._client.delete_objects(
                            Bucket=self.bucket_name,
                            Delete={
                                "Objects": [{"Key": obj["Key"]} for obj in objects]
                            },
                        )
        except (BotoCoreError, ClientError, Exception) as exc:
            logger.warning("Failed clearing S3 archive bucket: %s", exc)

        with self._lock:
            self._file_index.clear()
            self._total_archived_events = 0
