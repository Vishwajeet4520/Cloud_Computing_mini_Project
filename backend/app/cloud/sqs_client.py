"""SQS gateway abstracting Floci (Boto3) vs clearly labelled local simulation."""

from __future__ import annotations

import json
import logging
import threading
from dataclasses import dataclass
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from ..config import Settings
from .aws_client import create_boto3_client
from .simulator import SimulatedSQSClient

logger = logging.getLogger("streampulse.sqs")


@dataclass
class SQSMetrics:
    approximate_available: int
    approximate_in_flight: int
    total_enqueued: int
    total_deleted: int


class SQSGateway:
    """Publishes, consumes in batches, deletes, and inspects queue depth."""

    def __init__(self, settings: Settings, use_floci: bool) -> None:
        self._settings = settings
        self._lock = threading.Lock()
        self.queue_name = settings.sqs_queue_name
        self.is_simulated = not use_floci
        self.backend_mode = "floci" if use_floci else "simulation"
        self.backend_label = (
            f"Floci Local SQS ({settings.floci_endpoint_url})"
            if use_floci
            else "Simulated Local SQS (Floci unavailable)"
        )

        self._total_enqueued = 0
        self._total_deleted = 0

        if use_floci:
            self._client = create_boto3_client("sqs", settings)
            self.queue_url = self._ensure_floci_queue()
        else:
            self._client = SimulatedSQSClient(queue_name=self.queue_name)
            self.queue_url = self._client.queue_url

    def _ensure_floci_queue(self) -> str:
        try:
            resp = self._client.get_queue_url(QueueName=self.queue_name)
            return resp["QueueUrl"]
        except ClientError:
            resp = self._client.create_queue(QueueName=self.queue_name)
            return resp["QueueUrl"]

    def send_events(self, payloads: list[dict[str, Any] | str]) -> int:
        """Send events to SQS in batches of up to 10 (AWS SQS batch limit)."""
        if not payloads:
            return 0

        sent_count = 0
        for idx in range(0, len(payloads), 10):
            chunk = payloads[idx : idx + 10]
            entries = []
            for j, item in enumerate(chunk):
                body = item if isinstance(item, str) else json.dumps(item)
                entries.append({"Id": f"msg-{idx + j}", "MessageBody": body})

            if self.is_simulated:
                resp = self._client.send_message_batch(Entries=entries)
            else:
                resp = self._client.send_message_batch(
                    QueueUrl=self.queue_url, Entries=entries
                )
            successful = len(resp.get("Successful", []))
            sent_count += successful

        with self._lock:
            self._total_enqueued += sent_count
        return sent_count

    def receive_batch(self, max_messages: int = 10) -> list[dict[str, Any]]:
        """Retrieve a batch of messages from SQS."""
        limit = max(1, min(max_messages, 10))
        if self.is_simulated:
            resp = self._client.receive_message(MaxNumberOfMessages=limit)
        else:
            resp = self._client.receive_message(
                QueueUrl=self.queue_url,
                MaxNumberOfMessages=limit,
                WaitTimeSeconds=0,
                VisibilityTimeout=30,
            )
        return resp.get("Messages", [])

    def delete_batch(self, messages: list[dict[str, Any]]) -> int:
        """Delete processed messages from SQS only after processing succeeds."""
        if not messages:
            return 0

        deleted_count = 0
        for idx in range(0, len(messages), 10):
            chunk = messages[idx : idx + 10]
            entries = [
                {
                    "Id": f"del-{idx + j}",
                    "ReceiptHandle": msg["ReceiptHandle"],
                }
                for j, msg in enumerate(chunk)
                if msg.get("ReceiptHandle")
            ]
            if not entries:
                continue
            if self.is_simulated:
                resp = self._client.delete_message_batch(Entries=entries)
            else:
                resp = self._client.delete_message_batch(
                    QueueUrl=self.queue_url, Entries=entries
                )
            deleted_count += len(resp.get("Successful", []))

        with self._lock:
            self._total_deleted += deleted_count
        return deleted_count

    def get_metrics(self) -> SQSMetrics:
        """Fetch live queue attributes (available & in-flight counts)."""
        try:
            if self.is_simulated:
                resp = self._client.get_queue_attributes()
            else:
                resp = self._client.get_queue_attributes(
                    QueueUrl=self.queue_url,
                    AttributeNames=[
                        "ApproximateNumberOfMessages",
                        "ApproximateNumberOfMessagesNotVisible",
                    ],
                )
            attrs = resp.get("Attributes", {})
            available = int(attrs.get("ApproximateNumberOfMessages", 0))
            in_flight = int(attrs.get("ApproximateNumberOfMessagesNotVisible", 0))
        except (BotoCoreError, ClientError, ValueError) as exc:
            logger.warning("Failed reading SQS attributes: %s", exc)
            available = 0
            in_flight = 0

        with self._lock:
            return SQSMetrics(
                approximate_available=available,
                approximate_in_flight=in_flight,
                total_enqueued=self._total_enqueued,
                total_deleted=self._total_deleted,
            )

    def purge(self) -> None:
        """Clear all queued messages and reset queue counters for simulation reset."""
        try:
            if self.is_simulated:
                self._client.purge_queue()
            else:
                # Drain any remaining messages cleanly in case Floci purge_queue has cooldown
                try:
                    self._client.purge_queue(QueueUrl=self.queue_url)
                except ClientError:
                    while True:
                        batch = self.receive_batch(10)
                        if not batch:
                            break
                        self.delete_batch(batch)
        except Exception as exc:
            logger.warning("SQS purge encountered error: %s", exc)

        with self._lock:
            self._total_enqueued = 0
            self._total_deleted = 0
