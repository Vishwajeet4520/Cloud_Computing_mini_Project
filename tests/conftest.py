"""Shared pytest fixtures for StreamPulse backend tests."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure backend package is importable when pytest runs from project root
PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    """Create isolated test settings using simulation mode and temp archive directory."""
    return Settings(
        aws_mode="simulation",
        consumer_batch_size=10,
        consumer_poll_interval_seconds=0.05,
        consumer_batch_delay_seconds=0.02,
        local_archive_dir=tmp_path / "archives",
    )


@pytest.fixture()
def client(test_settings: Settings):
    """Yield a FastAPI TestClient with background SQS consumer running."""
    app = create_app(custom_settings=test_settings, start_consumer=True)
    with TestClient(app) as test_client:
        yield test_client
