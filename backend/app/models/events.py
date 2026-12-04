"""Pydantic models for viewer activity events and API requests."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


class EventType(str, Enum):
    """Supported viewer activity event types."""

    VIDEO_STARTED = "Video Started"
    VIDEO_PAUSED = "Video Paused"
    VIDEO_RESUMED = "Video Resumed"
    VIDEO_COMPLETED = "Video Completed"


class DeviceType(str, Enum):
    """Supported client playback devices."""

    WEB = "Web"
    MOBILE_IOS = "Mobile iOS"
    MOBILE_ANDROID = "Mobile Android"
    SMART_TV = "Smart TV"
    TABLET = "Tablet"


class ViewerEvent(BaseModel):
    """Canonical schema for a synthetic viewer activity event."""

    event_id: str = Field(default_factory=lambda: str(uuid4()))
    viewer_id: str = Field(..., min_length=1, max_length=64)
    video_id: str = Field(..., min_length=1, max_length=64)
    event_type: EventType
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    watch_duration: float = Field(..., ge=0.0, le=86400.0)
    device_type: DeviceType

    @field_validator("timestamp")
    @classmethod
    def validate_iso_timestamp(cls, value: str) -> str:
        """Ensure timestamp is valid ISO-8601 format."""
        normalized = value.replace("Z", "+00:00")
        datetime.fromisoformat(normalized)
        return value


class GenerateEventsRequest(BaseModel):
    """Request payload for POST /api/events/generate."""

    count: int = Field(default=10, ge=1, le=500)
    video_id: Optional[str] = Field(default=None, max_length=64)
    event_type: Optional[EventType] = None
    device_type: Optional[DeviceType] = None
    include_invalid_count: int = Field(default=0, ge=0, le=50)


class GenerateBurstRequest(BaseModel):
    """Request payload for POST /api/events/generate-burst."""

    count: int = Field(default=100, ge=1, le=2000)
    include_invalid_count: int = Field(default=0, ge=0, le=50)


class GenerateEventsResponse(BaseModel):
    """Response returned after publishing generated events to SQS."""

    requested_count: int
    enqueued_count: int
    invalid_injected_count: int = 0
    queue_backend: str
    event_ids: list[str]
    timestamp: str
