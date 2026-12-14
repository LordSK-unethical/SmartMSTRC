"""Tests for the request logging middleware."""

from __future__ import annotations

import logging

import pytest
from fastapi.testclient import TestClient

LOGGER_NAME = "app.request"


def test_request_logging_does_not_break_responses(client: TestClient) -> None:
    response = client.get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_processing_duration_is_logged(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        client.get("/api/v1/health")

    messages = [record.getMessage() for record in caplog.records if record.name == LOGGER_NAME]
    assert messages, "the request logger should emit at least one line"
    assert any("duration_ms=" in message for message in messages)


def test_request_id_matches_between_header_and_logs(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        response = client.get("/api/v1/health")

    request_id = response.headers["X-Request-ID"]
    records = [record for record in caplog.records if record.name == LOGGER_NAME]
    assert records
    assert any(getattr(record, "request_id", None) == request_id for record in records)


def test_incoming_request_id_is_reused(client: TestClient) -> None:
    response = client.get("/api/v1/health", headers={"X-Request-ID": "test-id-123"})
    assert response.headers["X-Request-ID"] == "test-id-123"


def test_sensitive_query_parameters_are_redacted(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        client.get("/api/v1/health", params={"token": "super-secret-value", "q": "pune"})

    combined = " ".join(
        record.getMessage() for record in caplog.records if record.name == LOGGER_NAME
    )
    assert "super-secret-value" not in combined
    assert "***REDACTED***" in combined
