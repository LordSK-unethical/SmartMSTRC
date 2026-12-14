"""PostgreSQL integration tests (Phase 3/4/5 acceptance evidence).

These run against a **real** PostgreSQL database named by the
``SMARTMSRTC_TEST_DATABASE_URL`` environment variable; without it the whole
module is skipped (the mock-mode suite remains the default). A tiny synthetic
dataset is generated in a temp directory and imported through the real
importer, so imports, migrations-equivalent schema creation, providers,
journeys, trips, tickets and occupancy are all exercised end to end.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from app.core.config import Settings
from app.database.models import Base
from app.database.session import get_session_factory
from app.domain.models import UserRole
from app.main import create_app
from app.providers.postgres import PostgresUserProvider
from app.providers.postgres.importer import import_dataset
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select

TEST_URL = os.environ.get("SMARTMSRTC_TEST_DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not TEST_URL,
    reason="SMARTMSRTC_TEST_DATABASE_URL not set (real-PostgreSQL integration tests)",
)


def _write_dataset(root: Path) -> None:
    (root / "json").mkdir(parents=True)
    (root / "geojson").mkdir()

    def stop(stop_id: str, name: str) -> dict:
        return {
            "stop_id": stop_id,
            "official_name": name,
            "name_en": name,
            "name_mr": None,
            "stop_code": stop_id,
            "aliases": [],
            "merged_from": [],
            "stop_type": "bus_stand",
            "district": "Pune",
            "raw_district_name": None,
            "taluka": None,
            "city_or_town": None,
            "state": "Maharashtra",
            "latitude": None,
            "longitude": None,
            "coordinate_source": None,
            "coordinate_accuracy": None,
            "coordinate_verification_status": "no_sourced_coordinate",
            "osm_id": None,
            "address": None,
            "phone": None,
            "std_code": None,
            "portal_stop_id": None,
            "portal_label": None,
            "source_ids": ["SRC_TEST"],
            "verification_status": "official_verified",
            "is_passenger_stop": True,
            "is_depot": False,
            "is_seed_record": False,
            "manual_review": False,
            "notes": None,
        }

    def route(route_id: str, name: str, origin: str, dest: str, o_stop: str, d_stop: str) -> dict:
        return {
            "route_id": route_id,
            "route_name": name,
            "origin_name": origin,
            "destination_name": dest,
            "origin_stop_id": o_stop,
            "destination_stop_id": d_stop,
            "origin_district": "Pune",
            "destination_district": "Pune",
            "origin_state": "Maharashtra",
            "destination_state": "Maharashtra",
            "direction": "up",
            "districts_traversed": ["Pune"],
            "crosses_state_boundary": False,
            "via_stops_text": [],
            "stop_count": 3,
            "route_distance_km": 42.0,
            "estimated_duration": "01:30",
            "route_type": "interdistrict",
            "operating_status": "active_observed",
            "operator": "MSRTC",
            "completeness_status": "complete_verified",
            "stop_sequence_complete": True,
            "geometry_status": "unavailable",
            "geometry_source": None,
            "source_ids": ["SRC_TEST"],
            "verification_status": "official_verified",
            "notes": None,
        }

    def route_stop(rs_id: str, route_id: str, stop_id: str, seq: int, name: str) -> dict:
        return {
            "route_stop_id": rs_id,
            "route_id": route_id,
            "stop_id": stop_id,
            "stop_name": name,
            "stop_code": stop_id,
            "stop_sequence": seq,
            "direction": "up",
            "district": "Pune",
            "state": "Maharashtra",
            "stage_no": str(seq),
            "distance_from_origin_km": float(seq * 10),
            "duration_from_prev": None,
            "halt_time": None,
            "arrival_time_offset": None,
            "departure_time_offset": None,
            "boarding_allowed": True,
            "alighting_allowed": True,
            "source_id": "SRC_TEST",
            "verification_status": "official_verified",
            "sequence_complete": True,
            "is_origin": seq == 1,
            "is_destination": seq == 3,
            "notes": None,
        }

    data: dict[str, list[dict]] = {
        "sources": [
            {
                "source_id": "SRC_TEST",
                "source_name": "Test source",
                "source_type": "test",
                "organization": "test",
                "source_url": None,
                "document_title": None,
                "publication_date": None,
                "access_date": "2026-12-02",
                "page_number": None,
                "relevant_section": None,
                "license_or_usage_notes": None,
                "reliability_level": "derived",
                "access_status": "ok",
                "notes": None,
            }
        ],
        "districts": [
            {
                "district_id": "DIST_TEST_PUNE",
                "district_name": "Pune",
                "historical_names": [],
                "msrtc_division": "Pune",
                "msrtc_region": "Pune",
                "state": "Maharashtra",
                "depot_count": 1,
                "stop_count": 5,
                "stops_with_coords_count": 0,
                "routes_originating_count": 1,
                "routes_terminating_count": 1,
                "routes_traversing_count": 2,
                "complete_routes_count": 2,
                "partial_or_endpoint_routes_count": 0,
                "services_count": 1,
                "coverage_status": "substantial_verified",
                "last_research_date": "2026-12-02",
                "source_ids": ["SRC_TEST"],
                "notes": None,
            }
        ],
        "stops": [
            stop("STOP_ALPHA", "Alpha"),
            stop("STOP_BETA", "Beta"),
            stop("STOP_GAMMA", "Gamma"),
            stop("STOP_DELTA", "Delta"),
            stop("STOP_EPSILON", "Epsilon"),
        ],
        "depots": [
            {
                "depot_id": "DEP_TEST_1",
                "depot_name_en": "Alpha Depot",
                "depot_name_mr": None,
                "division": "Pune",
                "district": "Pune",
                "state": "Maharashtra",
                "std_code": "020",
                "phone": None,
                "mobile": None,
                "latitude": None,
                "longitude": None,
                "coordinate_source": None,
                "coordinate_accuracy": None,
                "osm_id": None,
                "linked_stop_id": "STOP_ALPHA",
                "historical_stop_ids": [],
                "source_ids": ["SRC_TEST"],
                "verification_status": "official_verified",
                "manual_review": False,
                "notes": None,
            }
        ],
        "routes": [
            route("RTE_TEST_A", "Alpha-Gamma", "Alpha", "Gamma", "STOP_ALPHA", "STOP_GAMMA"),
            route("RTE_TEST_B", "Gamma-Epsilon", "Gamma", "Epsilon", "STOP_GAMMA", "STOP_EPSILON"),
        ],
        "route_stops": [
            route_stop("RS_A1", "RTE_TEST_A", "STOP_ALPHA", 1, "Alpha"),
            route_stop("RS_A2", "RTE_TEST_A", "STOP_BETA", 2, "Beta"),
            route_stop("RS_A3", "RTE_TEST_A", "STOP_GAMMA", 3, "Gamma"),
            route_stop("RS_B1", "RTE_TEST_B", "STOP_GAMMA", 1, "Gamma"),
            route_stop("RS_B2", "RTE_TEST_B", "STOP_DELTA", 2, "Delta"),
            route_stop("RS_B3", "RTE_TEST_B", "STOP_EPSILON", 3, "Epsilon"),
        ],
        "services": [
            {
                "service_id": "SVC_TEST_1",
                "route_id": "RTE_TEST_A",
                "service_no": "T1",
                "service_name": "Test Service",
                "service_category": "ordinary",
                "bus_type": "ordinary",
                "departure_stop_id": "STOP_ALPHA",
                "departure_time": "08:00",
                "arrival_stop_id": "STOP_GAMMA",
                "arrival_time": "09:30",
                "duration": "01:30",
                "operating_days": None,
                "schedule_type": "date_specific_observed",
                "valid_from": None,
                "valid_until": None,
                "fare": 120.0,
                "currency": "INR",
                "service_status": "observed_available",
                "source_id": "SRC_TEST",
                "observation_date": "2026-12-03",
                "verification_status": "official_observed",
                "notes": None,
            }
        ],
        "fares": [
            {
                "fare_id": "FARE_TEST_1",
                "route_id": "RTE_TEST_A",
                "origin_stop_id": "STOP_ALPHA",
                "origin_name": "Alpha",
                "destination_stop_id": "STOP_GAMMA",
                "destination_name": "Gamma",
                "service_category": "ordinary",
                "bus_type": "ordinary",
                "adult_fare": 120.0,
                "child_fare": None,
                "concession_category": "standard_adult",
                "reservation_charges": None,
                "other_surcharges": None,
                "currency": "INR",
                "source_id": "SRC_TEST",
                "observation_date": "2026-12-03",
                "validity_period": "date_specific_observation",
                "verification_status": "official_observed",
                "notes": None,
            }
        ],
    }
    for name, rows in data.items():
        (root / "json" / f"{name}.json").write_text(json.dumps(rows), encoding="utf-8")


@pytest.fixture(scope="module")
def pg_url() -> str:
    assert TEST_URL is not None
    return TEST_URL


@pytest.fixture(scope="module")
def pg_factory(pg_url: str):
    engine = create_engine(pg_url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    engine.dispose()
    return get_session_factory(pg_url)


@pytest.fixture(scope="module")
def dataset_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("msrtc-test-dataset")
    _write_dataset(root)
    return root


@pytest.fixture(scope="module")
def imported(pg_factory, dataset_dir: Path) -> dict:
    return import_dataset(pg_factory, dataset_dir)


@pytest.fixture(scope="module")
def pg_client(pg_url: str, imported: dict) -> Iterator[TestClient]:
    app = create_app(Settings(data_provider="postgres", database_url=pg_url))
    with TestClient(app) as client:
        yield client


def _register_login(client: TestClient, email: str, password: str = "Passw0rd-Test!1") -> str:
    registered = client.post(
        "/api/v1/auth/register", json={"email": email, "password": password, "full_name": "T"}
    )
    assert registered.status_code == 201, registered.text
    logged = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert logged.status_code == 200, logged.text
    return logged.json()["data"]["access_token"]


def test_dataset_backed_routes(pg_client: TestClient, imported: dict) -> None:
    assert imported["imported"]["routes"] == 2
    assert imported["rejected_count"] == 0
    response = pg_client.get("/api/v1/routes")
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["data_source"] == "database"
    assert body["meta"]["pagination"]["total"] == 2
    assert {r["route_id"] for r in body["data"]} == {"RTE_TEST_A", "RTE_TEST_B"}


def test_import_is_idempotent(pg_factory, dataset_dir: Path, imported: dict) -> None:
    again = import_dataset(pg_factory, dataset_dir)
    assert again["imported"] == imported["imported"]
    assert again["rejected_count"] == 0


def test_two_leg_journey_planning(pg_client: TestClient) -> None:
    direct_only = pg_client.get(
        "/api/v1/journeys", params={"from": "Alpha", "to": "Epsilon", "legs": 1}
    )
    assert direct_only.status_code == 200
    assert direct_only.json()["data"]["result_count"] == 0
    assert direct_only.json()["data"]["note"]

    planned = pg_client.get(
        "/api/v1/journeys", params={"from": "Alpha", "to": "Epsilon", "legs": 2}
    )
    assert planned.status_code == 200
    results = planned.json()["data"]["results"]
    assert len(results) == 1
    plan = results[0]
    assert plan["leg_count"] == 2
    assert plan["transfer_stop_id"] == "STOP_GAMMA"
    assert [leg["route_id"] for leg in plan["legs"]] == ["RTE_TEST_A", "RTE_TEST_B"]


def test_reverse_journey_not_invented(pg_client: TestClient) -> None:
    response = pg_client.get(
        "/api/v1/journeys", params={"from": "Epsilon", "to": "Alpha", "legs": 2}
    )
    assert response.status_code == 200
    assert response.json()["data"]["result_count"] == 0


def test_users_persist_in_database(pg_client: TestClient, pg_factory, pg_url: str) -> None:
    token = _register_login(pg_client, "persist.pg@example.com")
    assert token
    # Independent fresh engine (bypasses provider caches): the row must be in PG.
    engine = create_engine(pg_url)
    with engine.connect() as connection:
        from app.database.models import UserRow

        count = connection.scalar(
            select(func.count())
            .select_from(UserRow)
            .where(UserRow.email == "persist.pg@example.com")
        )
    engine.dispose()
    assert count == 1


def test_trip_ticket_occupancy_workflow(pg_client: TestClient, pg_factory) -> None:
    # Passenger registers; provider-level promotion mirrors admin provisioning.
    passenger_token = _register_login(pg_client, "trip.passenger@example.com")
    me = pg_client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {passenger_token}"}
    ).json()["data"]
    # Promote the already-registered passenger account to conductor (the same
    # mechanism an administrator uses), then log in again so the JWT role is
    # the conductor role.
    provider = PostgresUserProvider(pg_factory)
    provider.update_role(me["user_id"], UserRole.CONDUCTOR)
    login = pg_client.post(
        "/api/v1/auth/login",
        json={"email": "trip.passenger@example.com", "password": "Passw0rd-Test!1"},
    )
    conductor_auth = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}
    passenger_auth = {
        "Authorization": f"Bearer {_register_login(pg_client, 'trip.passenger2@example.com')}"
    }

    created = pg_client.post(
        "/api/v1/trips",
        headers=conductor_auth,
        json={"route_id": "RTE_TEST_A", "vehicle_registration": "MH12 TEST 1"},
    )
    assert created.status_code == 201, created.text
    trip = created.json()["data"]
    assert trip["status"] == "scheduled"

    invalid = pg_client.patch(
        f"/api/v1/trips/{trip['trip_id']}/status",
        headers=conductor_auth,
        json={"status": "departed"},
    )
    assert invalid.status_code == 400

    for status in ("boarding", "departed"):
        moved = pg_client.patch(
            f"/api/v1/trips/{trip['trip_id']}/status",
            headers=conductor_auth,
            json={"status": status},
        )
        assert moved.status_code == 200, moved.text
        assert moved.json()["data"]["status"] == status

    ticket = pg_client.post(
        "/api/v1/tickets",
        headers=passenger_auth,
        json={"fare_id": "FARE_TEST_1", "adult_count": 2, "trip_id": trip["trip_id"]},
    )
    assert ticket.status_code == 201, ticket.text
    ticket_data = ticket.json()["data"]
    assert ticket_data["total_fare"] == 240.0
    assert ticket_data["payment_status"] == "not_integrated"

    other = pg_client.get(f"/api/v1/tickets/{ticket_data['ticket_id']}", headers=conductor_auth)
    assert other.status_code == 200  # staff may read operational tickets

    observation = pg_client.post(
        f"/api/v1/trips/{trip['trip_id']}/occupancy",
        headers=conductor_auth,
        json={"occupancy_count": 17, "kind": "observed"},
    )
    assert observation.status_code == 201, observation.text
    latest = pg_client.get(
        f"/api/v1/trips/{trip['trip_id']}/occupancy/latest", headers=conductor_auth
    )
    assert latest.json()["data"]["occupancy_count"] == 17
    assert latest.json()["data"]["kind"] == "observed"

    cancelled = pg_client.patch(
        f"/api/v1/tickets/{ticket_data['ticket_id']}/cancel", headers=passenger_auth
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["data"]["status"] == "cancelled"
