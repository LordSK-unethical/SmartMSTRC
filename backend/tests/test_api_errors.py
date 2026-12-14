"""Tests for the standard error response format."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient


def test_unknown_versioned_endpoint_returns_structured_404(client: TestClient) -> None:
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert isinstance(body["message"], str)


def test_unknown_root_endpoint_returns_structured_404(client: TestClient) -> None:
    response = client.get("/not-a-real-page")
    assert response.status_code == 404

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"


def test_method_not_allowed_returns_structured_error(client: TestClient) -> None:
    response = client.post("/api/v1/health")
    assert response.status_code == 405

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "METHOD_NOT_ALLOWED"


@pytest.mark.parametrize("params", [{"limit": "abc"}, {"limit": "999"}, {}])
def test_invalid_request_returns_structured_422(client: TestClient, params: dict[str, str]) -> None:
    response = client.get("/_test/validation", params=params)
    assert response.status_code == 422

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert isinstance(body["error"]["details"], list)
    assert body["error"]["details"], "validation details must not be empty"


def test_validation_details_describe_the_problem(client: TestClient) -> None:
    body = client.get("/_test/validation", params={"limit": "abc"}).json()
    first_error = body["error"]["details"][0]
    assert "location" in first_error
    assert "message" in first_error


def test_unexpected_error_does_not_leak_internal_details(
    error_tolerant_client: TestClient,
) -> None:
    response = error_tolerant_client.get("/_test/boom")
    assert response.status_code == 500

    raw = response.text
    assert "internal detail that must not leak" not in raw
    assert "Traceback" not in raw
    assert "RuntimeError" not in raw

    body = json.loads(raw)
    assert body["success"] is False
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert body["error"]["details"] is None


def test_error_response_echoes_request_id(client: TestClient) -> None:
    response = client.get("/api/v1/does-not-exist")
    assert "X-Request-ID" in response.headers


def test_success_response_returns_request_id_header(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert "X-Request-ID" in response.headers
    assert response.headers["X-Request-ID"]
