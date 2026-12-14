# Phase 3 — Stops, Stations & Depot Reconciliation Report

- Dataset root: `msrtc-maharashtra-dataset/`
- Scope: `json/stops.json` (8,116), `json/depots.json` (278), the facility-related
  geographic artifacts, and their CSV twins.
- Mode: **read-only reconciliation + one documented, backed-up coordinate write-back.**
  No stops or depots were merged, renamed or deleted.
- Backups of every file touched: `checkpoints/phase3/`.
- Tooling: `scripts/reconcile_catalogue.py stops|facilities`, `scripts/apply_verified_coordinates.py`.

---

## 1. Stop catalogue

| metric | value |
|---|---:|
| total stops | 8,116 |
| passenger stops | 8,092 |
| depot-type stops | 14 |
| with coordinates (after Phase-3 write-back) | **139** (was 10) |
| with coordinates (before) | 10 |
| null `district` | 2,003 |
| null `taluka` | 2,216 |
| flagged `manual_review` | 99 |
| records with `merged_from` provenance | 1 |
| duplicate `stop_id` values | **0** |

### 1.1 By type

| stop_type | count | meaning |
|---|---:|---|
| `bus_stand` | 4,653 | MSRTC bus stand / ST stand |
| `boarding_stop` | 3,086 | route pickup/drop-off point |
| `bus_station` | 363 | major bus station |
| `depot` | 14 | stop records typed as a depot |

### 1.2 By state (interstate records preserved, not nationalised)

| state | count |
|---|---:|
| Maharashtra | 7,970 |
| Karnataka | 39 |
| Madhya Pradesh | 36 |
| Telangana | 31 |
| Gujarat | 29 |
| Goa | 6 |
| Chhattisgarh | 5 |

### 1.3 By verification status (unchanged by this phase)

| verification_status | count |
|---|---:|
| `official_verified` | 6,164 |
| `official_observed` | 1,945 |
| `unverified` | 7 |

---

## 2. Gaps and data-quality findings

### 2.1 Coordinate coverage — 10 → 139 (write-back of accepted matches)

Before this phase the structured catalogue carried coordinates for only **10** stops.
`scripts/apply_verified_coordinates.py` copied the coordinates of the
**129 stop targets** in `raw/geographic/local_matches_final_candidate.json` that are
**`status=success` AND `confidence=verified` AND not quarantined** into `stops.json`.

- Rule honoured: only *verified, non-quarantined* matches were written.
  `high_confidence_candidate` (80), `low_confidence_candidate` (43), `ambiguous` (337)
  and `unresolved` (4,552) were **not** written.
- The **23 quarantined** records were **not** reintroduced.
- Each written coordinate carries honest provenance:
  `coordinate_source = SRC_OSM_OSM_PBF_LOCAL`, `coordinate_accuracy = osm_derived`,
  `coordinate_verification_status = verified_local_osm_name_match`, plus `osm_id` and a
  note. The record's overall `verification_status` was **not** changed.
- Coordinates are OSM-derived, **not** official MSRTC geometry.

The 32 verified **depot** targets were **deliberately not** written into `depots.json`
(see §3.3). They are exported only as a provisional derived layer in Phase 6.

### 2.2 Missing district / taluka — genuine source gaps, not to be invented

- **2,003** stops have `district = null`. All carry `state = Maharashtra`. Breakdown:
  `boarding_stop` 1,945 + `bus_stand` 57 + `bus_station` 1. Verification is
  `official_observed` 1,945 + `official_verified` 58.
- Only **51** of the 2,003 have any `raw_district_name`; the majority are npublic
  pickup points whose source response never carried a district.
- **2,216** stops have `taluka = null`.
- **Decision:** district/taluka were **left null**. Filling them from the stop name
  alone would be invention; §14.3 forbids inventing data. This is recorded as an
  explicit, honest coverage limitation.

### 2.3 Name collisions — 406 groups / 1,149 stops (investigated, NOT merged)

| kind | groups | interpretation |
|---|---:|---|
| cross-district (same name, different district) | 309 | genuine homonyms (e.g. multiple "SHIVAJI NAGAR", "MALEGAON", "KHANDALA") — **keep separate** |
| same-district (same name, same district) | 97 | candidate duplicates — **review, do not auto-merge** |

**Decision:** no collision group was merged or deleted. Merging requires evidence of a
single physical facility; §6 ("Investigate before merging or deleting") and §14.2
forbid silent consolidation. The 97 same-district groups are surfaced for human review.

### 2.4 Shared OSM objects — physical identity vs record identity

**28 stops across 12 OSM objects** share the same `osm_id`. These are legitimate
co-located complexes (railway-station + bus-stand pairs, dual-named stands), for example:

| OSM object | stop ids |
|---|---|
| `way/1531434079` | `STOP_PUNE_STATION_BS`, `STOP_PUNE_RLY_STN_BS`, `STOP_PUNE_BS` |
| `way/49685673` | `STOP_NP_5443_MUMBAI_CENTRAL`, `STOP_BSD_MUMBAI_MUMBAI_CENTRAL_AGAR` |
| `node/9794474590` | `STOP_NP_16597_RATNIGIRI_RLY_STN`, `STOP_NP_16599_RATNAGIRI` |
| `way/1216451966` | `STOP_NP_31298_SATARA`, `STOP_NP_32620_SATARA_RLY_STN`, `STOP_BSD_SATARA_SATARA_MAIN_STATION` |

**Rule applied (preserved):** a shared OSM object is treated as a shared *physical
location*, **not** proof that the two records are the same *stop record*. The records
are kept distinct; their shared `osm_id` documents co-location. (This is the same
"physical facility identity vs OSM object identity" distinction mandated by §6/§9.)

### 2.5 `manual_review` records — 99 (kept, not deleted)

The 99 flagged records remain in the catalogue. Two clusters:
1. **OSM objects that are NOT MSRTC** — e.g. `STOP_SASWAD_BS` matched
   `node/7683783250` which is tagged `operator=PMPML` (municipal, not MSRTC); several
   Pune depots whose OSM ref names a bus *stand*, not a depot.
2. **Possible duplicates** — e.g. `STOP_SHIVAJINAGAR_PUNE_BS` vs
   `STOP_NEW_SHIVAJI_NAGAR_PUNE_BS`; `STOP_PUNE_STATION_BS` vs `STOP_PUNE_RLY_STN_BS`.

Coordinates removed by the earlier 2026-12-02 audit (for these records) were **not**
restored by the write-back, because none of them are in the verified set.

---

## 3. Depot / facility catalogue

| metric | value |
|---|---:|
| total depots | 278 |
| with coordinates | **0** (32 verified matches held — see §3.3) |
| null district | 0 |
| state | Maharashtra 278 |
| distinct districts | 36 |
| distinct divisions | 32 |
| depot-type *stop* records (`is_depot`) | 14 |
| depots with `linked_stop_id` | 14 |
| flagged `manual_review` | 8 |

Depot division distribution spans 32 MSRTC divisions (Pune 16, Nashik 15, Akola 15,
Kolhapur 13, Satara 12, … Gadchiroli 3). District assignment is complete and internally
consistent; every depot's `verification_status` is `official_verified` (facility
existence per the official directory).

### 3.1 Facility-count discrepancy — documented, not forced

Official documents report differing facility counts (568 / 597 / 607 bus stations;
~250 depots; 3,639 / 4,150 passenger shelters). These plausibly reflect different
dates, categories or definitions. Per §3 of the brief, **the dataset is not forced to
match any single figure**; this dataset's 278 depot records come from the official
division-wise directory extraction and are labelled as such.

### 3.2 Stop/facility type separation (per §6)

The catalogue keeps these categories distinct: `bus_station` (363), `bus_stand` (4,653),
`passenger pickup/drop-off` (`boarding_stop`, 3,086), `depot` (14 stop records + 278
depot records). Railway stations and settlements matched by name are **not** silently
re-classified as MSRTC facilities — where an OSM object is a railway station or a
settlement centroid it is flagged for review (`manual_review`) instead.

### 3.3 Depot coordinate write-back — deliberate decision NOT to write

All 8 depots that previously had coordinates removed (`DEPOT_PUNE_SWARGATE`, `_BHOR`,
`_BARAMATI`, `_SHIRUR`, `_SASWAD`, `_PIMPRI_CHINCHWAD`, `_BARAMATI_MIDC`, `_MANCHAR`)
carry the preserved 2026-12-02 rationale: the matched OSM object is a *bus stand*, so
depot identity is not established. The corrected matcher now returns 32 depots at
`confidence=verified`, but each matched object is still a bus *stand* / ST stand.

**Decision:** these 32 coordinates are **NOT** written into `depots.json` at this time.
Reason: writing an OSM bus-stand coordinate into a *depot* record would (a) reinterpret
an OSM object as establishing depot identity, which §14.6 forbids, and (b) undo a
preserved prior audit decision without new evidence, which §14.8 forbids. Instead they
are exposed as a clearly-labelled **provisional derived layer** in Phase 6
(`geojson/depots_coordinates_provisional.geojson` + CSV), so the prototype can still
use them while their confidence is explicit.

### 3.4 New source registered

`json/sources.json` referenced `SRC_OSM_OSM_PBF_LOCAL` (via the verified matches) but
had no entry for it. A registry entry was added (45 → 46 sources) describing the local
Maharashtra OSM PBF extract, `reliability_level = tier_3_geographic`, with an explicit
note that an OSM match does **not** confirm official MSRTC status. `sources.csv` was
regenerated to match.

---

## 4. Files changed in this phase

| file | change | backup |
|---|---|---|
| `json/stops.json` | coordinates written for 129 verified stops | `checkpoints/phase3/stops.json` |
| `csv/stops.csv` | regenerated to match | `checkpoints/phase3/stops.csv` |
| `json/sources.json` | +1 source (`SRC_OSM_OSM_PBF_LOCAL`) | `checkpoints/phase3/sources.json` |
| `csv/sources.csv` | regenerated to match | `checkpoints/phase3/sources.csv` |
| `json/depots.json` | **unchanged** | — |

New scripts: `scripts/apply_verified_coordinates.py` (documented, idempotent, dry-run
by default). Change log: `checkpoints/phase3/apply_verified_coordinates_log.json`.

---

## 5. Assessment & remaining work

**Prototype-ready stops:** 139 stops with usable (OSM-derived) coordinates; of these
129 are newly available for the connecting-route geometry pool. 8,092 passenger stops
remain catalogued without coordinates — usable for stop lists and sequences, not mapping.

**Outstanding (Group B, preserved):**
- 2,003 stops with null district and 2,216 with null taluka (source gaps).
- 32 provisional depot coordinates (held out of the core catalogue).
- 97 same-district name-collision groups and 99 `manual_review` stops awaiting a human.
- 337 `ambiguous` + 4,552 `unresolved` geographic targets (Phase 6 reports these).

No stop, station or depot record was merged, renamed or deleted in this phase.
