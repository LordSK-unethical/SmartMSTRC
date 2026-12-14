#!/usr/bin/env python3
"""
Validation tests for the repaired MSRTC geographic pipeline (task section 12).

Run:  python3 -m unittest -v test_geocoding_pipeline
or:   python3 test_geocoding_pipeline.py

These tests are hermetic: no network access. HTTP behaviour is injected via
`request_fn`, and all cache/file IO happens in temporary directories.
"""

import json
import os
import sys
import tempfile
import unittest

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import geocode_and_geometry as gag  # noqa: E402
import derive_route_geometry as geom  # noqa: E402


# --------------------------------------------------------------------------- #
# Test doubles
# --------------------------------------------------------------------------- #

class FakeResponse:
    def __init__(self, status_code=200, payload=None, text="", raise_on_json=False):
        self.status_code = status_code
        self._payload = payload
        self.text = text
        self._raise = raise_on_json

    def json(self):
        if self._raise or self._payload is None:
            raise ValueError("no JSON")
        return self._payload


class ScriptedTransport:
    """Returns scripted responses in order; repeats the last one when exhausted."""

    def __init__(self, items):
        self.items = list(items)
        self.calls = []

    def __call__(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        item = self.items[min(len(self.calls) - 1, len(self.items) - 1)]
        if isinstance(item, BaseException):
            raise item
        return item


def noop_sleep(_seconds):
    return None


def make_client(items, max_retries=4):
    transport = ScriptedTransport(items)
    limiter = gag.HostRateLimiter(default_interval=0.0, sleep=noop_sleep)
    client = gag.HttpClient(request_fn=transport, limiter=limiter, sleep=noop_sleep,
                            max_retries=max_retries)
    return client, transport


def stop(stop_id="STOP_X_BUS_STAND_BS", name="KOLHAPUR", district="Kolhapur",
         stop_type="bus_station"):
    return {
        "stop_id": stop_id, "name_en": name, "official_name": name, "name_mr": "",
        "aliases": [name], "stop_type": stop_type, "district": district,
        "state": "Maharashtra", "latitude": None, "longitude": None,
    }


def feat(osm_key="node/1", name="KOLHAPUR BUS STAND", lat=16.7, lon=74.2, **tags):
    t = {"name": name}
    t.update(tags)
    otype, oid = osm_key.split("/")
    return {
        "osm_type": otype, "osm_id": int(oid), "osm_key": osm_key,
        "latitude": lat, "longitude": lon, "tags": t, "source": "overpass",
    }


# --------------------------------------------------------------------------- #
# 1-3. Error classification
# --------------------------------------------------------------------------- #

class TestErrorClassification(unittest.TestCase):

    def test_network_error_is_connection_error_not_no_match(self):
        client, _ = make_client([requests.exceptions.ConnectionError("refused")], max_retries=2)
        res = client.request("GET", "https://nominatim.openstreetmap.org/search", expect_json=True)
        self.assertEqual(res.status, gag.STATUS_CONNECTION_ERROR)
        self.assertNotEqual(res.status, gag.STATUS_NO_MATCH)
        self.assertEqual(res.attempts, 3)  # 1 initial + 2 retries

    def test_timeout_classified_as_timeout(self):
        client, _ = make_client([requests.exceptions.ReadTimeout("slow")], max_retries=0)
        res = client.request("GET", "https://nominatim.openstreetmap.org/search")
        self.assertEqual(res.status, gag.STATUS_TIMEOUT)

    def test_http_429_is_rate_limited(self):
        client, _ = make_client([FakeResponse(429)], max_retries=0)
        res = client.request("GET", "https://overpass-api.de/api/interpreter")
        self.assertEqual(res.status, gag.STATUS_RATE_LIMITED)
        self.assertTrue(gag.is_retryable(res.status))

    def test_http_5xx_is_server_error(self):
        for code in (500, 502, 503):
            client, _ = make_client([FakeResponse(code)], max_retries=0)
            res = client.request("GET", "https://overpass-api.de/api/interpreter")
            self.assertEqual(res.status, gag.STATUS_SERVER_ERROR)

    def test_invalid_json_is_invalid_response(self):
        client, _ = make_client([FakeResponse(200, payload=None, raise_on_json=True)], max_retries=0)
        res = client.request("GET", "https://overpass-api.de/api/interpreter", expect_json=True)
        self.assertEqual(res.status, gag.STATUS_INVALID_RESPONSE)


# --------------------------------------------------------------------------- #
# 4. Genuine no-match handling
# --------------------------------------------------------------------------- #

class TestGenuineNoMatch(unittest.TestCase):

    def test_no_candidates_yields_no_match(self):
        conf, best, ev = gag.match_stop_against_features(stop(), {})
        self.assertEqual(conf, gag.CONF_UNRESOLVED)
        entry = gag.entry_from_match(stop(), conf, best, ev, "overpass")
        self.assertEqual(entry["status"], gag.STATUS_NO_MATCH)
        self.assertIsNone(entry["latitude"])
        self.assertFalse(gag.is_retryable(entry["status"]))

    def test_unrelated_object_is_not_matched(self):
        # an object with a totally different name must not match
        f = feat(osm_key="node/9", name="MUMBAI CENTRAL RAILWAY STATION",
                 lat=18.9, lon=72.8, railway="station")
        conf, best, _ = gag.match_stop_against_features(stop(), {f["osm_key"]: f})
        self.assertEqual(conf, gag.CONF_UNRESOLVED)

    def test_successful_empty_provider_response_is_no_match(self):
        conf, best, ev = gag.pick_nominatim_candidate(stop(), [])
        self.assertEqual(conf, gag.CONF_UNRESOLVED)
        entry = gag.entry_from_match(stop(), conf, best, ev, "nominatim")
        self.assertEqual(entry["status"], gag.STATUS_NO_MATCH)


# --------------------------------------------------------------------------- #
# 5 & 11. Cache persistence + resumability
# --------------------------------------------------------------------------- #

class TestCachePersistence(unittest.TestCase):

    def test_success_survives_restart(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "geocoded_cache.json")
            c1 = gag.GeoCache(path, checkpoint_every=1)
            entry = gag.make_entry(gag.STATUS_SUCCESS, latitude=16.7, longitude=74.2,
                                   confidence=gag.CONF_VERIFIED)
            c1.set("STOP_A", entry)
            c1.save()
            c2 = gag.GeoCache(path)
            self.assertEqual(c2.get("STOP_A")["status"], gag.STATUS_SUCCESS)
            self.assertEqual(c2.get("STOP_A")["latitude"], 16.7)

    def test_partial_run_resumes_without_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            jdir = os.path.join(d, "json")
            os.makedirs(jdir)
            stops = [stop("STOP_A", "KOLHAPUR"), stop("STOP_B", "SATARA"), stop("STOP_C", "SANGLI")]
            json.dump(stops, open(os.path.join(jdir, "stops.json"), "w"))
            json.dump([], open(os.path.join(jdir, "routes.json"), "w"))
            json.dump([], open(os.path.join(jdir, "route_stops.json"), "w"))
            json.dump([], open(os.path.join(jdir, "depots.json"), "w"))
            cache_path = os.path.join(d, "cache.json")
            feats_path = os.path.join(d, "feats.json")

            old_json_dir = gag.JSON_DIR
            gag.JSON_DIR = jdir
            try:
                # Nominatim-only, empty results -> genuine no_match
                client, _ = make_client([FakeResponse(200, payload=[]) for _ in range(10)])
                s1 = gag.run_geocode(limit=2, use_overpass=False, use_nominatim=True,
                                     client=client, cache_path=cache_path,
                                     features_path=feats_path, log=lambda *a: None)
                self.assertEqual(s1["considered"], 2)

                client2, t2 = make_client([FakeResponse(200, payload=[]) for _ in range(10)])
                s2 = gag.run_geocode(limit=None, use_overpass=False, use_nominatim=True,
                                     client=client2, cache_path=cache_path,
                                     features_path=feats_path, log=lambda *a: None)
                # Only the third stop should require a new request.
                self.assertEqual(s2["considered"], 1)
                self.assertEqual(len(t2.calls), 1)
                data = json.load(open(cache_path))
                self.assertEqual(len(data), 3)
            finally:
                gag.JSON_DIR = old_json_dir

    def test_interrupted_write_left_atomic_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cache.json")
            c = gag.GeoCache(path, checkpoint_every=2)
            c.set("A", gag.make_entry(gag.STATUS_CONNECTION_ERROR))
            c.set("B", gag.make_entry(gag.STATUS_CONNECTION_ERROR))
            # A checkpoint fired at 2 -> file must be complete, valid JSON
            self.assertTrue(os.path.exists(path))
            data = json.load(open(path))
            self.assertEqual(set(data), {"A", "B"})
            # no stray temp files left behind
            leftovers = [f for f in os.listdir(d) if ".tmp." in f]
            self.assertEqual(leftovers, [])


# --------------------------------------------------------------------------- #
# 6. Retryability
# --------------------------------------------------------------------------- #

class TestRetryability(unittest.TestCase):

    def test_failed_records_retryable_and_terminal_not(self):
        for s in (gag.STATUS_CONNECTION_ERROR, gag.STATUS_TIMEOUT, gag.STATUS_RATE_LIMITED,
                  gag.STATUS_SERVER_ERROR, gag.STATUS_INVALID_RESPONSE, gag.STATUS_PENDING):
            self.assertTrue(gag.is_retryable(s), s)
        for s in (gag.STATUS_NO_MATCH, gag.STATUS_MANUAL_REVIEW, gag.STATUS_SUCCESS):
            self.assertFalse(gag.is_retryable(s), s)


# --------------------------------------------------------------------------- #
# 7. OSM dedup
# --------------------------------------------------------------------------- #

class TestOsmDedup(unittest.TestCase):

    def test_duplicate_osm_objects_removed(self):
        body = {"elements": [
            {"type": "node", "id": 1, "lat": 16.7, "lon": 74.2, "tags": {"name": "A"}},
            {"type": "node", "id": 1, "lat": 16.7, "lon": 74.2, "tags": {"name": "A"}},
            {"type": "way", "id": 2, "center": {"lat": 16.8, "lon": 74.3}, "tags": {"name": "B"}},
        ]}
        objs = gag.osm_objects_from_overpass(body, source_tile="t")
        self.assertEqual(set(objs), {"node/1", "way/2"})

    def test_missing_coordinates_dropped(self):
        body = {"elements": [{"type": "node", "id": 5, "tags": {"name": "X"}}]}
        self.assertEqual(gag.osm_objects_from_overpass(body), {})


# --------------------------------------------------------------------------- #
# 8. Ambiguity is never promoted to verified
# --------------------------------------------------------------------------- #

class TestAmbiguity(unittest.TestCase):

    def test_ambiguous_not_promoted(self):
        s = stop(name="KOLHAPUR")
        f1 = feat(osm_key="node/11", name="KOLHAPUR BUS STAND", lat=16.700, lon=74.200,
                  amenity="bus_station")
        f2 = feat(osm_key="node/12", name="KOLHAPUR BUS STAND", lat=16.701, lon=74.201,
                  amenity="bus_station")
        conf, best, ev = gag.match_stop_against_features(s, {"node/11": f1, "node/12": f2})
        self.assertEqual(conf, gag.CONF_AMBIGUOUS)
        self.assertIsNone(best)
        entry = gag.entry_from_match(s, conf, best, ev, "overpass")
        self.assertEqual(entry["status"], gag.STATUS_MANUAL_REVIEW)
        self.assertIsNone(entry["latitude"])

    def test_unique_exact_bus_station_is_verified(self):
        s = stop(name="KOLHAPUR")
        f = feat(osm_key="node/11", name="KOLHAPUR BUS STAND", lat=16.7, lon=74.2,
                 amenity="bus_station")
        conf, best, ev = gag.match_stop_against_features(s, {"node/11": f})
        self.assertEqual(conf, gag.CONF_VERIFIED)
        self.assertEqual(best["osm_key"], "node/11")

    def test_prefix_extended_name_is_not_verified(self):
        # Regression: a stop named "Nashik" must NOT verify against
        # "Nashik Road Railway Station". The object names railway
        # infrastructure, which is hard-rejected (never a valid MSRTC bus
        # facility), so the record stays unresolved rather than verified.
        s = stop(name="Nashik", district="Nashik")
        f = feat(osm_key="node/30", name="Nashik Road Railway Station",
                 lat=19.9482, lon=73.8412, amenity="bus_station")
        conf, best, _ = gag.match_stop_against_features(s, {"node/30": f})
        self.assertNotEqual(conf, gag.CONF_VERIFIED)
        self.assertIsNone(best)
        self.assertEqual(conf, gag.CONF_UNRESOLVED)

    def test_extra_distinctive_token_is_only_low_confidence(self):
        # A non-railway object whose name adds an extra distinctive token
        # ("ROAD") is not the same facility: it may only be a candidate.
        s = stop(name="Nashik", district="Nashik")
        f = feat(osm_key="node/32", name="Nashik Road Bus Stand",
                 lat=19.9980, lon=73.7900, amenity="bus_station")
        conf, best, ev = gag.match_stop_against_features(s, {"node/32": f})
        self.assertNotEqual(conf, gag.CONF_VERIFIED)
        self.assertEqual(conf, gag.CONF_LOW)
        self.assertFalse(ev["exact_name"])
        self.assertIn("ROAD", ev["osm_distinctive"])

    def test_extra_generic_tokens_still_verify(self):
        # Generic words (BUS/STAND/CENTRAL) are filtered, so an OSM name that
        # only adds generic words is still an exact/verified match.
        s = stop(name="KOLHAPUR")
        f = feat(osm_key="node/31", name="KOLHAPUR CENTRAL BUS STAND",
                 lat=16.7, lon=74.2, amenity="bus_station")
        conf, best, _ = gag.match_stop_against_features(s, {"node/31": f})
        self.assertEqual(conf, gag.CONF_VERIFIED)

    def test_settlement_centroid_rejected(self):
        s = stop(name="KOLHAPUR")
        f = feat(osm_key="node/20", name="KOLHAPUR", lat=16.7, lon=74.2, place="city")
        conf, best, _ = gag.match_stop_against_features(s, {"node/20": f})
        self.assertEqual(conf, gag.CONF_UNRESOLVED)

    def test_pmpml_object_rejected(self):
        s = stop(name="SWARGATE", district="Pune")
        f = feat(osm_key="node/21", name="SWARGATE BUS STAND", lat=18.49, lon=73.86,
                 amenity="bus_station", operator="PMPML")
        conf, best, _ = gag.match_stop_against_features(s, {"node/21": f})
        self.assertEqual(conf, gag.CONF_UNRESOLVED)


# --------------------------------------------------------------------------- #
# 8b. Nominatim jsonv2 parsing (category, not class)
# --------------------------------------------------------------------------- #

class TestNominatimParsing(unittest.TestCase):

    def _result(self, **kw):
        r = {"lat": "16.7", "lon": "74.2", "osm_type": "node", "osm_id": 1}
        r.update(kw)
        return r

    def test_settlement_category_rejected(self):
        # A town/suburb centroid must never be promoted to a bus stop.
        r = self._result(name="Katraj", category="place", type="suburb",
                         display_name="Katraj, Pune, Maharashtra, India")
        conf, best, _ = gag.pick_nominatim_candidate(stop(name="KATRAJ"), [r])
        self.assertEqual(conf, gag.CONF_UNRESOLVED)
        self.assertIsNone(best)

    def test_railway_category_rejected(self):
        r = self._result(name="Kolhapur Railway Station", category="railway",
                         type="station", display_name="Kolhapur Railway Station, India")
        conf, best, _ = gag.pick_nominatim_candidate(stop(name="KOLHAPUR"), [r])
        self.assertEqual(conf, gag.CONF_UNRESOLVED)
        self.assertIsNone(best)

    def test_bus_station_category_verified(self):
        r = self._result(name="Kolhapur Bus Stand", category="amenity",
                         type="bus_station", display_name="Kolhapur Bus Stand, India")
        conf, best, _ = gag.pick_nominatim_candidate(stop(name="KOLHAPUR"), [r])
        self.assertEqual(conf, gag.CONF_VERIFIED)
        self.assertEqual(best["osm_key"], "node/1")

    def test_generic_name_is_manual_review_not_no_match(self):
        s = stop(name="BUS STAND")
        conf, best, ev = gag.pick_nominatim_candidate(s, [])
        self.assertEqual(conf, gag.CONF_UNRESOLVED)
        entry = gag.entry_from_match(s, conf, best, ev, "nominatim")
        self.assertEqual(entry["status"], gag.STATUS_MANUAL_REVIEW)
        self.assertIsNone(entry["latitude"])


# --------------------------------------------------------------------------- #
# 9. Existing verified data is preserved
# --------------------------------------------------------------------------- #

class TestPreservation(unittest.TestCase):

    def test_reclassify_preserves_success_and_leaves_plain_no_match(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cache.json")
            success = gag.make_entry(gag.STATUS_SUCCESS, latitude=16.7, longitude=74.2,
                                     confidence=gag.CONF_VERIFIED, osm_id="node/11")
            conn = {"status": "no_match", "latitude": None, "longitude": None,
                    "previous_status": "no_match",
                    "note": "Photon ConnectionError Errno 111 during run"}
            genuine = {"status": "no_match", "latitude": None, "longitude": None,
                       "note": "provider responded, no acceptable match"}
            json.dump({"STOP_OK": success, "STOP_CONN": conn, "STOP_GENUINE": genuine},
                      open(path, "w"))
            gag.reclassify_false_no_matches(cache_path=path, log=lambda *a: None)
            data = json.load(open(path))
            self.assertEqual(data["STOP_OK"], success)
            self.assertEqual(data["STOP_CONN"]["status"], gag.STATUS_CONNECTION_ERROR)
            self.assertEqual(data["STOP_CONN"]["attempts"], 0)
            self.assertEqual(data["STOP_CONN"]["previous_status"], gag.STATUS_NO_MATCH)
            self.assertEqual(data["STOP_GENUINE"]["status"], gag.STATUS_NO_MATCH)


# --------------------------------------------------------------------------- #
# 10. OSRM failures do not corrupt geocoding results
# --------------------------------------------------------------------------- #

class TestGeometryIsolation(unittest.TestCase):

    def test_osrm_failure_does_not_touch_geocode_cache(self):
        with tempfile.TemporaryDirectory() as d:
            jdir = os.path.join(d, "json")
            os.makedirs(jdir)
            json.dump([{ "stop_id": "STOP_A", "latitude": 16.7, "longitude": 74.2 },
                       { "stop_id": "STOP_B", "latitude": 16.9, "longitude": 74.4 }],
                      open(os.path.join(jdir, "stops.json"), "w"))
            json.dump([{"route_id": "R1", "completeness_status": "complete_verified"}],
                      open(os.path.join(jdir, "routes.json"), "w"))
            json.dump([{"route_id": "R1", "stop_id": "STOP_A", "stop_sequence": 1},
                       {"route_id": "R1", "stop_id": "STOP_B", "stop_sequence": 2}],
                      open(os.path.join(jdir, "route_stops.json"), "w"))
            json.dump([], open(os.path.join(jdir, "depots.json"), "w"))
            geo_cache = os.path.join(d, "geocoded_cache.json")
            json.dump({"STOP_A": gag.make_entry(gag.STATUS_SUCCESS, latitude=16.7,
                                                longitude=74.2, confidence=gag.CONF_VERIFIED)},
                      open(geo_cache, "w"))
            before = open(geo_cache, "rb").read()
            osrm_cache = os.path.join(d, "osrm_route_cache.json")

            old_json_dir = geom.JSON_DIR
            geom.JSON_DIR = jdir
            try:
                client, _ = make_client([requests.exceptions.ConnectionError("down")], max_retries=0)
                summary = geom.run_osrm_geometry(cache_path=osrm_cache, geo_cache_path=geo_cache,
                                                 client=client, log=lambda *a: None)
            finally:
                geom.JSON_DIR = old_json_dir

            after = open(geo_cache, "rb").read()
            self.assertEqual(before, after)  # geocoding cache untouched
            osrm = json.load(open(osrm_cache))
            self.assertEqual(osrm["R1"]["status"], "unavailable")
            self.assertTrue(osrm["R1"]["retryable"])
            self.assertFalse(osrm["R1"]["official_geometry"])

    def test_geometry_needs_two_verified_stops(self):
        with tempfile.TemporaryDirectory() as d:
            jdir = os.path.join(d, "json")
            os.makedirs(jdir)
            json.dump([{"stop_id": "STOP_A", "latitude": 16.7, "longitude": 74.2}],
                      open(os.path.join(jdir, "stops.json"), "w"))
            json.dump([{"route_id": "R1", "completeness_status": "complete_verified"}],
                      open(os.path.join(jdir, "routes.json"), "w"))
            json.dump([{"route_id": "R1", "stop_id": "STOP_A", "stop_sequence": 1}],
                      open(os.path.join(jdir, "route_stops.json"), "w"))
            json.dump([], open(os.path.join(jdir, "depots.json"), "w"))
            geo_cache = os.path.join(d, "geocoded_cache.json")
            json.dump({}, open(geo_cache, "w"))
            osrm_cache = os.path.join(d, "osrm_route_cache.json")
            old_json_dir = geom.JSON_DIR
            geom.JSON_DIR = jdir
            try:
                client, _ = make_client([FakeResponse(200, payload={"code": "Ok"})])
                geom.run_osrm_geometry(cache_path=osrm_cache, geo_cache_path=geo_cache,
                                       client=client, log=lambda *a: None)
            finally:
                geom.JSON_DIR = old_json_dir
            osrm = json.load(open(osrm_cache))
            # A complete_verified route that still lacks two verified stop
            # coordinates is deliberately left OUT of the cache (so it can be
            # retried once its stops resolve) rather than cached as
            # "unavailable".
            self.assertNotIn("R1", osrm)


if __name__ == "__main__":
    unittest.main(verbosity=2)
