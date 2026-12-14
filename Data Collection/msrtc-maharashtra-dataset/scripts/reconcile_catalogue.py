#!/usr/bin/env python3
"""
Reconciliation of the MSRTC catalogue (routes, stops/facilities, services, fares).

Read-only. Inspects the existing json/ dataset and prints a structured digest.
It does NOT modify any source file; the only writes are optional (--json).

Usage:
    python3 scripts/reconcile_catalogue.py               # print all sections
    python3 scripts/reconcile_catalogue.py routes        # one section
    python3 scripts/reconcile_catalogue.py all --json reports/reconciliation_digest.json

Sections: routes | stops | facilities | services | fares | integrity
"""

import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.dirname(HERE)


def load(name):
    with open(f"{DATASET}/json/{name}.json", encoding="utf-8") as fh:
        return json.load(fh)


def norm(s):
    """Normalise a place name for duplicate detection (keep Devanagari)."""
    s = (s or "").upper()
    s = re.sub(r"[^0-9A-Z\u0900-\u097F]+", " ", s)
    return " ".join(s.split())


def pct(a, b):
    return f"{100.0 * a / b:.1f}%" if b else "n/a"


# --------------------------------------------------------------------------- #
def routes_section(R):
    routes = load("routes")
    stops = {s["stop_id"]: s for s in load("stops")}
    rs = load("route_stops")

    R["routes_total"] = len(routes)
    R["by_completeness"] = dict(Counter(r.get("completeness_status") for r in routes))
    R["by_type"] = dict(Counter(r.get("route_type") for r in routes))
    R["by_operator"] = dict(Counter(r.get("operator") for r in routes))
    R["by_verification"] = dict(Counter(r.get("verification_status") for r in routes))
    R["crosses_state"] = sum(1 for r in routes if r.get("crosses_state_boundary"))
    R["missing_distance"] = sum(1 for r in routes if not r.get("route_distance_km"))
    R["missing_duration"] = sum(1 for r in routes if not r.get("estimated_duration"))
    R["missing_via"] = sum(1 for r in routes if not r.get("via_stops_text"))
    R["missing_districts_traversed"] = sum(1 for r in routes if not r.get("districts_traversed"))

    # ordered-sequence integrity
    bad_seq = 0
    for rid, rows in _by_route(rs).items():
        seqs = [x.get("stop_sequence") for x in rows]
        if sorted(s for s in seqs if s is not None) != list(range(1, len(rows) + 1)):
            bad_seq += 1
    R["routes_with_noncontiguous_sequence"] = bad_seq

    # duplicate O-D pairs (candidates for review, NOT auto-merged)
    pairs = defaultdict(list)
    for r in routes:
        pairs[(norm(r["origin_name"]), norm(r["destination_name"]))].append(r["route_id"])
    dup = {k: v for k, v in pairs.items() if len(v) > 1}
    R["distinct_od_pairs"] = len(pairs)
    R["od_pairs_with_multiple_routes"] = len(dup)
    R["routes_in_dup_od_pairs"] = sum(len(v) for v in dup.values())

    # origin/destination name vs referenced stop name (compare against EN + MR + official)
    mism = 0
    for r in routes:
        for side in ("origin", "destination"):
            st = stops.get(r.get(f"{side}_stop_id"))
            nm = norm(r.get(f"{side}_name"))
            if not st or not nm:
                continue
            cands = [norm(st.get(k)) for k in ("name_en", "name_mr", "official_name")]
            cands = [c for c in cands if c]
            if cands and not any(nm in c or c in nm for c in cands):
                mism += 1
                break
    R["od_name_stop_mismatch"] = mism
    return R


def stops_section(R):
    stops = load("stops")
    R["stops_total"] = len(stops)
    R["by_stop_type"] = dict(Counter(s.get("stop_type") for s in stops))
    R["by_state"] = dict(Counter(s.get("state") for s in stops))
    R["by_verification"] = dict(Counter(s.get("verification_status") for s in stops))
    R["null_district"] = sum(1 for s in stops if not s.get("district"))
    R["null_taluka"] = sum(1 for s in stops if not s.get("taluka"))
    R["with_coordinates"] = sum(1 for s in stops if s.get("latitude") is not None)
    R["manual_review"] = sum(1 for s in stops if s.get("manual_review"))
    R["merged_from_any"] = sum(1 for s in stops if s.get("merged_from"))
    # name collisions (same normalised name, different ids) -> review, not merge
    byname = defaultdict(set)
    for s in stops:
        byname[norm(s.get("name_en") or s.get("official_name"))].add(s["stop_id"])
    coll = {k: v for k, v in byname.items() if len(v) > 1 and k}
    R["name_collision_groups"] = len(coll)
    R["stops_in_collision_groups"] = sum(len(v) for v in coll.values())
    return R


def facilities_section(R):
    depots = load("depots")
    stops = load("stops")
    R["depots_total"] = len(depots)
    R["depots_with_coords"] = sum(1 for d in depots if d.get("latitude") is not None)
    R["depot_stops_in_stops"] = sum(1 for s in stops if s.get("is_depot"))
    R["depot_district_null"] = sum(1 for d in depots if not d.get("district"))
    R["depots_by_division"] = dict(Counter(d.get("division") for d in depots))
    # official-source facility-count discrepancy (documented, not forced)
    R["official_counts_note"] = (
        "Official documents report differing facility counts "
        "(568/597/607 stations; 250 vs ~607 depots; 3,639/4,150 shelters) — "
        "likely different dates/definitions. Dataset is not forced to match any."
    )
    return R


def services_section(R):
    svc = load("services")
    routes = {r["route_id"]: r for r in load("routes")}
    R["services_total"] = len(svc)
    R["by_category"] = dict(Counter(s.get("service_category") for s in svc))
    R["by_verification"] = dict(Counter(s.get("verification_status") for s in svc))
    R["by_schedule_type"] = dict(Counter(s.get("schedule_type") for s in svc))
    R["routes_with_services"] = len({s["route_id"] for s in svc})
    R["departure_time_present"] = sum(1 for s in svc if s.get("departure_time"))
    R["arrival_time_present"] = sum(1 for s in svc if s.get("arrival_time"))
    R["operating_days_present"] = sum(1 for s in svc if s.get("operating_days"))
    R["fare_present"] = sum(1 for s in svc if s.get("fare") is not None)
    # time format check
    bad = 0
    for s in svc:
        for f in ("departure_time", "arrival_time"):
            t = s.get(f)
            if t and not re.fullmatch(r"\d{1,2}:\d{2}", t):
                bad += 1
    R["bad_time_format"] = bad
    comp = [r for r in routes.values() if r.get("completeness_status") == "complete_verified"]
    svc_routes = {s["route_id"] for s in svc}
    R["complete_routes"] = len(comp)
    R["complete_routes_with_services"] = sum(1 for r in comp if r["route_id"] in svc_routes)
    # duplicate services
    seen = Counter((s["route_id"], s.get("service_no"), s.get("departure_time")) for s in svc)
    R["duplicate_service_keys"] = sum(1 for v in seen.values() if v > 1)
    return R


def fares_section(R):
    fares = load("fares")
    R["fares_total"] = len(fares)
    R["by_category"] = dict(Counter(f.get("service_category") for f in fares))
    R["by_currency"] = dict(Counter(f.get("currency") for f in fares))
    R["by_verification"] = dict(Counter(f.get("verification_status") for f in fares))
    bad = sum(1 for f in fares if not isinstance(f.get("adult_fare"), (int, float)) or f.get("adult_fare") <= 0)
    R["invalid_adult_fare"] = bad
    R["routes_with_fares"] = len({f["route_id"] for f in fares})
    R["with_effective_date"] = sum(1 for f in fares if f.get("validity_period") or f.get("observation_date"))
    return R


def integrity_section(R):
    stops = {s["stop_id"] for s in load("stops")}
    routes = {r["route_id"] for r in load("routes")}
    rs = load("route_stops")
    svc = load("services")
    fares = load("fares")
    R["route_stops_missing_stop"] = sum(1 for x in rs if x["stop_id"] not in stops)
    R["route_stops_missing_route"] = sum(1 for x in rs if x["route_id"] not in routes)
    R["services_missing_route"] = sum(1 for x in svc if x["route_id"] not in routes)
    R["fares_missing_route"] = sum(1 for x in fares if x["route_id"] not in routes)
    R["dup_stop_ids"] = _dups(load("stops"), "stop_id")
    R["dup_route_ids"] = _dups(load("routes"), "route_id")
    R["dup_service_ids"] = _dups(svc, "service_id")
    R["dup_fare_ids"] = _dups(fares, "fare_id")
    return R


def _by_route(rs):
    out = defaultdict(list)
    for x in rs:
        out[x["route_id"]].append(x)
    return out


def _dups(rows, key):
    c = Counter(r[key] for r in rows)
    return sum(1 for v in c.values() if v > 1)


SECTIONS = {
    "routes": routes_section,
    "stops": stops_section,
    "facilities": facilities_section,
    "services": services_section,
    "fares": fares_section,
    "integrity": integrity_section,
}


def main(argv):
    want = argv[1] if len(argv) > 1 and not argv[1].startswith("-") else "all"
    out_json = None
    if "--json" in argv:
        out_json = argv[argv.index("--json") + 1]
    result = {}
    names = list(SECTIONS) if want == "all" else [want]
    for name in names:
        result[name] = SECTIONS[name]({})
        print(f"\n===== {name.upper()} =====")
        for k, v in result[name].items():
            if isinstance(v, dict) and len(v) > 12:
                v = dict(sorted(v.items(), key=lambda x: -x[1])[:12])
            print(f"  {k}: {v}")
    if out_json:
        with open(out_json, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2, ensure_ascii=False)
        print(f"\n[digest written] {out_json}")


if __name__ == "__main__":
    main(sys.argv)
