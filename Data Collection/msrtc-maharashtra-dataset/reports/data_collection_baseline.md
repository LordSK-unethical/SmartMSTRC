# MSRTC Maharashtra — Data Collection Baseline (Phase 1)

- **Date:** 2026-12-02
- **Scope:** *inspection and gap analysis only.* No source file was modified to produce this report.
- **Dataset root:** `msrtc-maharashtra-dataset/`
- **Backup (frozen pre-existing snapshot):** `msrtc-maharashtra-dataset-backup-20261202T102246Z/`
- **Prior phase outputs inspected:** `reports/*`, `raw/geographic/*`, `geographic_correction_audit_20261202/*`

> This is an early-prototype dataset. The goal is a **reliable, traceable, useful** prototype dataset — not 100 % statewide coverage.

---

## 1. Existing files and their purpose

### Structured dataset (`json/` + `csv/`)
| file | rows | purpose |
|---|---:|---|
| `routes.json` / `.csv` | 2,440 | route catalogue (id, O/D, districts, type, completeness, geometry status) |
| `stops.json` / `.csv` | 8,116 | stops, bus stands, bus stations, the 14 depot-as-stop rows |
| `route_stops.json` / `.csv` | 25,603 | ordered stop sequences per route (stage, distance, halts, offsets) |
| `services.json` / `.csv` | 4,319 | observed services (time, category, fare, source) |
| `fares.json` / `.csv` | 2,214 | observed fares |
| `depots.json` / `.csv` | 278 | depot roster (division, district, phone, manager source) |
| `districts.json` / `.csv` | 36 | all Maharashtra districts + rollups |
| `sources.json` / `.csv` | 45 | source registry (provenance) |

### Raw source material (`raw/`)
- `raw/official_msrtc/` — official MSRTC HTML pages + parsed JSON (bus stands/depots directory 696 rows, depot-manager roster 249 rows, Shivshahi 311 route records, Shivneri 16, npublic autocomplete 5,888 stops, popular routes, timetable index 31 PDF links), `seed_json/` (the repaired Pune seed).
- `raw/official_msrtc/npublic_searches/` — 380 saved O–D reservation-portal search responses (route details with ordered stops, distances, times, fares).
- `raw/supplementary/` — third-party `msrtc.shivrajsinh.in` route index (136 links) — **tier-4, never treated as official**.
- `raw/geographic/` — local OSM feature extract, matcher runs, audits, caches, OSRM cache.

### Geographic matching artifacts (`raw/geographic/`)
| file | meaning |
|---|---|
| `osm_features_local.json` | offline Maharashtra OSM extract (5,454 features + 494 relations) |
| `local_osm_matches.json` → `_corrected.json` → `local_matches_final_candidate.json` | matcher output → false-positive-repaired → **161 verified** (23 quarantined) |
| `verified_matches_audit.json` | flag audit of the 184 pre-quarantine verified matches |
| `osrm_route_cache_corrected.json` | 12 derived-geometry entries: **7 usable, 4 unusable, 1 unavailable** |
| `geocoded_cache.json` (+ backups) | provider geocoding attempt cache (mostly failed — see §5) |

### Reports (`reports/`)
13 markdown reports + `verified_match_risk_audit.csv` from prior phases (final statewide, geocoding audit/investigation/recovery, geographic matching quality, local-matching before/after + QA, manual review required, OSRM readiness, post-correction verified-coordinate audit, route eligibility comparison, stage-E pilot, statewide coverage).

### Scripts (`scripts/`)
`normalize_data.py`, `harvest_official_pages_and_stops.py`, `harvest_npublic_routes.py`, `enrich_stops_and_gaps.py`, `geocode_and_geometry.py`, `local_match_run.py`, `local_match_corrected.py`, `derive_route_geometry.py`, plus tests `test_geocoding_pipeline.py`, `test_matcher_repair.py`, `test_geographic_correction.py`.

### Outside the dataset root
- `msrtc-route-data.zip` — original Pune-only package (PDF + page images + seed json).
- `msrtc-route-data-repair.zip` — earlier Pune repair package (audit + repair scripts and reports).

---

## 2. Existing record counts

| entity | count | key status split |
|---|---:|---|
| routes | 2,440 | `complete_verified` 552 · `partial_verified` 965 · `endpoint_only` 805 · `candidate_unverified` 118 |
| stops | 8,116 | `bus_station` 363 · `bus_stand` 4,653 · `boarding_stop` 3,086 · `depot` 14 |
| route_stops | 25,603 | all have `stop_sequence`; 552 routes `stop_sequence_complete=true` |
| services | 4,319 | all `official_observed`, all have `departure_time` + `fare` |
| fares | 2,214 | all `official_observed`, `INR` |
| depots | 278 | all `official_verified`; **0 coordinates populated** |
| districts | 36 | all present |
| sources | 45 | tier-1 official 41, tier-3 geographic 2, derived 1, tier-4 1 |

**Referential integrity (checked):** 0 broken FKs (route_stops→stops/routes, services→routes, fares→routes); 0 duplicate primary ids in any table.

---

## 3. Collection coverage

- **Routes:** 2,322 MSRTC + 118 third-party candidates. 552 (22.6 %) have complete ordered stop sequences; state-wide reach across **all 36 districts**.
- **Stops:** 5,888 official npublic stop records folded in; districts known for 6,113 stops, **2,003 stops have `district = null`**; **taluka null for 2,216**.
- **Geography:** coordinate pool = **10 seed stop coords + 161 verified matches = 171 distinct geolocated stops**; **3,226 / 25,603 (12.6 %) route-stop rows** are geolocated. **450** complete routes have ≥2 geolocated stops.
- **Services / fares:** 4,319 services and 2,214 fares, all on the 2,019 route ids that appear in npublic reservation searches (all 552 complete routes are covered). All are **single observation-date** (`2026-12-03`) snapshots — no permanent-timetable claim.
- **Depots:** 278 depots merged from the official directory + manager roster, but **no coordinates stored** (32 verified depot coordinates exist in the matcher output but were never written back — see §5).

---

## 4. Missing information (gaps)

| gap | size | note |
|---|---|---|
| Stop coordinates | 8,106 / 8,116 stops have none | core blocker for mapping/geometry |
| Depot coordinates | 278 / 278 have none | 32 verified coords available but not written back |
| Route geometry | 2,440 / 2,440 `geometry_status = unavailable` | only 7 derived OSRM geometries exist (in cache, not exported) |
| `operating_days` | 4,319 / 4,319 null | snapshot observation, not a schedule |
| Stops with unknown district | 2,003 | limits district-plausibility checks |
| Stops with unknown taluka | 2,216 | |
| GeoJSON | none in dataset root | pins/geometry not exported |
| Prototype export | none | no Group A/B separation yet |

---

## 5. Known data-quality problems

1. **Depot coordinates never persisted.** The corrected matcher has **32 verified depot matches** but `depots.json.coordinate_source` is null for all 278 and no lat/lon stored — a write-back gap.
2. **Sparse stop coordinates.** Only 171 distinct geolocated stops; stops are overwhelmingly empty of coordinates (by design — no bulk geocoding was run).
3. **23 quarantined matches** (cross-district false positives: Talegaon/Pune→Amravati, Amboli/Sindhudurg→Palghar, Loni/Yavatmal→Ahilyanagar, Khandala, Khardi, Shivajinagar, etc.) — excluded from the verified pool; see `geographic_correction_audit_20261202/`.
4. **137 non-verified match candidates** (80 high + 43 low + 337 ambiguous/manual_review) held separately; must not be treated as verified.
5. **Shared OSM objects / duplicate coordinates** — legitimate depot↔station complexes (Kagal, Kolhapur, Mumbai Central, Satara) mixed with genuine cross-district collisions (Uran) and common-place-name collisions (Loni, Khardi).
6. **Legacy Photon successes** (5) include a settlement centroid (`STOP_KATRAJ_BS`) and a railway station (`STOP_PUNE_STATION_BS`) — flagged, not deleted (`reports/manual_review_required.md`).
7. **1,999 + 2 district-labelled targets are `UNKNOWN`/Devanagari** — the ASCII-only tokenizer collapses names, the historical root cause of the 47 confirmed false positives (already repaired).
8. **Third-party candidate routes (118)** are `candidate_unverified` and must stay excluded from verified counts.
9. **Prior facilities-count discrepancy** (568 vs 597 vs 607 stations; 250 vs 607 depots) reflects official-source drift — the dataset is **not** forced to match any single figure.

---

## 6. Previously completed work (do not repeat)

- Statewide expansion from Pune-only seed; normalisation + source registry.
- Official harvesting: bus stands/depots (696), depot managers (249), Shivshahi (311) & Shivneri (16) routes, 5,888 npublic stops, 380 O–D reservation searches (services + fares + ordered stops).
- Offline local OSM matching (5,173 targets) + false-positive repair (47 FPs) + geographic correction (23 quarantined).
- Route eligibility recomputation (552 / 479 / 450 / 446) and risk audit of the 161 verified records.
- 74 hermetic regression tests passing.

---

## 7. Proposed remaining work (this task)

| phase | work |
|---|---|
| 2 | Route-catalogue reconciliation + `route_collection_report.md` |
| 3 | Stops/facilities reconciliation + **depot coordinate write-back** + `stops_and_facilities_report.md` |
| 4 | Timetable/service review + `timetable_collection_report.md` |
| 5 | Fare review + `fare_collection_report.md` |
| 6 | Geographic prep + export 7 derived geometries (no OSRM) + `geographic_data_report.md` |
| 7 | Validation scripts + `final_validation_report.md` |
| 8 | Prototype export (Group A/B, JSON/CSV/GeoJSON) + ZIP + `final_data_collection_summary.md` |

**Governing rules carried forward:** never overwrite raw sources; never invent routes/stops/times/fares/coordinates; never treat an OSM object as official MSRTC confirmation; never mark verified merely because structural validation passes; keep derived geometry labelled derived; do not run bulk geocoding or routing.
