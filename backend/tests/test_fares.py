"""Tests for the Phase 7 observed-fare endpoints.

Fares are reported exactly as observed for a single date. They are never
estimated, extrapolated or converted, and missing fields stay missing.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

FARES = "/api/v1/fares"
OBSERVED_ON = "2026-12-03"


def test_list_fares_returns_envelope(client: TestClient) -> None:
    response = client.get(FARES)
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert body["meta"]["pagination"]["total"] == 5
    assert body["meta"]["data_source"] == "mock"


def test_list_fares_is_stably_sorted(client: TestClient) -> None:
    ids = [fare["fare_id"] for fare in client.get(FARES, params={"limit": 100}).json()["data"]]
    assert ids == sorted(ids)


def test_list_fares_filter_by_route(client: TestClient) -> None:
    body = client.get(FARES, params={"route_id": "RTE_MOCK_PUNE_NASHIK_01"}).json()
    ids = {fare["fare_id"] for fare in body["data"]}
    assert ids == {"FARE_MOCK_PUNE_NASHIK"}


def test_list_fares_filter_by_origin(client: TestClient) -> None:
    body = client.get(FARES, params={"origin": "Pune", "limit": 100}).json()
    ids = {fare["fare_id"] for fare in body["data"]}
    assert ids == {"FARE_MOCK_PUNE_NASHIK", "FARE_MOCK_PUNE_HADAPSAR"}


def test_list_fares_filter_by_destination(client: TestClient) -> None:
    body = client.get(FARES, params={"destination": "Nashik"}).json()
    ids = {fare["fare_id"] for fare in body["data"]}
    assert ids == {"FARE_MOCK_PUNE_NASHIK"}


def test_list_fares_filter_by_observation_date(client: TestClient) -> None:
    matched = client.get(FARES, params={"observation_date": OBSERVED_ON}).json()
    unmatched = client.get(FARES, params={"observation_date": "2026-12-02"}).json()

    assert matched["meta"]["pagination"]["total"] == 5
    assert unmatched["meta"]["pagination"]["total"] == 0


def test_get_fare_detail(client: TestClient) -> None:
    response = client.get(f"{FARES}/FARE_MOCK_PUNE_NASHIK")
    assert response.status_code == 200

    data = response.json()["data"]
    assert data["fare_id"] == "FARE_MOCK_PUNE_NASHIK"
    assert data["route_id"] == "RTE_MOCK_PUNE_NASHIK_01"
    assert data["origin_name"] == "Pune"
    assert data["destination_name"] == "Nashik"
    assert data["adult_fare"] == 315.0
    assert data["currency"] == "INR"
    assert data["observation_date"] == OBSERVED_ON
    assert data["validity_period"] == "date_specific_observation"
    assert data["verification_status"] == "official_observed"
    assert data["source_id"] == "SRC_MOCK_DATASET"


def test_fare_detail_does_not_fabricate_missing_values(client: TestClient) -> None:
    data = client.get(f"{FARES}/FARE_MOCK_PUNE_NASHIK").json()["data"]
    # The dataset records no child fare; the API must not invent one.
    assert data["child_fare"] is None


def test_get_fare_returns_structured_404(client: TestClient) -> None:
    response = client.get(f"{FARES}/FARE_DOES_NOT_EXIST")
    assert response.status_code == 404

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert body["error"]["details"] == {"fare_id": "FARE_DOES_NOT_EXIST"}
