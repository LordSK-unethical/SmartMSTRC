#!/usr/bin/env python3
"""
Phase 8 — build the prototype-ready export (Group A) and the preserved remainder
(Group B), plus a machine-readable manifest and a data-dictionary README.

Split rule (documented in prototype/README.md and in reports/final_data_collection_summary.md):

  Group A  "prototype_ready"     routes with a complete, official, ordered stop
                                 sequence AND >= 2 geolocated stops (mappable).
                                 -> 450 routes
  Group B  "incomplete_statewide" every other preserved route (endpoint-only,
                                 partial, non-geolocated complete, third-party
                                 candidates). Nothing is deleted.

Status vocabulary used in the export (see README for the mapping):
  verified · sourced_unverified · provisional · derived · needs_review ·
  unresolved · quarantined        (existing schema values are preserved untouched;
  the new `prototype_status` field is additive and documented).

This script is READ-ONLY with respect to every source file. It only writes under
`prototype/` and creates an unrelated-to-source copy of the geographic layers.

Usage:  python3 scripts/export_prototype.py
"""

import csv
import json
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.dirname(HERE)
JSON_DIR = f"{DATASET}/json"
CSV_DIR = f"{DATASET}/csv"
GEOJSON = f"{DATASET}/geojson"
RAW_GEO = f"{DATASET}/raw/geographic"
OUT = f"{DATASET}/prototype"

PROTOTYPE_GROUP_A = "A_prototype_ready"
PROTOTYPE_GROUP_B = "B_incomplete_statewide"

# Route completeness_status -> prototype_status (brief §11 vocabulary)
ROUTE_STATUS = {
    "complete_verified": "verified",
    "partial_verified": "sourced_unverified",
    "endpoint_only": "needs_review",
    "candidate_unverified": "unresolved",
}


def load(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)


def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            out = {}
            for k in fieldnames:
                v = r.get(k)
                out[k] = json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
            w.writerow(out)


def emit(rows, dirname, name, extra_fields=()):
    """Write <OUT>/<dirname>/<name>.json and .csv. Adds prototype metadata fields."""
    os.makedirs(f"{OUT}/{dirname}", exist_ok=True)
    if not rows:
        write_json(f"{OUT}/{dirname}/{name}.json", [])
        return
    fields = list(rows[0].keys())
    for ef in extra_fields:
        if ef not in fields:
            fields.append(ef)
    write_json(f"{OUT}/{dirname}/{name}.json", rows)
    write_csv(f"{OUT}/{dirname}/{name}.csv", rows, fields)


def main():
    os.makedirs(OUT, exist_ok=True)

    stops = load(f"{JSON_DIR}/stops.json")
    routes = load(f"{JSON_DIR}/routes.json")
    route_stops = load(f"{JSON_DIR}/route_stops.json")
    services = load(f"{JSON_DIR}/services.json")
    fares = load(f"{JSON_DIR}/fares.json")
    depots = load(f"{JSON_DIR}/depots.json")
    districts = load(f"{JSON_DIR}/districts.json")
    sources = load(f"{JSON_DIR}/sources.json")

    geo = {s["stop_id"] for s in stops if s.get("latitude") is not None}

    # distinct geolocated stops per route
    rc = {}
    for x in route_stops:
        rc.setdefault(x["route_id"], set()).add(x["stop_id"])

    def geo_count(rid):
        return len(rc.get(rid, set()) & geo)

    a_routes = [r for r in routes if r.get("completeness_status") == "complete_verified" and geo_count(r["route_id"]) >= 2]
    a_ids = {r["route_id"] for r in a_routes}
    b_routes = [r for r in routes if r["route_id"] not in a_ids]
    b_ids = {r["route_id"] for r in b_routes}

    a_rs = [x for x in route_stops if x["route_id"] in a_ids]
    b_rs = [x for x in route_stops if x["route_id"] in b_ids]
    a_stops_ids = {x["stop_id"] for x in a_rs}
    b_stops_ids = {x["stop_id"] for x in b_rs}
    a_svc = [s for s in services if s["route_id"] in a_ids]
    b_svc = [s for s in services if s["route_id"] in b_ids]
    a_fare = [f for f in fares if f["route_id"] in a_ids]
    b_fare = [f for f in fares if f["route_id"] in b_ids]

    # annotate records with prototype metadata (copy, never mutate source)
    a_routes_o = [{**r, "prototype_status": ROUTE_STATUS["complete_verified"],
                   "prototype_group": PROTOTYPE_GROUP_A, "geolocated_stops": geo_count(r["route_id"])} for r in a_routes]
    b_routes_o = [{**r, "prototype_status": ROUTE_STATUS.get(r.get("completeness_status"), "needs_review"),
                   "prototype_group": PROTOTYPE_GROUP_B, "geolocated_stops": geo_count(r["route_id"])} for r in b_routes]

    a_stops = [{**s, "prototype_group": PROTOTYPE_GROUP_A, "has_coordinates": s.get("latitude") is not None}
               for s in stops if s["stop_id"] in a_stops_ids]
    # Self-contained groups: Group B stops = the stops its own routes reference.
    # (A stop served by both an A and a B route appears in both tables; the full
    #  8,116-row catalogue in json/stops.json remains the single source of truth.)
    b_stops = [{**s, "prototype_group": PROTOTYPE_GROUP_B, "has_coordinates": s.get("latitude") is not None}
               for s in stops if s["stop_id"] in b_stops_ids]

    a_rs = [{**x, "prototype_group": PROTOTYPE_GROUP_A} for x in a_rs]
    b_rs = [{**x, "prototype_group": PROTOTYPE_GROUP_B} for x in b_rs]
    a_svc = [{**s, "prototype_group": PROTOTYPE_GROUP_A} for s in a_svc]
    b_svc = [{**s, "prototype_group": PROTOTYPE_GROUP_B} for s in b_svc]
    a_fare = [{**f, "prototype_group": PROTOTYPE_GROUP_A} for f in a_fare]
    b_fare = [{**f, "prototype_group": PROTOTYPE_GROUP_B} for f in b_fare]

    # ---- Group A (prototype-ready) ----------------------------------------
    emit(a_routes_o, "group_a", "routes")
    emit(a_rs, "group_a", "route_stops")
    emit(a_svc, "group_a", "services")
    emit(a_fare, "group_a", "fares")
    emit(a_stops, "group_a", "stops")
    emit(depots, "group_a", "depots")           # official roster (all 278); coords provisional
    emit(districts, "group_a", "districts")
    emit(sources, "group_a", "sources")

    # ---- Group B (incomplete statewide, preserved) ------------------------
    emit(b_routes_o, "group_b", "routes")
    emit(b_rs, "group_b", "route_stops")
    emit(b_svc, "group_b", "services")
    emit(b_fare, "group_b", "fares")
    emit(b_stops, "group_b", "stops")

    # ---- geographic layers (verbatim copy) --------------------------------
    os.makedirs(f"{OUT}/geographic", exist_ok=True)
    for fn in os.listdir(GEOJSON):
        shutil.copyfile(f"{GEOJSON}/{fn}", f"{OUT}/geographic/{fn}")
    for fn in ("depots_coordinates_provisional.csv", "routes_derived_geometry.csv", "stops_ambiguous_held.csv"):
        shutil.copyfile(f"{CSV_DIR}/{fn}", f"{OUT}/geographic/{fn}")

    # ---- manifest ---------------------------------------------------------
    quarantined = load(f"{RAW_GEO}/local_matches_geographic_quarantine.json")
    n_quar = quarantined.get("count") if isinstance(quarantined, dict) else len(quarantined)
    manifest = {
        "dataset": "Smart MSRTC Maharashtra — prototype-ready export",
        "generated": "2026-12-02",
        "split_rule": "Group A = completeness_status=='complete_verified' AND >=2 geolocated stops; "
                      "Group B = every other preserved route. Nothing deleted.",
        "source_of_truth": "json/*.json (full statewide catalogue)",
        "group_a": {
            "routes": len(a_routes_o),
            "route_stops": len(a_rs),
            "stops": len(a_stops),
            "stops_with_coordinates": sum(1 for s in a_stops if s["has_coordinates"]),
            "services": len(a_svc),
            "fares": len(a_fare),
            "prototype_status": ROUTE_STATUS["complete_verified"],
        },
        "group_b": {
            "routes": len(b_routes_o),
            "route_stops": len(b_rs),
            "stops": len(b_stops),
            "services": len(b_svc),
            "fares": len(b_fare),
        },
        "split_completeness": {
            "routes_a_plus_b": len(a_routes_o) + len(b_routes_o),
            "route_stops_a_plus_b": len(a_rs) + len(b_rs),
            "services_a_plus_b": len(a_svc) + len(b_svc),
            "fares_a_plus_b": len(a_fare) + len(b_fare),
            "stops_referenced_by_any_route": len(a_stops_ids | b_stops_ids),
            "stops_not_referenced_by_any_route": len(stops) - len(a_stops_ids | b_stops_ids),
            "note": "Groups split routes/route_stops/services/fares exhaustively (A+B == full catalogue). "
                    "Stops are split by the routes that reference them; a stop served by both an A and a B "
                    "route appears in both stop tables. Stops referenced by no route_stop remain only in "
                    "json/stops.json.",
        },
        "full_catalogue": {
            "routes": len(routes), "stops": len(stops), "route_stops": len(route_stops),
            "services": len(services), "fares": len(fares), "depots": len(depots),
            "districts": len(districts), "sources": len(sources),
        },
        "geographic": {
            "geolocated_stops": len(geo),
            "geolocated_stops_used_by_group_a": len(a_stops_ids & geo),
            "quarantined_matches_excluded": n_quar,
        },
        "status_vocabulary": ["verified", "sourced_unverified", "provisional", "derived",
                              "needs_review", "unresolved", "quarantined"],
    }
    write_json(f"{OUT}/manifest.json", manifest)
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return manifest


if __name__ == "__main__":
    main()
