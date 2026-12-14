# Local OSM Matching -- Detailed QA & Correction Report

Corrected run: `20261202T122919Z`  |  Records: 5173  |  Network used: **none**  |  Original files: **untouched**

## Section 1 -- Reporting reconciliation

The five apparent discrepancies in the original report are **arithmetic artefacts of two independent classification dimensions**. A record has a `status` (the mechanical outcome) and a `confidence` (the qualitative class). They are not one-to-one, so the two sets of totals differ by a constant **80 records** and **47 records**.

### 1.1 `manual_review = 315` but `ambiguous = 235`

Of the 315 `manual_review` records, **235** carry confidence `ambiguous` (genuinely ambiguous due to rival candidates / cross-district collision) and **80** carry confidence `unresolved` (names that are only generic tokens after normalisation, e.g. `नागपूर - शहर बस वाहतूक` / `RAILWAY STATION`, so the matcher can neither accept nor pick a rival).

`315 = 235 (ambiguous) + 80 (unresolved)`

### 1.2 `no_match = 4,552` but `unresolved = 4,632`

`unresolved` is the *union* of two statuses:

`4,632 = 4,552 (status no_match) + 80 (status manual_review)`

The very same 80 generic-only records above add to the `unresolved` total without being `no_match`, which closes the second gap. Both gaps share the identical 80-record set.

### 1.3 unmatched-by-type total = 4,867

`4,867 = 315 (manual_review) + 4,552 (no_match) = 5,173 - 306 (success)`. It is simply every target that did **not** produce a `success` outcome, summed across all four facility types (bus_station 303, bus_stand 2,054, boarding_stop 2,324, depot 186).

### 1.4 How the 47 quarantined false positives are represented

All 47 were `success`/`verified` in the original run, i.e. they were *inside* the 179 verified total. In the corrected output they are quarantined and reclassified:

- 42 -> `no_match` / `unresolved`
- 4 -> `manual_review` / `ambiguous`
- 1 -> `success` / `low_confidence_candidate` (stop `DEPOT_BEED_490B56` "Beed - गेवराई", correctly redirected off the false-positive "Beed Bus Stand" onto the genuine `गेवराई बस स्थानक` object)

**0 of the 47 remain `verified` or `high_confidence_candidate`, and 0 still point at the object that was audited as the false positive.** The corrected `verified` total of 184 therefore contains none of them.

### 1.5 Record-level reconciliation

Every one of the 5,173 records now has exactly one authoritative `current_status` + `current_confidence` in `raw/geographic/local_matching_reconciliation.json`, alongside its original classification and a `change_reason`. Corrected cross-tab:

```
{
  "manual_review": {
    "ambiguous": 332
  },
  "no_match": {
    "unresolved": 4534
  },
  "success": {
    "high_confidence_candidate": 80,
    "low_confidence_candidate": 43,
    "verified": 184
  }
}
```
Note that in the corrected output **every** `manual_review` record is `ambiguous` (332) and **every** `no_match` record is `unresolved` (4,534): the generic-only names that previously sat at `manual_review`/`unresolved` are now either resolved to a real candidate or cleanly reported as `no_match`/`unresolved`.

## Section 2 -- Matcher repairs applied

Root causes of the 47 false positives and the corresponding fixes:

1. **Devanagari dropped by the ASCII tokenizer.** `local_match_run.py` prefiltered with `[A-Za-z0-9]{3,}`, so `Beed - परळी` collapsed to `{BEED}` and matched the unrelated `Beed Bus Stand`. The corrected matcher tokenises with `[^A-Za-z0-9\u0900-\u097f]+`, preserving Devanagari (minimum significant token length 2 for Devanagari vs 3 for Latin).

2. **Local qualifiers treated as generic.** Parent/qualifier distinctions such as `Beed - परळी` are now retained: locational tokens (`FATA, PHATA, NAKA, GAON, ROAD, CHOWK, BYPASS, DIV, शहर, नाका, चौक, फाटा, रोड, रस्ता, मार्ग ...`) are kept as *distinctive*, while only facility generics (`BUS, STAND, STATION, DEPOT, आगार, वाहतूक ...`) are removable. A qualifier stop can no longer be verified against the bare parent facility.

3. **Cross-district same-name collisions.** A new dataset-internal **district/place gazetteer** rule (`cross_district_place`) requires the matched facility's place token to be attested inside the stop's own district (via the `taluka`/`city_or_town` of stops in that district). A token attested **only** in other districts (e.g. `MALEGAON` attested in Nashik/Washim, matched for a Nanded stop) is demoted to `ambiguous`. A Mumbai-metropolitan exception treats Mumbai City/Suburban/Thane/Palghar as one locality region.

4. **District-HQ conflict** (pre-existing, retained): a stop matching a facility named after another district's HQ town is cross-district.

5. **No generic/parent credit.** Equality of the *distinctive-token set* (per name variant) is required for `verified`; sharing a parent district or a generic token is never sufficient.

6. **Depot validation** is no stricter than for stands in a way that would reject legitimate short names (`Wai`, `Kagal`): short names still verify when the district corroborates them; they fall to `ambiguous` when the district cannot corroborate and no district is supplied.

7. **Settlement centroids** and **railway stations** remain hard-rejected (`REJECTED_CLASSES = {railway, settlement, unrelated}`); no centroid was ever used as a facility coordinate.

## Section 3 -- Regression testing

`scripts/test_matcher_repair.py` (new) + `scripts/test_geocoding_pipeline.py` cover every requested category:

- All **47 known false positives** (data-level assertion against the frozen audit and logic-level assertions).
- Legitimate short-name matches (`Wai`, `Kagal`).
- Marathi and transliterated place names (`सासवड` corroborating `Saswad`; `Beed - गेवराई`).
- Same-name facilities in different districts (cross-district demotion).
- Missing district information (single generic token -> manual review).
- Railway stations and unrelated facilities (fast_food, settlement).
- Correct depot and bus-station matching; PMPML rejection.

```
python3 -m unittest scripts.test_geocoding_pipeline scripts.test_matcher_repair
Ran 58 tests ... OK
```
All 47 known false positives are rejected or sent to manual review (verified=0, high=0).

## Section 4 -- False-positive regression results

| metric | value |
|---|---:|
| total | 47 |
| still_verified | 0 |
| still_high_confidence | 0 |
| still_points_at_fp_object | 0 |

- New status of the 47: `{"manual_review": 4, "no_match": 42, "success": 1}`
- New confidence of the 47: `{"ambiguous": 4, "low_confidence_candidate": 1, "unresolved": 42}`
- By FP class -> new status:
    - `devanagari_qualifier_dropped`: {"no_match": 38, "success": 1, "manual_review": 1}
    - `ambiguous_placename_same_name_other_district`: {"no_match": 2, "manual_review": 3}
    - `generic_single_token`: {"no_match": 2}

### Per-record FP regression detail

| stop_id | fp_class | orig | new status/conf | still@fp? |
|---|---|---|---|---|
| DEPOT_BEED_076EF1 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_BEED_151AE4 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_BEED_490B56 | devanagari_qualifier_dropped | success/verified | success/low_confidence_candidate | False |
| DEPOT_BEED_6EB76B | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_BEED_A3E2DA | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_BEED_AB0E81 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_BEED_E048B1 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_GADCHIROLI_4575DB | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_GADCHIROLI_5E7108 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_KOLHAPUR_7F0E91 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_KOLHAPUR_MALKAPUR | ambiguous_placename_same_name_other_district | success/verified | no_match/unresolved | False |
| DEPOT_NAGPUR_258AE7 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_NAGPUR_3D6E85 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_NAGPUR_780131 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_NAGPUR_78B636 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_NAGPUR_899B8C | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_NAGPUR_8ED80F | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_NAGPUR_BE27B0 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_NAGPUR_CF9BBD | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_PALGHAR_6C177D | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_PARBHANI_00B957 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_PARBHANI_0953A5 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_PARBHANI_36FE56 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_PARBHANI_B50DA3 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_PARBHANI_BF3957 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_PUNE_21984C | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_PUNE_801F6F | devanagari_qualifier_dropped | success/verified | manual_review/ambiguous | False |
| DEPOT_SOLAPUR_9A8F30 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_WARDHA_3977C1 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_WARDHA_48715B | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_WARDHA_56E77B | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| DEPOT_WARDHA_8B96D8 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| STOP_BSD_BEED_076EF1 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| STOP_BSD_BEED_8D2DE2 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| STOP_BSD_BEED_D6E5CC | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| STOP_BSD_PARBHANI_079F64 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| STOP_BSD_PARBHANI_0953A5 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| STOP_BSD_PARBHANI_77BD9E | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| STOP_BSD_WARDHA_361E91 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| STOP_BSD_WARDHA_953546 | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| STOP_BSD_WARDHA_A5DACE | devanagari_qualifier_dropped | success/verified | no_match/unresolved | False |
| STOP_OBS_ANADNK_8A6683 | ambiguous_placename_same_name_other_district | success/verified | no_match/unresolved | False |
| STOP_OBS_MKPR_F8709C | ambiguous_placename_same_name_other_district | success/verified | manual_review/ambiguous | False |
| STOP_OBS_MLAPDW_386528 | ambiguous_placename_same_name_other_district | success/verified | manual_review/ambiguous | False |
| STOP_OBS_MLKPRMP_F977C2 | ambiguous_placename_same_name_other_district | success/verified | manual_review/ambiguous | False |
| STOP_OBS_RLWSTON_D5067F | generic_single_token | success/verified | no_match/unresolved | False |
| STOP_OBS_RLYSTRR_65C30C | generic_single_token | success/verified | no_match/unresolved | False |

## Section 5 -- Match counts by district (all districts)

| district | before verified | after verified | after high | after low | after ambiguous | after unresolved |
|---|---:|---:|---:|---:|---:|---:|
| Pune | 14 | 19 | 6 | 4 | 27 | 129 |
| Ratnagiri | 7 | 15 | 7 | 3 | 10 | 257 |
| Ahilyanagar | 0 | 13 | 0 | 3 | 5 | 107 |
| Satara | 9 | 13 | 4 | 2 | 13 | 130 |
| Mumbai City | 6 | 11 | 1 | 0 | 12 | 24 |
| Raigad | 2 | 10 | 6 | 3 | 20 | 161 |
| Thane | 4 | 10 | 5 | 1 | 21 | 38 |
| Solapur | 6 | 9 | 4 | 1 | 3 | 124 |
| Kolhapur | 5 | 8 | 1 | 0 | 8 | 214 |
| Sangli | 5 | 8 | 3 | 1 | 5 | 64 |
| Palghar | 5 | 7 | 3 | 1 | 3 | 54 |
| Nashik | 0 | 6 | 1 | 1 | 11 | 112 |
| Sindhudurg | 2 | 6 | 0 | 0 | 0 | 25 |
| Buldhana | 0 | 5 | 1 | 2 | 2 | 56 |
| Chhatrapati Sambhajinagar | 0 | 5 | 6 | 0 | 4 | 115 |
| Nagpur | 15 | 5 | 1 | 0 | 3 | 53 |
| Amravati | 0 | 3 | 4 | 0 | 3 | 159 |
| Beed | 12 | 3 | 0 | 3 | 3 | 84 |
| Chandrapur | 0 | 3 | 4 | 2 | 3 | 63 |
| Dharashiv | 1 | 3 | 0 | 1 | 0 | 45 |
| Wardha | 10 | 3 | 1 | 2 | 5 | 41 |
| Yavatmal | 1 | 3 | 0 | 2 | 0 | 70 |
| Gadchiroli | 4 | 2 | 2 | 0 | 0 | 26 |
| Jalna | 0 | 2 | 1 | 3 | 2 | 35 |
| Mumbai Suburban | 0 | 2 | 4 | 1 | 3 | 24 |
| Nanded | 0 | 2 | 1 | 1 | 4 | 30 |
| Washim | 0 | 2 | 0 | 0 | 3 | 24 |
| Akola | 0 | 1 | 1 | 0 | 2 | 57 |
| Gondia | 1 | 1 | 1 | 0 | 1 | 15 |
| Kar | 0 | 1 | 0 | 0 | 0 | 10 |
| Latur | 0 | 1 | 0 | 0 | 5 | 37 |
| Nandurbar | 1 | 1 | 0 | 0 | 1 | 24 |
| Parbhani | 10 | 1 | 2 | 0 | 1 | 30 |
| <none> | 57 | 0 | 6 | 1 | 139 | 1853 |
| Betul | 0 | 0 | 0 | 0 | 0 | 1 |
| Bhandara | 0 | 0 | 0 | 0 | 1 | 22 |
| Burhanpur | 0 | 0 | 0 | 0 | 0 | 2 |
| Chattisgarh | 0 | 0 | 0 | 0 | 0 | 5 |
| Dhule | 0 | 0 | 0 | 0 | 2 | 74 |
| Goa | 0 | 0 | 0 | 0 | 0 | 3 |
| Guj | 0 | 0 | 0 | 0 | 0 | 18 |
| Hingoli | 2 | 0 | 0 | 2 | 1 | 16 |
| Jalgaon | 0 | 0 | 4 | 2 | 5 | 59 |
| Karimnagar | 0 | 0 | 0 | 0 | 0 | 1 |
| Kumuram Bheem Asifabad | 0 | 0 | 0 | 0 | 0 | 2 |
| Mancherial | 0 | 0 | 0 | 0 | 0 | 2 |
| Mp | 0 | 0 | 0 | 0 | 0 | 18 |
| Telangana | 0 | 0 | 0 | 1 | 1 | 17 |
| औरंगाबाद | 0 | 0 | 0 | 0 | 0 | 2 |
| सोलापुर | 0 | 0 | 0 | 0 | 0 | 2 |

## Section 6 -- OSRM quality correction

A separate corrected view was written to `raw/geographic/osrm_route_cache_corrected.json`; the original `osrm_route_cache.json` is unchanged and no OSRM job was run.

- **Unusable for operational purposes (4):** `RTE_NP_KOLHAPUR_RATNAGIRI_58AB4B`, `RTE_NP_KOLHAPUR_DADAR_EAST_0AF242`, `RTE_NP_KOLHAPUR_DADAR_EAST_C3CF6F`, `RTE_NP_KOLHAPUR_DADAR_EAST_FDD6D4`
- **Kept as `derived_osrm` / `official_geometry=false` (7):** `RTE_NP_BARAMATI_SWARGATE_PUNE_650DEA`, `RTE_NP_BARAMATI_SWARGATE_PUNE_F99F07`, `RTE_NP_TARAKPUR_NEW_SHIVAJI_NA_7496A1`, `RTE_NP_KOLHAPUR_RATNAGIRI_93C4B9`, `RTE_NP_KOLHAPUR_SATARA_0B233F`, `RTE_NP_KOLHAPUR_DADAR_EAST_44D5E5`, `RTE_NP_KOLHAPUR_MUMBAI_CENTRAL_0FC17A`
- Original geometry and provenance are preserved verbatim on every entry; the unusable flag is additive (`operational_status`, `false_positive_waypoints`).

| route_id | operational_status | FP waypoints |
|---|---|---|
| RTE_NP_KOLHAPUR_RATNAGIRI_58AB4B | unusable | STOP_OBS_RLYSTRR_65C30C |
| RTE_NP_KOLHAPUR_DADAR_EAST_0AF242 | unusable | STOP_OBS_MKPR_F8709C |
| RTE_NP_KOLHAPUR_DADAR_EAST_C3CF6F | unusable | STOP_OBS_MKPR_F8709C |
| RTE_NP_KOLHAPUR_DADAR_EAST_FDD6D4 | unusable | STOP_OBS_MKPR_F8709C |
| RTE_NP_BARAMATI_SWARGATE_PUNE_650DEA | usable | - |
| RTE_NP_BARAMATI_SWARGATE_PUNE_F99F07 | usable | - |
| RTE_NP_TARAKPUR_NEW_SHIVAJI_NA_7496A1 | usable | - |
| RTE_NP_KOLHAPUR_RATNAGIRI_93C4B9 | usable | - |
| RTE_NP_KOLHAPUR_SATARA_0B233F | usable | - |
| RTE_NP_KOLHAPUR_DADAR_EAST_44D5E5 | usable | - |
| RTE_NP_KOLHAPUR_MUMBAI_CENTRAL_0FC17A | usable | - |

## Section 7 -- Deliverables & boundaries

Deliverables (all new; nothing overwritten):

- `raw/geographic/local_osm_matches_corrected.json` (corrected matcher output)
- `raw/geographic/local_matching_reconciliation.json` (record-level, 5,173 rows)
- `raw/geographic/osrm_route_cache_corrected.json` (OSRM correction)
- `reports/local_matching_before_after.md` (this comparison)
- `reports/local_matching_correction_qa_report.md` (this report)

Boundaries honoured: no Geoapify / Nominatim / Overpass requests, no bulk geocoding, no new OSRM batch, no application/backend/frontend development, no modification of original route/stop/service data. Original `local_osm_matches.json`, `local_matching_fp_audit.json`, `osrm_route_cache.json`, source JSON and backups remain untouched.

