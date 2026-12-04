"""Background SQS batch consumer worker with genuine pause/resume control."""

from __future__ import annotations

import json
import logging
import threading
import time
from collections import deque
from datetime import datetime, timezone
from typing import Optional

from pydantic import ValidationError

from ..cloud.sqs_client import SQSGateway
from ..models.analytics import ConsumerStatusResponse
from ..models.events import ViewerEvent
from ..services.analytics_store import AnalyticsStore
from ..services.archive_service import ArchiveService

logger = logging.getLogger("streampulse.consumer")


class SQSConsumerWorker:
    """Polls SQS in batches, validates events, updates analytics, archives to S3, and deletes."""

    def __init__(
        self,
        sqs_gateway: SQSGateway,
        analytics_store: AnalyticsStore,
        archive_service: ArchiveService,
        batch_size: int = 10,
        poll_interval_seconds: float = 0.75,
        batch_delay_seconds: float = 0.25,
    ) -> None:
        self._sqs = sqs_gateway
        self._analytics = analytics_store
        self._archive = archive_service
        self.batch_size = max(1, min(batch_size, 10))
        self.poll_interval_seconds = max(0.1, poll_interval_seconds)
        self.batch_delay_seconds = max(0.0, batch_delay_seconds)

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._paused = False
        self._thread: Optional[threading.Thread] = None

        self._batches_processed = 0
        self._last_batch_size = 0
        self._last_batch_duration_ms = 0.0
        self._last_poll_at: Optional[str] = None
        self._last_error: Optional[str] = None
        self._recent_logs: deque[str] = deque(maxlen=60)
        self._last_idle_snapshot_at = 0.0

    def _add_log(self, level: str, message: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        entry = f"[{ts}] [{level}] {message}"
        with self._lock:
            self._recent_logs.appendleft(entry)
        if level == "ERROR":
            logger.error(message)
        elif level == "WARN":
            logger.warning(message)
        else:
            logger.info(message)

    def start(self) -> None:
        """Start the background consumer thread if not already running."""
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self._run_loop,
                name="sqs-consumer-worker",
                daemon=True,
            )
            self._thread.start()
        self._add_log(
            "INFO",
            f"SQS consumer started (backend={self._sqs.backend_mode}, batch_size={self.batch_size})",
        )

    def stop(self, timeout: float = 3.0) -> None:
        """Stop the background consumer thread cleanly."""
        self._stop_event.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=timeout)
        self._add_log("INFO", "SQS consumer stopped")

    def pause(self) -> None:
        """Pause queue polling; incoming events will accumulate in SQS."""
        with self._lock:
            already = self._paused
            self._paused = True
        if not already:
            self._add_log("WARN", "Consumer PAUSED - incoming events will queue in SQS")

    def resume(self) -> None:
        """Resume queue polling to drain any accumulated SQS backlog."""
        with self._lock:
            was_paused = self._paused
            self._paused = False
        if was_paused:
            self._add_log("INFO", "Consumer RESUMED - draining SQS backlog in batches")

    def is_paused(self) -> bool:
        with self._lock:
            return self._paused

    def reset_metrics(self) -> None:
        """Reset worker batch counters and log buffer."""
        with self._lock:
            self._batches_processed = 0
            self._last_batch_size = 0
            self._last_batch_duration_ms = 0.0
            self._last_error = None
            self._recent_logs.clear()
        self._add_log("INFO", "Simulation reset - consumer counters cleared")

    def get_status(self) -> ConsumerStatusResponse:
        with self._lock:
            is_running = self._thread is not None and self._thread.is_alive()
            if not is_running:
                status = "stopped"
            elif self._paused:
                status = "paused"
            else:
                status = "running"
            return ConsumerStatusResponse(
                status=status,
                is_paused=self._paused,
                is_running=is_running,
                batch_size=self.batch_size,
                poll_interval_seconds=self.poll_interval_seconds,
                batches_processed=self._batches_processed,
                last_batch_size=self._last_batch_size,
                last_batch_duration_ms=self._last_batch_duration_ms,
                last_poll_at=self._last_poll_at,
                last_error=self._last_error,
                recent_logs=list(self._recent_logs),
            )

    def process_one_cycle(self) -> int:
        """Execute a single SQS receive -> validate -> archive -> delete cycle.

        Exposed publicly so unit/integration tests can deterministically verify
        single-batch behavior if needed. Returns count of messages handled.
        """
        if self.is_paused():
            return 0

        start_time = time.perf_counter()
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._lock:
            self._last_poll_at = now_iso

        messages = self._sqs.receive_batch(max_messages=self.batch_size)
        if not messages:
            return 0

        valid_events: list[ViewerEvent] = []
        handled_messages: list[dict] = []
        invalid_count = 0

        for msg in messages:
            body = msg.get("Body", "")
            try:
                raw_data = json.loads(body) if isinstance(body, str) else body
                event = ViewerEvent.model_validate(raw_data)
                if self._analytics.is_duplicate(event.event_id):
                    self._add_log(
                        "WARN",
                        f"Duplicate event skipped: {event.event_id}",
                    )
                else:
                    valid_events.append(event)
                handled_messages.append(msg)
            except (json.JSONDecodeError, ValidationError, TypeError) as exc:
                invalid_count += 1
                handled_messages.append(msg)
                self._add_log(
                    "WARN",
                    f"Discarded invalid event message_id={msg.get('MessageId')}: {exc}",
                )

        archived_count = 0
        if valid_events:
            # Archive BEFORE deleting from SQS so events are never lost if S3 fails
            archive_record = self._archive.archive_batch(valid_events)
            archived_count = archive_record["event_count"] if archive_record else 0

        # Delete processed (and safely quarantined/discarded invalid) messages from SQS
        self._sqs.delete_batch(handled_messages)

        elapsed_s = max(time.perf_counter() - start_time, 0.001)
        queue_metrics = self._sqs.get_metrics()

        processed_now = self._analytics.record_processed_batch(
            valid_events=valid_events,
            invalid_count=invalid_count,
            archived_count=archived_count,
            batch_duration_seconds=elapsed_s,
            queue_backlog=queue_metrics.approximate_available,
        )

        with self._lock:
            self._batches_processed += 1
            self._last_batch_size = len(messages)
            self._last_batch_duration_ms = round(elapsed_s * 1000.0, 2)
            self._last_error = None

        self._add_log(
            "INFO",
            (
                f"Processed batch #{self._batches_processed}: "
                f"{processed_now} valid, {invalid_count} invalid, "
                f"{archived_count} archived ({self._last_batch_duration_ms} ms, "
                f"remaining queue={queue_metrics.approximate_available})"
            ),
        )
        return len(messages)

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                if self.is_paused():
                    now = time.time()
                    if now - self._last_idle_snapshot_at >= 1.5:
                        q_metrics = self._sqs.get_metrics()
                        self._analytics.record_idle_snapshot(
                            queue_backlog=q_metrics.approximate_available,
                            is_paused=True,
                        )
                        self._last_idle_snapshot_at = now
                    self._stop_event.wait(0.4)
                    continue

                handled = self.process_one_cycle()
                if handled == 0:
                    now = time.time()
                    if now - self._last_idle_snapshot_at >= 2.0:
                        q_metrics = self._sqs.get_metrics()
                        self._analytics.record_idle_snapshot(
                            queue_backlog=q_metrics.approximate_available,
                            is_paused=False,
                        )
                        self._last_idle_snapshot_at = now
                    self._stop_event.wait(self.poll_interval_seconds)
                else:
                    # Slight controlled delay between batches so spike drainage is clearly observable
                    if self.batch_delay_seconds > 0:
                        self._stop_event.wait(self.batch_delay_seconds)
            except Exception as exc:
                with self._lock:
                    self._last_error = str(exc)
                self._add_log("ERROR", f"Consumer loop error (recovered): {exc}")
                self._stop_event.wait(self.poll_interval_seconds)
