"""Tests for the demo headcount endpoints.

Every record is simulated (``is_demo=True``, ``source="dummy_provider"``),
fixed and deterministic. The tests pin the contract: envelope shape, the
three demo records, occupancy maths, crowding thresholds, validation and
structured errors. No record may ever read as live or operational data.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from app.domain.models import CrowdingLevel, HeadcountSnapshot, crowding_level_for
from app.providers.dummy.headcount_provider import DEMO_UPDATED_AT, DummyHeadcountProvider
from app.schemas.headcount import HeadcountPublic
from app.services.headcount_service import HeadcountService
from fastapi.testclient import TestClient
from pydantic import ValidationError

HEADCOUNT = "/api/v1/headcount"
KNOWN_ROUTE = "RTE_MOCK_PUNE_NASHIK_01"


def test_list_demo_headcounts_returns_the_three_fixed_records(client: TestClient) -> None:
    response = client.get(HEADCOUNT)
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert body["message"] == "Demo headcounts retrieved successfully"

    data = body["data"]
    assert [d["trip_id"] for d in data] == ["DEMO_TRIP_001", "DEMO_TRIP_002", "DEMO_TRIP_003"]
    assert [(d["passengers_onboard"], d["vehicle_capacity"]) for d in data] == [
        (12, 52),
        (27, 52),
        (47, 52),
    ]
    assert [d["occupancy_percentage"] for d in data] == [23.1, 51.9, 90.4]
    assert [d["crowding_level"] for d in data] == ["low", "moderate", "high"]


def test_every_demo_record_is_labelled_as_simulated(client: TestClient) -> None:
    for record in client.get(HEADCOUNT).json()["data"]:
        assert record["is_demo"] is True
        assert record["source"] == "dummy_provider"
        assert record["updated_at"] == "2026-12-15T00:00:00Z"
        assert "Simulated demonstration data" in record["demo_note"]
        assert "not confirmed seat availability" in record["demo_note"]
        # Standalone demo trips are not silently tied to a real route.
        assert record["route_id"] is None


def test_list_response_is_deterministic(client: TestClient) -> None:
    first = client.get(HEADCOUNT)
    second = client.get(HEADCOUNT)
    assert first.status_code == second.status_code == 200
    # Envelope meta carries a fresh request id per call; the data must not vary.
    assert first.json()["data"] == second.json()["data"]


def test_get_one_demo_headcount(client: TestClient) -> None:
    response = client.get(f"{HEADCOUNT}/DEMO_TRIP_002")
    assert response.status_code == 200

    data = response.json()["data"]
    assert data["trip_id"] == "DEMO_TRIP_002"
    assert data["passengers_onboard"] == 27
    assert data["occupancy_percentage"] == 51.9
    assert data["crowding_level"] == "moderate"


def test_unknown_demo_trip_is_a_structured_404(client: TestClient) -> None:
    response = client.get(f"{HEADCOUNT}/DEMO_TRIP_999")
    assert response.status_code == 404

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert body["error"]["details"] == {"trip_id": "DEMO_TRIP_999"}


def test_real_trip_ids_are_not_invented_by_the_dummy_provider(client: TestClient) -> None:
    # A plausible-looking real trip id must not resolve to demo data.
    response = client.get(f"{HEADCOUNT}/TRIP_12345")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESOURCE_NOT_FOUND"


def test_demo_preview_is_deterministic_for_a_route(client: TestClient) -> None:
    first = client.get(f"{HEADCOUNT}/demo-preview", params={"route_id": KNOWN_ROUTE})
    second = client.get(f"{HEADCOUNT}/demo-preview", params={"route_id": KNOWN_ROUTE})
    assert first.status_code == second.status_code == 200
    assert first.json()["data"] == second.json()["data"]

    data = first.json()["data"]
    assert data["trip_id"].startswith("DEMO_TRIP_")
    assert data["route_id"] == KNOWN_ROUTE
    assert data["is_demo"] is True
    assert data["source"] == "dummy_provider"


def test_demo_preview_for_an_unknown_route_is_a_structured_404(client: TestClient) -> None:
    response = client.get(f"{HEADCOUNT}/demo-preview", params={"route_id": "RTE_DOES_NOT_EXIST"})
    assert response.status_code == 404

    body = response.json()
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert body["error"]["details"] == {"route_id": "RTE_DOES_NOT_EXIST"}


def test_demo_preview_without_route_id_is_a_validation_error(client: TestClient) -> None:
    response = client.get(f"{HEADCOUNT}/demo-preview")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_demo_preview_route_is_not_captured_by_the_trip_route(client: TestClient) -> None:
    # /demo-preview must win over /{trip_id}.
    response = client.get(f"{HEADCOUNT}/demo-preview", params={"route_id": KNOWN_ROUTE})
    assert response.status_code == 200
    assert response.json()["data"]["trip_id"] != "demo-preview"


def test_occupancy_percentage_and_crowding_thresholds() -> None:
    assert crowding_level_for(0.0) is CrowdingLevel.LOW
    assert crowding_level_for(39.9) is CrowdingLevel.LOW
    assert crowding_level_for(40.0) is CrowdingLevel.MODERATE
    assert crowding_level_for(74.9) is CrowdingLevel.MODERATE
    assert crowding_level_for(75.0) is CrowdingLevel.HIGH
    assert crowding_level_for(100.0) is CrowdingLevel.HIGH


def test_domain_validation_rejects_impossible_snapshots() -> None:
    with pytest.raises(ValueError, match="must not be negative"):
        HeadcountSnapshot(
            trip_id="DEMO_TRIP_X",
            passengers_onboard=-1,
            vehicle_capacity=52,
            updated_at=DEMO_UPDATED_AT,
        )
    with pytest.raises(ValueError, match="must not exceed"):
        HeadcountSnapshot(
            trip_id="DEMO_TRIP_X",
            passengers_onboard=53,
            vehicle_capacity=52,
            updated_at=DEMO_UPDATED_AT,
        )
    with pytest.raises(ValueError, match="greater than zero"):
        HeadcountSnapshot(
            trip_id="DEMO_TRIP_X",
            passengers_onboard=0,
            vehicle_capacity=0,
            updated_at=DEMO_UPDATED_AT,
        )


def test_schema_validation_rejects_passengers_above_capacity() -> None:
    with pytest.raises(ValidationError):
        HeadcountPublic(
            trip_id="DEMO_TRIP_X",
            passengers_onboard=60,
            vehicle_capacity=52,
            occupancy_percentage=115.4,
            crowding_level=CrowdingLevel.HIGH,
            updated_at=datetime(2026, 12, 15, tzinfo=timezone.utc),
            source="dummy_provider",
            is_demo=True,
            demo_note="demo",
        )


def test_schema_percentage_is_consistent_with_underlying_values() -> None:
    provider = DummyHeadcountProvider()
    for snapshot in provider.list_headcounts():
        public = HeadcountPublic.from_domain(snapshot)
        expected = round(100.0 * snapshot.passengers_onboard / snapshot.vehicle_capacity, 1)
        assert public.occupancy_percentage == expected
        assert 0 <= snapshot.passengers_onboard <= snapshot.vehicle_capacity


def test_service_maps_each_known_route_deterministically() -> None:
    from app.providers.mock import MockRouteProvider

    service = HeadcountService(DummyHeadcountProvider(), routes=MockRouteProvider())
    first = service.get_demo_preview_for_route(KNOWN_ROUTE)
    again = service.get_demo_preview_for_route(KNOWN_ROUTE)
    assert first == again
    assert first.route_id == KNOWN_ROUTE
    assert first.is_demo is True
