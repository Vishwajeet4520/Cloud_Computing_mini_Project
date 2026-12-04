# StreamPulse — Real-Time Streaming Analytics for a Media Platform

## 1. Project Introduction

**StreamPulse** is a full-stack local cloud prototype demonstrating real-time viewer activity ingestion, queue-based decoupling, batch processing, failure/backpressure recovery, and object storage archival for a video streaming service.

## 2. Problem Statement

Video streaming platforms experience highly variable traffic—from steady baseline playback (`Video Started`, `Video Paused`, `Video Resumed`, `Video Completed`) to sudden viral traffic spikes. Tightly coupling client ingestion directly to analytics computation risks dropped events or service overload during spikes or downstream worker pauses.

By decoupling ingestion with **Amazon SQS** (emulated locally via **Floci** or a clearly labelled local simulation fallback), processing messages in controlled batches, and archiving processed batches to **Amazon S3**, the platform absorbs bursts safely, visualizes queue backlog accumulation while consumers are paused, and drains backlogs smoothly upon recovery.

## 3. Technology Stack

- **Frontend:** React 18, Vite 7, Tailwind CSS 3, Recharts 2, Axios, Lucide Icons
- **Backend:** Python 3, FastAPI, Boto3, Pydantic v2, Uvicorn
- **Cloud Emulation / Simulation:** Floci (`floci/floci:latest` on port `4566` via Docker Compose) for Amazon SQS & Amazon S3, with an explicit local simulation mode (`SimulatedSQSClient` + local directory `data/archives/simulated-s3`) when Docker/Floci is offline
- **Testing:** Pytest + FastAPI `TestClient`

## 4. Architecture & Data Flow

```mermaid
flowchart LR
    UI["React + Vite Dashboard"] -->|POST /api/events/generate| API["FastAPI Backend"]
    API -->|Boto3 SendMessageBatch| SQS["Amazon SQS Queue<br/>(Floci or Simulated)"]
    SQS -->|Batch ReceiveMessage| WORKER["SQS Consumer Worker<br/>(Pause / Resume)"]
    WORKER -->|Update Counters| STORE["Analytics Store"]
    WORKER -->|PutObject JSON| S3["Amazon S3 Bucket<br/>(Date-Partitioned)"]
    STORE -->|Polling GET /api/analytics/*| UI
    S3 -->|GET /api/archive/stats| UI
```

1. The **React dashboard** generates synthetic viewer activity events (presets: 10, 50, 100, custom filters, or 100-event bursts).
2. **FastAPI** validates parameters and publishes unique-ID `ViewerEvent` payloads to **SQS** in batches of 10.
3. The **background SQS consumer** (`SQSConsumerWorker`) polls SQS at a configurable interval (`0.75s`) and batch size (`10`).
4. Validated events are archived as date-partitioned JSON files (`YYYY-MM-DD/events-batch-*.json`) in **S3** *before* `delete_message_batch` removes them from SQS.
5. Invalid JSON or schema payloads are logged and counted without crashing the consumer.
6. The **React dashboard** polls backend endpoints every `1.2s` to update KPIs, Recharts graphs, queue depth, worker logs, and archive statistics.

## 5. Prerequisites

- **Windows 10/11** with PowerShell
- **Python 3.10+** (verified on Python 3.14.1)
- **Node.js LTS & npm** (verified on Node v26.14.0 / npm 11.21.3)
- **Docker Desktop** (optional; required only for running Floci container on port `4566`)

## 6. Installation & Running Locally (Windows PowerShell)

### Step 1: Install Backend Dependencies
```powershell
cd "d:\Antigravity\Cloud Computing\backend"
pip install -r requirements.txt
```

### Step 2: Install Frontend Dependencies
```powershell
cd "d:\Antigravity\Cloud Computing\frontend"
npm install
```

### Step 3: Start Floci (Optional — Local AWS Emulator)
If Docker Desktop is running, start Floci on `http://localhost:4566`:
```powershell
cd "d:\Antigravity\Cloud Computing"
docker compose -f infrastructure/docker-compose.yml up -d
```
> **Note:** If Floci is not running, the backend (`AWS_MODE=auto`) automatically activates **Local Simulation Mode** and labels all SQS/S3 badges and API fields as `Simulated Local SQS` and `Simulated Local S3 Storage`. To force Floci mode, set `$env:AWS_MODE = "floci"`.

### Step 4: Start the FastAPI Backend
```powershell
cd "d:\Antigravity\Cloud Computing\backend"
$env:AWS_ENDPOINT_URL = "http://localhost:4566"
$env:AWS_DEFAULT_REGION = "us-east-1"
$env:AWS_ACCESS_KEY_ID = "test"
$env:AWS_SECRET_ACCESS_KEY = "test"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Step 5: Start the React Frontend (New PowerShell Window)
```powershell
cd "d:\Antigravity\Cloud Computing\frontend"
npm run dev -- --host 127.0.0.1 --port 5173
```
Open **`http://127.0.0.1:5173/`** in your browser.

## 7. Running Automated Tests

```powershell
cd "d:\Antigravity\Cloud Computing"
python -m pytest -v tests/
```

The test suite verifies:
1. Normal event generation and processing (`test_normal_event_generation_and_processing`)
2. Input validation (`test_input_validation_rejects_invalid_count`)
3. Consumer pause, 100-event traffic burst accumulation, and backlog recovery (`test_traffic_spike_while_consumer_paused_and_recovery`)
4. Date-partitioned JSON archiving (`test_event_archiving_date_partitioned_json`)
5. Invalid event handling without crashing the consumer (`test_invalid_event_handling_does_not_crash_consumer`)
6. Simulation reset (`test_simulation_reset_clears_state`)

## 8. API Endpoint Documentation

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Backend health, `aws_mode`, SQS/S3 mode & labels, consumer status |
| `POST` | `/api/events/generate` | Generate 1–500 synthetic events (optional video/event/device filters) |
| `POST` | `/api/events/generate-burst` | Enqueue a high-volume burst (default 100 events) into SQS |
| `GET` | `/api/analytics/overview` | KPI totals, pending queue count, active viewers, archived count, success rate |
| `GET` | `/api/analytics/videos` | Per-video event counts, unique viewers, average watch duration |
| `GET` | `/api/analytics/event-types` | Event counts and percentages across the 4 supported event types |
| `GET` | `/api/analytics/timeline` | Time-series buckets (`generated_events`, `processed_events`, `queue_backlog`, `throughput_eps`) |
| `GET` | `/api/queue/status` | Live SQS available/in-flight counts, queue URL, backend mode |
| `POST` | `/api/consumer/pause` | Pause the background SQS consumer worker |
| `POST` | `/api/consumer/resume` | Resume the background SQS consumer worker |
| `GET` | `/api/consumer/status` | Worker running/paused state, batch metrics, recent execution logs |
| `POST` | `/api/simulation/reset` | Purge SQS queue, clear S3 archive, reset counters and timeline |
| `GET` | `/api/archive/stats` | S3 bucket stats, date partitions, and recent JSON batch files |

## 9. SQS Consumer Explanation (`backend/app/workers/sqs_consumer.py`)

`SQSConsumerWorker` runs in a background daemon thread controlled by a `threading.Event` stop signal and a thread-safe `_paused` flag:

- **Genuine Pause:** When `pause()` is called, `_run_loop()` skips `receive_batch()` and only records periodic idle queue-depth snapshots so the dashboard chart captures backlog growth in real time.
- **Batch Processing (`process_one_cycle()`):**
  1. Calls `self._sqs.receive_batch(max_messages=self.batch_size)` (up to 10 messages).
  2. Parses JSON and validates each payload against `ViewerEvent`. Malformed JSON or schema errors increment `invalid_count` and log a warning without interrupting the worker.
  3. Checks `self._analytics.is_duplicate(event.event_id)` to avoid duplicate counting.
  4. Archives valid events to S3 via `self._archive.archive_batch(valid_events)` **before** deleting from SQS, ensuring durability.
  5. Calls `self._sqs.delete_batch(handled_messages)` and atomically updates `AnalyticsStore` under an `RLock`.

## 10. Simulation Assumptions & Limitations

- When Docker/Floci is unavailable, `AWS_MODE=auto` activates **Local Simulation Mode**: `SimulatedSQSClient` emulates SQS in memory (FIFO deque + visibility timeout + receipt handles) and `SimulatedS3Client` writes JSON files to `data/archives/simulated-s3/streaming-analytics-archive/`.
- In-memory analytics and simulated SQS state reset when the FastAPI process restarts (whereas Floci data and local archive JSON files persist on disk until `POST /api/simulation/reset`).
- All viewer IDs, video IDs, and watch durations are synthetic.

## 11. Verification Evidence & Screenshots

Full automated and browser test results are recorded in [docs/test-results.md](docs/test-results.md).

- **Normal Operation:** [docs/screenshots/01-normal-operation.png](docs/screenshots/01-normal-operation.png)
- **Paused Consumer & Backlog Spike (100 Pending):** [docs/screenshots/02-paused-backlog-spike.png](docs/screenshots/02-paused-backlog-spike.png)
- **Post-Resume Recovery Overview:** [docs/screenshots/03-recovery-overview.png](docs/screenshots/03-recovery-overview.png)
- **Queue Backlog Curve & Video Breakdown:** [docs/screenshots/04-backlog-drain-and-videos.png](docs/screenshots/04-backlog-drain-and-videos.png)
- **Consumer Batch Logs:** [docs/screenshots/05-event-processing-logs.png](docs/screenshots/05-event-processing-logs.png)
- **S3 Archive Storage View:** [docs/screenshots/06-archive-storage.png](docs/screenshots/06-archive-storage.png)
