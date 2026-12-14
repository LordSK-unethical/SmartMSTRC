"""Journey planner tests against the mock provider (direct + modes)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_direct_journey_plan(client: TestClient) -> None:
    response = client.get("/api/v1/journeys", params={"from": "Pune", "to": "Nashik", "legs": 1})
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["result_count"] >= 1
    assert data["results"][0]["leg_count"] == 1
    assert data["results"][0]["legs"][0]["route_id"]


def test_two_leg_mode_returns_direct_first(client: TestClient) -> None:
    response = client.get("/api/v1/journeys", params={"from": "Pune", "to": "Nashik", "legs": 2})
    assert response.status_code == 200
    results = response.json()["data"]["results"]
    assert results, "expected at least the direct plan"
    assert all(r["leg_count"] in (1, 2) for r in results)
    # Direct plans sort before transfer plans.
    leg_counts = [r["leg_count"] for r in results]
    assert leg_counts == sorted(leg_counts)


def test_journeys_empty_result_explains(client: TestClient) -> None:
    response = client.get(
        "/api/v1/journeys", params={"from": "Pune", "to": "Nowhereville", "legs": 2}
    )
    # Unknown destination stop is a structured 404 (same as /search).
    assert response.status_code == 404


def test_operations_unavailable_in_mock_mode(auth_client: TestClient) -> None:
    """Trips/tickets are PostgreSQL-backed; mock mode answers 503 honestly."""
    from tests.conftest import TEST_PASSENGER_EMAIL, TEST_PASSENGER_PASSWORD, login

    with login(auth_client, TEST_PASSENGER_EMAIL, TEST_PASSENGER_PASSWORD) as auth:
        response = auth_client.get("/api/v1/tickets/mine", headers={"Authorization": auth})
    assert response.status_code == 503
