"""Tests for health, event generation, validation, and analytics endpoints."""

from __future__ import annotations

import time


def _wait_until(predicate, timeout_s: float = 5.0, interval_s: float = 0.05) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(interval_s)
    return False


def test_health_endpoint(client) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["aws_mode"] in ("floci", "simulation")
    assert "sqs" in data and "s3" in data


def test_normal_event_generation_and_processing(client) -> None:
    """Test 1: Normal event generation, SQS ingestion, batch processing, and analytics."""
    gen_resp = client.post("/api/events/generate", json={"count": 25})
    assert gen_resp.status_code == 201
    gen_data = gen_resp.json()
    assert gen_data["enqueued_count"] == 25
    assert len(gen_data["event_ids"]) == 25
    assert len(set(gen_data["event_ids"])) == 25  # unique event IDs

    drained = _wait_until(
        lambda: client.get("/api/analytics/overview").json()["total_events_processed"] >= 25
    )
    assert drained, "Consumer did not process all 25 events in time"

    overview = client.get("/api/analytics/overview").json()
    assert overview["total_events_generated"] == 25
    assert overview["total_events_processed"] == 25
    assert overview["pending_events_in_queue"] == 0
    assert overview["total_archived_events"] == 25
    assert overview["processing_success_rate"] == 100.0

    videos = client.get("/api/analytics/videos").json()
    assert sum(v["total_events"] for v in videos) == 25

    event_types = client.get("/api/analytics/event-types").json()
    assert sum(e["count"] for e in event_types) == 25

    timeline = client.get("/api/analytics/timeline").json()
    assert len(timeline) >= 1


def test_input_validation_rejects_invalid_count(client) -> None:
    resp = client.post("/api/events/generate", json={"count": 0})
    assert resp.status_code == 422

    burst_resp = client.post("/api/events/generate-burst", json={"count": 5000})
    assert burst_resp.status_code == 422
