#!/usr/bin/env python3
"""
Phase 7 — structural & semantic validation of the MSRTC dataset.

Read-only. Prints ERRORS and WARNINGS separately (errors are integrity violations;
warnings are legitimate-but-imperfect data that is preserved, not hidden).

Usage:
    python3 scripts/validate_dataset.py
    python3 scripts/validate_dataset.py --json validation/validation_report.json
"""

import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.dirname(HERE)
J = f"{DATASET}/json"
C = f"{DATASET}/csv"
G = f"{DATASET}/geojson"

TIME_RE = re.compile(r"^\d{1,2}:\d{2}$")

ERRORS = []
WARNINGS = []
STATS = {}


def err(code, msg, n=1):
    ERRORS.append({"code": code, "message": msg, "count": n})


def warn(code, msg, n=1):
    WARNINGS.append({"code": code, "message": msg, "count": n})


def load(name):
    with open(f"{J}/{name}.json", encoding="utf-8") as fh:
        return json.load(fh)


def csv_rows(name):
    with open(f"{C}/{name}.csv", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def dups(rows, key):
    c = Counter(r.get(key) for r in rows)
    return [k for k, v in c.items() if v > 1 and k is not None]


def main(argv):
    stops = load("stops")
    routes = load("routes")
    rs = load("route_stops")
    svc = load("services")
    fares = load("fares")
    depots = load("depots")
    districts = load("districts")
    sources = load("sources")

    stop_ids = {s["stop_id"] for s in stops}
    route_ids = {r["route_id"] for r in routes}
    depot_ids = {d["depot_id"] for d in depots}
    district_ids = {d["district_id"] for d in districts}
    source_ids = {s["source_id"] for s in sources}

    # ---- 1. duplicate IDs --------------------------------------------------
    for name, rows, key in (("stops", stops, "stop_id"), ("routes", routes, "route_id"),
                            ("route_stops", rs, "route_stop_id") if rs and "route_stop_id" in rs[0] else ("route_stops", [], "x"),
                            ("services", svc, "service_id"), ("fares", fares, "fare_id"),
                            ("depots", depots, "depot_id"), ("districts", districts, "district_id"),
                            ("sources", sources, "source_id")):
        if not rows:
            continue
        d = dups(rows, key)
        if d:
            err("DUP_ID", f"{name}: duplicate {key}: {d[:5]}", len(d))

    # ---- 2. mandatory fields ----------------------------------------------
    missing_route = [r["route_id"] for r in routes if not (r.get("origin_stop_id") and r.get("destination_stop_id")
                     and r.get("origin_name") and r.get("destination_name"))]
    if missing_route:
        err("MISSING_MANDATORY", f"routes missing origin/destination: {len(missing_route)}", len(missing_route))
    missing_stop = [s["stop_id"] for s in stops if not (s.get("name_en") or s.get("official_name")) or not s.get("stop_type")]
    if missing_stop:
        err("MISSING_MANDATORY", f"stops missing name/stop_type: {len(missing_stop)}", len(missing_stop))
    missing_svc = [s["service_id"] for s in svc if not (s.get("route_id") and s.get("departure_time"))]
    if missing_svc:
        err("MISSING_MANDATORY", f"services missing route/time: {len(missing_svc)}", len(missing_svc))
    missing_fare = [f["fare_id"] for f in fares if not f.get("route_id") or f.get("adult_fare") is None]
    if missing_fare:
        err("MISSING_MANDATORY", f"fares missing route/fare: {len(missing_fare)}", len(missing_fare))

    # ---- 3. coordinates ----------------------------------------------------
    def bad_coord(rows, latk="latitude", lonk="longitude"):
        n = 0
        for r in rows:
            la, lo = r.get(latk), r.get(lonk)
            if (la is None) != (lo is None):
                n += 1
            elif la is not None and not (-90 <= la <= 90 and -180 <= lo <= 180):
                n += 1
        return n
    for name, rows in (("stops", stops), ("depots", depots)):
        n = bad_coord(rows)
        if n:
            err("BAD_COORD", f"{name}: invalid/partial coordinates: {n}", n)

    # ---- 4. broken foreign keys -------------------------------------------
    for name, rows, fk, pool, poolname in (
        ("route_stops.stop_id", rs, "stop_id", stop_ids, "stops"),
        ("route_stops.route_id", rs, "route_id", route_ids, "routes"),
        ("services.route_id", svc, "route_id", route_ids, "routes"),
        ("services.departure_stop_id", svc, "departure_stop_id", stop_ids, "stops"),
        ("services.arrival_stop_id", svc, "arrival_stop_id", stop_ids, "stops"),
        ("fares.route_id", fares, "route_id", route_ids, "routes"),
        ("fares.origin_stop_id", fares, "origin_stop_id", stop_ids, "stops"),
        ("fares.destination_stop_id", fares, "destination_stop_id", stop_ids, "stops"),
    ):
        n = sum(1 for r in rows if r.get(fk) not in pool)
        if n:
            err("BROKEN_FK", f"{name}: references to missing {poolname}: {n}", n)

    # source_id references
    def bad_src(rows, key="source_id"):
        n = 0
        for r in rows:
            v = r.get(key)
            ids = v if isinstance(v, list) else ([v] if v else [])
            n += sum(1 for i in ids if i not in source_ids)
        return n
    n = bad_src(svc) + bad_src(stops, "source_ids") + bad_src(routes, "source_ids") + bad_src(depots, "source_ids")
    if n:
        warn("DANGLING_SOURCE", f"records citing unknown source_id: {n}", n)

    # ---- 5. route_stops sequence integrity ---------------------------------
    by_route = defaultdict(list)
    for x in rs:
        by_route[x["route_id"]].append(x)
    noncontig = 0
    dup_seq = 0
    dup_assoc = 0
    for rid, rows in by_route.items():
        seqs = [x.get("stop_sequence") for x in rows]
        if sorted(s for s in seqs if s is not None) != list(range(1, len(rows) + 1)):
            noncontig += 1
        if len(set(seqs)) != len(seqs):
            dup_seq += 1
        if len({x["stop_id"] for x in rows}) != len(rows):
            dup_assoc += 1
    if noncontig:
        err("BAD_SEQUENCE", f"routes with non-contiguous stop_sequence 1..N: {noncontig}", noncontig)
    if dup_seq:
        err("DUP_SEQUENCE", f"routes with duplicate stop_sequence: {dup_seq}", dup_seq)
    if dup_assoc:
        warn("DUP_ROUTE_STOP", f"routes with a stop appearing more than once: {dup_assoc}", dup_assoc)

    # ---- 6. route O/D consistency -----------------------------------------
    od_mismatch = 0
    for r in routes:
        seq = sorted(by_route.get(r["route_id"], []), key=lambda x: x.get("stop_sequence") or 0)
        if seq and (seq[0]["stop_id"] != r.get("origin_stop_id") or seq[-1]["stop_id"] != r.get("destination_stop_id")):
            od_mismatch += 1
    if od_mismatch:
        warn("OD_SEQ_MISMATCH", f"routes whose ordered sequence endpoints != declared O/D: {od_mismatch}", od_mismatch)

    # ---- 7. services --------------------------------------------------------
    bad_time = sum(1 for s in svc for f in ("departure_time", "arrival_time") if s.get(f) and not TIME_RE.match(s[f]))
    if bad_time:
        err("BAD_TIME", f"malformed departure/arrival times: {bad_time}", bad_time)
    dup_svc = len(svc) - len({(s["route_id"], s.get("service_no"), s.get("departure_time")) for s in svc})
    if dup_svc:
        warn("DUP_SERVICE", f"duplicate (route,service_no,departure) services: {dup_svc}", dup_svc)

    # ---- 8. fares -----------------------------------------------------------
    bad_fare = sum(1 for f in fares if not isinstance(f.get("adult_fare"), (int, float)) or f["adult_fare"] <= 0)
    if bad_fare:
        err("BAD_FARE", f"invalid/non-positive adult_fare: {bad_fare}", bad_fare)
    if any(f.get("currency") != "INR" for f in fares):
        warn("CURRENCY", "fare rows with currency other than INR", sum(1 for f in fares if f.get("currency") != "INR"))

    # ---- 9. district/state contradictions ----------------------------------
    contradictions = [s["stop_id"] for s in stops
                      if s.get("district") in ("Mancherial", "Karimnager", "Karimnagar") and s.get("state") == "Maharashtra"]
    if contradictions:
        warn("DISTRICT_STATE_CONFLICT",
             f"stops whose district is a non-Maharashtra district but state=Maharashtra (preserved): {len(contradictions)}",
             len(contradictions))
    null_district = sum(1 for s in stops if not s.get("district"))
    if null_district:
        warn("NULL_DISTRICT", f"stops with null district (source gap, preserved): {null_district}", null_district)

    # ---- 10. GeoJSON integrity --------------------------------------------
    geo_expected = {
        "stops_verified.geojson": 129, "stops_provisional.geojson": 114,
        "stops_quarantined.geojson": None, "depots_provisional.geojson": None,
        "routes_derived_geometry.geojson": 7, "routes_straightline.geojson": 450,
    }
    for fn, exp in geo_expected.items():
        p = f"{G}/{fn}"
        if not os.path.exists(p):
            err("GEOJSON_MISSING", f"{fn} not found", 1)
            continue
        gj = json.load(open(p, encoding="utf-8"))
        feats = gj.get("features", [])
        if exp is not None and len(feats) != exp:
            err("GEOJSON_COUNT", f"{fn}: {len(feats)} features, expected {exp}", 1)
        badgeom = 0
        for ft in feats:
            g = ft.get("geometry") or {}
            if g.get("type") == "Point":
                c = g.get("coordinates") or [None, None]
                lo, la = (c + [None, None])[:2]
                if lo is None or la is None or not (-180 <= lo <= 180 and -90 <= la <= 90):
                    badgeom += 1
            elif g.get("type") == "LineString":
                if len(g.get("coordinates", [])) < 2 or any(not (-180 <= c[0] <= 180 and -90 <= c[1] <= 90) for c in g["coordinates"]):
                    badgeom += 1
            if ft.get("properties", {}).get("official_geometry") is True:
                err("OFFICIAL_GEOM_CLAIM", f"{fn} claims official geometry", 1)
        if badgeom:
            err("BAD_GEOMETRY", f"{fn}: invalid geometry features: {badgeom}", badgeom)
    # geometry endpoints vs the geometry's own input stops (OSRM layer)
    coord = {s["stop_id"]: (s["longitude"], s["latitude"]) for s in stops if s.get("latitude") is not None}
    gj = json.load(open(f"{G}/routes_derived_geometry.geojson", encoding="utf-8"))
    import math

    def dist_km(a, b):
        return math.hypot((a[0] - b[0]) * 105, (a[1] - b[1]) * 111)

    for ft in gj["features"]:
        rid = ft["properties"]["route_id"]
        ins = ft["properties"].get("input_stop_ids") or []
        pts = [coord[i] for i in ins if i in coord]
        coords = ft["geometry"]["coordinates"]
        for label, endpt in (("start", coords[0]), ("end", coords[-1])):
            if pts and min(dist_km(endpt, p) for p in pts) > 30:
                warn("GEOM_ENDPOINT",
                     f"{rid}: geometry {label} endpoint not corroborated by any input stop coordinate "
                     f"(an input stop has no coordinate in the catalogue)", 1)

    # ---- 11. JSON/CSV consistency -----------------------------------------
    for name, rows in (("stops", stops), ("routes", routes), ("route_stops", rs), ("services", svc),
                       ("fares", fares), ("depots", depots), ("districts", districts), ("sources", sources)):
        cp = f"{C}/{name}.csv"
        if os.path.exists(cp):
            n = len(csv_rows(name))
            if n != len(rows):
                err("CSV_JSON_MISMATCH", f"{name}: json {len(rows)} rows vs csv {n} rows", 1)

    # ---- report -------------------------------------------------------------
    STATS.update({
        "stops": len(stops), "routes": len(routes), "route_stops": len(rs),
        "services": len(svc), "fares": len(fares), "depots": len(depots),
        "districts": len(districts), "sources": len(sources),
    })
    print("=== VALIDATION ===")
    print("counts:", json.dumps(STATS))
    print(f"\nERRORS: {len(ERRORS)}")
    for e in ERRORS:
        print(f"  [{e['code']}] {e['message']}")
    print(f"\nWARNINGS: {len(WARNINGS)}")
    for w in WARNINGS:
        print(f"  [{w['code']}] {w['message']}")

    out = {"stats": STATS, "errors": ERRORS, "warnings": WARNINGS}
    if "--json" in argv:
        path = argv[argv.index("--json") + 1]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=2)
        print(f"\n[written] {path}")
    return 1 if ERRORS else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
