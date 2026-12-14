#!/usr/bin/env python3
"""
Geoapify geocoding PILOT for records left unresolved by local OSM matching
(approval sections 2 and 3).

Scope / guarantees
------------------
* Only records that remain UNRESOLVED after local OSM matching are submitted
  (status `no_match` in `local_osm_matches.json`). Resolved records are never
  re-queried.
* The API key is read from a file OUTSIDE the dataset/source
  (`/home/lordsk/.config/msrtc/geoapify_api_key`); it is never written to any
  dataset file or log.
* Free plan only: 1 request = 1 credit, hard `--max-requests` guard so the
  3,000 credits/day free quota can never be exceeded by this script.
* STRICT validation, identical to the pipeline: district + state validation,
  distinctive-token matching, object-type validation, railway-station rejection,
  settlement-centroid rejection, PMPML/MSRTC operator distinction.
* A successful API response is NOT a verified MSRTC stop. Nothing is promoted:
  the pilot only writes its own results file and never touches the geocoding
  cache or the stop/route/depot sources.
* Attribution ("© OpenStreetMap contributors", ODbL, Geoapify) is preserved in
  the output.

Two-step query per record
-------------------------
  1. Geocoding Search API (text = "<name>, <district>, Maharashtra, India").
     Used only to obtain candidate points. This endpoint returns fuzzy text
     matches, so settlement centroids MUST be rejected here by us.
  2. Places API (categories=public_transport, filter=circle around a candidate
     point) to fetch the RAW OSM tags of nearby transport objects, which is what
     makes real object-type validation possible. Railway objects are rejected.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import random
import sys
import time
from datetime import datetime, timezone

DATASET = "/run/media/lordsk/DriveX/Smart MSRTC/Data Collection/msrtc-maharashtra-dataset"
sys.path.insert(0, f"{DATASET}/scripts")
import geocode_and_geometry as gag  # noqa: E402

KEY_PATH = "/home/lordsk/.config/msrtc/geoapify_api_key"
LOCAL_MATCHES = f"{DATASET}/raw/geographic/local_osm_matches.json"
OUT_RESULTS = f"{DATASET}/raw/geographic/geoapify_pilot_results.json"

SEARCH_ENDPOINT = "https://api.geoapify.com/v1/geocode/search"
PLACES_ENDPOINT = "https://api.geoapify.com/v2/places"

# Result types that describe a settlement / administrative area rather than a
# transit facility. These are settlement centroids and must be rejected.
SETTLEMENT_TYPES = {
    "city", "town", "village", "suburb", "hamlet", "neighbourhood", "locality",
    "quarter", "borough", "isolated_dwelling", "district", "county", "state",
    "region", "country", "postcode", "street", "road", "administrative",
}
# Result types that could plausibly be a transit facility and therefore warrant
# a Places-API object-type check.
FACILITY_TYPES = {"amenity", "building", "public_transport", "bus_station"}

OSM_TYPE_NAMES = {"n": "node", "w": "way", "r": "relation"}
PLACES_RADIUS_FACILITY_M = 300     # search radius when the hint IS a facility
PLACES_RADIUS_SETTLEMENT_M = 1500  # wider radius when hint is only a town centroid
PLACES_MATCH_M = 200               # keep objects this close to a facility hint


def utc_stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def load_json(p, default=None):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load_full_records():
    """stop_id -> full source record (name_en/name_mr/official_name/aliases...).

    Guarantees the strict matcher receives exactly the same input as the local
    OSM run (which used the untrimmed records).
    """
    J = f"{DATASET}/json"
    recs = {}
    for s in load_json(f"{J}/stops.json"):
        recs[s["stop_id"]] = s
    for d in load_json(f"{J}/depots.json"):
        recs[d["depot_id"]] = {
            "stop_id": d["depot_id"],
            "name_en": d.get("depot_name_en"),
            "name_mr": d.get("depot_name_mr"),
            "official_name": d.get("depot_name_en"),
            "aliases": [],
            "stop_type": "depot",
            "district": d.get("district"),
            "is_depot": True,
            "latitude": d.get("latitude"),
            "longitude": d.get("longitude"),
        }
    return recs


def read_api_key():
    key = os.environ.get("GEOAPIFY_API_KEY")
    if key:
        return key.strip()
    if os.path.exists(KEY_PATH):
        with open(KEY_PATH, encoding="utf-8") as f:
            return f.read().strip()
    raise SystemExit(
        "Geoapify API key not found. Provide GEOAPIFY_API_KEY or create "
        f"{KEY_PATH} (outside the dataset). Do NOT store it in the dataset."
    )


def haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# --------------------------------------------------------------------------- #
# Sample selection (representative, deterministic)
# --------------------------------------------------------------------------- #

def _spread_across_districts(records, k, rng):
    """Pick k records round-robin across districts (geographic spread)."""
    by_d = collections.defaultdict(list)
    for r in records:
        by_d[r.get("district") or "UNKNOWN"].append(r)
    for d in by_d:
        rng.shuffle(by_d[d])
    out, i = [], 0
    districts = sorted(by_d)
    while len(out) < k:
        added = False
        for d in districts:
            if i < len(by_d[d]):
                out.append(by_d[d][i])
                added = True
                if len(out) >= k:
                    break
        if not added:
            break
        i += 1
    return out


def select_sample(records, size, seed=20261202, min_per_type=8):
    """Stratified sample: proportional by stop_type (floored so every object
    type is represented), spread across districts within each stratum."""
    rng = random.Random(seed)
    by_type = collections.defaultdict(list)
    for r in records:
        by_type[r.get("stop_type") or "UNKNOWN"].append(r)
    total = len(records)
    alloc = {}
    for t, v in by_type.items():
        alloc[t] = min(len(v), max(min_per_type, round(size * len(v) / total)))
    # trim/expand to exactly `size`
    sample = []
    for t in sorted(by_type):
        sample.extend(_spread_across_districts(by_type[t], alloc[t], rng))
    rng.shuffle(sample)
    return sample[:size]


# --------------------------------------------------------------------------- #
# Geoapify calls
# --------------------------------------------------------------------------- #

class Usage:
    def __init__(self, max_requests):
        self.n = 0
        self.max = max_requests
        self.by_endpoint = collections.Counter()

    def add(self, endpoint):
        self.n += 1
        self.by_endpoint[endpoint] += 1
        if self.n > self.max:
            raise RuntimeError(f"request budget exceeded ({self.max})")

    def remaining_budget(self):
        return max(0, self.max - self.n)


def search_geocode(client, usage, api_key, name, district):
    text = f"{name}, {district}, Maharashtra, India"
    params = {
        "text": text, "filter": "countrycode:in", "format": "json",
        "limit": 5, "apiKey": api_key,
    }
    usage.add("geocode_search")
    res = client.request("GET", SEARCH_ENDPOINT, expect_json=True, params=params, timeout=25)
    if res.status != gag.STATUS_SUCCESS:
        return {"ok": False, "http_status": res.http_status, "error": res.error}
    results = []
    for r in (res.json_obj or {}).get("results", []):
        results.append({
            "name": r.get("name"),
            "result_type": r.get("result_type"),
            "latitude": r.get("lat"),
            "longitude": r.get("lon"),
            "state": r.get("state"),
            "state_code": r.get("state_code"),
            "state_district": r.get("state_district"),
            "county": r.get("county"),
            "city": r.get("city"),
            "place_id": r.get("place_id"),
            "datasource": r.get("datasource"),
        })
    return {"ok": True, "text": text, "results": results}


def places_near(client, usage, api_key, lat, lon, radius_m, limit=50):
    params = {
        "categories": "public_transport",
        "filter": f"circle:{lon},{lat},{radius_m}",
        "limit": limit, "apiKey": api_key,
    }
    usage.add("places")
    res = client.request("GET", PLACES_ENDPOINT, expect_json=True, params=params, timeout=25)
    if res.status != gag.STATUS_SUCCESS:
        return {"ok": False, "http_status": res.http_status, "error": res.error}
    return {"ok": True, "features": (res.json_obj or {}).get("features", [])}


def feature_from_place(props):
    """Reconstruct the pipeline feature shape from Places raw OSM tags."""
    raw = dict((props.get("datasource") or {}).get("raw") or {})
    if props.get("name") and not raw.get("name"):
        raw["name"] = props["name"]
    if props.get("operator") and not raw.get("operator"):
        raw["operator"] = props["operator"]
    osm_id = raw.get("osm_id")
    osm_t = OSM_TYPE_NAMES.get(raw.get("osm_type"), raw.get("osm_type"))
    return {
        "osm_type": osm_t,
        "osm_id": osm_id,
        "osm_key": f"{osm_t}/{osm_id}" if osm_id is not None else None,
        "latitude": props.get("lat"),
        "longitude": props.get("lon"),
        "tags": raw,
        "categories": props.get("categories"),
        "attribution": (props.get("datasource") or {}).get("attribution"),
        "license": (props.get("datasource") or {}).get("license"),
    }


# --------------------------------------------------------------------------- #
# Per-record pilot
# --------------------------------------------------------------------------- #

def pilot_one(client, usage, api_key, rec):
    out = {
        "stop_id": rec["stop_id"],
        "name_en": rec.get("name_en"),
        "name_mr": rec.get("name_mr"),
        "stop_type": rec.get("stop_type"),
        "district": rec.get("district"),
        "is_depot": bool(rec.get("is_depot")),
        "api_calls": 0,
        "search_result_types": [],
        "hint_source": None,
        "pilot_status": None,
        "matched_confidence": None,
        "disposition": None,
        "candidate": None,
        "rejections": [],
        "evidence": {},
        "notes": None,
    }
    before = usage.n

    # ---- step 1: geocoding search ---------------------------------------- #
    s = search_geocode(client, usage, api_key, (rec.get("name_en") or ""), rec.get("district") or "")
    if not s["ok"]:
        out["pilot_status"] = "provider_error"
        out["notes"] = f"search failed: {s.get('http_status')} {s.get('error')}"
        out["api_calls"] = usage.n - before
        return out
    results = s["results"]
    out["search_result_types"] = [r["result_type"] for r in results]

    if not results:
        out["pilot_status"] = "provider_no_match"
        out["disposition"] = "unresolved"
        out["notes"] = "provider responded; no candidate of any type"
        out["api_calls"] = usage.n - before
        return out

    # ---- state validation on all results --------------------------------- #
    bad_state = [r for r in results if (r.get("state_code") not in (None, "MH")
                                        and (r.get("state") or "").upper() != "MAHARASHTRA")]
    if bad_state:
        out["rejections"].append({"reason": "state_mismatch",
                                  "states": sorted({r.get("state") for r in bad_state})})

    in_mh = [r for r in results if (r.get("state") or "").upper() == "MAHARASHTRA"
             or r.get("state_code") == "MH"]
    # Settlement-centroid rejection: these are never accepted as a stop coordinate.
    # They may ONLY be reused as an approximate LOCATION HINT for a coverage
    # check; any resulting match still has to pass the full strict rules.
    facility_hits = [r for r in in_mh if r["result_type"] in FACILITY_TYPES]
    settlement_hits = [r for r in in_mh if r["result_type"] in SETTLEMENT_TYPES]
    if settlement_hits:
        out["rejections"].append({
            "reason": "settlement_centroid",
            "result_types": sorted({r["result_type"] for r in settlement_hits}),
            "names": [r["name"] for r in settlement_hits][:3],
        })

    # A facility candidate is preferred; otherwise fall back to a settlement as a
    # coarse location hint so we can still test Geoapify's mapped-object coverage.
    hints = facility_hits[:2] if facility_hits else settlement_hits[:2]
    out["hint_source"] = "facility" if facility_hits else ("settlement" if settlement_hits else None)
    if not hints:
        out["pilot_status"] = "provider_no_match"
        out["disposition"] = "unresolved"
        out["notes"] = "no Maharashtra candidate of any type returned"
        out["api_calls"] = usage.n - before
        return out

    # ---- step 2: object-type validation via Places API ------------------- #
    settlement_hint = not facility_hits
    radius = PLACES_RADIUS_SETTLEMENT_M if settlement_hint else PLACES_RADIUS_FACILITY_M
    max_dist = radius if settlement_hint else PLACES_MATCH_M
    all_feats = {}
    for r in hints:
        if usage.n - before >= 3:  # bounded per record (1 search + <=2 places)
            break
        p = places_near(client, usage, api_key, r["latitude"], r["longitude"], radius)
        if not p["ok"]:
            out["rejections"].append({"reason": "places_error",
                                      "http_status": p.get("http_status")})
            continue
        for f in p["features"]:
            props = f.get("properties") or {}
            if props.get("lat") is None or props.get("lon") is None:
                continue
            d = haversine_m(r["latitude"], r["longitude"], props["lat"], props["lon"])
            if d > max_dist:
                continue
            feat = feature_from_place(props)
            feat["_dist_m"] = round(d, 1)
            feat["_result_type"] = r["result_type"]
            feat["_state"] = r.get("state")
            feat["_state_district"] = r.get("state_district")
            key = feat["osm_key"] or f"anon/{props.get('place_id')}"
            all_feats[key] = feat

    if not all_feats:
        out["pilot_status"] = "no_mapped_transit_object"
        out["disposition"] = "unresolved"
        out["notes"] = "facility candidate found but no mapped transport object nearby"
        out["api_calls"] = usage.n - before
        return out

    # ---- strict matching (identical matcher to the pipeline) ------------- #
    conf, best, ev = gag.match_stop_against_features(rec, all_feats)
    out["evidence"]["nearby_objects"] = [
        {"osm_key": k, "osm_name": f["tags"].get("name"),
         "osm_class": gag.classify_osm_object(f["tags"]),
         "distance_from_hint_m": f.get("_dist_m"),
         "categories": f.get("categories")}
        for k, f in list(all_feats.items())[:15]
    ]

    # record what was rejected explicitly (railway / unrelated / pmpml / bbox)
    rejected = []
    for k, f in all_feats.items():
        cls = gag.classify_osm_object(f["tags"])
        if cls in gag.REJECTED_CLASSES:
            rejected.append({"osm_key": k, "osm_class": cls,
                             "osm_name": f["tags"].get("name")})
        elif not gag.operator_is_msrtc_compatible(f["tags"]):
            rejected.append({"osm_key": k, "osm_class": cls, "reason": "pmpml_operator"})
    if rejected:
        out["rejections"].append({"reason": "object_type_or_operator", "objects": rejected[:5]})

    # district validation on the chosen candidate
    district_ok = True
    if best is not None:
        cand_district = best.get("_state_district") or best.get("_state")
        district_ok = gag.district_matches(rec.get("district") or "", cand_district or "")
        out["evidence"]["district_check"] = {
            "expected": rec.get("district"),
            "provider_state_district": best.get("_state_district"),
            "provider_county": None,
            "district_matches": district_ok,
        }

    if conf == gag.CONF_UNRESOLVED:
        out["pilot_status"] = "no_match_after_validation"
        out["disposition"] = "unresolved"
        out["notes"] = "mapped objects exist nearby but none passed the strict name/type rules"
    elif conf == gag.CONF_AMBIGUOUS:
        out["pilot_status"] = "ambiguous"
        out["matched_confidence"] = conf
        out["disposition"] = "manual_review"
        out["evidence"]["ambiguity"] = ev
        out["notes"] = "multiple equally-plausible candidates - manual review required"
    elif not district_ok:
        out["pilot_status"] = "district_mismatch"
        out["matched_confidence"] = conf
        out["disposition"] = "rejected"
        out["notes"] = "candidate located in a different district - rejected"
    else:
        # positive result -> NEVER auto-promoted to verified
        out["pilot_status"] = "candidate"
        out["matched_confidence"] = conf
        out["disposition"] = "manual_review"
        out["candidate"] = {
            "osm_key": best["osm_key"],
            "osm_name": best["tags"].get("name"),
            "osm_class": gag.classify_osm_object(best["tags"]),
            "latitude": best["latitude"],
            "longitude": best["longitude"],
            "operator": best["tags"].get("operator"),
            "network": best["tags"].get("network"),
            "location_hint": out["hint_source"],
            "distance_from_hint_m": best.get("_dist_m"),
            "provider_state_district": best.get("_state_district"),
            "attribution": best.get("attribution"),
            "license": best.get("license"),
        }
        out["notes"] = "candidate - requires manual review before any promotion"

    out["evidence"]["matcher"] = ev
    out["evidence"]["n_mapped_objects"] = len(all_feats)
    out["api_calls"] = usage.n - before
    return out


# --------------------------------------------------------------------------- #
# Driver
# --------------------------------------------------------------------------- #

def run(sample_size, max_requests, limit=None, log=print):
    api_key = read_api_key()
    data = load_json(LOCAL_MATCHES)
    full = load_full_records()
    unresolved = []
    for r in data["results"]:
        if r["status"] != "no_match":
            continue
        # prefer the untrimmed source record so the matcher sees aliases too
        unresolved.append(full.get(r["stop_id"], r))
    log(f"unresolved (status=no_match) records available: {len(unresolved):,}")
    sample = select_sample(unresolved, sample_size)
    if limit:
        sample = sample[:limit]
    log(f"pilot sample: {len(sample)} records across "
        f"{len({r.get('district') for r in sample})} districts")

    usage = Usage(max_requests)
    limiter = gag.HostRateLimiter(default_interval=0.25)  # ~4 req/s (< 5/s limit)
    client = gag.HttpClient(limiter=limiter, max_retries=3)

    t0 = time.time()
    results = []
    for n, rec in enumerate(sample, 1):
        results.append(pilot_one(client, usage, api_key, rec))
        if n % 10 == 0:
            log(f"  {n}/{len(sample)}  calls={usage.n}  ({time.time()-t0:.0f}s)")

    by_status = collections.Counter(r["pilot_status"] for r in results)
    by_conf = collections.Counter(r["matched_confidence"] for r in results if r["matched_confidence"])
    by_disposition = collections.Counter(r["disposition"] for r in results)
    by_hint = collections.Counter(r.get("hint_source") for r in results if r.get("hint_source"))
    by_district = collections.defaultdict(collections.Counter)
    for r in results:
        by_district[r.get("district") or "UNKNOWN"][r["pilot_status"]] += 1

    summary = {
        "run_at": utc_stamp(),
        "provider": "Geoapify",
        "endpoints": {"geocode_search": SEARCH_ENDPOINT, "places": PLACES_ENDPOINT},
        "sample_size": len(results),
        "districts_covered": len({r.get("district") for r in results}),
        "by_status": dict(by_status),
        "by_confidence": dict(by_conf),
        "by_disposition": dict(by_disposition),
        "by_hint_source": dict(by_hint),
        "by_district": {k: dict(v) for k, v in sorted(by_district.items())},
        "api": {
            "requests_used": usage.n,
            "by_endpoint": dict(usage.by_endpoint),
            "free_plan_quota_per_day": 3000,
            "estimated_remaining_today": 3000 - usage.n,
            "note": "estimated_remaining assumes no other usage today on this key",
        },
        "attribution": {
            "data_source": "© OpenStreetMap contributors",
            "license": "Open Database License (ODbL) 1.0",
            "provider": "Powered by Geoapify",
        },
        "rules": [
            "district + state validation",
            "distinctive-token set-equality matching",
            "object-type validation (bus_station/bus_stop/platform/stop_position/depot only)",
            "railway-station rejection",
            "settlement-centroid rejection",
            "PMPML operator rejection",
            "no automatic promotion to verified",
        ],
    }
    os.makedirs(os.path.dirname(OUT_RESULTS), exist_ok=True)
    with open(OUT_RESULTS, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "results": results}, f, ensure_ascii=False, indent=1)
    log(json.dumps({k: summary[k] for k in
                    ("sample_size", "by_status", "by_confidence", "by_disposition")},
                   indent=1, ensure_ascii=False))
    log(f"api requests used: {usage.n}  (free daily quota 3000)")
    log(f"wrote {OUT_RESULTS}")
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample-size", type=int, default=100)
    ap.add_argument("--max-requests", type=int, default=400)
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args(argv)
    run(args.sample_size, args.max_requests, args.limit)


if __name__ == "__main__":
    main()
