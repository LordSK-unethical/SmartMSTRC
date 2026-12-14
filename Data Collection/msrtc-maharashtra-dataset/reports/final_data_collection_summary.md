# Smart MSRTC — Final Data Collection Summary (Phase 8)

- **Task:** bring the existing Maharashtra MSRTC dataset to a clean, documented,
  prototype-ready state (data engineering only — no application development).
- **Date:** 2026-12-02 · **Phases completed:** 1–8.
- **Result:** a traceable, validated, prototype-ready dataset with an explicit
  Group A / Group B split. Coverage is deliberately partial and every record carries a status.

This document is the §17 final report. Machine-readable counts: `prototype/manifest.json`;
validation: `validation/validation_report.json`.

---

## 1. Exact output directory

```
/run/media/lordsk/DriveX/Smart MSRTC/Data Collection/msrtc-maharashtra-dataset/
```

Full updated dataset (`json/`, `csv/`, `geojson/`), the prototype export (`prototype/`),
all phase reports (`reports/`), scripts (`scripts/`), validation (`validation/`),
resumable checkpoints (`checkpoints/`) and the preserved raw source material (`raw/`).

## 2. Exact ZIP archive path

```
/run/media/lordsk/DriveX/Smart MSRTC/Data Collection/msrtc-maharashtra-prototype-dataset.zip
```

## 3. Total routes collected

**2,440** routes (2,322 MSRTC + 118 third-party candidates), spanning all 36 districts plus
interstate endpoints (Telangana, Karnataka, Gujarat, Madhya Pradesh, Chhattisgarh, Goa).
Completeness: `complete_verified` 552 · `partial_verified` 965 · `endpoint_only` 805 ·
`candidate_unverified` 118.

## 4. Total routes prototype-ready

**450** routes (Group A) — `complete_verified` **and** ≥ 2 geolocated stops. Each preserves its
exact ordered stop sequence. 102 further `complete_verified` routes have < 2 geolocated stops and
sit in Group B. Prototype-ready does **not** mean officially verified route geometry — see §9.

## 5. Total stops

**8,116** stops: `bus_stand` 4,653 · `boarding_stop` 3,086 · `bus_station` 363 · `depot` 14.
Of these, **139** carry coordinates (139 = 10 seed + 129 accepted OSM-derived). 2,003 have a null
`district` and 2,216 a null `taluka` (source gaps, left null).
`route_stops` ordered-sequence rows: **25,603** (all with a contiguous `stop_sequence`).

## 6. Total depots and stations

- **Depots: 278** (official division-wise roster; 36 districts, 32 divisions; `official_verified`).
  Coordinates are **held out** of `depots.json`; 43 provisional coordinates exist only in the
  geographic layer (depot identity unconfirmed).
- **Bus stations / bus stands (stopping-facility records):** 363 `bus_station` + 4,653 `bus_stand`
  = 5,016 facility-type stops. These are stop records, not an official facility audit — recorded
  facility counts in prior official documents differ (568 / 597 / 607 stations; ~250 depots) and
  the dataset is **not** forced to match any single figure.

## 7. Total services and timetables

**4,319** observed services (`official_observed`), all with departure & arrival time and fare;
**1,154** ride on the 450 prototype-ready routes. All 552 `complete_verified` routes have ≥ 1
service.
⚠️ These are **date-specific observations** for travel date **2026-12-03** (accessed 2026-12-02),
**not** a recurring timetable. `operating_days` is **unknown (null) for every service** — no day
pattern was returned by the source and none was invented. No intermediate timing is stored.
31 official division timetable PDFs were retrieved but are **image scans** (0 machine-readable
text) and contributed no parsed rows.

## 8. Total sourced fare records

**2,214** fares, all `INR`, all `official_observed` from the MSRTC reservation portal; **508** on
the 450 prototype routes (every prototype route has ≥ 1 sourced fare). Adult-fare range **₹30–₹1,665**.
**No estimated/derived fare is stored in `fares.json`** — official and derived fares are kept
strictly separate (brief §8); no derived fares were generated.

## 9. Number of routes with usable geometry

| geometry class | routes | official? |
|---|---:|---|
| officially-sourced MSRTC geometry | **0** | (none available) |
| derived road-network geometry (OSRM) | **7** | no (`official_geometry: false`) |
| straight-line approximation (geolocated stops) | **450** | no |
| missing geometry | 1,983 | — |

**457** routes have *some* usable derived geometry; **7** have real (derived) road geometry. No
route is labelled as having official MSRTC geometry. Each derived geometry records the
`input_stop_ids` used, so its construction is traceable.

## 10. Geographic record counts (5,173 matched targets)

| class | stops | depots | total |
|---|---:|---:|---:|
| `verified` (accepted) | 129 | 32 | **161** |
| `high_confidence_candidate` (provisional) | 74 | 6 | 80 |
| `low_confidence_candidate` (provisional) | 40 | 3 | 43 |
| `ambiguous` (held) | 319 | 18 | 337 |
| `unresolved` (no match) | 4,333 | 219 | 4,552 |
| **`quarantined`** (wrong-district, preserved & excluded) | — | — | **23** |

- Verified **161** → **129** accepted stop coordinates written into the catalogue (the 32 depot
  matches were deliberately **not** written; an OSM bus-stand match does not establish depot identity).
- The **23 quarantined** records remain excluded and were **not** reintroduced.
- 9 stops carry a non-Maharashtra `district` with `state = Maharashtra`; the contradiction is
  **preserved**, not silently fixed.
- OSRM cache: 12 entries → **7 usable**, 4 unusable, 1 unavailable.

## 11. Validation errors and warnings

`scripts/validate_dataset.py` — **0 errors, 5 warnings** (none suppressed):

| code | count | nature |
|---|---:|---|
| `DUP_ROUTE_STOP` | 104 routes | a stop legitimately reappears (junction/"fata" / town-loop); sequence preserved, not de-duplicated |
| `DISTRICT_STATE_CONFLICT` | 9 stops | non-Maharashtra district vs `state=Maharashtra`; preserved (§9) |
| `NULL_DISTRICT` | 2,003 stops | genuine source gap; left null (§14.3) |
| `GEOM_ENDPOINT` | 2 routes | a derived geometry's origin stop has no coordinate; transparency notice |

Structural checks all pass: 0 duplicate IDs, 0 broken foreign keys, 0 non-contiguous sequences,
0 malformed time formats, 0 invalid fares, JSON↔CSV row counts consistent, 0 features claiming
`official_geometry: true`, and 0 GeoJSON geometry errors. 74 hermetic unit tests pass
(28 + 30 + 16). A clean error count means **integrity, not completeness or official verification**.

## 12. Source coverage and source limitations

- **46 sources** registered with reliability tier and retrieval metadata (`json/sources.json`).
  Core data is `tier_1_official`: the MSRTC bus-stands/depots directory, the depot-manager roster,
  the Shivshahi/Shivneri service pages and the MSRTC online reservation portal (`npublic.msrtcors.com`).
- **`tier_3_geographic`** (local Maharashtra OSM extract): used for **coordinates only**, never as
  proof of MSRTC operation. **`tier_4_supplementary`** (third-party route index): 118 candidates,
  kept out of verified counts.
- **Limitations honest by construction:** coordinate coverage 12.6 % of route-stop rows; services
  and fares are single-date observations; operating days unknown; 31 PDF timetables are scans;
  2,003 stops lack a district; depot coordinates provisional. No bulk geocoding or routing was run
  and no source was overwritten.

## 13. Work that remains unfinished (Group B — preserved, not discarded)

- 1,990 routes not yet prototype-ready (endpoint-only / partial / non-geolocated complete / third-party).
- 7,977 stops without coordinates; 2,003 without district; 2,216 without taluka.
- 23 quarantined matches awaiting individual re-evidence; 337 ambiguous + 123 provisional candidates
  awaiting human review; 97 same-district name-collision groups.
- Operating days, intermediate timing and a permanent fare table (need OCR or a structured official feed).
- 32 verified depot-coordinate candidates held pending depot-identity evidence.

## 14. How to inspect and use the final dataset

```bash
BASE="/run/media/lordsk/DriveX/Smart MSRTC/Data Collection/msrtc-maharashtra-dataset"

# Load the prototype bundle
python3 -c "import json; print(len(json.load(open('$BASE/prototype/group_a/routes.json'))),'prototype routes')"

# Full statewide catalogue
ls "$BASE/json" "$BASE/csv" "$BASE/geojson"

# Re-run validation and the prototype export
python3 "$BASE/scripts/validate_dataset.py" --json "$BASE/validation/validation_report.json"
python3 "$BASE/scripts/export_prototype.py"

# Other tools
python3 "$BASE/scripts/reconcile_catalogue.py" routes|stops|facilities|services|fares|integrity
python3 "$BASE/scripts/apply_verified_coordinates.py"          # dry-run by default
python3 "$BASE/scripts/export_geojson.py"
cd "$BASE/scripts" && python3 -m unittest test_geocoding_pipeline test_matcher_repair test_geographic_correction
```

Field meanings, status vocabularies and the Group A/B split rule are documented in
`prototype/README.md`. Per-phase detail: `reports/data_collection_baseline.md`,
`route_collection_report.md`, `stops_and_facilities_report.md`, `timetable_collection_report.md`,
`fare_collection_report.md`, `geographic_data_report.md`, `final_validation_report.md`.

---

### Deliverable checklist (brief §13)

| deliverable | status |
|---|---|
| Updated routes / stops / route_stops / services / fares / depots — JSON + CSV | ✅ `json/`, `csv/` |
| Updated geographic GeoJSON | ✅ `geojson/` (6 layers) |
| Source registry | ✅ `json/sources.json` (46) |
| Prototype-ready dataset export | ✅ `prototype/` (Group A + B + manifest + README) |
| 8 required reports | ✅ `reports/` |
| Validation / reconciliation / collection scripts + run instructions | ✅ `scripts/` + §14 |
| Final ZIP archive | ✅ `msrtc-maharashtra-prototype-dataset.zip` |

**Bottom line — honest numbers:** 450 prototype-ready routes · 8,116 stops (139 geolocated) ·
278 depots · 4,319 observed services (1,154 prototype) · 2,214 observed fares (508 prototype) ·
7 derived OSRM + 450 straight-line geometries · 0 official geometries · 161 verified / 123
provisional / 337 ambiguous / 4,552 unresolved / 23 quarantined geographic targets · 0 validation
errors, 5 documented warnings.
