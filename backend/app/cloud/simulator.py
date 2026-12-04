"""Clearly labelled local simulation implementations of Amazon SQS and Amazon S3.

Used ONLY when Floci is unavailable or AWS_MODE=simulation is explicitly chosen.
Provides functionally equivalent queue semantics (visibility timeout, receipt
handles, batch send/receive/delete, queue attributes) and date-partitioned S3
object storage under a dedicated local directory.
"""

from __future__ import annotations

import json
import shutil
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import uuid4


@dataclass
class _SimulatedMessage:
    message_id: str
    body: str
    enqueued_at: float = field(default_factory=time.time)


@dataclass
class _InFlightMessage:
    message: _SimulatedMessage
    receipt_handle: str
    visible_at: float


class SimulatedSQSClient:
    """Thread-safe in-memory SQS queue simulator with receipt handles & visibility."""

    def __init__(self, queue_name: str, default_visibility_timeout: int = 30) -> None:
        self.queue_name = queue_name
        self.queue_url = f"sim://local-sqs/000000000000/{queue_name}"
        self._default_visibility_timeout = default_visibility_timeout
        self._lock = threading.Lock()
        self._available: deque[_SimulatedMessage] = deque()
        self._in_flight: dict[str, _InFlightMessage] = {}

    def _requeue_expired_locked(self) -> None:
        now = time.time()
        expired_handles = [
            handle
            for handle, entry in self._in_flight.items()
            if entry.visible_at <= now
        ]
        for handle in expired_handles:
            entry = self._in_flight.pop(handle)
            self._available.appendleft(entry.message)

    def send_message(self, MessageBody: str, **_kwargs: Any) -> dict[str, Any]:
        msg = _SimulatedMessage(message_id=str(uuid4()), body=MessageBody)
        with self._lock:
            self._available.append(msg)
        return {"MessageId": msg.message_id}

    def send_message_batch(self, Entries: list[dict[str, Any]], **_kwargs: Any) -> dict[str, Any]:
        successful: list[dict[str, str]] = []
        with self._lock:
            for entry in Entries:
                msg = _SimulatedMessage(
                    message_id=str(uuid4()),
                    body=entry["MessageBody"],
                )
                self._available.append(msg)
                successful.append({"Id": entry["Id"], "MessageId": msg.message_id})
        return {"Successful": successful, "Failed": []}

    def receive_message(
        self,
        MaxNumberOfMessages: int = 10,
        VisibilityTimeout: int | None = None,
        **_kwargs: Any,
    ) -> dict[str, Any]:
        timeout = (
            VisibilityTimeout
            if VisibilityTimeout is not None
            else self._default_visibility_timeout
        )
        batch_limit = max(1, min(MaxNumberOfMessages, 10))
        messages: list[dict[str, str]] = []
        with self._lock:
            self._requeue_expired_locked()
            while self._available and len(messages) < batch_limit:
                msg = self._available.popleft()
                receipt = f"sim-rh-{uuid4()}"
                self._in_flight[receipt] = _InFlightMessage(
                    message=msg,
                    receipt_handle=receipt,
                    visible_at=time.time() + timeout,
                )
                messages.append(
                    {
                        "MessageId": msg.message_id,
                        "ReceiptHandle": receipt,
                        "Body": msg.body,
                    }
                )
        return {"Messages": messages}

    def delete_message_batch(
        self, Entries: list[dict[str, str]], **_kwargs: Any
    ) -> dict[str, Any]:
        successful: list[dict[str, str]] = []
        failed: list[dict[str, Any]] = []
        with self._lock:
            for entry in Entries:
                rh = entry.get("ReceiptHandle", "")
                if rh in self._in_flight:
                    self._in_flight.pop(rh)
                    successful.append({"Id": entry["Id"]})
                else:
                    failed.append({"Id": entry["Id"], "Code": "ReceiptHandleIsInvalid"})
        return {"Successful": successful, "Failed": failed}

    def get_queue_attributes(self, **_kwargs: Any) -> dict[str, Any]:
        with self._lock:
            self._requeue_expired_locked()
            return {
                "Attributes": {
                    "ApproximateNumberOfMessages": str(len(self._available)),
                    "ApproximateNumberOfMessagesNotVisible": str(len(self._in_flight)),
                }
            }

    def purge_queue(self, **_kwargs: Any) -> dict[str, Any]:
        with self._lock:
            self._available.clear()
            self._in_flight.clear()
        return {}


class SimulatedS3Client:
    """Local directory-backed S3 simulator clearly separated from Floci S3."""

    def __init__(self, base_dir: Path, bucket_name: str) -> None:
        self.base_dir = Path(base_dir) / "simulated-s3"
        self.bucket_name = bucket_name
        self.bucket_dir = self.base_dir / bucket_name
        self._lock = threading.Lock()
        self.bucket_dir.mkdir(parents=True, exist_ok=True)

    def ensure_bucket(self) -> None:
        with self._lock:
            self.bucket_dir.mkdir(parents=True, exist_ok=True)

    def put_object(self, Key: str, Body: bytes | str, **_kwargs: Any) -> dict[str, Any]:
        target = self.bucket_dir / Key
        payload = Body.encode("utf-8") if isinstance(Body, str) else Body
        with self._lock:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(payload)
        return {"ETag": f"sim-{uuid4().hex[:12]}"}

    def list_objects(self, Prefix: str = "") -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        with self._lock:
            if not self.bucket_dir.exists():
                return results
            for path in sorted(self.bucket_dir.rglob("*.json")):
                rel_key = path.relative_to(self.bucket_dir).as_posix()
                if Prefix and not rel_key.startswith(Prefix):
                    continue
                stat = path.stat()
                event_count = 0
                try:
                    parsed = json.loads(path.read_text(encoding="utf-8"))
                    if isinstance(parsed, dict) and isinstance(parsed.get("events"), list):
                        event_count = len(parsed["events"])
                    elif isinstance(parsed, list):
                        event_count = len(parsed)
                except Exception:
                    event_count = 0
                results.append(
                    {
                        "key": rel_key,
                        "size_bytes": stat.st_size,
                        "last_modified": stat.st_mtime,
                        "event_count": event_count,
                    }
                )
        return results

    def clear_bucket(self) -> int:
        removed = 0
        with self._lock:
            if self.bucket_dir.exists():
                for path in self.bucket_dir.rglob("*"):
                    if path.is_file():
                        removed += 1
                shutil.rmtree(self.bucket_dir, ignore_errors=True)
            self.bucket_dir.mkdir(parents=True, exist_ok=True)
        return removed
