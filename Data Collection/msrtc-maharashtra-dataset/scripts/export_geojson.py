#!/usr/bin/env python3
"""
Phase 6 — build the derived geographic layers (GeoJSON + CSV).

Produces, under `geojson/` and `csv/`:

  stops_verified.geojson            verified local-OSM stop coordinates (accepted)
  stops_provisional.geojson         high/low confidence candidates (held, separate)
  stops_ambiguous_held.geojson      ambiguous matches (held, separate)
  depots_provisional.geojson        depot matches (provisional — depot identity UNCONFIRMED)
  routes_derived_geometry.geojson   OSRM road-network geometry (usable entries only)
  routes_straightline.geojson       straight-line approximation for geo-eligible routes

Every feature carries an explicit `geometry_class` and `official_geometry` flag so
that OFFICIAL, DERIVED-ROAD-NETWORK, STRAIGHT-LINE and MISSING geometry can never be
confused.  Nothing here is official MSRTC geometry.  No network calls are made; OSRM is
NOT run — only the pre-existing cache is re-emitted.

Usage:  python3 scripts/export_geojson.py
"""

import csv
import json
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.dirname(HERE)
JSON_DIR = f"{DATASET}/json"
CSV_DIR = f"{DATASET}/csv"
GEOJSON = f"{DATASET}/geojson"
RAW_GEO = f"{DATASET}/raw/geographic"

MATCHES = f"{RAW_GEO}/local_matches_final_candidate.json"
OSRM = f"{RAW_GEO}/osrm_route_cache_corrected.json"


def load(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def dump(p, obj):
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False)


def fc(features):
    return {"type": "FeatureCollection", "features": features}


def feat(lon, lat, props):
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": props}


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


def main():
    os.makedirs(GEOJSON, exist_ok=True)
    matches = load(MATCHES)["results"]
    stops = {s["stop_id"]: s for s in load(JSON_DIR + "/stops.json")}
    routes = {r["route_id"]: r for r in load(JSON_DIR + "/routes.json")}
    route_stops = load(JSON_DIR + "/route_stops.json")
    osrm = load(OSRM)

    stop_m = [m for m in matches if not m.get("is_depot")]
    depot_m = [m for m in matches if m.get("is_depot")]

    summary = {}

    # ---- 1. verified stops -------------------------------------------------
    ver = [m for m in stop_m if m["confidence"] == "verified" and m["status"] == "success"]
    feats = []
    for m in ver:
        s = stops.get(m["stop_id"], {})
        feats.append(feat(m["longitude"], m["latitude"], {
            "stop_id": m["stop_id"],
            "name_en": m.get("name_en"),
            "name_mr": m.get("name_mr"),
            "stop_type": m.get("stop_type"),
            "district": m.get("district"),
            "state": s.get("state"),
            "confidence": "verified",
            "geometry_class": "stop_point_verified_osm",
            "official_geometry": False,
            "coordinate_source": "SRC_OSM_OSM_PBF_LOCAL",
            "osm_id": m.get("matched_osm_key"),
            "matched_osm_name": m.get("matched_name"),
        }))
    dump(f"{GEOJSON}/stops_verified.geojson", fc(feats))
    summary["stops_verified"] = len(feats)

    # ---- 2. provisional (high + low) stops ---------------------------------
    prov = [m for m in stop_m if m["confidence"] in ("high_confidence_candidate", "low_confidence_candidate")]
    feats = []
    for m in prov:
        feats.append(feat(m["longitude"], m["latitude"], {
            "stop_id": m["stop_id"], "name_en": m.get("name_en"), "stop_type": m.get("stop_type"),
            "district": m.get("district"), "confidence": m["confidence"],
            "geometry_class": "stop_point_candidate", "official_geometry": False,
            "osm_id": m.get("matched_osm_key"), "matched_osm_name": m.get("matched_name"),
        }))
    dump(f"{GEOJSON}/stops_provisional.geojson", fc(feats))
    summary["stops_provisional"] = len(feats)

    # ---- 3. ambiguous (held) stops — CSV review list (most have no coordinate) ----
    amb = [m for m in stop_m if m["confidence"] == "ambiguous"]
    arows = [{
        "stop_id": m["stop_id"], "name_en": m.get("name_en"), "stop_type": m.get("stop_type"),
        "district": m.get("district"), "status": m["status"], "confidence": "ambiguous",
        "quarantined": bool(m.get("quarantined")), "latitude": m.get("latitude"),
        "longitude": m.get("longitude"), "osm_id": m.get("matched_osm_key"),
        "matched_osm_name": m.get("matched_name"),
    } for m in amb]
    write_csv(f"{CSV_DIR}/stops_ambiguous_held.csv", arows,
              ["stop_id", "name_en", "stop_type", "district", "status", "confidence",
               "quarantined", "latitude", "longitude", "osm_id", "matched_osm_name"])
    summary["stops_ambiguous_held_csv"] = len(arows)

    # ---- 3b. quarantined records (labelled, NOT accepted) ------------------
    qm = [m for m in matches if m.get("quarantined") and m.get("latitude") is not None]
    qfeats = []
    for m in qm:
        qfeats.append(feat(m["longitude"], m["latitude"], {
            "target_id": m["stop_id"], "name_en": m.get("name_en"), "is_depot": bool(m.get("is_depot")),
            "district": m.get("district"), "confidence": "quarantined",
            "geometry_class": "point_quarantined_do_not_use", "official_geometry": False,
            "osm_id": m.get("matched_osm_key"), "matched_osm_name": m.get("matched_name"),
            "note": "Quarantined: coordinate geometrically inconsistent with target district. Do NOT use.",
        }))
    dump(f"{GEOJSON}/stops_quarantined.geojson", fc(qfeats))
    summary["quarantined_points"] = len(qfeats)

    # ---- 4. depot coordinates (provisional) --------------------------------
    dfeats, drows = [], []
    for m in depot_m:
        if m.get("latitude") is None:
            continue
        dfeats.append(feat(m["longitude"], m["latitude"], {
            "depot_id": m["stop_id"], "name_en": m.get("name_en"), "district": m.get("district"),
            "confidence": m["confidence"], "geometry_class": "depot_point_provisional",
            "official_geometry": False, "depot_identity_confirmed": False,
            "osm_id": m.get("matched_osm_key"), "matched_osm_name": m.get("matched_name"),
            "note": "OSM bus-stand match; depot identity NOT confirmed. Held out of json/depots.json.",
        }))
        drows.append({
            "depot_id": m["stop_id"], "name_en": m.get("name_en"), "district": m.get("district"),
            "latitude": m["latitude"], "longitude": m["longitude"], "confidence": m["confidence"],
            "osm_id": m.get("matched_osm_key"), "matched_osm_name": m.get("matched_name"),
            "depot_identity_confirmed": False,
        })
    dump(f"{GEOJSON}/depots_provisional.geojson", fc(dfeats))
    write_csv(f"{CSV_DIR}/depots_coordinates_provisional.csv", drows,
              ["depot_id", "name_en", "district", "latitude", "longitude", "confidence",
               "osm_id", "matched_osm_name", "depot_identity_confirmed"])
    summary["depots_provisional"] = len(dfeats)

    # ---- 5. derived OSRM route geometry (usable only) ----------------------
    rfeats, rrows = [], []
    for rid, e in osrm.items():
        if e.get("operational_status") != "usable":
            continue
        geom = e.get("geometry")
        if not geom or geom.get("type") != "LineString":
            continue
        r = routes.get(rid, {})
        props = {
            "route_id": rid,
            "origin_name": r.get("origin_name"), "destination_name": r.get("destination_name"),
            "geometry_class": "route_geometry_derived_road_network_osrm",
            "official_geometry": False, "geometry_source": e.get("geometry_source", "OSRM"),
            "osrm_profile": e.get("osrm_profile"), "distance_m": e.get("distance_m"),
            "duration_s": e.get("duration_s"), "geolocated_stops_used": e.get("geolocated_stops_used"),
            "input_stop_ids": e.get("input_stop_ids"),
            "derived_at": e.get("derived_at"),
        }
        rfeats.append({"type": "Feature", "geometry": geom, "properties": props})
        rrows.append({**{k: props[k] for k in ("route_id", "origin_name", "destination_name",
                      "distance_m", "duration_s", "geolocated_stops_used")},
                      "geometry_class": props["geometry_class"], "official_geometry": False})
    dump(f"{GEOJSON}/routes_derived_geometry.geojson", fc(rfeats))
    write_csv(f"{CSV_DIR}/routes_derived_geometry.csv", rrows,
              ["route_id", "origin_name", "destination_name", "distance_m", "duration_s",
               "geolocated_stops_used", "geometry_class", "official_geometry"])
    summary["routes_derived_geometry_usable"] = len(rfeats)

    # ---- 6. straight-line approximation for geo-eligible routes ------------
    coord = {s["stop_id"]: (s["longitude"], s["latitude"]) for s in stops.values() if s.get("latitude") is not None}
    by_route = defaultdict(list)
    for x in route_stops:
        by_route[x["route_id"]].append(x)
    sfeats = []
    for r in routes.values():
        if r.get("completeness_status") != "complete_verified":
            continue
        seq = sorted(by_route.get(r["route_id"], []), key=lambda x: x.get("stop_sequence") or 0)
        pts = [coord[x["stop_id"]] for x in seq if x["stop_id"] in coord]
        if len(pts) < 2:
            continue
        sfeats.append({
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": pts},
            "properties": {
                "route_id": r["route_id"], "origin_name": r.get("origin_name"),
                "destination_name": r.get("destination_name"),
                "geometry_class": "route_geometry_straight_line_approximation",
                "official_geometry": False,
                "geolocated_stops_used": len(pts), "total_stops": len(seq),
                "note": "Straight segments between geolocated stops only; does NOT follow roads "
                        "and omits unlocated intermediate stops.",
            },
        })
    dump(f"{GEOJSON}/routes_straightline.geojson", fc(sfeats))
    summary["routes_straightline_approx"] = len(sfeats)

    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    main()
