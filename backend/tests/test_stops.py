"""Tests for the Phase 5 stop and location endpoints.

Geographic honesty is the focus: missing coordinates must stay missing,
provisional coordinates must be labelled as such, and quarantined coordinates
must never be returned as a usable location.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

STOPS = "/api/v1/stops"


def _pagination(body: dict) -> dict:
    return body["meta"]["pagination"]


def test_list_stops_returns_envelope(client: TestClient) -> None:
    response = client.get(STOPS)
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert _pagination(body)["total"] == 24
    assert body["meta"]["data_source"] == "mock"


def test_list_stops_pagination(client: TestClient) -> None:
    body = client.get(STOPS, params={"page": 2, "limit": 10}).json()
    assert _pagination(body)["page"] == 2
    assert _pagination(body)["total"] == 24
    assert _pagination(body)["total_pages"] == 3
    assert len(body["data"]) == 10


def test_list_stops_filter_by_district(client: TestClient) -> None:
    body = client.get(STOPS, params={"district": "Pune", "limit": 100}).json()
    ids = {stop["stop_id"] for stop in body["data"]}
    assert ids == {
        "STOP_MOCK_PUNE_BS",
        "STOP_MOCK_CHAKAN_BS",
        "STOP_MOCK_HADAPSAR_STOP",
        "STOP_MOCK_MAGARPATTA_STOP",
        "STOP_MOCK_PUNE_DEPOT",
        "STOP_MOCK_LONAVALA_BS",
        "STOP_MOCK_TALEGAON_BS",
    }


def test_list_stops_filter_by_stop_type_depot(client: TestClient) -> None:
    body = client.get(STOPS, params={"stop_type": "depot"}).json()
    ids = {stop["stop_id"] for stop in body["data"]}
    assert ids == {"STOP_MOCK_PUNE_DEPOT"}


def test_list_stops_filter_by_stop_type_bus_station(client: TestClient) -> None:
    body = client.get(STOPS, params={"stop_type": "bus_station", "limit": 100}).json()
    ids = {stop["stop_id"] for stop in body["data"]}
    assert ids == {
        "STOP_MOCK_NASHIK_BS",
        "STOP_MOCK_MUMBAI_CENTRAL_BS",
        "STOP_MOCK_NAGPUR_BS",
        "STOP_MOCK_HYDERABAD_BS",
    }


def test_list_stops_filter_by_coordinate_status(client: TestClient) -> None:
    body = client.get(STOPS, params={"coordinate_status": "provisional", "limit": 100}).json()
    ids = {stop["stop_id"] for stop in body["data"]}
    assert ids == {
        "STOP_MOCK_SANGAMNER_BS",
        "STOP_MOCK_HADAPSAR_STOP",
        "STOP_MOCK_LONAVALA_BS",
        "STOP_MOCK_AMRAVATI_BS",
    }


# --- Search ----------------------------------------------------------------


def test_search_stops_is_case_insensitive_and_partial(client: TestClient) -> None:
    body = client.get(f"{STOPS}/search", params={"q": "pUnE"}).json()
    ids = {stop["stop_id"] for stop in body["data"]}
    assert ids == {"STOP_MOCK_PUNE_BS", "STOP_MOCK_PUNE_DEPOT"}


def test_search_stops_returns_deterministic_order(client: TestClient) -> None:
    body = client.get(f"{STOPS}/search", params={"q": "nashik"}).json()
    ids = [stop["stop_id"] for stop in body["data"]]
    assert ids == ["STOP_MOCK_NASHIK_BS", "STOP_MOCK_NASHIK_ROAD_BS"]


def test_search_stops_returns_empty_for_no_match(client: TestClient) -> None:
    body = client.get(f"{STOPS}/search", params={"q": "zzzzzz"}).json()
    assert body["data"] == []
    assert _pagination(body)["total"] == 0


def test_search_stops_rejects_empty_query(client: TestClient) -> None:
    response = client.get(f"{STOPS}/search", params={"q": ""})
    assert response.status_code == 422


def test_search_stops_includes_stops_without_coordinates(client: TestClient) -> None:
    body = client.get(f"{STOPS}/search", params={"q": "Chakan"}).json()
    assert len(body["data"]) == 1
    stop = body["data"][0]
    assert stop["stop_id"] == "STOP_MOCK_CHAKAN_BS"
    # A missing coordinate must not remove the stop from results.
    assert stop["has_coordinates"] is False
    assert stop["latitude"] is None
    assert stop["longitude"] is None
    assert stop["coordinate_status"] == "unavailable"


# --- Detail ----------------------------------------------------------------


def test_get_stop_detail_with_verified_coordinate(client: TestClient) -> None:
    response = client.get(f"{STOPS}/STOP_MOCK_PUNE_BS")
    assert response.status_code == 200

    data = response.json()["data"]
    assert data["stop_id"] == "STOP_MOCK_PUNE_BS"
    assert data["name"] == "Pune"
    assert data["stop_type"] == "bus_stand"
    assert data["district"] == "Pune"
    assert data["has_coordinates"] is True
    assert data["coordinate_status"] == "verified"
    assert data["latitude"] == 18.5196
    assert data["longitude"] == 73.8553
    assert "Pune ST Stand" in data["aliases"]
    assert data["source_ids"] == ["SRC_MOCK_DATASET"]


def test_get_stop_detail_without_coordinates(client: TestClient) -> None:
    data = client.get(f"{STOPS}/STOP_MOCK_CHAKAN_BS").json()["data"]
    assert data["has_coordinates"] is False
    assert data["latitude"] is None
    assert data["longitude"] is None
    assert data["coordinate_status"] == "unavailable"


def test_get_stop_detail_with_provisional_coordinate(client: TestClient) -> None:
    data = client.get(f"{STOPS}/STOP_MOCK_SANGAMNER_BS").json()["data"]
    assert data["has_coordinates"] is True
    assert data["coordinate_status"] == "provisional"
    assert data["location_confidence"] == "high_confidence_candidate"


def test_get_stop_detail_quarantined_coordinate_is_not_exposed(client: TestClient) -> None:
    data = client.get(f"{STOPS}/STOP_MOCK_TALEGAON_BS").json()["data"]

    assert data["coordinate_status"] == "quarantined"
    # A quarantined match must never be returned as a usable location.
    assert data["has_coordinates"] is False
    assert data["latitude"] is None
    assert data["longitude"] is None
    assert data["coordinate_source"] is None


def test_get_stop_returns_structured_404(client: TestClient) -> None:
    response = client.get(f"{STOPS}/STOP_DOES_NOT_EXIST")
    assert response.status_code == 404

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert body["error"]["details"] == {"stop_id": "STOP_DOES_NOT_EXIST"}
