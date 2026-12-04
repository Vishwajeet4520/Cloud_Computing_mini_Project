"""Synthetic viewer activity event generator for the media streaming platform."""

from __future__ import annotations

import random
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from ..models.events import DeviceType, EventType, ViewerEvent

VIDEO_CATALOG: dict[str, str] = {
    "vid-101": "Cloud-Native Microservices at Scale",
    "vid-102": "Distributed Queues & Backpressure",
    "vid-103": "Real-Time Stream Processing 101",
    "vid-104": "Serverless Video Transcoding Pipelines",
    "vid-105": "High-Availability S3 Archival Patterns",
    "vid-106": "Kubernetes Autoscaling Under Spikes",
}

VIEWER_POOL: list[str] = [f"viewer-{num}" for num in range(1001, 1151)]

EVENT_WEIGHTS: list[tuple[EventType, float]] = [
    (EventType.VIDEO_STARTED, 0.35),
    (EventType.VIDEO_PAUSED, 0.20),
    (EventType.VIDEO_RESUMED, 0.18),
    (EventType.VIDEO_COMPLETED, 0.27),
]

DEVICE_WEIGHTS: list[tuple[DeviceType, float]] = [
    (DeviceType.WEB, 0.38),
    (DeviceType.MOBILE_IOS, 0.22),
    (DeviceType.MOBILE_ANDROID, 0.20),
    (DeviceType.SMART_TV, 0.14),
    (DeviceType.TABLET, 0.06),
]


def _weighted_choice(options: list[tuple[Any, float]]) -> Any:
    items, weights = zip(*options)
    return random.choices(items, weights=weights, k=1)[0]


def _realistic_watch_duration(event_type: EventType) -> float:
    if event_type == EventType.VIDEO_STARTED:
        return round(random.uniform(1.0, 25.0), 2)
    if event_type == EventType.VIDEO_PAUSED:
        return round(random.uniform(25.0, 620.0), 2)
    if event_type == EventType.VIDEO_RESUMED:
        return round(random.uniform(45.0, 880.0), 2)
    return round(random.uniform(240.0, 1800.0), 2)


def generate_viewer_events(
    count: int,
    video_id: Optional[str] = None,
    event_type: Optional[EventType] = None,
    device_type: Optional[DeviceType] = None,
) -> list[ViewerEvent]:
    """Generate realistic synthetic ViewerEvent objects with unique IDs."""
    video_ids = list(VIDEO_CATALOG.keys())
    events: list[ViewerEvent] = []
    now = datetime.now(timezone.utc).isoformat()

    for _ in range(count):
        chosen_event = event_type or _weighted_choice(EVENT_WEIGHTS)
        chosen_device = device_type or _weighted_choice(DEVICE_WEIGHTS)
        chosen_video = video_id if video_id in VIDEO_CATALOG else (video_id or random.choice(video_ids))
        chosen_viewer = random.choice(VIEWER_POOL)

        events.append(
            ViewerEvent(
                event_id=str(uuid4()),
                viewer_id=chosen_viewer,
                video_id=chosen_video,
                event_type=chosen_event,
                timestamp=now,
                watch_duration=_realistic_watch_duration(chosen_event),
                device_type=chosen_device,
            )
        )
    return events


def generate_invalid_payloads(count: int) -> list[str]:
    """Generate intentionally malformed JSON/schema payloads for resilience testing."""
    samples: list[str] = []
    for idx in range(count):
        if idx % 2 == 0:
            samples.append('{"corrupt_json": true, "missing_fields": ')
        else:
            samples.append(
                f'{{"event_id": "invalid-{uuid4().hex[:8]}", "viewer_id": "", "watch_duration": -99}}'
            )
    return samples
