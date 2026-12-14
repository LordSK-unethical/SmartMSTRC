"""Shared pytest fixtures for the Smart MSRTC backend test suite."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from app.api.deps import get_user_provider
from app.core.config import get_settings
from app.domain.models import UserRole, UserStatus
from app.main import create_app
from app.providers.mock import MockUserProvider, SeedUser
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient

# --------------------------------------------------------------------------- #
# Development/test-only seed credentials.
#
# These are clearly-labelled fixtures used only by the automated tests. They are
# not real credentials and are never loaded by the running application (the app
# only seeds an administrator when SEED_ADMIN_EMAIL/PASSWORD are configured).
# --------------------------------------------------------------------------- #
TEST_ADMIN_EMAIL = "admin.test@example.com"
TEST_ADMIN_PASSWORD = "Admin-Test-Passw0rd!"

TEST_CONDUCTOR_EMAIL = "conductor.test@example.com"
TEST_CONDUCTOR_PASSWORD = "Conductor-Test-Passw0rd!"

TEST_PASSENGER_EMAIL = "passenger.test@example.com"
TEST_PASSENGER_PASSWORD = "Passenger-Test-Passw0rd!"

TEST_SUSPENDED_EMAIL = "suspended.test@example.com"
TEST_SUSPENDED_PASSWORD = "Suspended-Test-Passw0rd!"

TEST_DISABLED_EMAIL = "disabled.test@example.com"
TEST_DISABLED_PASSWORD = "Disabled-Test-Passw0rd!"


@pytest.fixture(autouse=True)
def _reset_settings_cache() -> Iterator[None]:
    """Make sure every test starts from a clean configuration cache."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture()
def app() -> FastAPI:
    """Return an application instance with extra routes used by the tests.

    The extra routes exercise request validation (422) and unexpected errors
    (500) without adding test-only code to the production application.
    """
    application = create_app()

    @application.get("/_test/validation", include_in_schema=False)
    async def _validation(limit: int = Query(..., ge=1, le=10)) -> dict[str, int]:
        return {"limit": limit}

    @application.get("/_test/boom", include_in_schema=False)
    async def _boom() -> dict[str, str]:
        raise RuntimeError("internal detail that must not leak")

    return application


@pytest.fixture()
def client(app: FastAPI) -> Iterator[TestClient]:
    """Return a FastAPI test client bound to the test application."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def error_tolerant_client(app: FastAPI) -> Iterator[TestClient]:
    """Return a client that returns 500 responses instead of raising.

    Starlette always re-raises unhandled exceptions after sending the response,
    so the default client would raise instead of letting us inspect the body.
    """
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture()
def user_provider() -> MockUserProvider:
    """Return a fresh, isolated mock user provider with known seed accounts.

    A brand new provider is created for every test, so registrations and account
    changes never leak between tests.
    """
    return MockUserProvider(
        seed=(
            SeedUser(
                email=TEST_ADMIN_EMAIL,
                password=TEST_ADMIN_PASSWORD,
                role=UserRole.ADMINISTRATOR,
                full_name="Test Administrator",
            ),
            SeedUser(
                email=TEST_CONDUCTOR_EMAIL,
                password=TEST_CONDUCTOR_PASSWORD,
                role=UserRole.CONDUCTOR,
                full_name="Test Conductor",
            ),
            SeedUser(
                email=TEST_PASSENGER_EMAIL,
                password=TEST_PASSENGER_PASSWORD,
                role=UserRole.PASSENGER,
                full_name="Test Passenger",
            ),
            SeedUser(
                email=TEST_SUSPENDED_EMAIL,
                password=TEST_SUSPENDED_PASSWORD,
                role=UserRole.PASSENGER,
                status=UserStatus.SUSPENDED,
            ),
            SeedUser(
                email=TEST_DISABLED_EMAIL,
                password=TEST_DISABLED_PASSWORD,
                role=UserRole.PASSENGER,
                status=UserStatus.DISABLED,
            ),
        )
    )


@pytest.fixture()
def auth_client(app: FastAPI, user_provider: MockUserProvider) -> Iterator[TestClient]:
    """Return a test client whose user provider is the isolated fixture."""
    app.dependency_overrides[get_user_provider] = lambda: user_provider
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@contextmanager
def login(client: TestClient, email: str, password: str) -> Iterator[str]:
    """Helper context: log in and yield a bearer ``Authorization`` header value."""
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    token = response.json()["data"]["access_token"]
    yield f"Bearer {token}"
