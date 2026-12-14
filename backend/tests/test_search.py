"""Tests for the Phase 6 journey search endpoints.

The core rule under test is directional: the boarding stop must occur **before**
the destination stop in a route's ordered sequence. Reverse journeys are only
returned when the dataset actually contains the reverse route.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

SEARCH = "/api/v1/search"


def _search(client: TestClient, **params: object) -> dict:
    response = client.get(SEARCH, params=params)
    assert response.status_code == 200, response.text
    return response.json()


def test_direct_journey_is_found(client: TestClient) -> None:
    body = _search(client, **{"from": "Pune", "to": "Nashik"})

    assert body["success"] is True
    assert body["data"]["from"] == "Pune"
    assert body["data"]["to"] == "Nashik"
    assert body["data"]["result_count"] == 1

    result = body["data"]["results"][0]
    assert result["route_id"] == "RTE_MOCK_PUNE_NASHIK_01"
    assert result["boarding_stop"]["stop_id"] == "STOP_MOCK_PUNE_BS"
    assert result["boarding_sequence"] == 1
    # Boarding must precede alighting on the route sequence.
    assert result["boarding_sequence"] < result["destination_sequence"]


def test_intermediate_stops_are_returned_in_order(client: TestClient) -> None:
    body = _search(client, **{"from": "Pune", "to": "Nashik"})
    result = body["data"]["results"][0]

    intermediate = [stop["stop_id"] for stop in result["intermediate_stops"]]
    assert intermediate == [
        "STOP_MOCK_CHAKAN_BS",
        "STOP_MOCK_SANGAMNER_BS",
        "STOP_MOCK_SINNAR_BS",
    ]
    assert result["total_stops"] == 6


def test_reverse_journey_requires_the_reverse_route(client: TestClient) -> None:
    forward = _search(client, **{"from": "Pune", "to": "Nashik"})
    reverse = _search(client, **{"from": "Nashik", "to": "Pune"})

    forward_route = forward["data"]["results"][0]["route_id"]
    reverse_route = reverse["data"]["results"][0]["route_id"]

    # The reverse is served by the explicit reverse route, not the forward one.
    assert reverse_route == "RTE_MOCK_NASHIK_PUNE_02"
    assert reverse_route != forward_route

    reverse_result = reverse["data"]["results"][0]
    assert reverse_result["boarding_stop"]["stop_id"] == "STOP_MOCK_NASHIK_BS"
    assert reverse_result["boarding_sequence"] < reverse_result["destination_sequence"]


def test_unknown_direction_matches_nothing(client: TestClient) -> None:
    """Pune -> Nagpur exists nowhere: no false match is invented."""
    body = _search(client, **{"from": "Pune", "to": "Nagpur"})
    assert body["data"]["result_count"] == 0
    assert body["data"]["results"] == []


def test_source_equals_destination_is_rejected(client: TestClient) -> None:
    response = client.get(SEARCH, params={"from": "Pune", "to": "Pune"})
    assert response.status_code == 400

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "BAD_REQUEST"


def test_unknown_source_returns_404(client: TestClient) -> None:
    response = client.get(SEARCH, params={"from": "Atlantis", "to": "Pune"})
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert body["error"]["details"]["role"] == "origin"


def test_unknown_destination_returns_404(client: TestClient) -> None:
    response = client.get(SEARCH, params={"from": "Pune", "to": "Atlantis"})
    assert response.status_code == 404
    assert response.json()["error"]["details"]["role"] == "destination"


def test_missing_parameters_are_rejected(client: TestClient) -> None:
    assert client.get(SEARCH, params={"from": "Pune"}).status_code == 422
    assert client.get(SEARCH, params={"to": "Pune"}).status_code == 422
    assert client.get(SEARCH, params={"from": "", "to": "Pune"}).status_code == 422


def test_multiple_matching_routes_are_returned(client: TestClient) -> None:
    body = _search(client, **{"from": "Pune", "to": "Solapur"})
    assert body["data"]["result_count"] == 2

    route_ids = [result["route_id"] for result in body["data"]["results"]]
    assert route_ids == sorted(route_ids)
    assert set(route_ids) == {"RTE_MOCK_PUNE_HYDERABAD_09", "RTE_MOCK_PUNE_SOLAPUR_06"}


def test_result_limit_caps_matches(client: TestClient) -> None:
    body = _search(client, **{"from": "Pune", "to": "Solapur", "limit": 1})
    assert body["data"]["limit"] == 1
    assert body["data"]["result_count"] == 1


def test_repeated_stops_are_handled_on_loop_routes(client: TestClient) -> None:
    body = _search(client, **{"from": "Hadapsar", "to": "Pune"})
    assert body["data"]["result_count"] == 1

    result = body["data"]["results"][0]
    assert result["route_id"] == "RTE_MOCK_PUNE_LOOP_03"
    assert result["boarding_stop"]["stop_id"] == "STOP_MOCK_HADAPSAR_STOP"
    assert result["boarding_sequence"] == 2
    assert result["destination_sequence"] == 5
    intermediate = [stop["stop_id"] for stop in result["intermediate_stops"]]
    assert intermediate == ["STOP_MOCK_MAGARPATTA_STOP", "STOP_MOCK_HADAPSAR_STOP"]


def test_missing_stop_information_does_not_break_a_match(client: TestClient) -> None:
    """A route whose stops lack coordinates is still a valid journey."""
    body = _search(client, **{"from": "Chakan", "to": "Nashik Road"})
    assert body["data"]["result_count"] == 1

    result = body["data"]["results"][0]
    assert result["boarding_stop"]["stop_id"] == "STOP_MOCK_CHAKAN_BS"
    assert result["destination_stop"]["stop_id"] == "STOP_MOCK_NASHIK_ROAD_BS"
    # Neither stop has a coordinate, yet the journey is still returned.
    assert result["boarding_stop"]["latitude"] is None
    assert result["destination_stop"]["latitude"] is None
    assert result["boarding_stop"]["coordinate_status"] == "unavailable"


def test_observed_service_count_reflects_recorded_services(client: TestClient) -> None:
    with_services = _search(client, **{"from": "Pune", "to": "Nashik"})
    without_services = _search(client, **{"from": "Kolhapur", "to": "Satara"})

    assert with_services["data"]["results"][0]["observed_service_count"] == 2
    # No service was observed for the Kolhapur-Satara route; that is reported
    # honestly as zero rather than assumed to be a scheduled journey.
    assert without_services["data"]["results"][0]["observed_service_count"] == 0


def test_ordering_is_deterministic(client: TestClient) -> None:
    first = _search(client, **{"from": "Pune", "to": "Solapur"})
    second = _search(client, **{"from": "Pune", "to": "Solapur"})

    first_ids = [result["route_id"] for result in first["data"]["results"]]
    second_ids = [result["route_id"] for result in second["data"]["results"]]
    assert first_ids == second_ids
