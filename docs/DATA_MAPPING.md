# Data Mapping — dataset JSON → PostgreSQL → domain

Canonical source: `Data Collection/msrtc-maharashtra-dataset/json/*.json`
(declared source of truth; `csv/` is a verified cell-equivalent mirror and is
not imported separately). GeoJSON sidecars in `geojson/` supply derived route
geometry only. Importer: `backend/app/providers/postgres/importer.py`.

## Entity mapping (all eight canonical entities imported)

| Dataset file | Table | PK | Key relationships |
|---|---|---|---|
| sources.json (46) | `sources` | `source_id` | provenance registry; all other tables reference via `source_id(s)` |
| districts.json (36) | `districts` | `district_id` | `district_name` unique; stored rollups imported **as-is** (known-stale snapshot, see DATA_ASSESSMENT) |
| stops.json (8,116) | `stops` | `stop_id` | `stop_code`, `portal_stop_id` unique-where-present; district is **text** |
| depots.json (278) | `depots` | `depot_id` | `linked_stop_id → stops` (14 present); district/division text |
| routes.json (2,440) | `routes` | `route_id` | `origin_stop_id`, `destination_stop_id → stops`; + derived `prototype_status/group` |
| route_stops.json (25,603) | `route_stops` | `route_stop_id` | `route_id → routes`, `stop_id → stops`, `source_id → sources`; UNIQUE(route_id, stop_sequence) |
| services.json (4,319) | `services` | `service_id` | `route_id`, departure/arrival stops, `source_id` |
| fares.json (2,214) | `fares` | `fare_id` | `route_id`, origin/destination stops, `source_id` |
| geojson/routes_derived_geometry.geojson (7) + routes_straightline.geojson (450) | `route_geometries` | `route_id` | OSRM-derived rows win over straight-line for the same route → 452 rows; `official_geometry=false` always |

List fields (`aliases`, `source_ids`, `districts_traversed`, …) are stored as
JSON arrays and mapped back to tuples in the domain layer. Dataset fields with
no domain counterpart yet (stops `phone/std_code/portal_*`, routes
`via_stops_text`, route_stops textual offsets) are **stored in the DB** and
available to future API versions; the current domain/API surface is unchanged.

## Derived fields added at import (documented rules, no invention)

- `stops.coordinate_status`: `verified` iff `coordinate_verification_status =
  verified_local_osm_name_match` (129 stops); `provisional` for the other 10
  sourced coordinates; `unavailable` when no coordinate. Quarantined points
  exist only in sidecar geojson and are never imported as stop locations.
- `routes.prototype_group/status`: group A (`A_prototype_ready`/`verified`)
  iff `completeness_status=complete_verified` **and** ≥2 geolocated stops
  (yields exactly 450, matching `prototype/manifest.json`); else group B with
  status by completeness (`partial_verified→sourced_unverified`,
  `endpoint_only→needs_review`, `candidate_unverified→unresolved`).
- Divisions: no table — derived at read time from distinct
  `depots.division` ∪ `districts.msrtc_division` values (36 rows on real data),
  `division_id = DIV_<slug(name)>`, counts live-counted. Mirrors the mock builder.

## Types/nullability notes

Dates (`observation_date`, `last_research_date`) parsed to DATE; times and
durations kept as TEXT (dataset formats are heterogeneous: `HH:MM`, timedelta
strings, `''`). Empty-string offset fields (661 route_stop rows) normalize to
NULL. `operating_days`, child fares etc. stay NULL where the dataset is NULL —
the API reports them unknown, never assumed.
