"""Tests for the application entry point and health endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

EXPECTED_APP_NAME = "Smart MSRTC"


def test_application_imports() -> None:
    """The ASGI application must be importable as ``app.main:app``."""
    from app.main import app

    assert app.title == EXPECTED_APP_NAME


def test_root_endpoint(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert body["data"]["name"] == EXPECTED_APP_NAME
    assert body["data"]["version"] == "1.0.0"
    assert body["data"]["api_prefix"] == "/api/v1"


def test_openapi_schema_is_available(client: TestClient) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200

    schema = response.json()
    assert schema["info"]["title"] == EXPECTED_APP_NAME
    assert "/api/v1/health" in schema["paths"]
    assert "/api/v1/health/live" in schema["paths"]
    assert "/api/v1/health/ready" in schema["paths"]


def test_swagger_documentation_is_available(client: TestClient) -> None:
    response = client.get("/docs")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_redoc_documentation_is_available(client: TestClient) -> None:
    response = client.get("/redoc")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_general_health(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert body["message"] == "Smart MSRTC API is running"
    assert body["data"]["status"] == "healthy"
    assert body["data"]["application"] == EXPECTED_APP_NAME
    assert body["data"]["version"] == "1.0.0"


def test_liveness(client: TestClient) -> None:
    response = client.get("/api/v1/health/live")
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert body["data"]["status"] == "alive"


def test_readiness_reports_database_as_not_configured(client: TestClient) -> None:
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert body["data"]["status"] == "ready"

    checks = {check["name"]: check for check in body["data"]["checks"]}
    assert checks["application"]["status"] == "ready"
    assert checks["database"]["status"] == "not_configured"


def test_readiness_does_not_report_server_as_broken(client: TestClient) -> None:
    """A missing database must not mark the whole server as not ready."""
    body = client.get("/api/v1/health/ready").json()
    assert body["data"]["status"] != "not_ready"
