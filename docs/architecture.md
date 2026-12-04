# System Architecture — Real-Time Streaming Analytics Platform

## Overview

**StreamPulse** is a real-time media streaming analytics platform built with a React + Vite frontend, a FastAPI + Boto3 Python backend, and an AWS SQS + S3 messaging/storage layer powered by **Floci** (local AWS emulator) with an automatic, clearly labelled **Local Simulation Mode** fallback.

## Architecture Diagram

```mermaid
flowchart LR
    UI["React + Vite Dashboard<br/>(Event Generator & Analytics UI)"] -->|HTTP REST / Polling| API["FastAPI Backend<br/>(REST API & Validation)"]
    API -->|Boto3 SendMessageBatch| SQS["Amazon SQS Queue<br/>(Floci :4566 or Local Simulator)"]
    SQS -->|Batch ReceiveMessage| WORKER["Background SQS Consumer<br/>(Pause / Resume / Deduplicate)"]
    WORKER -->|Aggregate Metrics| STORE["Thread-Safe Analytics Store<br/>(Overview, Videos, Timeline)"]
    WORKER -->|Boto3 PutObject JSON| S3["Amazon S3 Archive Bucket<br/>(Date-Partitioned JSON)"]
    STORE -->|GET /api/analytics/*| UI
    S3 -->|GET /api/archive/stats| UI
```

## Data Flow

1. **Event Generation (Frontend / API)**: The React dashboard (or an external client) submits synthetic viewer activity requests (`Video Started`, `Video Paused`, `Video Resumed`, `Video Completed`) to `POST /api/events/generate` or `POST /api/events/generate-burst`.
2. **SQS Ingestion**: FastAPI validates the request via Pydantic (`GenerateEventsRequest` / `ViewerEvent`), attaches unique UUID `event_id`s, and publishes messages in batches of 10 using `SQSGateway.send_events()`.
3. **Queue Buffering & Backpressure**: Messages remain in the SQS queue (`viewer-activity-events`). When the consumer is **paused**, ingestion continues unabated while queue depth (`ApproximateNumberOfMessages`) grows.
4. **Batch Consumption**: `SQSConsumerWorker` runs in a daemon thread polling SQS in batches (`CONSUMER_BATCH_SIZE=10`). Each message is parsed and validated against `ViewerEvent`. Invalid payloads are logged and quarantined/counted without crashing the worker. Duplicate `event_id`s are skipped.
5. **S3 Archiving Before Ack**: Validated events are serialized as date-partitioned JSON batches (`YYYY-MM-DD/events-batch-<timestamp>-<id>.json`) and persisted to S3 (`S3Gateway.put_archive_batch()`) **before** `delete_message_batch` removes them from SQS.
6. **Live Dashboard Telemetry**: The React UI polls `/api/health`, `/api/analytics/*`, `/api/queue/status`, `/api/consumer/status`, and `/api/archive/stats` every 1.2 seconds via Axios and updates Recharts visualizations in real time.

## Floci vs. Local Simulation Mode

| Component | Floci Mode (`AWS_MODE=floci` or reachable `:4566`) | Local Simulation Mode (`AWS_MODE=simulation` or Floci unreachable) |
|---|---|---|
| **SQS Queue** | Real Boto3 `sqs` client calling `http://localhost:4566` | `SimulatedSQSClient`: thread-safe FIFO queue with receipt handles & visibility timeout |
| **S3 Storage** | Real Boto3 `s3` client calling `http://localhost:4566` | `SimulatedS3Client`: local directory `data/archives/simulated-s3/<bucket>/<date>/` |
| **UI & API Labelling** | Displays `Floci AWS SQS` / `Floci AWS S3` | Explicitly displays `Simulated Local SQS` / `Simulated Local S3` |

## SQS Consumer Code Walkthrough (`backend/app/workers/sqs_consumer.py`)

- **Pause/Resume (`pause()`, `resume()`, `_run_loop()`)**: When `is_paused()` is `True`, `_run_loop()` records an idle queue-backlog snapshot every 1.5s and sleeps on `_stop_event.wait(0.4)` without invoking `receive_batch()`. Incoming events therefore accumulate in SQS.
- **Batch Processing (`process_one_cycle()`)**:
  1. Calls `self._sqs.receive_batch(max_messages=self.batch_size)`.
  2. Parses JSON and validates each message with `ViewerEvent.model_validate(raw_data)`. Malformed JSON or schema violations increment `invalid_count` and are logged without raising exceptions.
  3. Checks `self._analytics.is_duplicate(event.event_id)` to prevent duplicate counting.
  4. Writes valid events to S3 via `self._archive.archive_batch(valid_events)` **first**.
  5. Only after archiving succeeds, deletes the batch from SQS via `self._sqs.delete_batch(handled_messages)`.
  6. Atomically updates `AnalyticsStore` under an `RLock` (`record_processed_batch`), ensuring concurrent API reads never observe corrupted counters.
