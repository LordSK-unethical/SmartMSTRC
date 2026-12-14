# Smart MSRTC — Prototype-Ready Dataset (`prototype/`)

Derived, self-contained export of the Maharashtra MSRTC dataset for the **early
prototype** (passenger app / conductor app / admin dashboard) of the *Smart MSRTC*
Diploma-IT capstone.

- **Generated:** 2026-12-02 · **Source of truth:** `../json/*.json` (the full statewide catalogue)
- **Scope:** Maharashtra MSRTC network — all 36 districts, inter-district, cross-district and
  Maharashtra-linked interstate routes, bus stations, depots, passenger stops, ordered route
  sequences, an observed service+timetable sample and an observed fare sample.
- **What it is NOT:** it is **not** an official MSRTC database, **not** a complete statewide
  timetable and **not** a permanent fare table. Coverage is deliberately partial and every
  record carries an explicit status. See *Limitations* below before trusting any number.

This export is produced by `../scripts/export_prototype.py` (read-only w.r.t. all source files).
Machine-readable counts: [`manifest.json`](manifest.json).

---

## 1. Directory layout

```
prototype/
├── README.md              this data dictionary
├── manifest.json          counts, split rule, status vocabulary
├── group_a/               PROTOTYPE-READY subset (self-contained)
│   ├── routes.json|.csv           450 routes — complete ordered sequence + ≥2 geolocated stops
│   ├── route_stops.json|.csv      18,885 ordered stop-sequence rows for those routes
│   ├── stops.json|.csv            4,027 stops referenced by Group-A routes
│   ├── services.json|.csv         1,154 observed services on those routes
│   ├── fares.json|.csv            508 observed fares on those routes
│   ├── depots.json|.csv           278-depot official roster (state-wide reference)
│   ├── districts.json|.csv        36 districts (state-wide reference)
│   └── sources.json|.csv          46-source provenance registry
├── group_b/               INCOMPLETE STATEWIDE remainder (preserved, self-contained)
│   ├── routes.json|.csv           1,990 routes (endpoint-only / partial / non-geolocated complete / third-party)
│   ├── route_stops.json|.csv      6,718 ordered rows for those routes
│   ├── stops.json|.csv            1,469 stops referenced by Group-B routes
│   ├── services.json|.csv         3,165 observed services on those routes
│   └── fares.json|.csv            1,706 observed fares on those routes
└── geographic/            derived geographic layers (all `official_geometry: false`)
    ├── stops_verified.geojson             129 accepted OSM-derived stop points
    ├── stops_provisional.geojson          114 high/low candidates (NOT accepted)
    ├── stops_quarantined.geojson          23 quarantined points (DO NOT USE)
    ├── stops_ambiguous_held.csv           319 ambiguous matches (review list)
    ├── depots_provisional.geojson/_coordinates_provisional.csv  43 depot coords, identity UNCONFIRMED
    ├── routes_derived_geometry.geojson/_geometry.csv            7 OSRM road geometries (derived)
    └── routes_straightline.geojson        450 straight-line approximations (derived)
```

### Group A / Group B split rule

- **Group A (prototype-ready)** = routes whose `completeness_status == "complete_verified"`
  **and** which have **≥ 2 geolocated stops**. These are the routes the prototype can map and
  search end-to-end.
- **Group B (incomplete statewide)** = **every other preserved route.** Nothing is deleted —
  Group A + Group B routes = all 2,440 catalogue routes. Group B is usable for stop lists,
  relationships and search *without* map rendering.

`routes`, `route_stops`, `services` and `fares` split **exhaustively** (A + B = full catalogue).
`stops` are split by the routes that reference them, so a stop served by both an A and a B
route appears in **both** stop tables (831 such stops). 3,451 stops are referenced by no
`route_stop` at all and exist only in the full catalogue `../json/stops.json`.

---

## 2. Status vocabularies (do not guess — this is what each value means)

### 2.1 `prototype_group` (added by this export, every exported record)
| value | meaning |
|---|---|
| `A_prototype_ready` | route has a complete ordered sequence and is mappable (≥2 geolocated stops) |
| `B_incomplete_statewide` | preserved record that is not yet prototype-ready |

### 2.2 `prototype_status` (added by this export, on routes only)
| value | applied to | meaning |
|---|---|---|
| `verified` | Group-A routes | complete, official ordered stop sequence + ≥2 geolocated stops |
| `sourced_unverified` | `partial_verified` routes | sourced sequence, but some stops/relationships missing |
| `needs_review` | `endpoint_only` routes | only origin + destination known |
| `unresolved` | `candidate_unverified` routes | third-party listing, no official confirmation |

### 2.3 Pre-existing status fields (carried through unchanged)
| field | values | meaning |
|---|---|---|
| `verification_status` | `official_verified`, `official_observed`, `third_party_verified`, `unverified` | how strongly the *record* is sourced. `official_observed` = observed on an official MSRTC system on a date, **not** a permanent published fact. |
| `completeness_status` (routes) | `complete_verified`, `partial_verified`, `endpoint_only`, `candidate_unverified` | how complete the ordered stop sequence is |
| `coordinate_verification_status` (stops) | `verified_local_osm_name_match`, `osm_st_stand_name_match`, … ; null | how the coordinate was obtained — an **OSM name match**, never an official survey |
| `coordinate_accuracy` (stops/depots) | `osm_derived`, … ; null | accuracy class of the coordinate |
| `schedule_type` (services) | `date_specific_observed` | the service was observed for one travel date only |
| `validity_period` (fares) | `date_specific_observation` | the fare is a one-date observation |

> **Rule:** a coordinate being OSM-derived does **not** make an MSRTC facility official, and a
> record passing structural validation is **not** thereby "verified" (brief §12/§14).

---

## 3. Data dictionary

### 3.1 `routes.json` — id, endpoints, districts, completeness
`route_id` · `route_name` · `origin_name` · `destination_name` · `origin_stop_id` ·
`destination_stop_id` · `origin_district` · `destination_district` · `origin_state` ·
`destination_state` · `direction` · `districts_traversed[]` · `crosses_state_boundary` ·
`via_stops_text[]` · `stop_count` · `route_distance_km` · `estimated_duration` · `route_type`
(`interdistrict`/`intradistrict`/`interstate`/`ac_express`/`candidate_third_party`) ·
`operating_status` · `operator` · `completeness_status` · `stop_sequence_complete` ·
`geometry_status` (all `unavailable` — no official geometry exists) · `geometry_source` ·
`source_ids[]` · `verification_status` · `notes`
**+ export fields:** `prototype_status`, `prototype_group`, `geolocated_stops`.

### 3.2 `stops.json` — stop / bus-stand / bus-station / depot-as-stop
`stop_id` · `official_name` · `name_en` · `name_mr` (Devanagari) · `stop_code` · `aliases[]` ·
`merged_from[]` · `stop_type` (`bus_stand` / `boarding_stop` / `bus_station` / `depot`) ·
`district` · `raw_district_name` · `taluka` · `city_or_town` · `state` · `latitude` ·
`longitude` · `coordinate_source` · `coordinate_accuracy` · `coordinate_verification_status` ·
`osm_id` · `address` · `phone` · `std_code` · `portal_stop_id` · `portal_label` ·
`source_ids[]` · `verification_status` · `is_passenger_stop` · `is_depot` · `is_seed_record` ·
`manual_review` · `notes`
**+ export field:** `prototype_group`, `has_coordinates`.
`latitude`/`longitude` are `null` for all but 139 stops (see *Limitations*).

### 3.3 `route_stops.json` — the **ordered** stop sequence (never re-sorted)
`route_stop_id` · `route_id` · `stop_id` · `stop_name` · `stop_code` · **`stop_sequence`**
(1..N, contiguous) · `direction` · `district` · `state` · `stage_no` ·
`distance_from_origin_km` · `duration_from_prev` · `halt_time` · `arrival_time_offset` ·
`departure_time_offset` · `boarding_allowed` · `alighting_allowed` · `source_id` ·
`verification_status` · `sequence_complete` · `is_origin` · `is_destination` · `notes`
**+ export field:** `prototype_group`.
⚠️ A `stop_id` may legitimately appear more than once (junction/"fata" or town-loop patterns);
this is preserved, **not** de-duplicated.

### 3.4 `services.json` — observed services (one travel date)
`service_id` · `route_id` · `service_no` (raw source string) · `service_name` ·
`service_category` · `bus_type` · `departure_stop_id` · `departure_time` (HH:MM) ·
`arrival_stop_id` · `arrival_time` · `duration` · `operating_days` (**null — unknown**) ·
`schedule_type` · `valid_from` · `valid_until` · `fare` · `currency` (`INR`) ·
`service_status` · `source_id` · `observation_date` (e.g. `2026-12-03`) ·
`verification_status` · `notes`
**+ export field:** `prototype_group`.
⚠️ These are **date-specific observations**, not a recurring timetable. `operating_days` is
unknown for every row and must not be assumed to be "daily".

### 3.5 `fares.json` — observed fares
`fare_id` · `route_id` · `origin_stop_id` · `origin_name` · `destination_stop_id` ·
`destination_name` · `service_category` · `bus_type` · `adult_fare` (INR) · `child_fare`
(null) · `concession_category` · `reservation_charges` (null) · `other_surcharges` (null) ·
`currency` · `source_id` · `observation_date` · `validity_period` · `verification_status` ·
`notes`
**+ export field:** `prototype_group`.
Only **observed** fares are present. No estimated/derived fare is stored here (brief §8).

### 3.6 `depots.json` — official depot roster (state-wide reference)
`depot_id` · `depot_name_en` · `depot_name_mr` · `division` · `district` · `state` ·
`std_code` · `phone` · `mobile` · `latitude`/`longitude` (**null — see geographic/**) ·
`coordinate_source` · `coordinate_accuracy` · `osm_id` · `linked_stop_id` ·
`historical_stop_ids[]` · `source_ids[]` · `verification_status` · `manual_review` · `notes`
Coordinate columns are intentionally null; 43 provisional depot coordinates live only in
`geographic/depots_provisional.geojson` with `depot_identity_confirmed: false`.

### 3.7 `districts.json` — 36 districts + rollups
`district_id` · `district_name` · `historical_names[]` · `msrtc_division` · `msrtc_region` ·
`state` · `depot_count` · `stop_count` · `stops_with_coords_count` · `routes_originating_count` ·
`routes_terminating_count` · `routes_traversing_count` · `complete_routes_count` ·
`partial_or_endpoint_routes_count` · `services_count` · `coverage_status` ·
`last_research_date` · `source_ids[]` · `notes`

### 3.8 `sources.json` — provenance registry
`source_id` · `source_name` · `source_type` · `organization` · `source_url` ·
`document_title` · `publication_date` · `access_date` · `page_number` · `relevant_section` ·
`license_or_usage_notes` · `reliability_level` (`tier_1_official`, `tier_3_geographic`,
`tier_4_supplementary`, `derived`) · `access_status` · `notes`.
Every data row references its provenance through `source_id`/`source_ids`.

---

## 4. Geographic layers — geometry classes are kept strictly separate (brief §9)

Every feature carries `geometry_class` and `official_geometry`. **No feature is official
MSRTC geometry.**

| layer | features | `geometry_class` | usable? |
|---|---:|---|---|
| `geographic/stops_verified.geojson` | 129 | `stop_point_verified_osm` | accepted OSM-derived stop points |
| `geographic/stops_provisional.geojson` | 114 | `stop_point_candidate` | held — investigate first |
| `geographic/stops_ambiguous_held.csv` | 319 | — | held review list |
| `geographic/stops_quarantined.geojson` | 23 | `point_quarantined_do_not_use` | **excluded** — wrong-district matches |
| `geographic/depots_provisional.geojson` | 43 | `depot_point_provisional` | identity unconfirmed |
| `geographic/routes_derived_geometry.geojson` | 7 | `route_geometry_derived_road_network_osrm` | derived OSRM road geometry |
| `geographic/routes_straightline.geojson` | 450 | `route_geometry_straight_line_approximation` | straight segments, **not roads** |
| officially-sourced MSRTC geometry | **0** | — | none available |

The 7 OSRM geometries record `input_stop_ids` and `geolocated_stops_used`, so the stops that
produced each geometry are traceable. Never colour a straight-line approximation as a real road.

---

## 5. Provenance

Sources are ranked `tier_1_official` (MSRTC website/portal and Maharashtra government
documents) → `tier_3_geographic` (OpenStreetMap, **geographic context only — an OSM match is
not proof of MSRTC operation**) → `tier_4_supplementary`. The 46 entries in `sources.json`
record name, URL/document, retrieval date, what was extracted and how it may be used.
Raw source material (official HTML, the npublic reservation responses, geographic correction
artifacts, audit reports) is preserved outside this export in `../raw/` and `../reports/`.

---

## 6. Limitations (read before presenting numbers)

- **Coordinate coverage is 12.6 % of route-stop rows** (139 of 8,116 stops). The map is sparse
  by design — **no bulk geocoding was run** (brief §14.12).
- Coordinates are **OSM-derived**, not official MSRTC geometry. Some matched OSM objects are
  municipal stands or railway stations (flagged `manual_review`).
- **2,003 stops have no `district` and 2,216 have no `taluka`** — genuine source gaps, left
  null rather than invented.
- **9 stops** carry a non-Maharashtra `district` with `state = Maharashtra`; the contradiction
  is **preserved**, not silently fixed.
- **Services and fares are single-date observations** (2026-12-03); operating days are unknown;
  no intermediate timing is stored.
- **31 official timetable PDFs are image scans** (0 machine-readable text) and contributed no rows.
- **Depot coordinates are provisional** and depot identity from an OSM bus-stand match is **not**
  established — they are deliberately kept out of `depots.json`.
- The 23 quarantined matches remain excluded and were **not** reintroduced.

Validation: **0 errors, 5 documented warnings** — see `../reports/final_validation_report.md`.

---

## 7. How to use this export

```bash
# Everything is plain JSON/CSV/GeoJSON — no dependencies.
# 1. Load the prototype bundle:
python3 -c "import json; r=json.load(open('group_a/routes.json')); print(len(r),'routes')"

# 2. Find services on a prototype route (journey search):
#    route_id -> group_a/services.json (departure_time, arrival_time, fare)

# 3. Render the map:
#    group_a/stops.json (lat/lon where present) + geographic/routes_derived_geometry.geojson
#    Always branch on geometry_class / official_geometry before styling.
```

Regenerate this export any time with:

```bash
cd ..    # msrtc-maharashtra-dataset/
python3 scripts/export_prototype.py
```
