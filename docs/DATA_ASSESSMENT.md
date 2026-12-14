# Data Assessment (executed checks, 2026-12-15)

Canonical location: `Data Collection/msrtc-maharashtra-dataset/json/*.json`
(declared source of truth in `prototype/manifest.json`; `scripts/export_prototype.py`
and `validate_dataset.py` read JSON. `csv/` is a cell-equivalent mirror —
0 real mismatches; importer reads JSON for native types). `checkpoints/` is an
older snapshot (45 sources) — excluded. `prototype/` is derived — excluded
from import (its rule is reproduced by the importer instead).

## Verified counts (CSV == JSON)

routes 2,440 · route_stops 25,603 · stops 8,116 · services 4,319 ·
fares 2,214 · depots 278 · districts 36 · sources 46. All `*_id` PKs unique,
no nulls. Validator (`validation/validation_report.json`): 0 errors.

## Integrity

- **All ID foreign references: 0 orphans** (route_stops→routes/stops,
  services→routes/stops, fares→routes/stops, routes origin/destination stops,
  all `source_id`/`source_ids[]`→sources, depots.linked_stop_id→stops).
  One designed orphan: `stops.merged_from[]` → `STOP_SWARGATE_PUNE_BS`
  (merged-away record) — stored as data, not FK-enforced.
- `UNIQUE(route_id, stop_sequence)` holds; `(route_id, stop_id)` does not —
  104 routes legitimately repeat a stop. Preserved, never de-duplicated.
- District references are **free text names**, not ids: `stops.district`
  159 non-Maharashtra values + 2,003 null; routes origin/destination district
  include Telangana/Goa/MP/Gujarat for interstate routes; `districts_traversed[]`
  has 112 refs outside the 36-district roster. Depots' district is the only
  fully-referential one (278/278). → DB keeps district text verbatim; no FK on it.

## Quality classifications to preserve (never upgrade)

- Stops: only 139/8,116 have coordinates (lat/lon always paired, all in range,
  all in Maharashtra bbox). `coordinate_verification_status`:
  `verified_local_osm_name_match` 129, `osm_st_stand_name_match` 4,
  `osm_name_match` 4, `osm_generic_name_match` 2, `no_sourced_coordinate` 7,977.
  API mapping: verified_local → `verified`; other coord statuses →
  `provisional` (coordinates returned, labelled); none → `unavailable`.
- Routes: `completeness_status` complete_verified 552, partial_verified 965,
  endpoint_only 805, candidate_unverified 118; `geometry_status=unavailable` ×2,440
  (derived geometry lives only in geojson/ sidecar files).
- Services/fares are **single-date observations** (2026-12-02/03);
  `operating_days`, `valid_from/until`, child fares are 100% NULL — stay NULL.
- Districts: rollup counts are a stored snapshot (e.g. `stops_with_coords_count`
  sums to 10 vs actual 138) — imported as-is, flagged stale; not recomputed silently.
- Depots: 0/278 coordinates in canonical table (43 provisional coords exist only
  in `csv/depots_coordinates_provisional.csv` with identity unconfirmed — not
  imported as depot locations).

## Prototype split (reproduced by importer, verified)

Group A = `complete_verified` AND ≥2 geolocated stops → 450 routes;
Group B = remaining 1,990. A+B partition routes/route_stops/services/fares
exactly; stops overlap (831 in both).

## Known gaps (documented, never invented)

No official geometry; 98.3% of stops have no coordinates; 421 routes have no
services/fares; services have no operating days or intermediate timings;
route-stop time offsets are inconsistent text (`'0'`, `'9:58'`, `''`) —
stored as TEXT. 31 official timetable PDFs are image scans (0 rows contributed).
