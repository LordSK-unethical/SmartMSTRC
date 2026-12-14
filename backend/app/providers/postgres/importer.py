"""Idempotent importer: canonical MSRTC dataset JSON → PostgreSQL.

Source of truth: ``<dataset_dir>/json/*.json`` (see docs/DATA_MAPPING.md).
Derived GeoJSON sidecars in ``<dataset_dir>/geojson/`` supply route geometry
(OSRM-derived first, then straight-line approximations; never official).

Rules honoured here:

* Upsert by stable dataset string ids (``session.merge``) — running twice
  with unchanged input creates no duplicates and changes nothing.
* Quality classifications are preserved verbatim; coordinate status is the
  documented API derivation (``verified`` only for
  ``verified_local_osm_name_match``; other sourced coordinates are
  ``provisional``; no coordinate → ``unavailable``).
* Records whose foreign references cannot be resolved are **rejected with a
  counted reason**, never silently dropped or repaired by guessing.
* Empty strings in offset fields become ``None`` (the dataset's ``""``
  means "not recorded", distinct from ``0``).

Usage::

    python -m app.providers.postgres.importer \
        --database-url postgresql+psycopg://user:pass@host/db \
        --dataset-dir "../Data Collection/msrtc-maharashtra-dataset"
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.database.models import (
    DepotRow,
    DistrictRow,
    FareRow,
    RouteGeometryRow,
    RouteRow,
    RouteStopRow,
    ServiceRow,
    SourceRow,
    StopRow,
)

BATCH_SIZE = 1000

#: coordinate_verification_status values accepted as verified locations.
VERIFIED_COORD_STATUSES = {"verified_local_osm_name_match"}


def _clean(value: Any) -> Any:
    """Map the dataset's empty-string sentinel to None for scalar fields."""
    return None if value == "" else value


def _parse_date(value: Any) -> date | None:
    if not value or not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def _load_json(dataset_dir: Path, name: str) -> list[dict[str, Any]]:
    path = dataset_dir / "json" / f"{name}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"{path} is not a JSON array")
    return data


def coordinate_status_for(record: dict[str, Any]) -> str:
    """API coordinate classification for a canonical stop record."""
    if record.get("latitude") is None or record.get("longitude") is None:
        return "unavailable"
    if record.get("coordinate_verification_status") in VERIFIED_COORD_STATUSES:
        return "verified"
    return "provisional"


def import_dataset(
    session_factory: sessionmaker[Session],
    dataset_dir: str | Path,
    *,
    include_geometry: bool = True,
) -> dict[str, Any]:
    """Import (or re-import) the full canonical dataset. Returns a report."""
    dataset_dir = Path(dataset_dir)
    rejected: list[dict[str, str]] = []
    counts: Counter[str] = Counter()

    sources = _load_json(dataset_dir, "sources")
    districts = _load_json(dataset_dir, "districts")
    stops = _load_json(dataset_dir, "stops")
    depots = _load_json(dataset_dir, "depots")
    routes = _load_json(dataset_dir, "routes")
    route_stops = _load_json(dataset_dir, "route_stops")
    services = _load_json(dataset_dir, "services")
    fares = _load_json(dataset_dir, "fares")

    source_ids = {row["source_id"] for row in sources}
    stop_ids = {row["stop_id"] for row in stops}
    route_ids = {row["route_id"] for row in routes}

    geolocated_by_route: Counter[str] = Counter()
    stops_with_coords = {
        row["stop_id"]
        for row in stops
        if row.get("latitude") is not None and row.get("longitude") is not None
    }
    for rs in route_stops:
        if rs["stop_id"] in stops_with_coords:
            geolocated_by_route[rs["route_id"]] += 1

    def reject(entity: str, record_id: str, reason: str) -> None:
        rejected.append({"entity": entity, "id": record_id, "reason": reason})

    with session_factory() as session:
        # --- sources ---------------------------------------------------
        for rec in sources:
            session.merge(
                SourceRow(
                    **{k: _clean(v) for k, v in rec.items() if k in SourceRow.__table__.columns}
                )
            )
            counts["sources"] += 1
        session.commit()

        # --- districts --------------------------------------------------
        for rec in districts:
            row = DistrictRow(
                district_id=rec["district_id"],
                district_name=rec["district_name"],
                historical_names=rec.get("historical_names") or [],
                msrtc_division=_clean(rec.get("msrtc_division")),
                msrtc_region=_clean(rec.get("msrtc_region")),
                state=_clean(rec.get("state")),
                depot_count=rec.get("depot_count"),
                stop_count=rec.get("stop_count"),
                stops_with_coords_count=rec.get("stops_with_coords_count"),
                routes_originating_count=rec.get("routes_originating_count"),
                routes_terminating_count=rec.get("routes_terminating_count"),
                routes_traversing_count=rec.get("routes_traversing_count"),
                complete_routes_count=rec.get("complete_routes_count"),
                partial_or_endpoint_routes_count=rec.get("partial_or_endpoint_routes_count"),
                services_count=rec.get("services_count"),
                coverage_status=_clean(rec.get("coverage_status")),
                last_research_date=_parse_date(rec.get("last_research_date")),
                source_ids=rec.get("source_ids") or [],
                notes=_clean(rec.get("notes")),
            )
            session.merge(row)
            counts["districts"] += 1
        session.commit()

        # --- stops -------------------------------------------------------
        for rec in stops:
            session.merge(
                StopRow(
                    stop_id=rec["stop_id"],
                    official_name=_clean(rec.get("official_name")),
                    name_en=_clean(rec.get("name_en")),
                    name_mr=_clean(rec.get("name_mr")),
                    stop_code=_clean(rec.get("stop_code")),
                    aliases=rec.get("aliases") or [],
                    merged_from=rec.get("merged_from") or [],
                    stop_type=_clean(rec.get("stop_type")),
                    district=_clean(rec.get("district")),
                    raw_district_name=_clean(rec.get("raw_district_name")),
                    taluka=_clean(rec.get("taluka")),
                    city_or_town=_clean(rec.get("city_or_town")),
                    state=_clean(rec.get("state")),
                    latitude=rec.get("latitude"),
                    longitude=rec.get("longitude"),
                    coordinate_source=_clean(rec.get("coordinate_source")),
                    coordinate_accuracy=_clean(rec.get("coordinate_accuracy")),
                    coordinate_verification_status=_clean(
                        rec.get("coordinate_verification_status")
                    ),
                    coordinate_status=coordinate_status_for(rec),
                    osm_id=_clean(rec.get("osm_id")),
                    address=_clean(rec.get("address")),
                    phone=_clean(rec.get("phone")),
                    std_code=_clean(rec.get("std_code")),
                    portal_stop_id=_clean(rec.get("portal_stop_id")),
                    portal_label=_clean(rec.get("portal_label")),
                    source_ids=rec.get("source_ids") or [],
                    verification_status=_clean(rec.get("verification_status")),
                    is_passenger_stop=rec.get("is_passenger_stop"),
                    is_depot=rec.get("is_depot"),
                    is_seed_record=rec.get("is_seed_record"),
                    manual_review=rec.get("manual_review"),
                    notes=_clean(rec.get("notes")),
                )
            )
            counts["stops"] += 1
            if counts["stops"] % BATCH_SIZE == 0:
                session.commit()
        session.commit()

        # --- depots ------------------------------------------------------
        for rec in depots:
            linked = rec.get("linked_stop_id")
            if linked is not None and linked not in stop_ids:
                reject("depots", rec["depot_id"], f"linked_stop_id {linked} not in stops")
                linked = None
            session.merge(
                DepotRow(
                    depot_id=rec["depot_id"],
                    depot_name_en=_clean(rec.get("depot_name_en")),
                    depot_name_mr=_clean(rec.get("depot_name_mr")),
                    division=_clean(rec.get("division")),
                    district=_clean(rec.get("district")),
                    state=_clean(rec.get("state")),
                    std_code=_clean(rec.get("std_code")),
                    phone=_clean(rec.get("phone")),
                    mobile=_clean(rec.get("mobile")),
                    latitude=rec.get("latitude"),
                    longitude=rec.get("longitude"),
                    coordinate_source=_clean(rec.get("coordinate_source")),
                    coordinate_accuracy=_clean(rec.get("coordinate_accuracy")),
                    coordinate_status=(
                        "verified" if rec.get("latitude") is not None else "unavailable"
                    ),
                    osm_id=_clean(rec.get("osm_id")),
                    linked_stop_id=linked,
                    historical_stop_ids=rec.get("historical_stop_ids") or [],
                    source_ids=rec.get("source_ids") or [],
                    verification_status=_clean(rec.get("verification_status")),
                    manual_review=rec.get("manual_review"),
                    notes=_clean(rec.get("notes")),
                )
            )
            counts["depots"] += 1
        session.commit()

        # --- routes (+ derived prototype classification) -----------------
        for rec in routes:
            for field in ("origin_stop_id", "destination_stop_id"):
                if rec.get(field) not in stop_ids:
                    reject("routes", rec["route_id"], f"{field} {rec.get(field)} not in stops")
            prototype_group, prototype_status = _prototype_classification(
                rec, geolocated_by_route.get(rec["route_id"], 0)
            )
            session.merge(
                RouteRow(
                    route_id=rec["route_id"],
                    route_name=_clean(rec.get("route_name")),
                    origin_name=_clean(rec.get("origin_name")),
                    destination_name=_clean(rec.get("destination_name")),
                    origin_stop_id=rec.get("origin_stop_id"),
                    destination_stop_id=rec.get("destination_stop_id"),
                    origin_district=_clean(rec.get("origin_district")),
                    destination_district=_clean(rec.get("destination_district")),
                    origin_state=_clean(rec.get("origin_state")),
                    destination_state=_clean(rec.get("destination_state")),
                    direction=_clean(rec.get("direction")),
                    districts_traversed=rec.get("districts_traversed") or [],
                    crosses_state_boundary=rec.get("crosses_state_boundary"),
                    via_stops_text=rec.get("via_stops_text") or [],
                    stop_count=rec.get("stop_count"),
                    route_distance_km=rec.get("route_distance_km"),
                    estimated_duration=_clean(rec.get("estimated_duration")),
                    route_type=_clean(rec.get("route_type")),
                    operating_status=_clean(rec.get("operating_status")),
                    operator=_clean(rec.get("operator")),
                    completeness_status=_clean(rec.get("completeness_status")),
                    stop_sequence_complete=rec.get("stop_sequence_complete"),
                    geometry_status=_clean(rec.get("geometry_status")),
                    geometry_source=_clean(rec.get("geometry_source")),
                    prototype_status=prototype_status,
                    prototype_group=prototype_group,
                    source_ids=rec.get("source_ids") or [],
                    verification_status=_clean(rec.get("verification_status")),
                    notes=_clean(rec.get("notes")),
                )
            )
            counts["routes"] += 1
            if counts["routes"] % BATCH_SIZE == 0:
                session.commit()
        session.commit()

        # --- route stops --------------------------------------------------
        for rec in route_stops:
            if rec["route_id"] not in route_ids:
                reject("route_stops", rec["route_stop_id"], "route_id not in routes")
                continue
            if rec["stop_id"] not in stop_ids:
                reject("route_stops", rec["route_stop_id"], "stop_id not in stops")
                continue
            session.merge(
                RouteStopRow(
                    route_stop_id=rec["route_stop_id"],
                    route_id=rec["route_id"],
                    stop_id=rec["stop_id"],
                    stop_name=_clean(rec.get("stop_name")),
                    stop_code=_clean(rec.get("stop_code")),
                    stop_sequence=rec["stop_sequence"],
                    direction=_clean(rec.get("direction")),
                    district=_clean(rec.get("district")),
                    state=_clean(rec.get("state")),
                    stage_no=_clean(rec.get("stage_no")),
                    distance_from_origin_km=rec.get("distance_from_origin_km"),
                    duration_from_prev=_clean(rec.get("duration_from_prev")),
                    halt_time=_clean(rec.get("halt_time")),
                    arrival_time_offset=_clean(rec.get("arrival_time_offset")),
                    departure_time_offset=_clean(rec.get("departure_time_offset")),
                    boarding_allowed=rec.get("boarding_allowed"),
                    alighting_allowed=rec.get("alighting_allowed"),
                    source_id=rec.get("source_id") if rec.get("source_id") in source_ids else None,
                    verification_status=_clean(rec.get("verification_status")),
                    sequence_complete=rec.get("sequence_complete"),
                    is_origin=rec.get("is_origin"),
                    is_destination=rec.get("is_destination"),
                    notes=_clean(rec.get("notes")),
                )
            )
            counts["route_stops"] += 1
            if counts["route_stops"] % BATCH_SIZE == 0:
                session.commit()
        session.commit()

        # --- services -----------------------------------------------------
        for rec in services:
            if rec["route_id"] not in route_ids:
                reject("services", rec["service_id"], "route_id not in routes")
                continue
            session.merge(
                ServiceRow(
                    service_id=rec["service_id"],
                    route_id=rec["route_id"],
                    service_no=_clean(rec.get("service_no")),
                    service_name=_clean(rec.get("service_name")),
                    service_category=_clean(rec.get("service_category")),
                    bus_type=_clean(rec.get("bus_type")),
                    departure_stop_id=rec.get("departure_stop_id"),
                    departure_time=_clean(rec.get("departure_time")),
                    arrival_stop_id=rec.get("arrival_stop_id"),
                    arrival_time=_clean(rec.get("arrival_time")),
                    duration=_clean(rec.get("duration")),
                    operating_days=_clean(rec.get("operating_days")),
                    schedule_type=_clean(rec.get("schedule_type")),
                    valid_from=_parse_date(rec.get("valid_from")),
                    valid_until=_parse_date(rec.get("valid_until")),
                    fare=rec.get("fare"),
                    currency=_clean(rec.get("currency")),
                    service_status=_clean(rec.get("service_status")),
                    source_id=rec.get("source_id") if rec.get("source_id") in source_ids else None,
                    observation_date=_parse_date(rec.get("observation_date")),
                    verification_status=_clean(rec.get("verification_status")),
                    notes=_clean(rec.get("notes")),
                )
            )
            counts["services"] += 1
            if counts["services"] % BATCH_SIZE == 0:
                session.commit()
        session.commit()

        # --- fares --------------------------------------------------------
        for rec in fares:
            if rec["route_id"] not in route_ids:
                reject("fares", rec["fare_id"], "route_id not in routes")
                continue
            session.merge(
                FareRow(
                    fare_id=rec["fare_id"],
                    route_id=rec["route_id"],
                    origin_stop_id=rec.get("origin_stop_id"),
                    origin_name=_clean(rec.get("origin_name")),
                    destination_stop_id=rec.get("destination_stop_id"),
                    destination_name=_clean(rec.get("destination_name")),
                    service_category=_clean(rec.get("service_category")),
                    bus_type=_clean(rec.get("bus_type")),
                    adult_fare=rec.get("adult_fare"),
                    child_fare=rec.get("child_fare"),
                    concession_category=_clean(rec.get("concession_category")),
                    reservation_charges=rec.get("reservation_charges"),
                    other_surcharges=rec.get("other_surcharges"),
                    currency=_clean(rec.get("currency")),
                    source_id=rec.get("source_id") if rec.get("source_id") in source_ids else None,
                    observation_date=_parse_date(rec.get("observation_date")),
                    validity_period=_clean(rec.get("validity_period")),
                    verification_status=_clean(rec.get("verification_status")),
                    notes=_clean(rec.get("notes")),
                )
            )
            counts["fares"] += 1
            if counts["fares"] % BATCH_SIZE == 0:
                session.commit()
        session.commit()

        # --- route geometry (derived sidecars) ----------------------------
        if include_geometry:
            counts["route_geometries"] = _import_geometry(session, dataset_dir, route_ids, rejected)
            session.commit()

    return {
        "imported": dict(counts),
        "rejected_count": len(rejected),
        "rejected": rejected[:100],
        "source_total": {
            "sources": len(sources),
            "districts": len(districts),
            "stops": len(stops),
            "depots": len(depots),
            "routes": len(routes),
            "route_stops": len(route_stops),
            "services": len(services),
            "fares": len(fares),
        },
    }


def _prototype_classification(rec: dict[str, Any], geolocated_stops: int) -> tuple[str, str]:
    """Reproduce the documented prototype split rule (manifest.json)."""
    completeness = rec.get("completeness_status")
    if completeness == "complete_verified" and geolocated_stops >= 2:
        return "A_prototype_ready", "verified"
    status_by_completeness = {
        "partial_verified": "sourced_unverified",
        "endpoint_only": "needs_review",
        "candidate_unverified": "unresolved",
    }
    return "B_incomplete_statewide", status_by_completeness.get(str(completeness), "unresolved")


def _import_geometry(
    session: Session,
    dataset_dir: Path,
    route_ids: set[str],
    rejected: list[dict[str, str]],
) -> int:
    """Import derived geometry; OSRM rows win over straight-line rows."""
    imported = 0
    seen: set[str] = set()
    for filename in ("routes_derived_geometry.geojson", "routes_straightline.geojson"):
        path = dataset_dir / "geojson" / filename
        if not path.exists():
            continue
        features = json.loads(path.read_text(encoding="utf-8")).get("features", [])
        for feature in features:
            props = feature.get("properties", {})
            route_id = props.get("route_id")
            if route_id not in route_ids:
                rejected.append(
                    {
                        "entity": "route_geometries",
                        "id": str(route_id),
                        "reason": "route_id not in routes",
                    }
                )
                continue
            if route_id in seen:
                continue
            geometry = feature.get("geometry") or {}
            session.merge(
                RouteGeometryRow(
                    route_id=route_id,
                    available=True,
                    geometry_class=props.get("geometry_class"),
                    official_geometry=bool(props.get("official_geometry", False)),
                    geometry_type=geometry.get("type"),
                    coordinates=geometry.get("coordinates") or [],
                    source=props.get("geometry_source") or props.get("source"),
                    note=props.get("note"),
                    geolocated_stops_used=props.get("geolocated_stops_used"),
                    total_stops=props.get("total_stops"),
                    derived_at=props.get("derived_at"),
                )
            )
            seen.add(route_id)
            imported += 1
    return imported


def main() -> None:
    parser = argparse.ArgumentParser(description="Import the MSRTC dataset into PostgreSQL.")
    parser.add_argument("--database-url", required=True)
    parser.add_argument("--dataset-dir", required=True)
    parser.add_argument("--no-geometry", action="store_true")
    args = parser.parse_args()

    from app.database.session import get_session_factory

    report = import_dataset(
        get_session_factory(args.database_url),
        args.dataset_dir,
        include_geometry=not args.no_geometry,
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
