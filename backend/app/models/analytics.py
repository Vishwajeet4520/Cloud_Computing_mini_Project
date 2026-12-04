"""Pydantic models for analytics, queue status, consumer status, and archive stats."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class OverviewAnalytics(BaseModel):
    """Top-level KPIs displayed on the dashboard."""

    total_events_generated: int
    total_events_processed: int
    total_invalid_events: int
    pending_events_in_queue: int
    active_viewers: int
    total_archived_events: int
    processing_success_rate: float
    current_throughput_eps: float
    avg_watch_duration_seconds: float
    last_processed_at: Optional[str] = None


class VideoAnalyticsItem(BaseModel):
    """Per-video aggregated metrics."""

    video_id: str
    title: str
    total_events: int
    started_count: int
    paused_count: int
    resumed_count: int
    completed_count: int
    unique_viewers: int
    avg_watch_duration: float


class EventTypeDistributionItem(BaseModel):
    """Counts per event type."""

    event_type: str
    count: int
    percentage: float


class TimelineBucket(BaseModel):
    """Time-series bucket for activity, throughput, and queue backlog charts."""

    timestamp: str
    label: str
    generated_events: int
    processed_events: int
    invalid_events: int
    queue_backlog: int
    throughput_eps: float


class QueueStatusResponse(BaseModel):
    """Current SQS queue status and backend metadata."""

    queue_name: str
    queue_url: str
    backend_mode: str
    backend_label: str
    is_simulated: bool
    approximate_messages_available: int
    approximate_messages_in_flight: int
    total_enqueued: int
    total_deleted: int


class ConsumerStatusResponse(BaseModel):
    """State of the background SQS batch consumer."""

    status: str  # "running" | "paused" | "stopped"
    is_paused: bool
    is_running: bool
    batch_size: int
    poll_interval_seconds: float
    batches_processed: int
    last_batch_size: int
    last_batch_duration_ms: float
    last_poll_at: Optional[str] = None
    last_error: Optional[str] = None
    recent_logs: list[str]


class ArchiveFileSummary(BaseModel):
    """Metadata for one archived JSON batch file."""

    key: str
    date_partition: str
    event_count: int
    size_bytes: int
    archived_at: str


class ArchiveStatsResponse(BaseModel):
    """S3 / simulated-S3 archive summary."""

    bucket_name: str
    backend_mode: str
    backend_label: str
    is_simulated: bool
    storage_location: str
    total_archived_events: int
    total_archive_files: int
    date_partitions: dict[str, int]
    recent_files: list[ArchiveFileSummary]
