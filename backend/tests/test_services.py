"""Tests for the Phase 7 observed-service endpoints.

Services are single-date observations. Operating days are unknown in the
dataset and must be reported as null — never inferred as a daily schedule.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

ROUTES = "/api/v1/routes"
SERVICES = "/api/v1/services"
OBSERVED_ON = "2026-12-03"


def test_list_services_for_route(client: TestClient) -> None:
    response = client.get(f"{ROUTES}/RTE_MOCK_PUNE_NASHIK_01/services")
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert body["meta"]["pagination"]["total"] == 2
    assert body["meta"]["data_source"] == "mock"

    ids = {service["service_id"] for service in body["data"]}
    assert ids == {"SRV_MOCK_PUNE_NASHIK_0600", "SRV_MOCK_PUNE_NASHIK_1730"}


def test_list_services_keeps_observation_date_and_unknown_operating_days(
    client: TestClient,
) -> None:
    body = client.get(f"{ROUTES}/RTE_MOCK_PUNE_NASHIK_01/services").json()
    service = body["data"][0]

    assert service["observation_date"] == OBSERVED_ON
    assert service["schedule_type"] == "date_specific_observed"
    # Operating days are unknown and are never assumed to be "daily".
    assert service["operating_days"] is None
    assert service["operating_days_known"] is False


def test_list_services_returns_empty_for_route_without_observations(
    client: TestClient,
) -> None:
    response = client.get(f"{ROUTES}/RTE_MOCK_KOLHAPUR_SATARA_05/services")
    assert response.status_code == 200

    body = response.json()
    assert body["data"] == []
    assert body["meta"]["pagination"]["total"] == 0


def test_list_services_returns_404_for_unknown_route(client: TestClient) -> None:
    response = client.get(f"{ROUTES}/RTE_UNKNOWN/services")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESOURCE_NOT_FOUND"


def test_list_services_filter_by_observation_date(client: TestClient) -> None:
    matched = client.get(
        f"{ROUTES}/RTE_MOCK_PUNE_NASHIK_01/services",
        params={"observation_date": OBSERVED_ON},
    ).json()
    unmatched = client.get(
        f"{ROUTES}/RTE_MOCK_PUNE_NASHIK_01/services",
        params={"observation_date": "2026-12-02"},
    ).json()

    assert matched["meta"]["pagination"]["total"] == 2
    assert unmatched["meta"]["pagination"]["total"] == 0


def test_get_service_detail(client: TestClient) -> None:
    response = client.get(f"{SERVICES}/SRV_MOCK_PUNE_NASHIK_0600")
    assert response.status_code == 200

    data = response.json()["data"]
    assert data["service_id"] == "SRV_MOCK_PUNE_NASHIK_0600"
    assert data["route_id"] == "RTE_MOCK_PUNE_NASHIK_01"
    assert data["departure_stop_id"] == "STOP_MOCK_PUNE_BS"
    assert data["departure_time"] == "06:00"
    assert data["arrival_stop_id"] == "STOP_MOCK_NASHIK_BS"
    assert data["currency"] == "INR"
    assert data["fare"] == 315.0
    assert data["observation_date"] == OBSERVED_ON
    assert data["source_id"] == "SRC_MOCK_DATASET"
    assert data["operating_days"] is None


def test_get_service_returns_structured_404(client: TestClient) -> None:
    response = client.get(f"{SERVICES}/SRV_DOES_NOT_EXIST")
    assert response.status_code == 404

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert body["error"]["details"] == {"service_id": "SRV_DOES_NOT_EXIST"}
