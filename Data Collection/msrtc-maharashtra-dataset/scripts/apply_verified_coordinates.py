#!/usr/bin/env python3
"""
Phase 3 — persist ACCEPTED local-OSM stop coordinates into the structured catalogue.

What this does
--------------
Reads the corrected local-matching output
(`raw/geographic/local_matches_final_candidate.json`) and writes the coordinates of
records that are BOTH `status == "success"` AND `confidence == "verified"` AND NOT
quarantined into `json/stops.json` (and the matching `csv/stops.csv`).

Rules honoured
--------------
* Only VERIFIED, NON-QUARANTINED matches are written. `high_confidence_candidate`,
  `low_confidence_candidate`, `ambiguous` and `unresolved` records are NOT written.
* The 23 quarantined records are never reintroduced.
* The record's overall `verification_status` is NEVER changed — the coordinate
  provenance is recorded in the coordinate_* fields only.
* Depot targets (`is_depot == True`) are deliberately NOT written back into
  `json/depots.json` (an OSM *bus-stand* match does not establish *depot* identity,
  which is the documented 2026-12-02 audit policy). They are exported separately as a
  provisional derived layer by `scripts/export_geojson.py`.
* Originals are backed up to `checkpoints/phase3/` before any write.

Usage
-----
    python3 scripts/apply_verified_coordinates.py            # dry-run (no writes)
    python3 scripts/apply_verified_coordinates.py --apply    # perform the write-back
"""

import csv
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.dirname(HERE)
JSON_DIR = f"{DATASET}/json"
CSV_DIR = f"{DATASET}/csv"
RAW_GEO = f"{DATASET}/raw/geographic"
CKPT = f"{DATASET}/checkpoints/phase3"

MATCHES = f"{RAW_GEO}/local_matches_final_candidate.json"
OSM_LOCAL_SOURCE = "SRC_OSM_OSM_PBF_LOCAL"

# A new source id is required because the verified matches cite
# coordinate_source="SRC_OSM_OSM_PBF_LOCAL", which had no entry in sources.json.
OSM_LOCAL_SOURCE_ENTRY = {
    "source_id": OSM_LOCAL_SOURCE,
    "source_name": "Local Maharashtra OpenStreetMap (OSM PBF extract)",
    "source_type": "openstreetmap_extract",
    "organization": "OpenStreetMap contributors",
    "source_url": "https://download.geofabrik.de/asia/india/maharashtra-latest.osm.pbf",
    "document_title": "Maharashtra OSM extract — bus stops / bus stations / depots",
    "publication_date": None,
    "access_date": "2026-12-02",
    "page_number": None,
    "relevant_section": "raw/geographic/osm_features_local.json (5,454 features + 494 relations)",
    "license_or_usage_notes": "OpenStreetMap ODbL. Used for geographic context only — "
                             "an OSM match does NOT confirm official MSRTC facility status.",
    "reliability_level": "tier_3_geographic",
    "access_status": "accessible_parsed",
    "notes": "Offline extract used by the local matcher (no live network calls). "
             "Coordinates derived here are 'osm_derived', not official MSRTC geometry.",
}


def norm_note_append(rec, line):
    prev = rec.get("notes") or ""
    if line in prev:
        return
    rec["notes"] = (prev + (" " if prev else "") + line).strip()


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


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


def csv_fieldnames(path):
    with open(path, encoding="utf-8") as fh:
        return next(csv.reader(fh))


def accepted(match):
    return (
        match.get("status") == "success"
        and match.get("confidence") == "verified"
        and not match.get("quarantined")
        and match.get("latitude") is not None
    )


def main(argv):
    apply = "--apply" in argv
    matches = load(MATCHES)["results"]

    verified = [m for m in matches if accepted(m)]
    stop_matches = [m for m in verified if not m.get("is_depot")]
    depot_matches = [m for m in verified if m.get("is_depot")]

    stops = load(f"{JSON_DIR}/stops.json")
    by_id = {s["stop_id"]: s for s in stops}

    written, already, missing = 0, 0, []
    for m in stop_matches:
        sid = m["stop_id"]
        rec = by_id.get(sid)
        if rec is None:
            missing.append(sid)
            continue
        if rec.get("latitude") is not None and rec.get("coordinate_verification_status") == "verified_local_osm_name_match":
            already += 1
            continue
        if apply:
            rec["latitude"] = m["latitude"]
            rec["longitude"] = m["longitude"]
            rec["coordinate_source"] = OSM_LOCAL_SOURCE
            rec["coordinate_accuracy"] = "osm_derived"
            rec["coordinate_verification_status"] = "verified_local_osm_name_match"
            rec["osm_id"] = m.get("matched_osm_key")
            norm_note_append(
                rec,
                f"Coordinate (lat {m['latitude']}, lon {m['longitude']}) from local OSM "
                f"name match {m.get('matched_osm_key')} ('{m.get('matched_name')}') on "
                f"2026-12-02 (Phase 3 write-back); osm_derived, not official MSRTC geometry.",
            )
        written += 1

    print("=== apply_verified_coordinates ===")
    print(f"mode                : {'APPLY' if apply else 'DRY-RUN (no writes)'}")
    print(f"verified matches    : {len(verified)}  (stops {len(stop_matches)} / depots {len(depot_matches)})")
    print(f"stops to write      : {written}")
    print(f"stops already set   : {already}")
    print(f"stop ids not found  : {len(missing)} {missing[:5]}")
    print(f"depot targets held  : {len(depot_matches)} (NOT written — provisional export only)")

    if not apply:
        print("\n(dry-run; re-run with --apply to persist)")
        return 0

    os.makedirs(CKPT, exist_ok=True)
    for name in ("json/stops.json", "csv/stops.csv", "json/sources.json", "csv/sources.csv"):
        src = f"{DATASET}/{name}"
        if os.path.exists(src):
            shutil.copy2(src, f"{CKPT}/{os.path.basename(name)}")

    save(f"{JSON_DIR}/stops.json", stops)
    write_csv(f"{CSV_DIR}/stops.csv", stops, csv_fieldnames(f"{CSV_DIR}/stops.csv"))

    # register the missing source id referenced by the coordinate write-back
    sources = load(f"{JSON_DIR}/sources.json")
    if OSM_LOCAL_SOURCE not in {s["source_id"] for s in sources}:
        sources.append(OSM_LOCAL_SOURCE_ENTRY)
        save(f"{JSON_DIR}/sources.json", sources)
        write_csv(f"{CSV_DIR}/sources.csv", sources, csv_fieldnames(f"{CSV_DIR}/sources.csv"))
        print(f"registered new source: {OSM_LOCAL_SOURCE} ({len(sources)} sources)")
    else:
        print(f"source {OSM_LOCAL_SOURCE} already present")

    log = {
        "phase": 3,
        "affected": "json/stops.json, csv/stops.csv, json/sources.json, csv/sources.csv",
        "backup_dir": "checkpoints/phase3/",
        "stops_coordinates_written": written,
        "stops_already_set": already,
        "stop_ids_not_found": missing,
        "depots_written": 0,
        "depots_held_provisional": sorted(m["stop_id"] for m in depot_matches),
        "rule": "only status=success AND confidence=verified AND not quarantined",
    }
    with open(f"{CKPT}/apply_verified_coordinates_log.json", "w", encoding="utf-8") as fh:
        json.dump(log, fh, ensure_ascii=False, indent=2)
    print(f"\n[written] stops.json / stops.csv / sources.json / sources.csv")
    print(f"[backup]  {CKPT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
