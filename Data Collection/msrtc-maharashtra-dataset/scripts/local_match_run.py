#!/usr/bin/env python3
"""
Statewide LOCAL OSM matching for the priority set (approval §1).

Scope: all priority stops without coordinates (endpoints / complete_verified
route stops / bus_stations) plus all depots -- i.e. the 5,173-record set -- matched
against the LOCAL Maharashtra OSM index. NO network requests are made.

Guarantees
----------
* Uses the SAME, un-weakened matcher as the pipeline
  (`geocode_and_geometry.match_stop_against_features` + `entry_from_match`).
* Existing terminal results (`success`, `manual_review`) in the geocoding cache
  are preserved verbatim; only fresh/no-match entries are (re)written.
* Candidates stay labelled (`high_confidence_candidate` / `low_confidence_candidate`)
  and are excluded from verified geometry by `build_verified_stop_coords`.
* Writes a dedicated results file with full evidence so candidates and verified
  coordinates can be audited separately.
* A timestamped backup of the cache is made before any write.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime, timezone

DATASET = "/run/media/lordsk/DriveX/Smart MSRTC/Data Collection/msrtc-maharashtra-dataset"
sys.path.insert(0, f"{DATASET}/scripts")
import geocode_and_geometry as gag  # noqa: E402

J = f"{DATASET}/json"
FEATURES_LOCAL = f"{DATASET}/raw/geographic/osm_features_local.json"
OUT_RESULTS = f"{DATASET}/raw/geographic/local_osm_matches.json"
TOKEN_RE = re.compile(r"[A-Za-z0-9]{3,}")


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def utc_stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def stop_like_from_depot(d):
    return {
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


def build_targets():
    stops = load(f"{J}/stops.json")
    routes = load(f"{J}/routes.json")
    rs = load(f"{J}/route_stops.json")
    depots = load(f"{J}/depots.json")

    eps = {r["origin_stop_id"] for r in routes} | {r["destination_stop_id"] for r in routes}
    comp_rids = {r["route_id"] for r in routes if r.get("completeness_status") == "complete_verified"}
    comp_sids = {x["stop_id"] for x in rs if x["route_id"] in comp_rids}

    prio = [s for s in stops
            if s.get("latitude") is None
            and (s["stop_id"] in eps or s["stop_id"] in comp_sids
                 or s.get("stop_type") == "bus_station")]
    depot_recs = [stop_like_from_depot(d) for d in depots]
    return prio, depot_recs


def _tokens(text):
    return set(TOKEN_RE.findall((text or "").upper()))


def stop_tokens(rec):
    t = set()
    for v in [rec.get("name_en"), rec.get("official_name"), rec.get("name_mr")]:
        t |= _tokens(v)
    for a in (rec.get("aliases") or []):
        t |= _tokens(a)
    return t


def feat_tokens(feat):
    tags = feat.get("tags") or {}
    t = set()
    for k in ("name", "name:en", "name:mr"):
        t |= _tokens(tags.get(k))
    return t


def build_token_index(features):
    """token -> [feature keys]. A feature with zero shared tokens cannot score
    overlap >= 0.5, so this prefilter never changes the matcher's decisions."""
    idx = collections.defaultdict(list)
    for key, feat in features.items():
        for tok in feat_tokens(feat):
            idx[tok].append(key)
    return idx


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--no-cache-write", action="store_true")
    args = ap.parse_args(argv)

    feats = load(FEATURES_LOCAL)["features"]
    print(f"local index features: {len(feats):,}")
    prio, depots = build_targets()
    targets = prio + depots
    if args.limit:
        targets = targets[:args.limit]
    print(f"targets: {len(targets):,} (priority stops {len(prio):,} + depots {len(depots):,})")

    idx = build_token_index(feats)
    t0 = time.time()
    results = []
    for n, rec in enumerate(targets, 1):
        stoks = stop_tokens(rec)
        cand_keys = set()
        for tok in stoks:
            cand_keys.update(idx.get(tok, ()))
        if cand_keys:
            sub = {k: feats[k] for k in cand_keys}
            conf, feat, ev = gag.match_stop_against_features(rec, sub)
        else:
            conf, feat, ev = gag.CONF_UNRESOLVED, None, {}
        entry = gag.entry_from_match(rec, conf, feat, ev, "osm_pbf_local")
        results.append({
            "stop_id": rec["stop_id"],
            "name_en": rec.get("name_en"),
            "name_mr": rec.get("name_mr"),
            "stop_type": rec.get("stop_type"),
            "district": rec.get("district"),
            "is_depot": bool(rec.get("is_depot")),
            "status": entry["status"],
            "confidence": entry.get("confidence"),
            "matched_osm_key": entry.get("osm_id"),
            "matched_name": (entry.get("evidence") or {}).get("osm_name"),
            "matched_class": (entry.get("evidence") or {}).get("osm_class"),
            "operator": (entry.get("evidence") or {}).get("operator"),
            "latitude": entry.get("latitude"),
            "longitude": entry.get("longitude"),
            "evidence": entry.get("evidence") or {},
            "entry": entry,
        })
        if n % 500 == 0:
            print(f"  matched {n:,}/{len(targets):,}  ({time.time()-t0:.1f}s)")

    print(f"matching done in {time.time()-t0:.1f}s")

    # ------------------------- merge into cache ---------------------------- #
    cache = gag.load_json(gag.CACHE_PATH, {})
    backup = f"{gag.CACHE_PATH}.backup-{utc_stamp()}.json"
    if not args.no_cache_write:
        shutil.copy2(gag.CACHE_PATH, backup)
        print(f"cache backup: {backup}")

    preserved = written = 0
    for r in results:
        sid = r["stop_id"]
        existing = cache.get(sid)
        if isinstance(existing, dict) and existing.get("status") in (gag.STATUS_SUCCESS,
                                                                   gag.STATUS_MANUAL_REVIEW):
            preserved += 1
            continue
        if not args.no_cache_write:
            cache[sid] = r["entry"]
        written += 1
    if not args.no_cache_write:
        gag.atomic_write_json(gag.CACHE_PATH, cache)
    print(f"cache: written={written:,} preserved_existing={preserved:,} total={len(cache):,}")

    # ------------------------------ outputs -------------------------------- #
    by_status = collections.Counter(r["status"] for r in results)
    by_conf = collections.Counter(r["confidence"] for r in results)
    by_district = collections.defaultdict(collections.Counter)
    for r in results:
        by_district[r.get("district") or "UNKNOWN"][r["status"]] += 1
    by_type = collections.defaultdict(collections.Counter)
    for r in results:
        by_type[r.get("stop_type") or "UNKNOWN"][r["status"]] += 1

    summary = {
        "run_at": utc_stamp(),
        "targets": len(results),
        "priority_stops": len([r for r in results if not r["is_depot"]]),
        "depots": len([r for r in results if r["is_depot"]]),
        "by_status": dict(by_status),
        "by_confidence": dict(by_conf),
        "by_type": {k: dict(v) for k, v in by_type.items()},
        "by_district": {k: dict(v) for k, v in sorted(by_district.items())},
        "cache_written": written,
        "cache_preserved": preserved,
        "network": False,
    }
    os.makedirs(os.path.dirname(OUT_RESULTS), exist_ok=True)
    with open(OUT_RESULTS, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "results": results}, f, ensure_ascii=False)
    print(json.dumps({k: summary[k] for k in
                      ("targets", "priority_stops", "depots", "by_status", "by_confidence")},
                     indent=1, ensure_ascii=False))
    print(f"wrote {OUT_RESULTS}")
    return summary


if __name__ == "__main__":
    main()
