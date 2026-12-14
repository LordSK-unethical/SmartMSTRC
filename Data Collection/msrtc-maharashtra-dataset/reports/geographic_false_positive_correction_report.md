# MSRTC — Geographic False-Positive Correction

- Generated: `2026-12-02T13:04:16.898030+00:00`
- Scope: **isolated, offline data-quality correction** of the 23 geographically-inconsistent verified matches identified in `reports/post_correction_verified_coordinate_audit.md`.
- **No network. No geocoding. No OSRM. No app/backend/frontend changes.** Original source JSON and all previous outputs/backups are untouched; every file produced here is new.
- Inputs (read-only): `raw/geographic/local_osm_matches.json` (original), `raw/geographic/local_osm_matches_corrected.json` (corrected), `raw/geographic/verified_matches_audit.json`, `raw/geographic/district_classification.json`, `json/stops.json`, `json/depots.json`, `json/routes.json`, `json/route_stops.json`, `raw/geographic/osm_features_local.json`, `raw/geographic/osrm_route_cache_corrected.json`.

## 1. Quarantine of the 23 geographically-inconsistent records

All 23 records flagged `coordinate_inconsistent_with_target_district` (their verified coordinate sits far from the target district's headquarters — >150 km, or >100 km and clearly closer to another district's HQ) were **quarantined**: excluded from the verified-coordinate pool until individually resolved. **Nothing was deleted**: the original stop id, name, matched OSM object id + name, original latitude/longitude, and the original status/confidence (both pre- and post-correction) are all preserved in `raw/geographic/local_matches_geographic_quarantine.json`.

- Reclassified to **`manual_review` / `ambiguous`** (a same-named bus facility exists inside the target district → a human must pick the intended physical location): **5**
- Reclassified to **`no_match` / `unresolved`** (no genuine location found in the local extract): **18**

> `no_match` here follows the local matcher's existing semantics: *the offline local search found no acceptable candidate*. It is **not** a provider response. No unrelated record was demoted.

| stop_id | name | target district | matched OSM | lat, lon | own-HQ km | nearest other HQ | new status/conf | in-district candidate? |
|---|---|---|---|---|---|---|---|---|
| DEPOT_PUNE_SHIVAJIN | Shivajinagar Depot | Pune | way/189924611 “Shivajinagar Bus Stand” | 17.5256, 73.5229 | 116.1 | Satara @ 55.3 km | manual_review/ambiguous | yes (weak) |
| DEPOT_PUNE_TALEGAON | Talegaon Depot | Pune | node/1632586987 “Talegaon” | 21.1057, 78.2028 | 537.9 | Amravati @ 50.6 km | manual_review/ambiguous | yes (strong) |
| STOP_NP_11172_SHIVAJI_NAGAR | SHIVAJI NAGAR | Ratnagiri | way/395230147 “Shivaji Nagar Bus Depot” | 19.0660, 72.9291 | 233.7 | Mumbai Suburban @ 8.2 km | manual_review/ambiguous | yes (weak) |
| STOP_NP_16416_PALI | PALI | Ratnagiri | way/1456452358 “Pali ST Stand” | 18.5405, 73.2179 | 172.1 | Raigad @ 38.1 km | no_match/unresolved | no |
| STOP_NP_16994_CHIKHLI | CHIKHLI | Ahilyanagar | way/1246963198 “Chikhli” | 20.3466, 76.2606 | 210.8 | Buldhana @ 21.8 km | no_match/unresolved | no |
| STOP_NP_17097_KHANDALA | KHANDALA | Ahilyanagar | way/1068993941 “Khandala” | 17.2364, 73.2692 | 259.1 | Ratnagiri @ 27.1 km | no_match/unresolved | no |
| STOP_NP_19070_WADALA | WADALA | Ahilyanagar | node/1640942358 “Wadala Depot” | 19.0148, 72.8524 | 199.4 | Mumbai City @ 8.6 km | no_match/unresolved | no |
| STOP_NP_22197_KHANDALA | KHANDALA | Ahilyanagar | way/1068993941 “Khandala” | 17.2364, 73.2692 | 259.1 | Ratnagiri @ 27.1 km | no_match/unresolved | no |
| STOP_NP_22773_MALEGAON | MALEGAON | Washim | node/2202914276 “Malegaon Bus Depot” | 20.5547, 74.5346 | 275.4 | Dhule @ 46.2 km | no_match/unresolved | no |
| STOP_NP_26880_MALEGAON | MALEGAON | Washim | node/2202914276 “Malegaon Bus Depot” | 20.5547, 74.5346 | 275.4 | Dhule @ 46.2 km | no_match/unresolved | no |
| STOP_NP_29331_LONI | LONI | Amravati | node/3679865419 “Loni Bus Stand” | 19.5777, 74.4683 | 374.2 | Ahilyanagar @ 61.2 km | no_match/unresolved | no |
| STOP_NP_30828_TALEGAON_RLY_STN | TALEGAON RLY. STN. | Pune | node/1632586987 “Talegaon” | 21.1057, 78.2028 | 537.9 | Amravati @ 50.6 km | manual_review/ambiguous | yes (strong) |
| STOP_NP_33329_SHIVAJI_NAGAR | SHIVAJI NAGAR | Sangli | way/395230147 “Shivaji Nagar Bus Depot” | 19.0660, 72.9291 | 301.9 | Mumbai Suburban @ 8.2 km | no_match/unresolved | no |
| STOP_NP_34027_PRIMARY_HEALTH_CENTRE | PRIMARY HEALTH CENTRE | Sangli | node/7655922216 “Primary Health Centre, Agar” | 20.8198, 76.9520 | 506.8 | Akola @ 14.5 km | no_match/unresolved | no |
| STOP_NP_39248_KHANDALA | KHANDALA | Chhatrapati Sambhajinagar | way/1068993941 “Khandala” | 17.2364, 73.2692 | 366.0 | Ratnagiri @ 27.1 km | no_match/unresolved | no |
| STOP_NP_42504_NATEPUTE | NATEPUTE | Solapur | way/823760104 “Natepute ST Stand” | 17.9021, 74.7522 | 125.1 | Satara @ 81.5 km | no_match/unresolved | no |
| STOP_NP_43806_KHARDI | KHARDI | Solapur | way/388843845 “Khardi Bus Stop” | 19.5858, 73.3883 | 341.0 | Thane @ 59.3 km | no_match/unresolved | no |
| STOP_NP_45725_SELU | SELU | Wardha | way/1162006902 “Selu Bus Stand” | 19.4515, 76.4326 | 268.4 | Parbhani @ 41.2 km | no_match/unresolved | no |
| STOP_NP_47565_KHARDI | KHARDI | Solapur | way/388843845 “Khardi Bus Stop” | 19.5858, 73.3883 | 341.0 | Thane @ 59.3 km | no_match/unresolved | no |
| STOP_NP_55016_JAMB | JAMB. | Buldhana | node/2070578569 “Jamb” | 20.6174, 78.9314 | 286.1 | Wardha @ 37.1 km | no_match/unresolved | no |
| STOP_NP_8470_AMBOLI | AMBOLI | Sindhudurg | node/3026704800 “amboli” | 20.0475, 72.9187 | 443.9 | Palghar @ 42.2 km | no_match/unresolved | no |
| STOP_NP_87890_LONI | LONI | Yavatmal | node/3679865419 “Loni Bus Stand” | 19.5777, 74.4683 | 392.1 | Ahilyanagar @ 61.2 km | no_match/unresolved | no |
| STOP_TALEGAON_BS | Talegaon | Pune | node/1632586987 “Talegaon” | 21.1057, 78.2028 | 537.9 | Amravati @ 50.6 km | manual_review/ambiguous | yes (strong) |

## 2. Per-record investigation (local OSM extract only)

For every quarantined record the investigation searched the **existing local Maharashtra OSM extract** for (a) other same-named OSM objects, (b) those same-named objects that lie plausibly inside the target district (closest Maharashtra HQ == target district, ≤60 km), (c) nearby bus stations/stops at the wrong coordinate, and (d) whether a *bus* facility sharing a distinctive name token exists inside the target district. Full detail: `raw/geographic/local_matches_geographic_quarantine.json`.

### 2.1 Records where the intended location appears to exist (→ manual_review)

These matched a cross-district same-name object, but a same-named **bus** facility does exist inside the target district — so the target is probably right and the *match* wrong. Human confirmation required.

**`DEPOT_PUNE_SHIVAJIN`** (Shivajinagar Depot) — target **Pune**; wrongly matched `way/189924611` “Shivajinagar Bus Stand” at 17.5256,73.5229 (116.1 km from Pune HQ). In-district candidates:

| OSM object | name | dist to target HQ | class | token strength |
|---|---|---|---|---|
| node/7822566346 | Shivajinagar Railway Station | 1.4 km | stop_position | weak |
| node/7822586029 | Shivajinagar Railway Station | 1.4 km | stop_position | weak |
| node/13598401780 | Simla Office Shivajinagar | 1.5 km | platform | weak |
| node/13598401781 | Simla Office Shivajinagar | 1.5 km | platform | weak |

**`DEPOT_PUNE_TALEGAON`** (Talegaon Depot) — target **Pune**; wrongly matched `node/1632586987` “Talegaon” at 21.1057,78.2028 (537.9 km from Pune HQ). In-district candidates:

| OSM object | name | dist to target HQ | class | token strength |
|---|---|---|---|---|
| node/5149282123 | Talegaon Phata S.T. Stand | 26.2 km | bus_stop | weak |
| node/5149351036 | Talegaon Phata S.T. Stand | 26.2 km | bus_station | STRONG (bus_station) |
| way/815070255 | Talegaon Dabhade ST Stand | 30.8 km | bus_station | STRONG (bus_station) |

**`STOP_NP_11172_SHIVAJI_NAGAR`** (SHIVAJI NAGAR) — target **Ratnagiri**; wrongly matched `way/395230147` “Shivaji Nagar Bus Depot” at 19.0660,72.9291 (233.7 km from Ratnagiri HQ). In-district candidates:

| OSM object | name | dist to target HQ | class | token strength |
|---|---|---|---|---|
| node/13568677454 | Shivaji Chawk | 35.0 km | bus_stop | weak |

**`STOP_NP_30828_TALEGAON_RLY_STN`** (TALEGAON RLY. STN.) — target **Pune**; wrongly matched `node/1632586987` “Talegaon” at 21.1057,78.2028 (537.9 km from Pune HQ). In-district candidates:

| OSM object | name | dist to target HQ | class | token strength |
|---|---|---|---|---|
| node/5149282123 | Talegaon Phata S.T. Stand | 26.2 km | bus_stop | weak |
| node/5149351036 | Talegaon Phata S.T. Stand | 26.2 km | bus_station | STRONG (bus_station) |
| way/815070255 | Talegaon Dabhade ST Stand | 30.8 km | bus_station | STRONG (bus_station) |

**`STOP_TALEGAON_BS`** (Talegaon) — target **Pune**; wrongly matched `node/1632586987` “Talegaon” at 21.1057,78.2028 (537.9 km from Pune HQ). In-district candidates:

| OSM object | name | dist to target HQ | class | token strength |
|---|---|---|---|---|
| node/5149282123 | Talegaon Phata S.T. Stand | 26.2 km | bus_stop | weak |
| node/5149351036 | Talegaon Phata S.T. Stand | 26.2 km | bus_station | STRONG (bus_station) |
| way/815070255 | Talegaon Dabhade ST Stand | 30.8 km | bus_station | STRONG (bus_station) |

### 2.2 Records with no genuine location in the extract (→ no_match/unresolved)

No same-named bus facility exists inside the target district in the local extract (a few have only a similarly-named non-bus object, or a name more common elsewhere). These cannot be resolved offline and are left **unresolved** — never substituted with a settlement centroid or a guessed coordinate.

| stop_id | name | target district | wrongly matched OSM | own-HQ km |
|---|---|---|---|---|
| STOP_NP_16416_PALI | PALI | Ratnagiri | way/1456452358 “Pali ST Stand” | 172.1 |
| STOP_NP_16994_CHIKHLI | CHIKHLI | Ahilyanagar | way/1246963198 “Chikhli” | 210.8 |
| STOP_NP_17097_KHANDALA | KHANDALA | Ahilyanagar | way/1068993941 “Khandala” | 259.1 |
| STOP_NP_19070_WADALA | WADALA | Ahilyanagar | node/1640942358 “Wadala Depot” | 199.4 |
| STOP_NP_22197_KHANDALA | KHANDALA | Ahilyanagar | way/1068993941 “Khandala” | 259.1 |
| STOP_NP_22773_MALEGAON | MALEGAON | Washim | node/2202914276 “Malegaon Bus Depot” | 275.4 |
| STOP_NP_26880_MALEGAON | MALEGAON | Washim | node/2202914276 “Malegaon Bus Depot” | 275.4 |
| STOP_NP_29331_LONI | LONI | Amravati | node/3679865419 “Loni Bus Stand” | 374.2 |
| STOP_NP_33329_SHIVAJI_NAGAR | SHIVAJI NAGAR | Sangli | way/395230147 “Shivaji Nagar Bus Depot” | 301.9 |
| STOP_NP_34027_PRIMARY_HEALTH_CENTRE | PRIMARY HEALTH CENTRE | Sangli | node/7655922216 “Primary Health Centre, Agar” | 506.8 |
| STOP_NP_39248_KHANDALA | KHANDALA | Chhatrapati Sambhajinagar | way/1068993941 “Khandala” | 366.0 |
| STOP_NP_42504_NATEPUTE | NATEPUTE | Solapur | way/823760104 “Natepute ST Stand” | 125.1 |
| STOP_NP_43806_KHARDI | KHARDI | Solapur | way/388843845 “Khardi Bus Stop” | 341.0 |
| STOP_NP_45725_SELU | SELU | Wardha | way/1162006902 “Selu Bus Stand” | 268.4 |
| STOP_NP_47565_KHARDI | KHARDI | Solapur | way/388843845 “Khardi Bus Stop” | 341.0 |
| STOP_NP_55016_JAMB | JAMB. | Buldhana | node/2070578569 “Jamb” | 286.1 |
| STOP_NP_8470_AMBOLI | AMBOLI | Sindhudurg | node/3026704800 “amboli” | 443.9 |
| STOP_NP_87890_LONI | LONI | Yavatmal | node/3679865419 “Loni Bus Stand” | 392.1 |

## 3. District-plausibility safeguard

**Principle:** a *soft, non-destructive* gate. It can route a candidate to manual review — it never deletes or silently rewrites a match, and it is **not** an unconditional district-HQ rejection rule.

**Tests (all offline, using existing local evidence):**

- matched-object locality / nearby OSM place name conflicting with the target district (hard only if <=2 km)
- dataset-internal gazetteer corroboration of the target district (own_district_corroborated)
- district-HQ distance -- SOFT signal only; SKIPPED for interstate / non-Maharashtra targets

- **Explicitly NOT used:** district-HQ distance as an unconditional rejection rule (would wrongly kill legitimate interstate routes)
- **Insufficient evidence ⇒** route to manual_review

Applied to the 184 corrected verified matches: **152 accept** / **32 manual_review**. Besides the 23 already quarantined, the gate would route a further **9** records to manual review:

| stop_id |
|---|
| DEPOT_PUNE_PIMPRI_CHINCHWAD |
| DEPOT_THANE_BHIWANDI |
| STOP_BSD_THANE_BHIWANDI |
| STOP_NP_357_KHOPOLI |
| STOP_NP_4031_KHARDI |
| STOP_NP_70431_NIMANI |
| STOP_NP_84365_KALMESHWAR |
| STOP_NP_85069_NAGPUR |
| STOP_PIMPRI_CHINCHWAD_BS |

**Recommended integration (NOT implemented here — the matcher was not modified):** call this gate at the end of the local matcher's `verify` step, immediately before a candidate is labelled `verified`; if the verdict is `manual_review`, assign `confidence=ambiguous`, `status=manual_review` instead. Interstate / non-Maharashtra targets must skip the HQ test.

## 4. Route eligibility after quarantine

Using **only** the corrected verified coordinates with the 23 quarantined records removed. A route is eligible iff `completeness_status=complete_verified` **and** it has **≥2 distinct physical OSM locations** (not merely ≥2 stop ids). Operationally-unusable routes are excluded. **OSRM was NOT run.**

| metric | value |
|---|---|
| eligible before quarantine (≥2 distinct physical) | 479 |
| eligible after quarantine (≥2 distinct physical) | 450 |
| eligible after quarantine, excluding 4 unusable | 446 |
| routes losing eligibility | 29 |
| routes gaining eligibility | 0 |
| routes with duplicate physical stop references | 12 |

Full breakdown in [route_eligibility_comparison.md](computer:///run/media/lordsk/DriveX/Smart%20MSRTC/Data%20Collection/msrtc-maharashtra-dataset/reports/route_eligibility_comparison.md).

## 5. Risk audit of the remaining 161 unflagged verified matches

The 161 verified matches that were **not** flagged are **not** auto-demoted. The separate risk report `reports/verified_match_risk_audit.csv` records, per record: unsupported district evidence, multiple records sharing one OSM object, depot/bus-station records sharing coordinates, facility-classification issues, and weak/incomplete OSM evidence.

| risk level | records |
|---|---|
| low | 107 |
| high | 3 |
| medium | 51 |

Key identification lists (from `verified_match_risk_audit.csv`):

| category | count | note |
|---|---|---|
| unsupported district evidence | 50 | district asserted by the source label only; no dataset token corroboration |
| shared OSM object (cross-district, live) | 3 | one object used by verified records in *different* districts — investigate |
| shared OSM object (cross-district, other side quarantined) | 6 | resolved by the quarantine; remainder is the plausible user |
| multiple records sharing one OSM object | 83 | mostly legitimate depot ↔ its bus-station stop |
| depot & bus-station records sharing coordinates | 61 | same physical facility recorded twice |
| weak / incomplete OSM evidence | 2 | no amenity/public_transport class tag |
| facility classification mismatch | 0 | stop_type vs matched OSM class |

## 6. Integrity and safety

- ✅ Original source JSON untouched (`json/stops.json`, `json/depots.json`, `json/routes.json`, `json/route_stops.json`, `json/districts.json`).
- ✅ Previous matching outputs and backups preserved — nothing overwritten; all new files are additive.
- ✅ No network access; no Geoapify / Nominatim / Overpass; no bulk geocoding.
- ✅ No OSRM execution; no geometry generation.
- ✅ No application / backend / frontend code modified (the matcher source was not edited).
- ✅ Original coordinates, OSM references, district labels and status/confidence preserved for every quarantined record; the quarantine is a *reclassification*, not a deletion.

## 7. Deliverables

| file | contents |
|---|---|
| raw/geographic/local_matches_geographic_quarantine.json | the 23 quarantined records (originals preserved + evidence + reclassification) |
| raw/geographic/local_matches_final_candidate.json | corrected matches with the 23 quarantined (all 5,173 records) |
| reports/geographic_false_positive_correction_report.md | this report |
| reports/verified_match_risk_audit.csv | risk audit of the remaining 161 unflagged verified matches |
| raw/geographic/route_eligibility_after_geographic_quarantine.json | route eligibility recalculated after quarantine |
| reports/route_eligibility_comparison.md | before/after route-eligibility comparison |

---

## ⏸ STOP — awaiting approval

All seven deliverables are produced. Nothing further was changed; no re-matching, no OSRM, no network. Recommended next steps (for a *separate, approved* task):
1. Human-review the 5 `manual_review` records and pick the intended in-district object.
2. Integrate the district-plausibility gate into the matcher's verify step (see §3).
3. Decide the fate of the 3 live cross-district shared-object records (`Uran` group) in §5.
