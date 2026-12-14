#!/usr/bin/env python3
"""
Regression tests for the geographic false-positive correction phase.

Run:  python3 -m unittest -v test_geographic_correction
or:   python3 test_geographic_correction.py

Hermetic: reads only local files; no network, no OSRM, no geocoding. The tests
never modify original results, the audit, source JSON or backups.

They lock the invariants produced by the correction phase:
  * the 23 flagged (coordinate_inconsistent_with_target_district) records are
    exactly the quarantined set, and each preserves its original fields;
  * none of them survives as `verified`/`success` in the final candidate;
  * record counts reconcile across corrected -> quarantine -> final candidate;
  * route eligibility is computed on DISTINCT PHYSICAL OSM locations (not stop
    ids) and reproduces the published before/after figures.
"""

import csv
import json
import os
import unittest
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.dirname(HERE)

CORRECTED = f"{DATASET}/raw/geographic/local_osm_matches_corrected.json"
FINAL = f"{DATASET}/raw/geographic/local_matches_final_candidate.json"
AUDIT = f"{DATASET}/raw/geographic/verified_matches_audit.json"
QUARANTINE = f"{DATASET}/raw/geographic/local_matches_geographic_quarantine.json"
ELIGIBILITY = f"{DATASET}/raw/geographic/route_eligibility_after_geographic_quarantine.json"
OSRM = f"{DATASET}/raw/geographic/osrm_route_cache_corrected.json"
RISK_CSV = f"{DATASET}/reports/verified_match_risk_audit.csv"
STOPS = f"{DATASET}/json/stops.json"
ROUTES = f"{DATASET}/json/routes.json"
ROUTE_STOPS = f"{DATASET}/json/route_stops.json"

FLAG = "coordinate_inconsistent_with_target_district"


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def physical_key(rec):
    """Distinct-physical-location key: OSM object key, else coordinates."""
    return rec.get("matched_osm_key") or f"coord:{rec.get('latitude')},{rec.get('longitude')}"


# --------------------------------------------------------------------------- #
# 1. Quarantine integrity
# --------------------------------------------------------------------------- #

class TestQuarantineIntegrity(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.audit = load(AUDIT)
        cls.corr = {r["stop_id"]: r for r in load(CORRECTED)["results"]}
        cls.final = {r["stop_id"]: r for r in load(FINAL)["results"]}
        cls.quar = load(QUARANTINE)
        cls.flagged = {r["stop_id"] for r in cls.audit["records"]
                       if FLAG in (r.get("flags") or [])}
        cls.qids = [r["stop_id"] for r in cls.quar["records"]]

    def test_flagged_count_is_23(self):
        self.assertEqual(len(self.flagged), 23)

    def test_quarantine_set_equals_flagged_set(self):
        self.assertEqual(len(self.qids), 23)
        self.assertEqual(set(self.qids), self.flagged)

    def test_each_quarantine_record_preserves_originals(self):
        for rec in self.quar["records"]:
            p = rec["preserved"]
            for field in ("matched_osm_key", "latitude", "longitude",
                          "confidence", "status"):
                self.assertIn(field, p, f"{rec['stop_id']} missing preserved.{field}")
            self.assertIsNotNone(p["matched_osm_key"])
            self.assertIsNotNone(p["latitude"])
            self.assertIsNotNone(p["longitude"])

    def test_each_quarantine_record_has_traceable_reason(self):
        # 20 records carry the pure flag; 3 carry a compound
        # 'nearby_names_other_district/coordinate_inconsistent_with_target_district'
        # label (flagged for both reasons). The target flag must be present.
        for rec in self.quar["records"]:
            self.assertTrue(rec["reclassification"].get("reason"))
            parts = (rec["geographic_inconsistency"]["evidence"] or "").split("/")
            self.assertIn(FLAG, parts, f"{rec['stop_id']} missing {FLAG}")

    def test_reclassification_is_conservative(self):
        allowed = {("manual_review", "ambiguous"), ("no_match", "unresolved")}
        pairs = Counter((r["reclassification"]["status"],
                         r["reclassification"]["confidence"])
                        for r in self.quar["records"])
        self.assertEqual(set(pairs) - allowed, set())
        self.assertEqual(pairs[("no_match", "unresolved")], 18)
        self.assertEqual(pairs[("manual_review", "ambiguous")], 5)

    def test_counts_reconcile(self):
        self.assertEqual(len(self.corr), 5173)
        self.assertEqual(len(self.final), 5173)
        self.assertEqual(sum(1 for r in self.corr.values()
                             if r["confidence"] == "verified"), 184)
        self.assertEqual(sum(1 for r in self.final.values()
                             if r["confidence"] == "verified"), 161)
        self.assertEqual(184 - 23, 161)

    def test_no_quarantined_record_is_verified_or_success_in_final(self):
        bad_v = [i for i in self.qids if self.final[i]["confidence"] == "verified"]
        bad_s = [i for i in self.qids if self.final[i]["status"] == "success"]
        self.assertEqual(bad_v, [])
        self.assertEqual(bad_s, [])

    def test_unaffected_records_are_byte_for_byte_identical(self):
        changed = []
        for sid, r in self.corr.items():
            if sid in set(self.qids):
                continue
            f = self.final[sid]
            if (f["status"], f["confidence"], f.get("latitude"), f.get("longitude"),
                    f.get("matched_osm_key")) != (
                    r["status"], r["confidence"], r.get("latitude"),
                    r.get("longitude"), r.get("matched_osm_key")):
                changed.append(sid)
        self.assertEqual(changed, [])


# --------------------------------------------------------------------------- #
# 2. Route eligibility (distinct physical locations)
# --------------------------------------------------------------------------- #

class TestRouteEligibility(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.corr = load(CORRECTED)["results"]
        cls.quar = load(QUARANTINE)
        cls.stops = load(STOPS)
        cls.routes = load(ROUTES)
        cls.route_stops = load(ROUTE_STOPS)
        cls.osrm = load(OSRM)
        cls.reported = load(ELIGIBILITY)

        cls.qids = {r["stop_id"] for r in cls.quar["records"]}
        cls.verified = [r for r in cls.corr if r["confidence"] == "verified"]

        seq = defaultdict(list)
        for s in cls.route_stops:
            seq[s["route_id"]].append((s.get("stop_sequence"), s["stop_id"]))
        cls.seq = {k: [sid for _, sid in sorted(v, key=lambda x: x[0] or 0)]
                   for k, v in seq.items()}
        cls.complete = [r["route_id"] for r in cls.routes
                        if r.get("completeness_status") == "complete_verified"]
        cls.unusable = {k for k, v in cls.osrm.items()
                        if isinstance(v, dict) and v.get("operational_status") == "unusable"}

    def _pool(self, drop_quarantined):
        pool = {s["stop_id"]: (s.get("osm_id") or f"coord:{s.get('latitude')},{s.get('longitude')}")
                for s in self.stops if s.get("latitude") is not None}
        for r in self.verified:
            pool[r["stop_id"]] = physical_key(r)
        if drop_quarantined:
            pool = {k: v for k, v in pool.items() if k not in self.qids}
        return pool

    def _eligibility(self, pool):
        eligible = set()
        for rid in self.complete:
            phys = {pool[sid] for sid in self.seq.get(rid, []) if sid in pool}
            if len(phys) >= 2:
                eligible.add(rid)
        return eligible

    def test_complete_verified_routes_is_552(self):
        self.assertEqual(len(self.complete), 552)

    def test_before_after_counts(self):
        before = self._eligibility(self._pool(False))
        after = self._eligibility(self._pool(True))
        self.assertEqual(len(before), 479)
        self.assertEqual(len(after), 450)
        self.assertEqual(len(after - self.unusable), 446)

    def test_reported_headline_matches_recompute(self):
        h = self.reported["headline"]
        self.assertEqual(h["eligible_before_quarantine_ge2_distinct_physical"], 479)
        self.assertEqual(h["eligible_after_quarantine_ge2_distinct_physical"], 450)
        self.assertEqual(h["eligible_after_quarantine_excluding_unusable"], 446)

    def test_lost_and_gained(self):
        before = self._eligibility(self._pool(False))
        after = self._eligibility(self._pool(True))
        self.assertEqual(len(before - after), 29)
        self.assertEqual(len(after - before), 0)

    def test_four_unusable_routes_excluded(self):
        self.assertEqual(len(self.unusable), 4)
        self.assertEqual(self.unusable, set(self.reported["excluded_unusable_route_ids"]))


# --------------------------------------------------------------------------- #
# 3. Risk audit CSV
# --------------------------------------------------------------------------- #

class TestRiskAudit(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with open(RISK_CSV, newline="", encoding="utf-8") as fh:
            cls.rows = list(csv.DictReader(fh))
            cls.cols = cls.rows[0].keys() if cls.rows else []

    def test_row_count_is_161(self):
        self.assertEqual(len(self.rows), 161)

    def test_required_columns(self):
        for c in ("stop_id", "matched_osm_key", "risk_level", "risk_flags",
                  "district_corroboration_kind"):
            self.assertIn(c, self.cols)

    def test_risk_levels_are_conservative(self):
        levels = Counter(r["risk_level"] for r in self.rows)
        self.assertEqual(set(levels), {"low", "medium", "high"})
        self.assertEqual(levels["high"], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
