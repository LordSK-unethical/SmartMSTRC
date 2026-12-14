"""Tests for the Phase 8 depot endpoints.

Depot coordinates are usually missing and the provisional points that exist are
not identity-confirmed. These tests pin down that the API reports the coordinate
*status* honestly and never exposes a quarantined or unavailable point as a
location.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

DEPOTS = "/api/v1/depots"


def _pagination(body: dict) -> dict:
    return body["meta"]["pagination"]


# --- Listing ---------------------------------------------------------------


def test_list_depots_returns_envelope(client: TestClient) -> None:
    response = client.get(DEPOTS)
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert _pagination(body)["total"] == 9
    assert body["meta"]["data_source"] == "mock"


def test_list_depots_pagination(client: TestClient) -> None:
    body = client.get(DEPOTS, params={"page": 2, "limit": 4}).json()
    assert _pagination(body)["page"] == 2
    assert _pagination(body)["total"] == 9
    assert _pagination(body)["total_pages"] == 3
    assert len(body["data"]) == 4


def test_list_depots_is_deterministically_ordered(client: TestClient) -> None:
    ids = [item["depot_id"] for item in client.get(DEPOTS, params={"limit": 100}).json()["data"]]
    assert ids == sorted(ids)


def test_list_depots_search_by_name(client: TestClient) -> None:
    body = client.get(DEPOTS, params={"search": "shivaji"}).json()
    ids = {item["depot_id"] for item in body["data"]}
    assert ids == {"DEPOT_MOCK_PUNE_SHIVAJINAGAR"}


def test_list_depots_search_by_identifier(client: TestClient) -> None:
    body = client.get(DEPOTS, params={"search": "DEPOT_MOCK_NASHIK_CBS"}).json()
    ids = {item["depot_id"] for item in body["data"]}
    assert ids == {"DEPOT_MOCK_NASHIK_CBS"}


def test_list_depots_filter_by_district(client: TestClient) -> None:
    body = client.get(DEPOTS, params={"district": "Pune", "limit": 100}).json()
    ids = {item["depot_id"] for item in body["data"]}
    assert ids == {
        "DEPOT_MOCK_PUNE_SWARGATE",
        "DEPOT_MOCK_PUNE_SHIVAJINAGAR",
        "DEPOT_MOCK_PUNE_BHOR",
    }


def test_list_depots_filter_by_division(client: TestClient) -> None:
    body = client.get(DEPOTS, params={"division": "Pune", "limit": 100}).json()
    ids = {item["depot_id"] for item in body["data"]}
    assert ids == {
        "DEPOT_MOCK_PUNE_SWARGATE",
        "DEPOT_MOCK_PUNE_SHIVAJINAGAR",
        "DEPOT_MOCK_PUNE_BHOR",
        "DEPOT_MOCK_DIVISION_ONLY",
    }


def test_list_depots_filter_by_coordinate_status_provisional(client: TestClient) -> None:
    body = client.get(DEPOTS, params={"coordinate_status": "provisional"}).json()
    ids = {item["depot_id"] for item in body["data"]}
    assert ids == {"DEPOT_MOCK_PUNE_SHIVAJINAGAR"}


def test_list_depots_filter_by_coordinate_status_quarantined(client: TestClient) -> None:
    body = client.get(DEPOTS, params={"coordinate_status": "quarantined"}).json()
    ids = {item["depot_id"] for item in body["data"]}
    assert ids == {"DEPOT_MOCK_KOLHAPUR"}


def test_list_depots_filter_by_coordinate_status_unavailable(client: TestClient) -> None:
    body = client.get(DEPOTS, params={"coordinate_status": "unavailable", "limit": 100}).json()
    assert _pagination(body)["total"] == 7


# --- Detail ----------------------------------------------------------------


def test_get_depot_detail_without_coordinates(client: TestClient) -> None:
    data = client.get(f"{DEPOTS}/DEPOT_MOCK_PUNE_SWARGATE").json()["data"]
    assert data["depot_id"] == "DEPOT_MOCK_PUNE_SWARGATE"
    assert data["name"] == "Swargate Depot"
    assert data["division"] == "Pune"
    assert data["district"] == "Pune"
    assert data["has_coordinates"] is False
    assert data["latitude"] is None
    assert data["longitude"] is None
    assert data["coordinate_status"] == "unavailable"
    assert data["source_ids"] == ["SRC_MOCK_DATASET"]


def test_get_depot_detail_with_provisional_coordinate(client: TestClient) -> None:
    data = client.get(f"{DEPOTS}/DEPOT_MOCK_PUNE_SHIVAJINAGAR").json()["data"]
    assert data["coordinate_status"] == "provisional"
    assert data["has_coordinates"] is True
    assert data["latitude"] == 18.5308
    assert data["longitude"] == 73.8478
    # A provisional point is explicitly NOT confirmed, never presented as verified.
    assert data["coordinate_identity_confirmed"] is False


def test_get_depot_detail_quarantined_coordinate_is_not_exposed(client: TestClient) -> None:
    data = client.get(f"{DEPOTS}/DEPOT_MOCK_KOLHAPUR").json()["data"]
    assert data["coordinate_status"] == "quarantined"
    assert data["has_coordinates"] is False
    assert data["latitude"] is None
    assert data["longitude"] is None
    assert data["coordinate_source"] is None


def test_get_depot_detail_reports_unrecorded_district_as_null(client: TestClient) -> None:
    data = client.get(f"{DEPOTS}/DEPOT_MOCK_DIVISION_ONLY").json()["data"]
    # Association is not recorded, so it is null — never guessed from the name.
    assert data["district"] is None
    assert data["division"] == "Pune"


def test_get_depot_returns_structured_404(client: TestClient) -> None:
    response = client.get(f"{DEPOTS}/DEPOT_DOES_NOT_EXIST")
    assert response.status_code == 404

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert body["error"]["details"] == {"depot_id": "DEPOT_DOES_NOT_EXIST"}


# --- Depot routes (unsupported relationship) -------------------------------


def test_depot_routes_reports_unsupported_relationship(client: TestClient) -> None:
    response = client.get(f"{DEPOTS}/DEPOT_MOCK_PUNE_SWARGATE/routes")
    assert response.status_code == 200

    data = response.json()["data"]
    # The dataset has no depot-route relationship; the API says so honestly.
    assert data["depot_id"] == "DEPOT_MOCK_PUNE_SWARGATE"
    assert data["supported"] is False
    assert data["route_count"] == 0
    assert data["routes"] == []
    assert data["reason"]


def test_depot_routes_unknown_depot_returns_404(client: TestClient) -> None:
    response = client.get(f"{DEPOTS}/DEPOT_DOES_NOT_EXIST/routes")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESOURCE_NOT_FOUND"
