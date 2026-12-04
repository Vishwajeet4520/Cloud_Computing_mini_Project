"""Tests for consumer pause/resume, invalid event resilience, archiving, and reset."""

from __future__ import annotations

import json
import time
from pathlib import Path


def _wait_until(predicate, timeout_s: float = 6.0, interval_s: float = 0.05) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(interval_s)
    return False


def test_invalid_event_handling_does_not_crash_consumer(client) -> None:
    """Test 6: Malformed/invalid payloads are discarded safely without crashing consumer."""
    resp = client.post(
        "/api/events/generate",
        json={"count": 12, "include_invalid_count": 4},
    )
    assert resp.status_code == 201
    assert resp.json()["enqueued_count"] == 16

    done = _wait_until(
        lambda: (
            client.get("/api/queue/status").json()["approximate_messages_available"] == 0
            and client.get("/api/analytics/overview").json()["total_events_processed"] == 12
        )
    )
    assert done, "Consumer did not drain mixed valid+invalid batch"

    overview = client.get("/api/analytics/overview").json()
    assert overview["total_events_processed"] == 12
    assert overview["total_invalid_events"] == 4
    assert overview["processing_success_rate"] == 75.0

    consumer_status = client.get("/api/consumer/status").json()
    assert consumer_status["is_running"] is True
    assert consumer_status["status"] == "running"


def test_event_archiving_date_partitioned_json(client) -> None:
    """Test 5: Processed events are archived as date-partitioned JSON files."""
    resp = client.post("/api/events/generate", json={"count": 15})
    assert resp.status_code == 201

    done = _wait_until(
        lambda: client.get("/api/archive/stats").json()["total_archived_events"] == 15
    )
    assert done, "Archived event count did not reach 15"

    stats = client.get("/api/archive/stats").json()
    assert stats["total_archived_events"] == 15
    assert stats["total_archive_files"] >= 2  # batch size 10 -> at least 2 files
    assert len(stats["date_partitions"]) >= 1
    assert len(stats["recent_files"]) == stats["total_archive_files"]

    # Verify actual JSON file contents on disk in simulation mode
    storage_dir = Path(stats["storage_location"])
    first_key = stats["recent_files"][0]["key"]
    archive_file = storage_dir / first_key
    assert archive_file.exists()
    content = json.loads(archive_file.read_text(encoding="utf-8"))
    assert "events" in content
    assert content["event_count"] == len(content["events"])


def test_simulation_reset_clears_state(client) -> None:
    """Verify simulation reset clears analytics, queue backlog, and archive."""
    client.post("/api/consumer/pause")
    client.post("/api/events/generate", json={"count": 20})
    assert client.get("/api/queue/status").json()["approximate_messages_available"] == 20

    reset_resp = client.post("/api/simulation/reset")
    assert reset_resp.status_code == 200
    reset_data = reset_resp.json()
    assert reset_data["status"] == "reset_complete"
    assert reset_data["queue_pending"] == 0
    assert reset_data["archived_events"] == 0

    overview = client.get("/api/analytics/overview").json()
    assert overview["total_events_generated"] == 0
    assert overview["total_events_processed"] == 0
    assert overview["pending_events_in_queue"] == 0
    assert overview["total_archived_events"] == 0
