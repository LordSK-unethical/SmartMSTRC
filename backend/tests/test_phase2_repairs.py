"""Regression tests for Phase 2 backend repairs (DEFECT_REGISTER D-C2/H1/H5/L1)."""

from __future__ import annotations

import pytest
from app.core.config import Settings
from app.domain.models import CoordinateStatus, RouteStop, Stop, StopType
from app.main import create_app
from fastapi.testclient import TestClient
from pydantic import ValidationError


def _stop(status: CoordinateStatus) -> Stop:
    return Stop(
        stop_id="STOP_X",
        official_name="X",
        name_en="X",
        name_mr=None,
        stop_code=None,
        stop_type=StopType.BUS_STAND,
        district="Pune",
        taluka=None,
        city_or_town=None,
        state="Maharashtra",
        latitude=18.5,
        longitude=73.8,
        coordinate_source="SRC",
        coordinate_accuracy="osm_derived",
        coordinate_verification_status="x",
        coordinate_status=status,
        location_confidence=None,
        verification_status=None,
        is_passenger_stop=True,
        is_depot=False,
    )


@pytest.mark.parametrize("status", [CoordinateStatus.QUARANTINED, CoordinateStatus.UNAVAILABLE])
def test_domain_strips_unusable_coordinates(status: CoordinateStatus) -> None:
    """D-C2: quarantined/unavailable coordinates never survive domain construction."""
    stop = _stop(status)
    assert stop.latitude is None
    assert stop.longitude is None


def test_domain_keeps_verified_coordinates() -> None:
    stop = _stop(CoordinateStatus.VERIFIED)
    assert stop.latitude == 18.5
    assert stop.longitude == 73.8


def test_route_stop_strips_quarantined_coordinates() -> None:
    route_stop = RouteStop(
        stop_sequence=1,
        stop_id="STOP_X",
        stop_name="X",
        stop_code=None,
        stage_no=None,
        district=None,
        distance_from_origin_km=None,
        arrival_time_offset=None,
        departure_time_offset=None,
        boarding_allowed=True,
        alighting_allowed=True,
        is_origin=True,
        is_destination=False,
        verification_status=None,
        latitude=18.5,
        longitude=73.8,
        coordinate_status=CoordinateStatus.QUARANTINED,
    )
    assert route_stop.latitude is None
    assert route_stop.longitude is None


def test_create_app_settings_are_authoritative(client: TestClient) -> None:
    """D-H1: a custom Settings passed to the factory drives responses."""
    application = create_app(Settings(app_name="Custom MSRTC Name"))
    with TestClient(application) as custom_client:
        response = custom_client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["data"]["application"] == "Custom MSRTC Name"


def test_search_limit_is_capped(client: TestClient) -> None:
    """D-H5: ?limit= above search_max_results is clamped, not honoured raw."""
    response = client.get(
        "/api/v1/search",
        params={"from": "Pune", "to": "Nashik", "limit": 1000000},
    )
    assert response.status_code == 200
    assert response.json()["data"]["limit"] == 50


def test_services_list_endpoint(client: TestClient) -> None:
    """D-L1: GET /services lists observed services (previously detail-only)."""
    response = client.get("/api/v1/services")
    assert response.status_code == 200
    data = response.json()["data"]
    assert isinstance(data, list)
    assert len(data) >= 1


def test_postgres_provider_requires_database_url() -> None:
    """Phase 4 config guard: postgres selection without a URL fails fast."""
    with pytest.raises(ValidationError):
        Settings(data_provider="postgres")


def test_change_password_rejects_reuse(auth_client: TestClient) -> None:
    """The new password must differ from the current one."""
    from tests.conftest import TEST_PASSENGER_EMAIL, TEST_PASSENGER_PASSWORD, login

    with login(auth_client, TEST_PASSENGER_EMAIL, TEST_PASSENGER_PASSWORD) as auth:
        response = auth_client.post(
            "/api/v1/auth/change-password",
            headers={"Authorization": auth},
            json={
                "current_password": TEST_PASSENGER_PASSWORD,
                "new_password": TEST_PASSENGER_PASSWORD,
            },
        )
    assert response.status_code == 400
