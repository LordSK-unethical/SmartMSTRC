"""Tests for the Phase 8 district endpoints.

The focus is data integrity: a route may belong to more than one district, a
depot is associated with a district only through its recorded field, and unknown
identifiers return a structured 404.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

DISTRICTS = "/api/v1/districts"


def _pagination(body: dict) -> dict:
    return body["meta"]["pagination"]


# --- Listing ---------------------------------------------------------------


def test_list_districts_returns_envelope(client: TestClient) -> None:
    response = client.get(DISTRICTS)
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert _pagination(body)["total"] == 13
    assert body["meta"]["data_source"] == "mock"


def test_list_districts_pagination(client: TestClient) -> None:
    body = client.get(DISTRICTS, params={"page": 2, "limit": 5}).json()
    assert _pagination(body)["page"] == 2
    assert _pagination(body)["total"] == 13
    assert _pagination(body)["total_pages"] == 3
    assert len(body["data"]) == 5


def test_list_districts_is_deterministically_ordered(client: TestClient) -> None:
    ids = [
        item["district_id"] for item in client.get(DISTRICTS, params={"limit": 100}).json()["data"]
    ]
    assert ids == sorted(ids)


def test_list_districts_search_by_name(client: TestClient) -> None:
    body = client.get(DISTRICTS, params={"search": "pune", "limit": 100}).json()
    ids = {item["district_id"] for item in body["data"]}
    assert ids == {"DIST_MOCK_PUNE"}


def test_list_districts_search_by_identifier(client: TestClient) -> None:
    body = client.get(DISTRICTS, params={"search": "DIST_MOCK_NASHIK"}).json()
    ids = {item["district_id"] for item in body["data"]}
    assert ids == {"DIST_MOCK_NASHIK"}


def test_list_districts_search_by_historical_name(client: TestClient) -> None:
    body = client.get(DISTRICTS, params={"search": "Ahmednagar", "limit": 100}).json()
    ids = {item["district_id"] for item in body["data"]}
    assert ids == {"DIST_MOCK_AHILYANAGAR"}


def test_list_districts_limit_over_max_is_rejected(client: TestClient) -> None:
    response = client.get(DISTRICTS, params={"limit": 1000})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BAD_REQUEST"


# --- Detail ----------------------------------------------------------------


def test_get_district_detail(client: TestClient) -> None:
    data = client.get(f"{DISTRICTS}/DIST_MOCK_PUNE").json()["data"]
    assert data["district_id"] == "DIST_MOCK_PUNE"
    assert data["district_name"] == "Pune"
    assert data["msrtc_division"] == "Pune"
    assert data["msrtc_region"] == "Nashik"
    assert data["state"] == "Maharashtra"
    assert data["depot_count"] == 3
    assert data["stop_count"] == 7
    assert data["routes_originating_count"] == 4
    assert data["routes_terminating_count"] == 3
    assert data["routes_traversing_count"] == 6
    assert data["complete_routes_count"] == 3
    assert data["partial_or_endpoint_routes_count"] == 3
    assert data["stops_with_coords_count"] == 3
    # Not recorded in the mock dataset: reported as null rather than estimated.
    assert data["services_count"] is None
    assert "Poona" in data["historical_names"]
    assert data["source_ids"] == ["SRC_MOCK_DATASET"]


def test_get_district_detail_keeps_division_distinct_from_district(client: TestClient) -> None:
    """A district's division is a separate fact and may differ from its name."""
    data = client.get(f"{DISTRICTS}/DIST_MOCK_GONDIA").json()["data"]
    assert data["district_name"] == "Gondia"
    assert data["msrtc_division"] == "Bhandara"
    assert data["district_name"] != data["msrtc_division"]


def test_get_district_returns_structured_404(client: TestClient) -> None:
    response = client.get(f"{DISTRICTS}/DIST_DOES_NOT_EXIST")
    assert response.status_code == 404

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert body["error"]["details"] == {"district_id": "DIST_DOES_NOT_EXIST"}


# --- District routes -------------------------------------------------------


def test_list_district_routes(client: TestClient) -> None:
    body = client.get(f"{DISTRICTS}/DIST_MOCK_PUNE/routes", params={"limit": 100}).json()
    assert _pagination(body)["total"] == 6
    ids = {route["route_id"] for route in body["data"]}
    assert ids == {
        "RTE_MOCK_PUNE_NASHIK_01",
        "RTE_MOCK_NASHIK_PUNE_02",
        "RTE_MOCK_PUNE_LOOP_03",
        "RTE_MOCK_MUMBAI_PUNE_04",
        "RTE_MOCK_PUNE_SOLAPUR_06",
        "RTE_MOCK_PUNE_HYDERABAD_09",
    }


def test_district_routes_preserve_cross_district_relationships(client: TestClient) -> None:
    """A route that spans districts appears under every district it touches."""
    cross = "RTE_MOCK_PUNE_NASHIK_01"
    pune = {
        route["route_id"]
        for route in client.get(f"{DISTRICTS}/DIST_MOCK_PUNE/routes", params={"limit": 100}).json()[
            "data"
        ]
    }
    nashik = {
        route["route_id"]
        for route in client.get(
            f"{DISTRICTS}/DIST_MOCK_NASHIK/routes", params={"limit": 100}
        ).json()["data"]
    }
    assert cross in pune
    assert cross in nashik


def test_list_district_routes_pagination(client: TestClient) -> None:
    body = client.get(f"{DISTRICTS}/DIST_MOCK_PUNE/routes", params={"page": 1, "limit": 4}).json()
    assert _pagination(body)["total"] == 6
    assert len(body["data"]) == 4


def test_list_district_routes_unknown_district_404(client: TestClient) -> None:
    response = client.get(f"{DISTRICTS}/DIST_DOES_NOT_EXIST/routes")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESOURCE_NOT_FOUND"


# --- District depots -------------------------------------------------------


def test_list_district_depots(client: TestClient) -> None:
    body = client.get(f"{DISTRICTS}/DIST_MOCK_PUNE/depots", params={"limit": 100}).json()
    ids = {depot["depot_id"] for depot in body["data"]}
    assert ids == {
        "DEPOT_MOCK_PUNE_SWARGATE",
        "DEPOT_MOCK_PUNE_SHIVAJINAGAR",
        "DEPOT_MOCK_PUNE_BHOR",
    }


def test_list_district_depots_does_not_guess_from_names(client: TestClient) -> None:
    """A depot whose district is not recorded never shows up under a district."""
    body = client.get(f"{DISTRICTS}/DIST_MOCK_PUNE/depots", params={"limit": 100}).json()
    ids = {depot["depot_id"] for depot in body["data"]}
    assert "DEPOT_MOCK_DIVISION_ONLY" not in ids


def test_list_district_depots_empty_when_none_recorded(client: TestClient) -> None:
    body = client.get(f"{DISTRICTS}/DIST_MOCK_SATARA/depots").json()
    assert body["data"] == []
    assert _pagination(body)["total"] == 0


def test_list_district_depots_unknown_district_404(client: TestClient) -> None:
    response = client.get(f"{DISTRICTS}/DIST_DOES_NOT_EXIST/depots")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESOURCE_NOT_FOUND"
