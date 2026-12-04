"""Thread-safe analytics state store and rolling time-series metrics."""

from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from ..models.analytics import (
    EventTypeDistributionItem,
    OverviewAnalytics,
    TimelineBucket,
    VideoAnalyticsItem,
)
from ..models.events import EventType, ViewerEvent
from .event_generator import VIDEO_CATALOG


@dataclass
class _VideoCounters:
    video_id: str
    title: str
    total_events: int = 0
    started_count: int = 0
    paused_count: int = 0
    resumed_count: int = 0
    completed_count: int = 0
    watch_duration_sum: float = 0.0
    unique_viewers: set[str] = field(default_factory=set)


@dataclass
class _TimelinePoint:
    timestamp: str
    label: str
    generated_events: int = 0
    processed_events: int = 0
    invalid_events: int = 0
    queue_backlog: int = 0
    throughput_eps: float = 0.0


class AnalyticsStore:
    """Thread-safe in-memory analytics aggregator updated by the SQS consumer."""

    def __init__(self, max_timeline_points: int = 60) -> None:
        self._lock = threading.RLock()
        self._max_timeline_points = max_timeline_points
        self._reset_state_locked()

    def _reset_state_locked(self) -> None:
        self._total_generated = 0
        self._total_processed = 0
        self._total_invalid = 0
        self._total_archived = 0
        self._watch_duration_sum = 0.0
        self._last_processed_at: Optional[str] = None
        self._current_throughput_eps = 0.0
        self._last_throughput_sample_at = time.time()

        self._seen_event_ids: set[str] = set()
        self._viewer_last_event: dict[str, EventType] = {}
        self._event_type_counts: dict[str, int] = {
            et.value: 0 for et in EventType
        }
        self._video_stats: dict[str, _VideoCounters] = {
            vid: _VideoCounters(video_id=vid, title=title)
            for vid, title in VIDEO_CATALOG.items()
        }
        self._timeline: deque[_TimelinePoint] = deque(
            maxlen=self._max_timeline_points
        )

    def reset(self) -> None:
        """Reset all counters, deduplication cache, and timeline history."""
        with self._lock:
            self._reset_state_locked()

    def record_generated(self, count: int, queue_backlog: int) -> None:
        """Record newly enqueued events and update timeline."""
        now_iso = datetime.now(timezone.utc).isoformat()
        label = datetime.now().strftime("%H:%M:%S")
        with self._lock:
            self._total_generated += count
            self._append_or_update_timeline_locked(
                timestamp=now_iso,
                label=label,
                generated_delta=count,
                processed_delta=0,
                invalid_delta=0,
                queue_backlog=queue_backlog,
                throughput_eps=self._current_throughput_eps,
            )

    def is_duplicate(self, event_id: str) -> bool:
        """Return True if an event_id was already processed."""
        with self._lock:
            return event_id in self._seen_event_ids

    def record_processed_batch(
        self,
        valid_events: list[ViewerEvent],
        invalid_count: int,
        archived_count: int,
        batch_duration_seconds: float,
        queue_backlog: int,
    ) -> int:
        """Atomically update analytics counters for a processed SQS batch."""
        now_iso = datetime.now(timezone.utc).isoformat()
        label = datetime.now().strftime("%H:%M:%S")
        processed_now = 0

        with self._lock:
            for event in valid_events:
                if event.event_id in self._seen_event_ids:
                    continue
                self._seen_event_ids.add(event.event_id)
                processed_now += 1
                self._total_processed += 1
                self._watch_duration_sum += event.watch_duration

                self._viewer_last_event[event.viewer_id] = event.event_type
                self._event_type_counts[event.event_type.value] = (
                    self._event_type_counts.get(event.event_type.value, 0) + 1
                )

                v_stat = self._video_stats.get(event.video_id)
                if v_stat is None:
                    v_stat = _VideoCounters(
                        video_id=event.video_id,
                        title=VIDEO_CATALOG.get(event.video_id, f"Video {event.video_id}"),
                    )
                    self._video_stats[event.video_id] = v_stat

                v_stat.total_events += 1
                v_stat.watch_duration_sum += event.watch_duration
                v_stat.unique_viewers.add(event.viewer_id)
                if event.event_type == EventType.VIDEO_STARTED:
                    v_stat.started_count += 1
                elif event.event_type == EventType.VIDEO_PAUSED:
                    v_stat.paused_count += 1
                elif event.event_type == EventType.VIDEO_RESUMED:
                    v_stat.resumed_count += 1
                elif event.event_type == EventType.VIDEO_COMPLETED:
                    v_stat.completed_count += 1

            self._total_invalid += invalid_count
            self._total_archived += archived_count

            if processed_now > 0 or invalid_count > 0:
                self._last_processed_at = now_iso
                effective_duration = max(batch_duration_seconds, 0.05)
                self._current_throughput_eps = round(
                    processed_now / effective_duration, 2
                )
                self._last_throughput_sample_at = time.time()

            self._append_or_update_timeline_locked(
                timestamp=now_iso,
                label=label,
                generated_delta=0,
                processed_delta=processed_now,
                invalid_delta=invalid_count,
                queue_backlog=queue_backlog,
                throughput_eps=self._current_throughput_eps,
            )
        return processed_now

    def record_idle_snapshot(self, queue_backlog: int, is_paused: bool) -> None:
        """Record periodic queue backlog & zeroed throughput when idle or paused."""
        now_iso = datetime.now(timezone.utc).isoformat()
        label = datetime.now().strftime("%H:%M:%S")
        with self._lock:
            if is_paused or (time.time() - self._last_throughput_sample_at > 2.0):
                self._current_throughput_eps = 0.0
            self._append_or_update_timeline_locked(
                timestamp=now_iso,
                label=label,
                generated_delta=0,
                processed_delta=0,
                invalid_delta=0,
                queue_backlog=queue_backlog,
                throughput_eps=self._current_throughput_eps,
            )

    def _append_or_update_timeline_locked(
        self,
        timestamp: str,
        label: str,
        generated_delta: int,
        processed_delta: int,
        invalid_delta: int,
        queue_backlog: int,
        throughput_eps: float,
    ) -> None:
        if self._timeline and self._timeline[-1].label == label:
            last = self._timeline[-1]
            last.generated_events += generated_delta
            last.processed_events += processed_delta
            last.invalid_events += invalid_delta
            last.queue_backlog = queue_backlog
            last.throughput_eps = max(last.throughput_eps, throughput_eps)
            last.timestamp = timestamp
        else:
            self._timeline.append(
                _TimelinePoint(
                    timestamp=timestamp,
                    label=label,
                    generated_events=generated_delta,
                    processed_events=processed_delta,
                    invalid_events=invalid_delta,
                    queue_backlog=queue_backlog,
                    throughput_eps=throughput_eps,
                )
            )

    def get_overview(
        self, pending_in_queue: int, total_archived_override: Optional[int] = None
    ) -> OverviewAnalytics:
        """Build OverviewAnalytics snapshot."""
        with self._lock:
            active_viewers = sum(
                1
                for last_type in self._viewer_last_event.values()
                if last_type != EventType.VIDEO_COMPLETED
            )
            attempted = self._total_processed + self._total_invalid
            success_rate = (
                round((self._total_processed / attempted) * 100.0, 2)
                if attempted > 0
                else 100.0
            )
            avg_watch = (
                round(self._watch_duration_sum / self._total_processed, 2)
                if self._total_processed > 0
                else 0.0
            )
            archived = (
                total_archived_override
                if total_archived_override is not None
                else self._total_archived
            )
            return OverviewAnalytics(
                total_events_generated=self._total_generated,
                total_events_processed=self._total_processed,
                total_invalid_events=self._total_invalid,
                pending_events_in_queue=pending_in_queue,
                active_viewers=active_viewers,
                total_archived_events=archived,
                processing_success_rate=success_rate,
                current_throughput_eps=self._current_throughput_eps,
                avg_watch_duration_seconds=avg_watch,
                last_processed_at=self._last_processed_at,
            )

    def get_video_analytics(self) -> list[VideoAnalyticsItem]:
        """Return per-video aggregated analytics sorted by total events descending."""
        with self._lock:
            items = [
                VideoAnalyticsItem(
                    video_id=v.video_id,
                    title=v.title,
                    total_events=v.total_events,
                    started_count=v.started_count,
                    paused_count=v.paused_count,
                    resumed_count=v.resumed_count,
                    completed_count=v.completed_count,
                    unique_viewers=len(v.unique_viewers),
                    avg_watch_duration=(
                        round(v.watch_duration_sum / v.total_events, 2)
                        if v.total_events > 0
                        else 0.0
                    ),
                )
                for v in self._video_stats.values()
            ]
            items.sort(key=lambda item: item.total_events, reverse=True)
            return items

    def get_event_type_distribution(self) -> list[EventTypeDistributionItem]:
        """Return counts and percentages per supported event type."""
        with self._lock:
            total = sum(self._event_type_counts.values())
            return [
                EventTypeDistributionItem(
                    event_type=et.value,
                    count=self._event_type_counts.get(et.value, 0),
                    percentage=(
                        round((self._event_type_counts.get(et.value, 0) / total) * 100.0, 2)
                        if total > 0
                        else 0.0
                    ),
                )
                for et in EventType
            ]

    def get_timeline(self) -> list[TimelineBucket]:
        """Return chronological timeline buckets for charts."""
        with self._lock:
            return [
                TimelineBucket(
                    timestamp=p.timestamp,
                    label=p.label,
                    generated_events=p.generated_events,
                    processed_events=p.processed_events,
                    invalid_events=p.invalid_events,
                    queue_backlog=p.queue_backlog,
                    throughput_eps=p.throughput_eps,
                )
                for p in self._timeline
            ]
