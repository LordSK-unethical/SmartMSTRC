"""Tests for the Phase 8 division endpoints.

A division is a distinct entity from a district: its identifiers live in a
separate namespace and a district's division may differ from the district's own
name.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

DIVISIONS = "/api/v1/divisions"


def _pagination(body: dict) -> dict:
    return body["meta"]["pagination"]


def test_list_divisions_returns_envelope(client: TestClient) -> None:
    response = client.get(DIVISIONS)
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert _pagination(body)["total"] == 10
    assert body["meta"]["data_source"] == "mock"


def test_list_divisions_is_deterministically_ordered(client: TestClient) -> None:
    ids = [
        item["division_id"] for item in client.get(DIVISIONS, params={"limit": 100}).json()["data"]
    ]
    assert ids == sorted(ids)


def test_list_divisions_pagination(client: TestClient) -> None:
    body = client.get(DIVISIONS, params={"page": 2, "limit": 4}).json()
    assert _pagination(body)["total"] == 10
    assert _pagination(body)["total_pages"] == 3
    assert len(body["data"]) == 4


def test_list_divisions_search(client: TestClient) -> None:
    body = client.get(DIVISIONS, params={"search": "kolhapur"}).json()
    ids = {item["division_id"] for item in body["data"]}
    assert ids == {"DIV_MOCK_KOLHAPUR"}


def test_get_division_detail(client: TestClient) -> None:
    data = client.get(f"{DIVISIONS}/DIV_MOCK_MUMBAI").json()["data"]
    assert data["division_id"] == "DIV_MOCK_MUMBAI"
    assert data["name"] == "Mumbai"
    assert data["region"] == "Mumbai"
    assert data["state"] == "Maharashtra"
    assert data["district_count"] == 4
    assert data["depot_count"] == 1
    assert data["source_ids"] == ["SRC_MOCK_DATASET"]


def test_division_and_district_are_distinct_entities(client: TestClient) -> None:
    """A division identifier is not a district identifier and vice versa."""
    # A district id is not a division.
    assert client.get(f"{DIVISIONS}/DIST_MOCK_PUNE").status_code == 404
    # A division id is not a district.
    assert client.get("/api/v1/districts/DIV_MOCK_PUNE").status_code == 404


def test_get_division_returns_structured_404(client: TestClient) -> None:
    response = client.get(f"{DIVISIONS}/DIV_DOES_NOT_EXIST")
    assert response.status_code == 404

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert body["error"]["details"] == {"division_id": "DIV_DOES_NOT_EXIST"}


def test_list_division_depots(client: TestClient) -> None:
    body = client.get(f"{DIVISIONS}/DIV_MOCK_PUNE/depots", params={"limit": 100}).json()
    ids = {depot["depot_id"] for depot in body["data"]}
    assert ids == {
        "DEPOT_MOCK_PUNE_SWARGATE",
        "DEPOT_MOCK_PUNE_SHIVAJINAGAR",
        "DEPOT_MOCK_PUNE_BHOR",
        "DEPOT_MOCK_DIVISION_ONLY",
    }


def test_list_division_depots_empty_when_none_recorded(client: TestClient) -> None:
    body = client.get(f"{DIVISIONS}/DIV_MOCK_SATARA/depots").json()
    assert body["data"] == []
    assert _pagination(body)["total"] == 0


def test_list_division_depots_unknown_division_404(client: TestClient) -> None:
    response = client.get(f"{DIVISIONS}/DIV_DOES_NOT_EXIST/depots")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESOURCE_NOT_FOUND"
