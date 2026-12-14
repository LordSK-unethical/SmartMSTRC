# OSRM Geometry Readiness Report

**Date:** 2026-12-02
**Subject:** Readiness of the separate OSRM road-geometry stage for the 552
`complete_verified` routes. **No geometry job has been started.**

---

## 1. Design principle

Customary mistake: "generating route geometry" is **not** part of geocoding.
Geometry runs in its own stage (`scripts/derive_route_geometry.py`) and is
**independent of the geocoding stage completing**.

- Uses **only `verified` coordinates** — stops.json coordinates (official seed
  records) or cache entries with `status=success` **and** `confidence=verified`.
- Never writes to `stops.json`, `routes.json` or the geocoding cache. Its only
  output is `raw/geographic/osrm_route_cache.json`.
- Output is labelled `derived_osrm` with `official_geometry: false` — **OSRM
  output is never called official MSRTC geometry**.
- Routes with < 2 verified stops get an explicit `{"status": "unavailable",
  "reason": "fewer_than_2_verified_stops"}` record — never a fabricated geometry.
- Transient OSRM failures are recorded `retryable` and do **not** mark the route
  done.
- Resumable (skips routes already in the cache) and atomic.

---

## 2. Inspection of the 552 `complete_verified` routes

| Metric | Value |
|---|---|
| `complete_verified` routes | **552** |
| … with ≥ 2 ordered stops in `route_stops.json` | **552** |
| … with **both** endpoints carrying a verified coordinate | **1** |
| … with **all** stops carrying a verified coordinate | **0** |
| Stop rows referenced by these routes | 21,827 |
| … of those rows resolving to a geocoded stop | 178 |

**Interpretation:** `complete_verified` means **route topology** is complete
(valid origin/destination references, ordered stop sequence, valid stop
references) — **it does not mean the stops are geocoded.** Of 552 routes only one
(really a seed-to-seed pair) has both endpoints geocoded:

```
RTE_NP_SWARGATE_PUNE_BARAMATI_1F38FD : STOP_PUNE_SWARGATE_BS -> STOP_BARAMATI_BS
```

Both are official seed stops with coordinates in `stops.json`. The 178 "rows with
a coordinate" are the same ~10 seed stops repeated across routes.

---

## 3. Why geometry cannot run yet

OSRM needs at least two verified waypoints per route. Currently:

- **551 / 552** routes have < 2 verified stops → would record `unavailable`.
- **1 / 552** route could be derived.

So the honest status is: the geometry stage is **blocked on geocoding**. This is
exactly the dependency the task warned about — `complete_verified` must not be
read as "geographically ready".

---

## 4. Readiness prerequisites

| Prerequisite | Status |
|---|---|
| Route topology (ordered stops, valid refs) | ✅ 552/552 |
| Verified endpoint coordinates | ❌ 1/552 |
| OSRM endpoint reachable | not yet probed |
| Geocoding cache producing `verified` coords | ❌ (0 verified) |

---

## 5. Proposed controlled batch plan (for approval — not started)

1. Finish geocoding so routes accumulate verified endpoints; re-evaluate
   readiness after each geocoding batch.
2. Process **only** routes with ≥ 2 verified waypoints, in batches of ~50, OSRM
   throttled to 1 req/s.
3. Keep geometry strictly derived: `official_geometry: false`, provenance
   (`geometry_source: OSRM`, `osrm_profile`, `derived_at`, `input_stop_ids`).
4. Flag `multiple_plausible_paths` when OSRM returns > 1 alternative.
5. Leave missing geometry explicitly `unavailable` — never interpolate.
6. Re-run safely at any time (resumable, atomic, idempotent).

**The bulk geometry job will not start until the plan is approved and enough
routes have verified endpoints.**

---

## 6. Validation evidence

`test_osrm_failure_does_not_touch_geocode_cache` — an OSRM connection failure
leaves the geocoding cache byte-for-byte unchanged, records the route as
`unavailable`, `retryable: true`, `official_geometry: false`.

`test_geometry_needs_two_verified_stops` — a route with one verified stop is
recorded `unavailable`/`fewer_than_2_verified_stops`.

---

## 7. Known limitations

- OSRM road geometry is a *derived* artefact and can differ from the actual MSRTC
  bus path; it must never be presented as official.
- Routes whose stops are only *candidates* (high/low confidence) are excluded
  until those stops are verified.
- The OSRM demo server has no SLA; failures are retryable.
