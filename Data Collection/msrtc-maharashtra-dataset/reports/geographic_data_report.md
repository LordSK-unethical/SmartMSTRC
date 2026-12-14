# Phase 6 — Geographic Data Report

- Scope: accepted coordinate records, the quarantine set, district/state integrity, and
  the derived geographic layers produced for the prototype.
- Mode: **read-only preparation + derived-layer export.** No new geocoding; **OSRM was
  NOT run**; no network calls. Only the pre-existing corrected cache was re-emitted.
- Tooling: `scripts/export_geojson.py`.

---

## 1. Coordinate status — what is accepted, and at what confidence

Source of truth for accepted coordinates: `raw/geographic/local_matches_final_candidate.json`
(the corrected, quarantined local-OSM matcher output).

| class | stops | depots | written into catalogue? |
|---|---:|---:|---|
| `verified` (accepted) | 129 | 32 | stops **yes** (`json/stops.json`); depots **no** (held) |
| `high_confidence_candidate` | 74 | 6 | no (provisional layer only) |
| `low_confidence_candidate` | 40 | 3 | no (provisional layer only) |
| `ambiguous` (held) | 319 | 18 | no (ambiguous layer only) |
| `unresolved` (no match) | 4,333 | 219 | no |

Plus the **10 seed stop coordinates** already present in `stops.json`.

**Total stops with usable coordinates now = 139** (10 seed + 129 verified), covering
**32 districts**. This is 1.7 % of the 8,116 stops — an honest, partial coverage.

### 1.1 Route-stop population

| metric | value |
|---|---:|
| route_stop rows with a geolocated stop | 3,226 / 25,603 (**12.6 %**) |
| `complete_verified` routes with ≥2 geolocated stops | **450** |
| of those, excluding 4 operationally-unusable routes | **446** |

The 450 / 446 figures are the brief's "geographically eligible provisional routes". They
are **not** officially verified routes — eligibility means only "≥2 of this route's stops
have an accepted OSM-derived coordinate".

---

## 2. Quarantine — 23 records kept OUT, not reintroduced

`raw/geographic/local_matches_geographic_quarantine.json` holds the **23 records** whose
coordinates are geometrically inconsistent with their claimed district (e.g. a "Talegaon"
stop matched to a same-named place ~538 km away near Amravati; "Shivajinagar Pune Depot"
matched to a Shivajinagar plot inside Mumbai). They matched a same-named place in the
**wrong** district.

- They were reclassified to `manual_review`/`ambiguous` or `no_match`/`unresolved`.
- Their original coordinates, OSM references and pre-quarantine status are **preserved**
  in the record (`quarantined: true`, `entry`, `evidence`).
- **They were NOT reintroduced** by the Phase-3 write-back (the write-back requires
  `status=success AND confidence=verified AND not quarantined`).
- Route-eligibility impact: quarantining them reduced eligible routes from 479 → 450
  (up to **29 routes** were eligible only because of these implausible coordinates).

---

## 3. District / state integrity — contradictions preserved, not silently fixed

The normalised district classification (`raw/geographic/district_classification.json`)
resolves every record into `maharashtra_district` (6,236), `interstate_location` (155),
`unknown_district` (2,003) or `invalid_unrecognized` (0).

⚠️ **Preserved contradictions (recorded, not corrected):** `Mancherial` (7 stops) and
`Karimnager` (2 stops) are **Telangana** districts, but their `state` field says
**Maharashtra**. The district value and state value were both left untouched; the
contradiction is recorded in the classification `reason`. §9 forbids silently changing a
source's original district or state.

- **155** stops are interstate locations (Karnataka 39, MP 36, Telangana 31, Gujarat 29,
  Goa 6, Chhattisgarh 5, etc.) — retained as legitimate interstate endpoints.
- **2,003** stops have an empty district (`unknown_district`) — a genuine source gap
  (see `stops_and_facilities_report.md` §2.2).

---

## 4. Derived geographic layers produced

All layers are under `geojson/` (CSV twins under `csv/`). **Every feature carries
`geometry_class` and `official_geometry: false`** so official, derived-road-network,
straight-line and missing geometry can never be confused.

| file | features | `geometry_class` | meaning |
|---|---:|---|---|
| `geojson/stops_verified.geojson` | 129 | `stop_point_verified_osm` | accepted OSM-derived stop points |
| `geojson/stops_provisional.geojson` | 114 | `stop_point_candidate` | high/low candidates, **not** accepted |
| `csv/stops_ambiguous_held.csv` | 319 | — | ambiguous, held for review (CSV — only 3 of 319 carry a coordinate) |
| `geojson/stops_quarantined.geojson` | 23 | `point_quarantined_do_not_use` | quarantined points, **excluded** |
| `geojson/depots_provisional.geojson` | 43 | `depot_point_provisional` | depot coords; **depot identity unconfirmed** |
| `geojson/routes_derived_geometry.geojson` | 7 | `route_geometry_derived_road_network_osrm` | OSRM road geometry (derived) |
| `geojson/routes_straightline.geojson` | 450 | `route_geometry_straight_line_approximation` | straight segments between geolocated stops |
| `csv/depots_coordinates_provisional.csv` | 43 | — | provisional depot coordinates |
| `csv/routes_derived_geometry.csv` | 7 | — | usable derived geometries |

### 4.1 The four geometry classes, kept strictly separate (per §9)

| class | count | source | official? |
|---|---:|---|---|
| officially-sourced MSRTC geometry | **0** | — | (none available) |
| derived road-network geometry (OSRM) | **7** | OSRM public router | no |
| straight-line approximation | **450** | computed from geolocated stops | no |
| missing geometry | 2,003 complete / rest | — | — |

**No route is labelled as having official MSRTC geometry.** The 7 OSRM entries are
`official_geometry: false`, `geometry_source: OSRM`. All 450 straight-line geometries
carry an explicit note that they do not follow roads.

### 4.2 Route geometry from the OSRM cache

`raw/geographic/osrm_route_cache_corrected.json` holds **12** entries:
`usable` **7**, `unusable` **4**, `unavailable` **1**. Only the **7 usable** entries are
re-emitted as geometry. Each records `input_stop_ids`, `geolocated_stops_used`,
`distance_m`, `duration_s` and `derived_at`, so the stops used to build each geometry are
traceable. The 4 unusable routes (`RTE_NP_KOLHAPUR_DADAR_EAST_*`, `RTE_NP_KOLHAPUR_RATNAGIRI_58AB4B`)
are excluded from eligibility.

---

## 5. Assessment & limitations

**What the prototype can map:** 139 stop points across 32 districts; 450 routes with a
straight-line approximation; 7 routes with real (derived) road geometry; 43 provisional
depot points.

**Honest limitations:**
- Coordinate coverage is **12.6 %** of route-stop rows — the map will be sparse.
- Coordinates are **OSM-derived**, not official MSRTC geometry; several matched objects
  are city/municipal stands (flagged in `manual_review`).
- Depot coordinates are **provisional** — an OSM bus-stand match does not establish
  depot identity (§14.6), so they are kept out of `json/depots.json`.
- 23 quarantined records remain excluded; nothing was reintroduced.
- Interstate district/state contradictions are preserved as explicit issues.
- No OCR, no new geocoding and no OSRM routing was performed — coverage was **not**
  inflated artificially (§14.12).
