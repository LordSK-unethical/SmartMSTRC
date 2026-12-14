"""Tests for the Phase 4 route endpoints.

The suite runs against the in-process mock dataset (``meta.data_source ==
"mock"``). It also verifies that the provider is swappable through FastAPI
dependency overrides, which is what makes the later PostgreSQL provider a
drop-in replacement.
"""

from __future__ import annotations

from collections.abc import Collection

from app.api.deps import get_route_provider
from app.domain.models import (
    CompletenessStatus,
    Page,
    PrototypeStatus,
    Route,
    RouteGeometry,
    RouteStop,
    RouteType,
    VerificationStatus,
)
from app.interfaces.route_provider import RouteProvider
from app.main import create_app
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROUTES = "/api/v1/routes"


def _pagination(body: dict) -> dict:
    return body["meta"]["pagination"]


# --- Listing ---------------------------------------------------------------


def test_list_routes_returns_envelope_and_pagination(client: TestClient) -> None:
    response = client.get(ROUTES)
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert isinstance(body["data"], list)
    assert _pagination(body)["total"] == 10
    assert _pagination(body)["page_size"] == 20
    assert body["meta"]["data_source"] == "mock"


def test_list_routes_is_stably_sorted_by_id(client: TestClient) -> None:
    ids = [route["route_id"] for route in client.get(ROUTES, params={"limit": 100}).json()["data"]]
    assert ids == sorted(ids)


def test_list_routes_pagination_slices_results(client: TestClient) -> None:
    first = client.get(ROUTES, params={"page": 1, "limit": 3}).json()
    second = client.get(ROUTES, params={"page": 2, "limit": 3}).json()

    assert len(first["data"]) == 3
    assert _pagination(first)["total"] == 10
    assert _pagination(first)["total_pages"] == 4
    assert _pagination(second)["page"] == 2

    first_ids = {route["route_id"] for route in first["data"]}
    second_ids = {route["route_id"] for route in second["data"]}
    assert first_ids.isdisjoint(second_ids)


def test_list_routes_rejects_limit_above_maximum(client: TestClient) -> None:
    response = client.get(ROUTES, params={"limit": 101})
    assert response.status_code == 400

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "BAD_REQUEST"


def test_list_routes_rejects_invalid_page(client: TestClient) -> None:
    response = client.get(ROUTES, params={"page": 0})
    assert response.status_code == 422
    assert response.json()["success"] is False


def test_list_routes_filter_by_district(client: TestClient) -> None:
    body = client.get(ROUTES, params={"district": "Nashik"}).json()
    ids = {route["route_id"] for route in body["data"]}
    assert ids == {
        "RTE_MOCK_PUNE_NASHIK_01",
        "RTE_MOCK_NASHIK_PUNE_02",
        "RTE_MOCK_TARAKPUR_SANGAMNER_10",
    }


def test_list_routes_filter_by_source(client: TestClient) -> None:
    body = client.get(ROUTES, params={"source": "Pune", "limit": 100}).json()
    ids = {route["route_id"] for route in body["data"]}
    assert ids == {
        "RTE_MOCK_PUNE_NASHIK_01",
        "RTE_MOCK_PUNE_LOOP_03",
        "RTE_MOCK_PUNE_SOLAPUR_06",
        "RTE_MOCK_PUNE_HYDERABAD_09",
    }


def test_list_routes_filter_by_destination(client: TestClient) -> None:
    body = client.get(ROUTES, params={"destination": "Mumbai"}).json()
    ids = {route["route_id"] for route in body["data"]}
    assert ids == {"RTE_MOCK_THANE_MUMBAI_08"}


def test_list_routes_filter_by_route_type(client: TestClient) -> None:
    body = client.get(ROUTES, params={"route_type": "interstate"}).json()
    ids = {route["route_id"] for route in body["data"]}
    assert ids == {"RTE_MOCK_PUNE_HYDERABAD_09"}


def test_list_routes_filter_by_verification_status(client: TestClient) -> None:
    body = client.get(ROUTES, params={"verification_status": "unverified"}).json()
    ids = {route["route_id"] for route in body["data"]}
    assert ids == {"RTE_MOCK_KOLHAPUR_SATARA_05", "RTE_MOCK_PUNE_HYDERABAD_09"}


def test_list_routes_filter_by_completeness_status(client: TestClient) -> None:
    body = client.get(ROUTES, params={"completeness_status": "endpoint_only"}).json()
    ids = {route["route_id"] for route in body["data"]}
    assert ids == {"RTE_MOCK_KOLHAPUR_SATARA_05"}


def test_list_routes_filter_by_prototype_status(client: TestClient) -> None:
    body = client.get(ROUTES, params={"prototype_status": "needs_review"}).json()
    ids = {route["route_id"] for route in body["data"]}
    assert ids == {"RTE_MOCK_KOLHAPUR_SATARA_05"}


def test_list_routes_filter_rejects_unknown_enum_value(client: TestClient) -> None:
    response = client.get(ROUTES, params={"route_type": "not_a_real_type"})
    assert response.status_code == 422


def test_list_routes_search_matches_name_and_id(client: TestClient) -> None:
    body = client.get(ROUTES, params={"search": "nashik"}).json()
    ids = {route["route_id"] for route in body["data"]}
    assert ids == {"RTE_MOCK_PUNE_NASHIK_01", "RTE_MOCK_NASHIK_PUNE_02"}


# --- Detail ----------------------------------------------------------------


def test_get_route_detail(client: TestClient) -> None:
    response = client.get(f"{ROUTES}/RTE_MOCK_PUNE_NASHIK_01")
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert data["route_id"] == "RTE_MOCK_PUNE_NASHIK_01"
    assert data["route_name"] == "Pune to Nashik via Chakan"
    assert data["origin_stop_id"] == "STOP_MOCK_PUNE_BS"
    assert data["destination_stop_id"] == "STOP_MOCK_NASHIK_BS"
    assert data["districts_traversed"] == ["Pune", "Ahilyanagar", "Nashik"]
    assert data["source_ids"] == ["SRC_MOCK_DATASET"]
    assert data["verification_status"] == "official_observed"


def test_get_route_returns_structured_404(client: TestClient) -> None:
    response = client.get(f"{ROUTES}/RTE_DOES_NOT_EXIST")
    assert response.status_code == 404

    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert body["error"]["details"] == {"route_id": "RTE_DOES_NOT_EXIST"}


# --- Ordered stop sequence -------------------------------------------------


def test_route_stops_are_ordered(client: TestClient) -> None:
    response = client.get(f"{ROUTES}/RTE_MOCK_PUNE_NASHIK_01/stops")
    assert response.status_code == 200

    data = response.json()["data"]
    assert data["route_id"] == "RTE_MOCK_PUNE_NASHIK_01"
    assert data["stop_count"] == 6
    assert [stop["stop_sequence"] for stop in data["stops"]] == [1, 2, 3, 4, 5, 6]
    assert data["stops"][0]["is_origin"] is True
    assert data["stops"][-1]["is_destination"] is True
    # Not sorted alphabetically: Chakan (seq 2) precedes Nashik Road (seq 5).
    assert data["stops"][1]["stop_id"] == "STOP_MOCK_CHAKAN_BS"


def test_route_stops_preserve_repeated_stops(client: TestClient) -> None:
    response = client.get(f"{ROUTES}/RTE_MOCK_PUNE_LOOP_03/stops")
    assert response.status_code == 200

    data = response.json()["data"]
    sequences = [stop["stop_sequence"] for stop in data["stops"]]
    stop_ids = [stop["stop_id"] for stop in data["stops"]]

    assert sequences == [1, 2, 3, 4, 5]
    assert stop_ids == [
        "STOP_MOCK_PUNE_BS",
        "STOP_MOCK_HADAPSAR_STOP",
        "STOP_MOCK_MAGARPATTA_STOP",
        "STOP_MOCK_HADAPSAR_STOP",
        "STOP_MOCK_PUNE_BS",
    ]
    # The repeated stop is genuinely present twice, not de-duplicated.
    assert stop_ids.count("STOP_MOCK_HADAPSAR_STOP") == 2
    assert stop_ids.count("STOP_MOCK_PUNE_BS") == 2


def test_route_stops_exclude_quarantined_coordinates(client: TestClient) -> None:
    data = client.get(f"{ROUTES}/RTE_MOCK_MUMBAI_PUNE_04/stops").json()["data"]
    talegaon = next(stop for stop in data["stops"] if stop["stop_id"] == "STOP_MOCK_TALEGAON_BS")

    assert talegaon["coordinate_status"] == "quarantined"
    assert talegaon["latitude"] is None
    assert talegaon["longitude"] is None


def test_route_stops_include_verified_coordinates(client: TestClient) -> None:
    data = client.get(f"{ROUTES}/RTE_MOCK_PUNE_NASHIK_01/stops").json()["data"]
    pune = data["stops"][0]

    assert pune["coordinate_status"] == "verified"
    assert pune["latitude"] == 18.5196
    assert pune["longitude"] == 73.8553


def test_route_stops_returns_404_for_unknown_route(client: TestClient) -> None:
    response = client.get(f"{ROUTES}/RTE_NOPE/stops")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESOURCE_NOT_FOUND"


# --- Geometry --------------------------------------------------------------


def test_route_geometry_reports_derived_provenance(client: TestClient) -> None:
    response = client.get(f"{ROUTES}/RTE_MOCK_PUNE_NASHIK_01/geometry")
    assert response.status_code == 200

    data = response.json()["data"]
    assert data["available"] is True
    assert data["geometry_class"] == "route_geometry_derived_road_network_osrm"
    assert data["official_geometry"] is False
    assert len(data["coordinates"]) == 5
    assert data["coordinates"][0] == {"latitude": 18.5196, "longitude": 73.8553}


def test_route_geometry_reports_approximation(client: TestClient) -> None:
    data = client.get(f"{ROUTES}/RTE_MOCK_PUNE_LOOP_03/geometry").json()["data"]
    assert data["available"] is True
    assert data["geometry_class"] == "route_geometry_straight_line_approximation"
    assert data["official_geometry"] is False


def test_route_geometry_unavailable_is_not_fabricated(client: TestClient) -> None:
    data = client.get(f"{ROUTES}/RTE_MOCK_KOLHAPUR_SATARA_05/geometry").json()["data"]
    assert data["available"] is False
    assert data["geometry_class"] == "unavailable"
    assert data["official_geometry"] is False
    assert data["coordinates"] == []


def test_route_geometry_returns_404_for_unknown_route(client: TestClient) -> None:
    response = client.get(f"{ROUTES}/RTE_NOPE/geometry")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESOURCE_NOT_FOUND"


# --- Dependency injection --------------------------------------------------


class _StubRouteProvider(RouteProvider):
    """A minimal provider used to prove the endpoints honour injections."""

    def __init__(self) -> None:
        self.route = Route(
            route_id="RTE_STUB_01",
            route_name="Stub Route",
            origin_name="Stub A",
            destination_name="Stub B",
            origin_stop_id="STOP_STUB_A",
            destination_stop_id="STOP_STUB_B",
            origin_district="Stub",
            destination_district="Stub",
            direction="STUB A -> STUB B",
            route_type=RouteType.INTRADISTRICT,
            route_distance_km=1.0,
            estimated_duration="00:01",
            stop_count=2,
            operating_status="active_observed",
            operator="MSRTC",
            completeness_status=CompletenessStatus.COMPLETE_VERIFIED,
            verification_status=VerificationStatus.OFFICIAL_VERIFIED,
            prototype_status=PrototypeStatus.VERIFIED,
            prototype_group=None,
            geometry_status="unavailable",
            crosses_state_boundary=False,
        )

    def list_routes(self, **_: object) -> Page[Route]:
        return Page(items=(self.route,), total=1)

    def get_route(self, route_id: str) -> Route | None:
        return self.route if route_id == self.route.route_id else None

    def get_route_stops(self, route_id: str) -> tuple[RouteStop, ...] | None:
        return ()

    def get_route_geometry(self, route_id: str) -> RouteGeometry | None:
        return None

    def find_route_stop_sequences(
        self, *, stop_ids: Collection[str]
    ) -> tuple[tuple[Route, tuple[RouteStop, ...]], ...]:
        return ()


def test_route_provider_is_replaceable_via_dependency_override() -> None:
    application: FastAPI = create_app()
    application.dependency_overrides[get_route_provider] = _StubRouteProvider
    try:
        with TestClient(application) as test_client:
            body = test_client.get(ROUTES).json()
    finally:
        application.dependency_overrides.clear()

    assert body["data"][0]["route_id"] == "RTE_STUB_01"
    assert body["data"][0]["route_name"] == "Stub Route"
    # The injected provider returns exactly one route, proving the override won.
    assert body["meta"]["pagination"]["total"] == 1
