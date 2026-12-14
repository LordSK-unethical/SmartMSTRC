#!/usr/bin/env python3
"""
Corrected local OSM matching run (data-quality repair, section 4).

Re-runs the LOCAL OSM matcher over the exact same 5,173-record target set used
by `local_match_run.py`, but:

  * uses whatever matcher is currently in `geocode_and_geometry`
    (run it before the repair for a baseline, after the repair for the
     corrected output);
  * uses a UNICODE-aware candidate prefilter (Devanagari tokens included) so
    the prefilter can never hide a legitimate Marathi-name match;
  * writes ONLY to the requested --output file;
  * NEVER writes the geocoding cache, the original results file, or any source
    JSON / backup (strict boundary, section 6).

This keeps the before/after comparison honest: the only thing that changes
between a baseline run and a corrected run is the matcher logic itself.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import time
from datetime import datetime, timezone

DATASET = "/run/media/lordsk/DriveX/Smart MSRTC/Data Collection/msrtc-maharashtra-dataset"
sys.path.insert(0, f"{DATASET}/scripts")
import geocode_and_geometry as gag  # noqa: E402
import local_match_run as lmr      # noqa: E402  (reuse build_targets)

FEATURES_LOCAL = f"{DATASET}/raw/geographic/osm_features_local.json"
DEFAULT_OUTPUT = f"{DATASET}/raw/geographic/local_osm_matches_corrected.json"


def utc_stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def feat_tokens(feat):
    """Unicode-aware distinctive token set for an OSM feature."""
    tags = feat.get("tags") or {}
    t = set()
    for k in ("name", "name:en", "name:mr"):
        t |= set(gag.name_tokens(gag.normalize_name(tags.get(k) or "")))
    return t


def stop_query_tokens(rec):
    """All non-generic tokens used to look up candidate features."""
    t = set()
    for v in (rec.get("name_en") or "", rec.get("name_mr") or "", rec.get("official_name") or ""):
        t |= set(gag.name_tokens(gag.clean_query_name(v)))
    return t


def build_token_index(features):
    idx = collections.defaultdict(list)
    for key, feat in features.items():
        for tok in feat_tokens(feat):
            idx[tok].append(key)
    return idx


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", default=DEFAULT_OUTPUT)
    ap.add_argument("--label", default="corrected")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args(argv)

    feats = lmr.load(FEATURES_LOCAL)["features"]
    print(f"local index features: {len(feats):,}")
    prio, depots = lmr.build_targets()
    targets = prio + depots
    if args.limit:
        targets = targets[:args.limit]
    print(f"targets: {len(targets):,} (priority stops {len(prio):,} + depots {len(depots):,})")

    idx = build_token_index(feats)
    t0 = time.time()
    results = []
    for n, rec in enumerate(targets, 1):
        cand_keys = set()
        for tok in stop_query_tokens(rec):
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
        if n % 1000 == 0:
            print(f"  matched {n:,}/{len(targets):,}  ({time.time()-t0:.1f}s)")

    print(f"matching done in {time.time()-t0:.1f}s")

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
        "label": args.label,
        "targets": len(results),
        "priority_stops": len([r for r in results if not r["is_depot"]]),
        "depots": len([r for r in results if r["is_depot"]]),
        "by_status": dict(by_status),
        "by_confidence": dict(by_conf),
        "by_type": {k: dict(v) for k, v in by_type.items()},
        "by_district": {k: dict(v) for k, v in sorted(by_district.items())},
        "network": False,
        "cache_written": False,
    }
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "results": results}, f, ensure_ascii=False)
    print(json.dumps({k: summary[k] for k in
                      ("targets", "by_status", "by_confidence")}, indent=1, ensure_ascii=False))
    print(f"wrote {args.output}")
    return summary


if __name__ == "__main__":
    main()
