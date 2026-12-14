#!/usr/bin/env python3
"""
Regression tests for the local-matching repair (data-quality correction, section 3).

Run:  python3 -m unittest -v test_matcher_repair
or:   python3 test_matcher_repair.py

Two layers:

  * Data-level tests that audit the corrected results against the frozen
    false-positive audit (`local_matching_fp_audit.json`).  These prove the 47
    confirmed false positives are no longer accepted as verified coordinates.
  * Logic-level tests that exercise the matcher directly on synthetic stops and
    OSM objects, with an injected district gazetteer fixture so the behaviour is
    deterministic and hermetic (no network, no dependence on live data).

The tests never modify the original results, the audit, source JSON or backups.
"""

import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import geocode_and_geometry as gag  # noqa: E402

CORRECTED = f"{DATASET}/raw/geographic/local_osm_matches_corrected.json"
ORIGINAL = f"{DATASET}/raw/geographic/local_osm_matches.json"
FP_AUDIT = f"{DATASET}/raw/geographic/local_matching_fp_audit.json"


# --------------------------------------------------------------------------- #
# Test doubles / helpers
# --------------------------------------------------------------------------- #

def stop(stop_id="STOP_X", name="KOLHAPUR", district="Kolhapur",
         stop_type="bus_station", name_mr=None, taluka=None, city_or_town=None):
    return {
        "stop_id": stop_id,
        "name_en": name,
        "official_name": name,
        "name_mr": name_mr if name_mr is not None else "",
        "aliases": [],
        "stop_type": stop_type,
        "district": district,
        "taluka": taluka,
        "city_or_town": city_or_town,
        "state": "Maharashtra",
        "latitude": None,
        "longitude": None,
    }


def feat(osm_key="node/1", name="KOLHAPUR BUS STAND", lat=16.7, lon=74.2, **tags):
    t = {"name": name}
    t.update(tags)
    otype, oid = osm_key.split("/")
    return {"osm_type": otype, "osm_id": int(oid), "osm_key": osm_key,
            "latitude": lat, "longitude": lon, "tags": t, "source": "osm_pbf_local"}


def match_one(s, f):
    return gag.match_stop_against_features(s, {f["osm_key"]: f})


# --------------------------------------------------------------------------- #
# 1. The 47 confirmed false positives must never be verified again
# --------------------------------------------------------------------------- #

class TestKnownFalsePositives(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with open(CORRECTED, encoding="utf-8") as fh:
            cls.corr = {r["stop_id"]: r for r in json.load(fh)["results"]}
        with open(FP_AUDIT, encoding="utf-8") as fh:
            cls.audit = json.load(fh)
        cls.fps = cls.audit["false_positives"]

    def test_audit_lists_47_false_positives(self):
        self.assertEqual(len(self.fps), 47)
        self.assertEqual(self.audit["confirmed_false_positives"], 47)

    def test_no_false_positive_is_verified(self):
        bad = [f["stop_id"] for f in self.fps
               if self.corr.get(f["stop_id"], {}).get("confidence") == gag.CONF_VERIFIED]
        self.assertEqual(bad, [], f"false positives still verified: {bad}")

    def test_no_false_positive_is_a_high_confidence_candidate(self):
        bad = [f["stop_id"] for f in self.fps
               if self.corr.get(f["stop_id"], {}).get("confidence") == gag.CONF_HIGH]
        self.assertEqual(bad, [], f"false positives promoted to high confidence: {bad}")

    def test_all_false_positives_are_rejected_or_referred_for_review(self):
        """Every known false positive must be rejected (no_match), referred to
        manual review, or -- at the very most -- demoted to an unverified
        low-confidence candidate that no longer points at the audited object.

        Exactly one record qualifies for the last case: the repair redirected
        `DEPOT_BEED_490B56` ("Beed - गेवराई") from the wrong parent stand
        ("Beed Bus Stand") to the correct facility ("गेवराई बस स्थानक"), so the
        original false positive no longer exists for it.
        """
        allowed_status = {gag.STATUS_NO_MATCH, gag.STATUS_MANUAL_REVIEW}
        success = []
        for f in self.fps:
            r = self.corr[f["stop_id"]]
            if r["status"] in allowed_status:
                continue
            # Not in the strict set: only acceptable if it is a non-verified
            # candidate pointing at a DIFFERENT object than the audited false
            # positive.
            self.assertNotEqual(r["confidence"], gag.CONF_VERIFIED, f["stop_id"])
            self.assertNotEqual(r["confidence"], gag.CONF_HIGH, f["stop_id"])
            self.assertNotEqual(r.get("matched_osm_key"), f.get("matched_osm_key"),
                                f"{f['stop_id']} still points at its false-positive object")
            success.append(f["stop_id"])
        self.assertLessEqual(len(success), 1,
                             f"too many false positives still status=success: {success}")
        if success:
            self.assertEqual(success, ["DEPOT_BEED_490B56"])

    def test_devanagari_qualifier_false_positives_no_longer_match_parent(self):
        """The 40 Devanagari-qualifier false positives must not collapse to the
        parent-district stand (the original defect)."""
        parent_keys = {f["matched_osm_key"] for f in self.fps
                       if f.get("fp_class") == "devanagari_qualifier_dropped"}
        offenders = [f["stop_id"] for f in self.fps
                     if f.get("fp_class") == "devanagari_qualifier_dropped"
                     and self.corr[f["stop_id"]].get("matched_osm_key") in parent_keys
                     and self.corr[f["stop_id"]].get("confidence") == gag.CONF_VERIFIED]
        self.assertEqual(offenders, [])

    def test_generic_token_false_positives_are_not_verified(self):
        for f in self.fps:
            if f.get("fp_class") != "generic_single_token":
                continue
            self.assertNotEqual(self.corr[f["stop_id"]]["confidence"], gag.CONF_VERIFIED)

    def test_ambiguous_placename_false_positives_are_not_verified(self):
        for f in self.fps:
            if f.get("fp_class") != "ambiguous_placename_same_name_other_district":
                continue
            self.assertNotEqual(self.corr[f["stop_id"]]["confidence"], gag.CONF_VERIFIED)


# --------------------------------------------------------------------------- #
# 2. Devanagari tokenisation + parent/qualifier preservation
# --------------------------------------------------------------------------- #

class TestDevanagariTokenisation(unittest.TestCase):

    def test_devanagari_tokens_are_preserved(self):
        self.assertEqual(set(gag.name_tokens("परळी")), {"परळी"})
        self.assertIn("गेवराई", gag.name_tokens("Beed - गेवराई"))

    def test_parent_qualifier_kept_apart(self):
        toks = set(gag.name_tokens(gag.clean_query_name("Beed - परळी")))
        self.assertEqual(toks, {"BEED", "परळी"})

    def test_qualifier_stop_does_not_match_parent_stand(self):
        # The exact defect behind 40 false positives.
        s = stop(stop_id="DEPOT_BEED_076EF1", name="Beed - परळी", district="Beed",
                 stop_type="depot")
        f = feat(osm_key="way/240974995", name="Beed Bus Stand", lat=18.9930,
                 lon=75.7536, amenity="bus_station")
        conf, best, _ = match_one(s, f)
        self.assertEqual(conf, gag.CONF_UNRESOLVED)
        self.assertIsNone(best)

    def test_marathi_transliteration_corroborates_english_name(self):
        # English stop name, OSM object named only in Marathi.
        s = stop(stop_id="STOP_SASWAD", name="Saswad", district="Pune",
                 name_mr="सासवड")
        f = feat(osm_key="node/500", name="सासवड", lat=18.34, lon=74.03,
                 amenity="bus_station")
        conf, best, ev = match_one(s, f)
        self.assertEqual(conf, gag.CONF_VERIFIED)
        self.assertEqual(best["osm_key"], "node/500")

    def test_devanagari_qualifier_matches_its_own_facility(self):
        # The corrected outcome of the "Beed - गेवराई" record.
        s = stop(stop_id="DEPOT_BEED_490B56", name="Beed - गेवराई", district="Beed",
                 name_mr="गेवराई", stop_type="depot")
        f = feat(osm_key="node/11835203563", name="गेवराई बस स्थानक", lat=19.2681,
                 lon=75.7463, amenity="bus_station")
        conf, best, ev = match_one(s, f)
        self.assertNotEqual(conf, gag.CONF_VERIFIED)  # depot vs bus_station: candidate only
        self.assertEqual(conf, gag.CONF_LOW)
        self.assertEqual(best["osm_key"], "node/11835203563")


# --------------------------------------------------------------------------- #
# 3. District disambiguation + same-name facilities in different districts
# --------------------------------------------------------------------------- #

class TestDistrictDisambiguation(unittest.TestCase):

    def setUp(self):
        # Fixed gazetteer fixture: MALEGAON lives in Nashik and Washim only;
        # TALEGAON in Pune; WAI in Satara.
        gag.set_district_place_gazetteer({
            "MALEGAON": {"NASHIK", "WASHIM"},
            "TALEGAON": {"PUNE"},
            "WAI": {"SATARA"},
        })

    def tearDown(self):
        gag.set_district_place_gazetteer(None)

    def test_same_name_other_district_is_not_verified(self):
        s = stop(stop_id="STOP_NP_82306_MALEGAON", name="MALEGAON",
                 district="Nanded", taluka="Loha", city_or_town="Loha")
        f = feat(osm_key="node/2202914276", name="Malegaon Bus Depot", lat=20.5547,
                 lon=74.5346, amenity="bus_station")
        conf, best, ev = match_one(s, f)
        self.assertNotEqual(conf, gag.CONF_VERIFIED)
        self.assertIsNone(best)
        self.assertEqual(conf, gag.CONF_AMBIGUOUS)
        self.assertEqual(ev.get("rule"), "cross_district_place")

    def test_same_name_same_district_is_verified(self):
        s = stop(stop_id="STOP_NP_22773_MALEGAON", name="MALEGAON",
                 district="Washim", city_or_town="Malegaon")
        f = feat(osm_key="node/2202914276", name="Malegaon Bus Depot", lat=20.5547,
                 lon=74.5346, amenity="bus_station")
        conf, best, ev = match_one(s, f)
        self.assertEqual(conf, gag.CONF_VERIFIED)

    def test_talegaon_outside_pune_is_demoted(self):
        s = stop(stop_id="STOP_NP_44238_TALEGAON", name="TALEGAON",
                 district="Wardha")
        f = feat(osm_key="node/700", name="Talegaon", lat=18.73, lon=73.67,
                 amenity="bus_station")
        conf, best, _ = match_one(s, f)
        self.assertNotEqual(conf, gag.CONF_VERIFIED)
        self.assertEqual(conf, gag.CONF_AMBIGUOUS)

    def test_talegaon_inside_pune_is_verified(self):
        s = stop(stop_id="DEPOT_PUNE_TALEGAON", name="Talegaon Depot",
                 district="Pune", stop_type="depot")
        f = feat(osm_key="node/701", name="Talegaon", lat=18.73, lon=73.67,
                 amenity="bus_station")
        conf, _, _ = match_one(s, f)
        # depot name vs bus_station object: exact name match, depot class rule
        # requires the OSM class to be a depot, so this is a high candidate.
        self.assertIn(conf, (gag.CONF_HIGH, gag.CONF_VERIFIED))

    def test_metro_locality_corroborates_across_mumbai_region(self):
        # "Borivali" is recorded under Thane in the source data but the stop is
        # in Mumbai Suburban; the shared metro convention must keep the match.
        gag.set_district_place_gazetteer({"BORIVALI": {"THANE"}})
        s = stop(stop_id="STOP_NP_5312_BORIVALI_SUKURWADI",
                 name="BORIVALI SUKURWADI", district="Mumbai Suburban",
                 city_or_town="Mumbai")
        f = feat(osm_key="node/900", name="Borivali Sukurwadi ST Bus Stop",
                 lat=19.23, lon=72.86, amenity="bus_station")
        conf, _, ev = match_one(s, f)
        self.assertEqual(conf, gag.CONF_VERIFIED)
        self.assertNotEqual(ev.get("rule"), "cross_district_place")

    def test_gazetteer_ignores_stop_names(self):
        # The gazetteer must be built from location fields only, never names.
        gaz = gag.build_district_place_gazetteer([
            stop(name="MALEGAON", district="Nanded", taluka="Loha", city_or_town="Loha"),
        ])
        self.assertNotIn("MALEGAON", gaz)
        self.assertIn("LOHA", gaz)


# --------------------------------------------------------------------------- #
# 4. Missing district information
# --------------------------------------------------------------------------- #

class TestMissingDistrict(unittest.TestCase):

    def setUp(self):
        gag.set_district_place_gazetteer({})

    def tearDown(self):
        gag.set_district_place_gazetteer(None)

    def test_single_token_without_district_is_ambiguous(self):
        s = stop(stop_id="STOP_OBS_MKPR_F8709C", name="MALKAPUR", district=None)
        f = feat(osm_key="node/4439277489", name="Malkapur Bus Stand", lat=20.88,
                 lon=76.20, amenity="bus_station")
        conf, best, ev = match_one(s, f)
        self.assertEqual(conf, gag.CONF_AMBIGUOUS)
        self.assertIsNone(best)
        self.assertEqual(ev.get("rule"), "single_token_no_district")

    def test_no_district_single_token_entry_is_manual_review(self):
        s = stop(stop_id="STOP_OBS_MKPR_F8709C", name="MALKAPUR", district=None)
        f = feat(osm_key="node/4439277489", name="Malkapur Bus Stand", lat=20.88,
                 lon=76.20, amenity="bus_station")
        conf, best, ev = match_one(s, f)
        entry = gag.entry_from_match(s, conf, best, ev, "osm_pbf_local")
        self.assertEqual(entry["status"], gag.STATUS_MANUAL_REVIEW)
        self.assertIsNone(entry["latitude"])


# --------------------------------------------------------------------------- #
# 5. Railway stations, settlements, unrelated facilities
# --------------------------------------------------------------------------- #

class TestRejectedClasses(unittest.TestCase):

    def setUp(self):
        gag.set_district_place_gazetteer({})

    def tearDown(self):
        gag.set_district_place_gazetteer(None)

    def test_railway_tag_rejected(self):
        s = stop(name="KOLHAPUR")
        f = feat(osm_key="node/20", name="KOLHAPUR BUS STAND", lat=16.7, lon=74.2,
                 amenity="bus_station", railway="station")
        conf, best, _ = match_one(s, f)
        self.assertEqual(conf, gag.CONF_UNRESOLVED)
        self.assertIsNone(best)

    def test_railway_word_in_name_rejected(self):
        s = stop(name="RAILWAY STATION", district=None)
        f = feat(osm_key="node/11210277343", name="Old Railway Station Bus Stand",
                 lat=18.3980, lon=76.5784, amenity="bus_station")
        conf, best, _ = match_one(s, f)
        self.assertEqual(conf, gag.CONF_UNRESOLVED)
        self.assertIsNone(best)

    def test_settlement_centroid_rejected(self):
        s = stop(name="KOLHAPUR")
        f = feat(osm_key="node/21", name="KOLHAPUR", lat=16.7, lon=74.2, place="city")
        conf, best, _ = match_one(s, f)
        self.assertEqual(conf, gag.CONF_UNRESOLVED)
        self.assertIsNone(best)

    def test_unrelated_facility_rejected(self):
        s = stop(name="KOLHAPUR")
        f = feat(osm_key="node/22", name="KOLHAPUR", lat=16.7, lon=74.2,
                 amenity="fast_food")
        conf, best, _ = match_one(s, f)
        self.assertEqual(conf, gag.CONF_UNRESOLVED)
        self.assertIsNone(best)

    def test_pmpml_operator_rejected(self):
        s = stop(name="SWARGATE", district="Pune")
        f = feat(osm_key="node/23", name="SWARGATE BUS STAND", lat=18.49, lon=73.86,
                 amenity="bus_station", operator="PMPML")
        conf, best, _ = match_one(s, f)
        self.assertEqual(conf, gag.CONF_UNRESOLVED)
        self.assertIsNone(best)


# --------------------------------------------------------------------------- #
# 6. Correct depot and bus-station matching (legitimate short names)
# --------------------------------------------------------------------------- #

class TestLegitimateMatches(unittest.TestCase):

    def setUp(self):
        gag.set_district_place_gazetteer({"WAI": {"SATARA"}, "INDAPUR": {"PUNE"}})

    def tearDown(self):
        gag.set_district_place_gazetteer(None)

    def test_short_name_bus_station_verified(self):
        s = stop(stop_id="STOP_NP_33617_WAI", name="WAI", district="Satara")
        f = feat(osm_key="node/300", name="Wai ST Stand", lat=17.9497, lon=73.8836,
                 amenity="bus_station")
        conf, best, _ = match_one(s, f)
        self.assertEqual(conf, gag.CONF_VERIFIED)
        self.assertEqual(best["osm_key"], "node/300")

    def test_depot_matching_depot_verified(self):
        s = stop(stop_id="DEPOT_X_KAGAL", name="Kagal Depot", district="Kolhapur",
                 stop_type="depot")
        f = feat(osm_key="node/301", name="KAGAL DEPOT", lat=16.58, lon=74.32,
                 amenity="bus_station")
        conf, _, _ = match_one(s, f)
        self.assertEqual(conf, gag.CONF_VERIFIED)

    def test_generic_depot_name_is_manual_review(self):
        s = stop(stop_id="DEPOT_GENERIC", name="DEPOT", district="Kolhapur",
                 stop_type="depot")
        f = feat(osm_key="node/302", name="MSRTC Depot", lat=16.7, lon=74.2,
                 amenity="bus_station")
        conf, best, ev = match_one(s, f)
        entry = gag.entry_from_match(s, conf, best, ev, "osm_pbf_local")
        self.assertEqual(entry["status"], gag.STATUS_MANUAL_REVIEW)
        self.assertIsNone(entry["latitude"])

    def test_generic_osm_name_rejected(self):
        s = stop(name="KAGAL", district="Kolhapur")
        f = feat(osm_key="node/303", name="Bus Stand", lat=16.7, lon=74.2,
                 amenity="bus_station")
        conf, best, ev = match_one(s, f)
        self.assertNotEqual(conf, gag.CONF_VERIFIED)
        self.assertIsNone(best)

    def test_exact_bus_station_verified(self):
        s = stop(stop_id="STOP_INDAPUR_BS", name="Indapur", district="Pune")
        f = feat(osm_key="node/304", name="Indapur MSRTC Bus Stand", lat=18.11,
                 lon=75.02, amenity="bus_station")
        conf, _, _ = match_one(s, f)
        self.assertEqual(conf, gag.CONF_VERIFIED)


if __name__ == "__main__":
    unittest.main(verbosity=2)
