# Phase 7 — Final Validation Report

- Validator: `scripts/validate_dataset.py` (read-only; errors vs warnings reported
  separately). Machine-readable output: `validation/validation_report.json`.
- Prior hermetic unit suites re-run: `scripts/test_geocoding_pipeline.py`,
  `scripts/test_matcher_repair.py`, `scripts/test_geographic_correction.py`.
- Result: **0 errors, 5 warnings.** No warning was suppressed to obtain a clean result.

---

## 1. Dataset counts at validation time

| table | rows |
|---|---:|
| stops | 8,116 |
| routes | 2,440 |
| route_stops | 25,603 |
| services | 4,319 |
| fares | 2,214 |
| depots | 278 |
| districts | 36 |
| sources | 46 |

## 2. ERRORS — 0

All of the following checks passed with **zero** violations:

| check | result |
|---|---|
| duplicate primary IDs (all 8 tables) | 0 |
| missing mandatory fields (routes/stops/services/fares) | 0 |
| invalid or partial coordinates (stops/depots) | 0 |
| broken foreign keys (route_stops→stops/routes; services→routes/stops; fares→routes/stops) | 0 |
| route_stops non-contiguous `stop_sequence` (must be 1..N) | 0 |
| duplicate `stop_sequence` within a route | 0 |
| malformed departure/arrival time formats | 0 |
| invalid / non-positive `adult_fare` | 0 |
| duplicate `service_id` | 0 |
| GeoJSON files present with expected feature counts | 0 issues |
| invalid GeoJSON geometries (lon/lat out of range, <2 LineString points) | 0 |
| any feature claiming `official_geometry: true` | 0 |
| JSON vs CSV row-count consistency (all 8 core tables) | 0 mismatches |

## 3. WARNINGS — 5 (all preserved, none hidden)

### W1 · `DUP_ROUTE_STOP` — 104 routes where a stop appears more than once
The ordered sequence of 104 routes lists one `stop_id` at two or more positions
(97 routes repeat once; a few repeat 3–7 times). Inspection shows these are typically
junction/"fata" or town-loop patterns where a service legitimately passes the same stop
more than once. The **exact ordered sequence is preserved** (§5 forbids reordering or
de-duplicating route stops). Reported as informational, not corrected.

### W2 · `DISTRICT_STATE_CONFLICT` — 9 stops
Stops whose `district` is a **non-Maharashtra** district (e.g. `Mancherial`,
`Karimnager`) but whose `state` is `Maharashtra`. Per §9, neither value was silently
changed; the contradiction is preserved and recorded (see `geographic_data_report.md` §3).

### W3 · `NULL_DISTRICT` — 2,003 stops
Stops with an empty `district` — a genuine source gap (mostly npublic `boarding_stop`
pickup points). Left null rather than invented (§14.3). See
`stops_and_facilities_report.md` §2.2.

### W4 & W5 · `GEOM_ENDPOINT` — 2 routes
For two of the seven derived OSRM geometries
(`RTE_NP_TARAKPUR_NEW_SHIVAJI_NA_7496A1`, `RTE_NP_KOLHAPUR_RATNAGIRI_93C4B9`) the
geometry's **start endpoint is not corroborated by any input stop coordinate**, because
the corresponding input stop (`STOP_OBS_*`) has **no coordinate** in the catalogue. The
**end** endpoint matches its stop exactly (0.0 km). This is a transparency warning about
a derived geometry whose origin stop is unlocated — the geometry is retained as
`official_geometry: false` and must not be treated as exact at that end.

## 4. Prior hermetic unit suites (re-run)

| suite | tests | result |
|---|---:|---|
| `test_geocoding_pipeline.py` | 28 | OK |
| `test_matcher_repair.py` | 30 | OK |
| `test_geographic_correction.py` | 16 | OK |
| **total** | **74** | **all pass** |

These cover the tokenizer/normaliser, the matcher repair logic and the geographic
false-positive correction — i.e. they guard the very logic whose output this dataset
depends on. They run offline (no network).

## 5. Semantic / provenance checks performed (beyond structure)

- Every coordinate written in Phase 3 traces to a `verified`, non-quarantined match and
  carries `coordinate_source` + `coordinate_verification_status` + `osm_id`.
- No feature anywhere is labelled official geometry; the four geometry classes
  (official / derived-road-network / straight-line / missing) are explicitly separated.
- Service origin/destination equal their route's origin/destination (0 mismatches).
- Fare origin/destination equal their route's origin/destination (0 mismatches).
- Interstate records (155 stops) retained and classified, not nationalised.

## 6. Interpretation

The dataset is **structurally and referentially sound** (0 errors) and carries **five
documented, intentional imperfections** (preserved data gaps and two flagged derived
geometries). Per §12, warnings are reported separately from errors and were **not**
resolved by deletion, reordering or invention. A clean error count here means integrity,
**not** completeness or official verification — coverage remains partial
(see `geographic_data_report.md` §5).
