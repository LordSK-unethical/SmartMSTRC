# MSRTC Maharashtra — Statewide Local Matching + Controlled Geocoding Pilot: Consolidated Report

**Date:** 2026-12-02 · **Stage:** §1 statewide local matching, §2–3 Geoapify pilot, §4 incremental OSRM, §5 reporting
**Scope:** geographic data only — **no application/backend/frontend/API development was performed.**
**Network policy:** §1 local matching made **zero** network requests. Network was used only inside the §3 Geoapify pilot.

---

## 0. Headline result

| Item | Value |
|---|---|
| Local-match targets processed (offline) | **5,173** (4,895 priority stops + 278 depots) |
| Local matches — raw `success` | **306** (verified 179 · high 85 · low 42) |
| Local matches — `verified` after QA quarantine | **≈ 132** (47 false positives removed) |
| Held for manual review (`ambiguous`) | **315** |
| Unresolved after local matching | **4,632** |
| Geoapify pilot sampled / resolved | **100 / 0** (false-positive rate **0 %**) |
| Geoapify credits used / remaining today | **241** / **≈ 2,759** (Free plan, 3,000/day) |
| Geometrically complete routes (`complete_verified`) | **552** |
| Routes with **≥2 verified stops** (OSRM-eligible) | **249** (244 after FP quarantine) |
| Routes with derived geometry | **11** (7 clean, 4 touched a false-positive stop) |

> ⚠️ **The most important finding is a quality defect in the local matcher**, not a coverage gain: **47 of the 179 `verified` matches (26.3 %) are false positives**. They are documented, quarantined and excluded from usable-coordinate counts; the raw results file is untouched. Detail in §3.2.

---

## 1. Statewide local matching

Run `20261202T111523Z`, candidates from the **local Maharashtra OSM extract** (`raw/geographic/osm_features_local.json`: 5,454 features + 494 relations). **No network.** Results: `raw/geographic/local_osm_matches.json`.

| Status | Count |
|---|---:|
| `success` | 306 |
| `manual_review` | 315 |
| `no_match` | 4,552 |
| **total** | **5,173** |

| Confidence | Count |
|---|---:|
| `verified` | 179 |
| `high_confidence_candidate` | 85 |
| `low_confidence_candidate` | 42 |
| `ambiguous` | 235 |
| `unresolved` | 4,632 |

By target type (success / total): `bus_station` 50/303 · `bus_stand` 32/2,086 · `boarding_stop` 132/2,456 · `depot` 92/278.
Cache merge: **written 5,168 · preserved 5** (pre-existing `success`/`manual_review` entries kept verbatim); timestamped backups taken before every write.

**District-wise coverage:** full table in the companion [statewide local matching coverage report](computer:///run/media/lordsk/DriveX/Smart MSRTC/Data Collection/msrtc-maharashtra-dataset/reports/statewide_local_matching_coverage.md) — 50 district buckets, 25 with ≥1 match. Highest verified: Nagpur (15), Pune (14), Beed (12), Wardha (10), Parbhani (10), Satara (9). Note: **1,999 targets have a null `district`** (`UNKNOWN` bucket, 131 matches) — these are observed route stops (`STOP_OBS_*`) recorded without a district, which is also where the generic-token false positives cluster.

Candidates remain separated from verified coordinates: only `confidence = verified` flows into geometry (`build_verified_stop_coords`); `high`/`low` candidates and `ambiguous` are excluded by construction.

---

## 2. External provider — Geoapify (terms verified live, 2026-12-02)

| Requirement | Finding |
|---|---|
| Free-plan quota | **3,000 credits/day (~90,000/month)**, up to **5 requests/second** (source: pricing + pricing-details pages) |
| Credit cost | Geocoding API = 1 request = 1 credit; **Places API = 1 credit for ≤20 places, +1 credit per additional 20 returned** |
| Commercial/production use | Free plan allowed in development and, with limitations, in production (vendor contact for details) |
| Permanent storage / redistribution | Returned data is OpenStreetMap under **ODbL 1.0** — storage and redistribution permitted **with attribution**; no vendor clause forbids it |
| Attribution (mandatory) | `© OpenStreetMap contributors` **and**, on the Free plan, `Powered by Geoapify` (follow-link) |
| Paid subscription | **Not purchased.** Free plan only; usage kept far under quota |
| Credential storage | `/home/lordsk/.config/msrtc/geoapify_api_key` (chmod 600, 32 chars) — **outside** the dataset and source tree; code reads `GEOAPIFY_API_KEY` env var or that file, never a hard-coded key |

Only records **unresolved after local matching** were submitted.

---

## 3. Geocoding validation

### 3.1 Pilot result (100 unresolved records, 46 districts) — `raw/geographic/geoapify_pilot_results.json`

| Outcome | Count |
|---|---:|
| `no_mapped_transit_object` (hint found, no mapped transit object within radius) | 49 |
| `no_match_after_validation` (objects existed, **all rejected** by strict rules) | 39 |
| `provider_no_match` (no Maharashtra candidate at all) | 12 |

Rejections applied: `settlement_centroid` 83 · `state_mismatch` 26 · `object_type_or_operator` (railway/unrelated/PMPML) 29.
Hint source: settlement 63 · facility 25 (a settlement result is used **only** as an approximate centre, never as a coordinate).

**False-positive rate from manual inspection: 0 / 100 (0 %).** A successful API response was never auto-promoted — `candidate` is null for all 100 records; every one remains `unresolved`.

**The rules were the binding constraint, not object typing:** 21 records had ≥1 *accepted-class* object nearby (`bus_stop`/`bus_station`/`platform`) yet **all** were rejected on name/state/district rules — confirming the strict matcher, not type filtering alone, is doing the work. Confirmed rejections include railway objects (Akola Jn, Sangli, Kolhapur Terminus), out-of-state coordinates (Telangana, MP, Karnataka, Goa) and settlement centroids.

Observed effect: the strict rules produce **conservative false negatives**, e.g. `Wathar Station Bus Stand` 43 m from `WATHAR FATA`, or `Goregaon Bus Station (East)` 22 m from `GOREGAON EAST POLICE STN.` — plausible matches rejected because of extra tokens in the mapped name. This means Geoapify + these rules **under-match rather than over-match** — safe, but it caps achievable coverage.

### 3.2 Local-matching false-positive audit (critical) — `raw/geographic/local_matching_fp_audit.json`

An audit of the **179 local `verified` matches** found **47 confirmed false positives (26.3 %)**:

| Class | Count | Cause |
|---|---:|---|
| `devanagari_qualifier_dropped` | 40 | ASCII-only tokenizer discards the Devanagari town in *"District - <town>"* / *"District (<town>)"* names |
| `generic_single_token` | 2 | name reduces to a generic infrastructure token (`RAILWAY STATION`) |
| `ambiguous_placename_same_name_other_district` | 5 | short name (e.g. `MALKAPUR`) matched a same-named object in a different district; stop had no district to validate |

By record type: **depot records 32 · bus-station records 9 · observed stops 6**.

Worked example: `DEPOT_BEED_076EF1` = *"Beed - परळी"* (the **Parli** depot) matched `Beed Bus Stand` in **Beed city** (~70 km away), because `परळी` is dropped and the distinctive set collapses to `{BEED}`. The same collapse hit Nagpur→Umred/Katol/Ramtek/Savner, Parbhani→Jintur/Selu/Hingoli, Wardha→Arvi/Hinganghat, Gadchiroli→Aheri/Bhamragad, Palghar→Dahanu, Solapur→Mangalwedha, Pune→Indapur, and the duplicate `MALKAPUR` (Kolhapur depot resolved to Buldhana's Malkapur).

**Impact:** verified usable coordinates **187 → 140**; OSRM-eligible routes **249 → 244**; **4 of the 11 derived routes** consumed a false-positive waypoint.

**Status:** results **preserved** (not deleted or re-labelled); false positives **quarantined** in a separate audit file and excluded from the corrected counts. This is a **strengthening** issue, not a rule weakening — recommended fix in §6.

---

## 4. OSRM geometry (independent of geocoding)

Preserved: the **2 original pilot routes** (`RTE_NP_BARAMATI_SWARGATE_PUNE_650DEA`, `..._F99F07`). Backups: `osrm_route_cache.backup-20261202T113408Z.json` and per-write backups.

| Metric | Value |
|---|---:|
| `complete_verified` routes | 552 |
| Routes (any status) with ≥2 verified stops | 402 |
| **Geo-ready** (`complete_verified` **and** ≥2 verified stops) | **249** (244 after FP quarantine) |
| Cache entries | 12 (11 `derived_osrm`, 1 `unavailable`) |
| Derived this batch | 9 (+2 preserved pilots) |

Every derived entry: `status="derived_osrm"`, **`official_geometry=false`**, `geometry_source="OSRM"`, `osrm_profile="driving"`, `input_stop_ids`, `geolocated_stops_used`, `derived_at`. No stop coordinate was ever fabricated; routes with <2 verified stops are recorded `unavailable` (`fewer_than_2_verified_stops`), never invented.

**Geometry validation (newly added):** an off-corridor diagnostic (`waypoint_validation`) checks how far intermediate waypoints stray from the straight origin→destination corridor. Results (additive; geometry unchanged):

- **3 routes SUSPICIOUS at 149.9 km off-corridor** — `RTE_NP_KOLHAPUR_DADAR_EAST_0AF242 / _C3CF6F / _FDD6D4` (their waypoints include `MALKAPUR` in Buldhana, ~600 km from the Kolhapur–Dadar corridor).
- **6 routes** contain a suspect waypoint; **4 routes** consumed a confirmed false-positive stop (`RTE_NP_KOLHAPUR_RATNAGIRI_58AB4B`, `..._DADAR_EAST_0AF242/_C3CF6F/_FDD6D4`).
- **7 routes are clean** (no false-positive / suspect waypoint).

Flagged in-cache via `validation.max_off_corridor_km`, `validation.consistent`, `suspect_stops[]`, `qa_warning[]`. Distances otherwise plausible (route/straight-line ratio 1.17–1.37).

---

## 5. Reporting metrics (as requested)

- **Total matches by district** — §1 table / companion coverage report. 25 districts with ≥1 match; totals: 306 success (179 verified raw / ≈132 verified post-quarantine).
- **Verified / candidate / ambiguous / unresolved** — 179 / 85+42 / 235 / 4,632 (raw); **≈132 / 127 / 235 / 4,632** corrected.
- **External-provider success rate** — **0 %** (0 of 100 promoted; 0 false positives; every record remains unresolved).
- **False-positive rate from manual inspection** — **Geoapify pilot 0 %**; **local matching 26.3 %** (47/179) — see §3.2.
- **Remaining unmatched rural stops** — 4,378 unmatched `boarding_stop`/`bus_stand`, of which **2,427 have a known Maharashtra district** (true rural); plus 186 unmatched depots and 303 unmatched bus stations.
- **Geographically complete routes** — **552** `complete_verified`; **249** also have ≥2 verified stops (244 after quarantine).
- **Routes with derived geometry** — **11** (7 clean, 4 touched a false-positive stop).
- **API usage / remaining credits** — **241 requests used** (geocode 100 + places 141); **≈2,759 credits remaining today** (Free plan, 3,000/day). *Lower bound:* a Places call returning >20 places costs >1 credit, so true usage may be higher if any call returned >20 objects — mitigate by setting `limit ≤ 20`.

---

## 6. Findings requiring a decision

1. **Local matcher false positives (26.3 % of verified) — highest priority.** Recommended *strengthening* (not a weakening): make the tokenizer transliteration/Devanagari-aware, or **reject a match when the stop name is `Parent - <qualifier>` but the matched object's name lacks the qualifier**, plus require ≥2 distinctive tokens for depot-style names. This would re-classify the 47 FPs to `ambiguous`/`unresolved` and drop verified to ≈132. **Awaiting approval before changing rules/results.**
2. **Provider pilot verdict: Geoapify does not extend coverage for rural stops.** With strict rules it resolved 0/100 and produced 0 false positives; the bottleneck is the absence of mapped bus-stop objects in rural OSM plus conservative name matching. Recommend **not** expanding the Geoapify run until the local-matcher fix is reviewed; if expanded, cap `limit ≤ 20` for exact 1-credit accounting.
3. **The 4 OSRM routes that consumed a false-positive waypoint should be withdrawn** from the usable set (keep the data, mark unusable). The other 7 derived routes are clean.
4. **1,999 targets have no district**, blocking district validation for observed stops — a provenance gap worth closing.

---

## 7. Data integrity

- **Preserved:** all original `json/stops.json`, `json/routes.json`, `json/route_stops.json`, `json/depots.json`; 2 original OSRM pilot routes.
- **Backups created:** `geocoded_cache.backup-*.json` (before local matching), `osrm_route_cache.backup-20261202T113408Z.json` and per-write `osrm_route_cache.json.backup-*.json`.
- **New artifacts:** `local_osm_matches.json`, `local_matching_fp_audit.json`, `geoapify_pilot_results.json`, `statewide_local_matching_coverage.md`, this report.
- **API key:** outside dataset and source (`~/.config/msrtc/geoapify_api_key`, chmod 600); never logged or committed.
- **No application development** was performed.

**No statewide bulk geocoding, no large OSRM batch, and no rule changes were made. Halting for approval.**
