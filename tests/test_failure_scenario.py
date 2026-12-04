"""Mandatory failure test: traffic spike while consumer is paused, then recovery."""

from __future__ import annotations

import time


def _wait_until(predicate, timeout_s: float = 8.0, interval_s: float = 0.05) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(interval_s)
    return False


def test_traffic_spike_while_consumer_paused_and_recovery(client) -> None:
    """Tests 2, 3, 4: Pause consumer, inject 100-event spike, verify backlog, resume & drain."""
    # Step 1 & 2: Generate initial 50 events under normal operation
    r1 = client.post("/api/events/generate", json={"count": 50})
    assert r1.status_code == 201

    # Step 3: Allow consumer to process all 50 events
    processed_50 = _wait_until(
        lambda: (
            client.get("/api/analytics/overview").json()["total_events_processed"] == 50
            and client.get("/api/queue/status").json()["approximate_messages_available"] == 0
        )
    )
    assert processed_50, "Initial 50 events were not fully processed before pause"

    # Step 4: Pause the consumer
    pause_resp = client.post("/api/consumer/pause")
    assert pause_resp.status_code == 200
    assert pause_resp.json()["status"] == "paused"
    assert pause_resp.json()["is_paused"] is True

    # Small wait so any in-flight poll finishes cleanly
    time.sleep(0.15)
    processed_before_spike = client.get("/api/analytics/overview").json()[
        "total_events_processed"
    ]
    assert processed_before_spike == 50

    # Step 5: Generate 100 additional viewer events (traffic burst)
    burst_resp = client.post("/api/events/generate-burst", json={"count": 100})
    assert burst_resp.status_code == 201
    assert burst_resp.json()["enqueued_count"] == 100

    # Step 6: Verify generated count increased, processed count stayed frozen, backlog = 100
    time.sleep(0.35)
    overview_paused = client.get("/api/analytics/overview").json()
    queue_paused = client.get("/api/queue/status").json()

    assert overview_paused["total_events_generated"] == 150
    assert overview_paused["total_events_processed"] == 50
    assert overview_paused["pending_events_in_queue"] == 100
    assert queue_paused["approximate_messages_available"] == 100

    # Step 7: Resume the consumer
    resume_resp = client.post("/api/consumer/resume")
    assert resume_resp.status_code == 200
    assert resume_resp.json()["status"] == "running"
    assert resume_resp.json()["is_paused"] is False

    # Step 8: Verify backlog drains in batches, processed=150, archived=150, queue=0
    recovered = _wait_until(
        lambda: (
            client.get("/api/analytics/overview").json()["total_events_processed"] == 150
            and client.get("/api/queue/status").json()["approximate_messages_available"] == 0
        )
    )
    assert recovered, "Queue backlog did not drain to 0 after resuming consumer"

    overview_after = client.get("/api/analytics/overview").json()
    archive_after = client.get("/api/archive/stats").json()
    consumer_after = client.get("/api/consumer/status").json()

    assert overview_after["total_events_generated"] == 150
    assert overview_after["total_events_processed"] == 150
    assert overview_after["pending_events_in_queue"] == 0
    assert overview_after["total_archived_events"] == 150
    assert archive_after["total_archived_events"] == 150
    assert consumer_after["batches_processed"] >= 15  # 150 / batch_size(10)
