# Test Results Report — StreamPulse Real-Time Streaming Analytics

**Execution Date:** 2026-12-04  
**Environment:** Windows (Python 3.14.1, Pytest 9.2.0, Node.js v26.14.0, Vite 7.3.8)  
**Cloud Mode Observed:** Local Simulation Mode (`Simulated Local SQS` + `Simulated Local S3 Storage`, triggered automatically by `AWS_MODE=auto` because Docker Desktop Linux engine was not active on host)

---

## 1. Automated Pytest Suite (`python -m pytest -v tests/`)

**Summary:** `7 passed in 2.23s` (0 failed, 0 skipped)

| # | Test Name | Expected Result | Actual Result | Status |
|---|---|---|---|---|
| 1 | `test_health_endpoint` (`tests/test_events.py`) | `GET /api/health` returns `200 OK` with `status="healthy"`, `aws_mode`, `sqs`, and `s3` metadata. | Returned `200 OK`, `status="healthy"`, `aws_mode="simulation"`, `sqs` & `s3` metadata verified. | **PASS** |
| 2 | `test_normal_event_generation_and_processing` (`tests/test_events.py`) | Generating 25 events assigns 25 unique `event_id`s, drains queue to `0`, processes & archives all 25 events (`100.0%` success), populates video/event-type/timeline analytics. | All 25 unique events generated, processed, archived; `pending_events_in_queue == 0`; video & event-type sums equaled `25`. | **PASS** |
| 3 | `test_input_validation_rejects_invalid_count` (`tests/test_events.py`) | Out-of-bounds event counts (`0` or `5000`) return HTTP `422 Unprocessable Entity`. | Both requests returned HTTP `422`. | **PASS** |
| 4 | `test_traffic_spike_while_consumer_paused_and_recovery` (`tests/test_failure_scenario.py`) | Mandatory 8-step scenario: generate 50 -> drain -> pause consumer -> burst 100 (`generated=150`, `processed=50`, `pending=100`) -> resume -> drain to `pending=0`, `processed=150`, `archived=150`, `batches_processed >= 15`. | Initial 50 processed; while paused, burst 100 held `processed=50` and `pending=100`; after resume, drained in 15 batches to `processed=150`, `archived=150`, `pending=0`. | **PASS** |
| 5 | `test_event_archiving_date_partitioned_json` (`tests/test_consumer.py`) | 15 generated events produce date-partitioned JSON batch files under `YYYY-MM-DD/` and accurate `/api/archive/stats`. | Produced `>= 2` batch JSON files totaling `15` archived events; verified JSON payload structure on disk. | **PASS** |
| 6 | `test_invalid_event_handling_does_not_crash_consumer` (`tests/test_consumer.py`) | Sending 12 valid + 4 malformed events processes 12 valid, quarantines 4 invalid (`75.0%` success rate), drains queue, and keeps consumer `running`. | `total_events_processed == 12`, `total_invalid_events == 4`, `processing_success_rate == 75.0`, consumer remained `running`. | **PASS** |
| 7 | `test_simulation_reset_clears_state` (`tests/test_consumer.py`) | `POST /api/simulation/reset` purges queued messages, clears archive storage, and zeros all overview counters. | Queue pending `0`, archived `0`, generated `0`, processed `0`. | **PASS** |

---

## 2. End-to-End Live Browser Verification (`http://127.0.0.1:5173/`)

Executed against the live FastAPI (`127.0.0.1:8000`) + Vite React (`127.0.0.1:5173`) stack:

| Stage | Action Performed | Expected Outcome | Observed Outcome | Status |
|---|---|---|---|---|
| **Initial Boot** | Opened `http://127.0.0.1:5173/` | Dashboard loads with live backend, SQS, S3, and consumer badges. | `Backend: Connected`, `SQS: Simulated Local SQS`, `S3: Simulated Local S3`, `Consumer: Running`. | **PASS** |
| **Normal Operation** | Clicked `+ Generate 50` | 50 events queued, consumed in 5 batches, archived, and graphed. | `Events Generated: 50`, `Events Processed: 50`, `Pending in Queue: 0`, `Archived Events: 50`, `Active Viewers: 31`, `Batches processed: 5`. | **PASS** |
| **Pause & Spike** | Clicked `1. Pause Consumer`, then `2. Generate Traffic Burst (100)` | Consumer stops polling; `generated=150`, `processed` stays `50`, `pending=100`. | Badge turned `Consumer: Paused`; `Events Generated: 150`, `Events Processed: 50` (`0 events/sec`), `Pending in Queue: 100`. | **PASS** |
| **Recovery** | Clicked `3. Resume Consumer` | Consumer drains 100 queued events in 10 batches; `pending=0`, `processed=150`, `archived=150`. | Badge turned `Consumer: Running`; drained in batches `#6`–`#15` (`1.32–9.92 ms` each) to `Pending: 0`, `Processed: 150`, `Archived: 150`. | **PASS** |
| **Logs & Archive UI** | Inspected `Event Processing` and `Archive Storage` tabs | Consumer batch logs and 15 S3 JSON batch files rendered. | 15 batch logs + Pause/Resume events visible; 15 JSON files (`2026-12-04/events-batch-*.json`, `3,069–3,123 B` each) listed. | **PASS** |

---

## 3. Sample Backend Pipeline Logs (Captured During E2E Run)

```text
2026-12-04 22:17:27,667 | WARNING | streampulse.cloud | Floci unavailable at http://localhost:4566: Connect timeout on endpoint URL: "http://localhost:4566/"
2026-12-04 22:17:27,668 | INFO    | streampulse.context | Initializing gateways (use_floci=False): Floci unavailable at http://localhost:4566; using clearly labelled local simulation mode
2026-12-04 22:17:27,671 | INFO    | streampulse.consumer | SQS consumer started (backend=simulation, batch_size=10)
INFO:     127.0.0.1:57131 - "POST /api/events/generate HTTP/1.1" 201 Created
2026-12-04 22:18:00,329 | INFO    | streampulse.consumer | Processed batch #1: 10 valid, 0 invalid, 10 archived (2.59 ms, remaining queue=40)
2026-12-04 22:18:00,593 | INFO    | streampulse.consumer | Processed batch #2: 10 valid, 0 invalid, 10 archived (2.2 ms, remaining queue=30)
2026-12-04 22:18:00,854 | INFO    | streampulse.consumer | Processed batch #3: 10 valid, 0 invalid, 10 archived (1.5 ms, remaining queue=20)
2026-12-04 22:18:01,120 | INFO    | streampulse.consumer | Processed batch #4: 10 valid, 0 invalid, 10 archived (1.97 ms, remaining queue=10)
2026-12-04 22:18:01,386 | INFO    | streampulse.consumer | Processed batch #5: 10 valid, 0 invalid, 10 archived (2.32 ms, remaining queue=0)
2026-12-04 22:18:31,839 | WARNING | streampulse.consumer | Consumer PAUSED - incoming events will queue in SQS
INFO:     127.0.0.1:51730 - "POST /api/consumer/pause HTTP/1.1" 200 OK
INFO:     127.0.0.1:53833 - "POST /api/events/generate-burst HTTP/1.1" 201 Created
2026-12-04 22:18:48,988 | INFO    | streampulse.consumer | Consumer RESUMED - draining SQS backlog in batches
INFO:     127.0.0.1:63339 - "POST /api/consumer/resume HTTP/1.1" 200 OK
2026-12-04 22:18:49,069 | INFO    | streampulse.consumer | Processed batch #6: 10 valid, 0 invalid, 10 archived (1.86 ms, remaining queue=90)
2026-12-04 22:18:49,334 | INFO    | streampulse.consumer | Processed batch #7: 10 valid, 0 invalid, 10 archived (1.32 ms, remaining queue=80)
2026-12-04 22:18:49,596 | INFO    | streampulse.consumer | Processed batch #8: 10 valid, 0 invalid, 10 archived (1.63 ms, remaining queue=70)
2026-12-04 22:18:49,860 | INFO    | streampulse.consumer | Processed batch #9: 10 valid, 0 invalid, 10 archived (1.91 ms, remaining queue=60)
2026-12-04 22:18:50,123 | INFO    | streampulse.consumer | Processed batch #10: 10 valid, 0 invalid, 10 archived (1.35 ms, remaining queue=50)
2026-12-04 22:18:50,386 | INFO    | streampulse.consumer | Processed batch #11: 10 valid, 0 invalid, 10 archived (1.32 ms, remaining queue=40)
2026-12-04 22:18:50,651 | INFO    | streampulse.consumer | Processed batch #12: 10 valid, 0 invalid, 10 archived (1.52 ms, remaining queue=30)
2026-12-04 22:18:50,924 | INFO    | streampulse.consumer | Processed batch #13: 10 valid, 0 invalid, 10 archived (9.92 ms, remaining queue=20)
2026-12-04 22:18:51,183 | INFO    | streampulse.consumer | Processed batch #14: 10 valid, 0 invalid, 10 archived (1.95 ms, remaining queue=10)
2026-12-04 22:18:51,445 | INFO    | streampulse.consumer | Processed batch #15: 10 valid, 0 invalid, 10 archived (1.52 ms, remaining queue=0)
```
