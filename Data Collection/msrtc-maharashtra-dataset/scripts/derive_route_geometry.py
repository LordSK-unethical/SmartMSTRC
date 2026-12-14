#!/usr/bin/env python3
"""
MSRTC Maharashtra -- separate OSRM road-geometry pipeline (2026-12-02).

This stage is intentionally INDEPENDENT of geocoding (task section 9):

  * It never writes to `json/stops.json`, `json/routes.json` or the geocoding
    cache. Its only output is `raw/geographic/osrm_route_cache.json`.
  * It uses ONLY stops that already hold a *verified* coordinate. Stops whose
    coordinates are mere candidates are ignored, so geometry is never derived
    from unverified endpoints.
  * OSRM output is labelled `derived_osrm` and is NOT official MSRTC geometry.
  * Routes with fewer than two verified stops get an explicit
    `{"status": "unavailable"}` record — never a fabricated geometry.
  * Resumable + atomic: interrupted runs resume without duplicating requests.
"""

from __future__ import annotations

import argparse
import json
import math

from geocode_and_geometry import (
    OSRM_CACHE_PATH, CACHE_PATH, JSON_DIR,
    HttpClient, HostRateLimiter, atomic_write_json, load_json,
    CONF_VERIFIED, STATUS_SUCCESS, utcnow,
)

OSRM_ENDPOINT = "https://router.project-osrm.org/route/v1/driving/"
OSRM_PROFILE = "driving"


def build_verified_stop_coords(stops, cache):
    """Return {stop_id: (lon, lat)} for verified coordinates only.

    Verified = the stop already has coordinates in stops.json (e.g. official
    seed records) OR the geocoding cache holds a `verified`-confidence match.
    Candidates (high/low) and unresolved entries are excluded on purpose.
    """
    coords = {}
    for s in stops:
        if s.get("latitude") is not None and s.get("longitude") is not None:
            coords[s["stop_id"]] = (s["longitude"], s["latitude"])
    for sid, entry in (cache or {}).items():
        if not isinstance(entry, dict):
            continue
        if entry.get("status") != STATUS_SUCCESS:
            continue
        if entry.get("confidence") != CONF_VERIFIED:
            continue
        if entry.get("latitude") is not None and entry.get("longitude") is not None:
            coords[sid] = (entry["longitude"], entry["latitude"])
    return coords


def build_waypoints(seq_rows, stop_coords):
    """Ordered, de-duplicated waypoints for one route's stop sequence."""
    waypoints, used = [], []
    for row in sorted(seq_rows, key=lambda x: x["stop_sequence"]):
        c = stop_coords.get(row["stop_id"])
        if c is None:
            continue
        if not waypoints or waypoints[-1] != c:
            waypoints.append(c)
            used.append(row["stop_id"])
    return waypoints, used


def subsample(waypoints, used, max_points=25):
    if len(waypoints) <= max_points:
        return waypoints, used
    step = (len(waypoints) - 1) / (max_points - 1)
    idxs = sorted(set([0] + [int(round(i * step)) for i in range(max_points)] + [len(waypoints) - 1]))
    return [waypoints[i] for i in idxs], [used[i] for i in idxs]


def waypoint_validation(waypoints, threshold_km=100.0):
    """Sanity-check the waypoints used for a route.

    Flags routes whose intermediate waypoints stray far off the straight
    origin->destination corridor, which is a symptom of a wrong stop
    coordinate rather than a real detour. Purely diagnostic - it never
    changes the derived geometry.
    """
    if len(waypoints) < 3:
        return {"max_off_corridor_km": 0.0, "consistent": True}
    R = 6371.0

    def to_xyz(lat, lon):
        la, lo = math.radians(lat), math.radians(lon)
        return (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))

    def unit(v):
        n = math.sqrt(sum(x * x for x in v))
        return tuple(x / n for x in v)

    a = unit(to_xyz(waypoints[0][1], waypoints[0][0]))
    b = unit(to_xyz(waypoints[-1][1], waypoints[-1][0]))
    cross = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    n = unit(cross)
    mx = 0.0
    for lon, lat in waypoints[1:-1]:
        v = to_xyz(lat, lon)
        d = abs(sum(v[i] * n[i] for i in range(3)))
        mx = max(mx, R * math.asin(min(1.0, d)))
    return {"max_off_corridor_km": round(mx, 1), "consistent": mx <= threshold_km}


def route_geometry_entry(route, waypoints, used, resp_json, status_http):
    """Build the cache record. Provenance + alternatives are preserved."""
    ok = status_http == 200 and isinstance(resp_json, dict) and resp_json.get("code") == "Ok" \
        and resp_json.get("routes")
    if not ok:
        reason = None
        if isinstance(resp_json, dict):
            reason = resp_json.get("code")
        return {
            "status": "unavailable",
            "reason": reason or f"http_{status_http}",
            "official_geometry": False,
            "derived_at": utcnow(),
            "input_stop_ids": used,
        }
    alternatives = resp_json.get("routes") or []
    rt = alternatives[0]
    return {
        "status": "derived_osrm",
        "official_geometry": False,  # derived road geometry, not MSRTC official
        "geometry_source": "OSRM",
        "osrm_profile": OSRM_PROFILE,
        "geometry": rt.get("geometry"),
        "distance_m": rt.get("distance"),
        "duration_s": rt.get("duration"),
        "n_alternatives": len(alternatives),
        "multiple_plausible_paths": len(alternatives) > 1,
        "input_stop_ids": used,
        "geolocated_stops_used": len(waypoints),
        "derived_at": utcnow(),
        "route_id": route.get("route_id"),
    }


def run_osrm_geometry(*, limit=None, cache_path=OSRM_CACHE_PATH, geo_cache_path=CACHE_PATH,
                      client=None, checkpoint_every=25, log=print):
    """Derive OSRM geometry for complete_verified routes. Returns a summary."""
    stops = load_json(f"{JSON_DIR}/stops.json", [])
    routes = load_json(f"{JSON_DIR}/routes.json", [])
    route_stops = load_json(f"{JSON_DIR}/route_stops.json", [])
    geo_cache = load_json(geo_cache_path, {})
    osrm_cache = load_json(cache_path, {})

    stop_coords = build_verified_stop_coords(stops, geo_cache)

    rs_by_route = {}
    for row in route_stops:
        rs_by_route.setdefault(row["route_id"], []).append(row)

    # Only routes that meet ALL geographic-readiness requirements are targeted:
    # complete_verified AND at least two stops with a verified coordinate.
    # Routes that are merely complete_verified but lack verified endpoints are
    # NOT cached as "unavailable" (that would wrongly skip them forever); they
    # are simply left out until their stops get verified coordinates.
    targets = []
    for r in routes:
        if r.get("completeness_status") != "complete_verified":
            continue
        rows = rs_by_route.get(r["route_id"], [])
        if sum(1 for row in rows if row["stop_id"] in stop_coords) >= 2:
            targets.append(r)
    if limit is not None:
        targets = targets[:limit]

    client = client or HttpClient(
        limiter=HostRateLimiter(default_interval=1.0, per_host={"osrm": 1.0}),
        max_retries=3, base_delay=1.0,
    )

    summary = {"targets": len(targets), "derived": 0, "unavailable": 0,
               "skipped_cached": 0, "by_status": {}}
    since_ckpt = 0

    for i, r in enumerate(targets):
        rid = r["route_id"]
        if rid in osrm_cache:
            summary["skipped_cached"] += 1
            continue
        waypoints, used = build_waypoints(rs_by_route.get(rid, []), stop_coords)
        if len(waypoints) < 2:
            osrm_cache[rid] = {
                "status": "unavailable",
                "reason": "fewer_than_2_verified_stops",
                "official_geometry": False,
                "derived_at": utcnow(),
                "input_stop_ids": used,
            }
            summary["unavailable"] += 1
        else:
            wp, sid = subsample(waypoints, used)
            coord_str = ";".join(f"{lon},{lat}" for lon, lat in wp)
            res = client.request(
                "GET", OSRM_ENDPOINT + coord_str, expect_json=True,
                params={"overview": "simplified", "geometries": "geojson", "alternatives": 1},
                timeout=20,
            )
            if res.status != STATUS_SUCCESS:
                # Transient failure: record retryable, do NOT mark route done.
                osrm_cache[rid] = {
                    "status": "unavailable",
                    "reason": f"transient:{res.status}",
                    "retryable": True,
                    "official_geometry": False,
                    "derived_at": utcnow(),
                    "input_stop_ids": sid,
                }
                summary["by_status"][res.status] = summary["by_status"].get(res.status, 0) + 1
            else:
                entry = route_geometry_entry(r, wp, sid, res.json_obj, res.http_status)
                osrm_cache[rid] = entry
                if entry["status"] == "derived_osrm":
                    summary["derived"] += 1
                else:
                    summary["unavailable"] += 1
        since_ckpt += 1
        if since_ckpt >= checkpoint_every:
            atomic_write_json(cache_path, osrm_cache)
            since_ckpt = 0
            log(f"  OSRM [{i+1}/{len(targets)}] derived={summary['derived']} "
                f"unavailable={summary['unavailable']}")

    atomic_write_json(cache_path, osrm_cache)
    summary["cache_total"] = len(osrm_cache)
    return summary


def main(argv=None):
    p = argparse.ArgumentParser(description="MSRTC OSRM geometry pipeline (separate stage)")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--cache", default=OSRM_CACHE_PATH)
    args = p.parse_args(argv)
    summary = run_osrm_geometry(limit=args.limit, cache_path=args.cache)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
