# Local OSM Matching -- Before / After Correction

- Original run: `20261202T111523Z`  |  Corrected run: `20261202T122919Z`
- Target records: 5173 (priority stops 4895 + depots 278)
- Original file `raw/geographic/local_osm_matches.json` and the FP audit `raw/geographic/local_matching_fp_audit.json` are **unchanged**; all corrected output is separate.

## 1. Headline counts

| Metric | Before | After | Change |
|---|---:|---:|---:|
| success | 306 | 307 | +1 |
| manual_review | 315 | 332 | +17 |
| no_match | 4552 | 4534 | -18 |
| **verified** | 179 | 184 | +5 |
| high_confidence_candidate | 85 | 80 | -5 |
| low_confidence_candidate | 42 | 43 | +1 |
| ambiguous | 235 | 332 | +97 |
| unresolved | 4632 | 4534 | -98 |

> The verified total is **net +5**, but this masks a large internal correction: **47 confirmed false positives were removed from `verified`** while **117 newly, strictly-validated matches** entered `verified`. Net verified change = 117 new - 65 legitimate demotions - 47 FP removals = +5. No rule was weakened to lift the count; the increase comes from the corrected Devanagari-aware tokenizer now matching Marathi names that the ASCII-only matcher could not see (see the QA report, Section 4).

## 2. Status x confidence cross-tab

### Before

| status \ confidence | verified | high | low | ambiguous | unresolved | total |
|---|--:|--:|--:|--:|--:|--:|
| success | 179 | 85 | 42 | 0 | 0 | 306 |
| manual_review | 0 | 0 | 0 | 235 | 80 | 315 |
| no_match | 0 | 0 | 0 | 0 | 4552 | 4552 |

### After

| status \ confidence | verified | high | low | ambiguous | unresolved | total |
|---|--:|--:|--:|--:|--:|--:|
| success | 184 | 80 | 43 | 0 | 0 | 307 |
| manual_review | 0 | 0 | 0 | 332 | 0 | 332 |
| no_match | 0 | 0 | 0 | 0 | 4534 | 4534 |

## 3. Match counts by facility type

| stop_type | before success | after success | before manual_review | after manual_review | before no_match | after no_match |
|---|---:|---:|---:|---:|---:|---:|
| boarding_stop | 132 | 20 | 80 | 149 | 2244 | 2287 |
| bus_stand | 32 | 198 | 97 | 135 | 1957 | 1753 |
| bus_station | 50 | 46 | 63 | 32 | 240 | 275 |
| depot | 92 | 43 | 75 | 16 | 111 | 219 |

> The per-type totals are identical across both runs (bus_station 353, bus_stand 2,086, boarding_stop 2,456, depot 278); only the *outcome* moves. Two opposite corrections drive the redistribution:
> - **boarding_stop success 132 -> 20:** the original ASCII matcher over-accepted generic observational stops (e.g. `LONI` with no district, `DILAIL ROAD` matching the unrelated `Mumbai Central Bus Station`, `RAILWAY STATION`, bare `MALEGAON`). These are now demoted.
> - **bus_stand success 32 -> 198:** the corrected Devanagari-aware matcher now resolves official (`STOP_NP_*`) stops whose names are Marathi, e.g. `ALIBAG` / अलिबाग -> *Alibag Bus Station* (Raigad), `KHOPOLI` / खोपोली -> *Khopoli Msrtc Bus Stand*. Every gain is district-corroborated; the `cross_district_place` rule blocks same-name cross-district collisions.

## 4. Verified-match counts by district (top 20 by corrected verified)

| district | before verified | after verified | before high | after high | after ambiguous | after unresolved |
|---|---:|---:|---:|---:|---:|---:|
| Pune | 14 | 19 | 6 | 6 | 27 | 129 |
| Ratnagiri | 7 | 15 | 1 | 7 | 10 | 257 |
| Ahilyanagar | 0 | 13 | 0 | 0 | 5 | 107 |
| Satara | 9 | 13 | 2 | 4 | 13 | 130 |
| Mumbai City | 6 | 11 | 6 | 1 | 12 | 24 |
| Raigad | 2 | 10 | 0 | 6 | 20 | 161 |
| Thane | 4 | 10 | 4 | 5 | 21 | 38 |
| Solapur | 6 | 9 | 1 | 4 | 3 | 124 |
| Kolhapur | 5 | 8 | 0 | 1 | 8 | 214 |
| Sangli | 5 | 8 | 1 | 3 | 5 | 64 |
| Palghar | 5 | 7 | 1 | 3 | 3 | 54 |
| Nashik | 0 | 6 | 1 | 1 | 11 | 112 |
| Sindhudurg | 2 | 6 | 0 | 0 | 0 | 25 |
| Buldhana | 0 | 5 | 0 | 1 | 2 | 56 |
| Chhatrapati Sambhajinagar | 0 | 5 | 0 | 6 | 4 | 115 |
| Nagpur | 15 | 5 | 0 | 1 | 3 | 53 |
| Amravati | 0 | 3 | 0 | 4 | 3 | 159 |
| Beed | 12 | 3 | 0 | 0 | 3 | 84 |
| Chandrapur | 0 | 3 | 0 | 4 | 3 | 63 |
| Dharashiv | 1 | 3 | 0 | 0 | 0 | 45 |

_Full district breakdown (50 districts) is in the QA report._

## 5. Confidence transitions (top 20)

| from (status/conf) | to (status/conf) | records |
|---|---|---:|
| no_match/unresolved | no_match/unresolved | 4200 |
| no_match/unresolved | manual_review/ambiguous | 150 |
| manual_review/ambiguous | no_match/unresolved | 142 |
| no_match/unresolved | success/verified | 112 |
| manual_review/ambiguous | manual_review/ambiguous | 85 |
| success/verified | no_match/unresolved | 73 |
| manual_review/unresolved | no_match/unresolved | 70 |
| success/verified | success/verified | 67 |
| no_match/unresolved | success/high_confidence_candidate | 56 |
| success/high_confidence_candidate | manual_review/ambiguous | 39 |
| success/verified | manual_review/ambiguous | 37 |
| no_match/unresolved | success/low_confidence_candidate | 34 |
| success/high_confidence_candidate | no_match/unresolved | 25 |
| success/low_confidence_candidate | no_match/unresolved | 24 |
| success/high_confidence_candidate | success/high_confidence_candidate | 20 |
| success/low_confidence_candidate | manual_review/ambiguous | 12 |
| manual_review/unresolved | manual_review/ambiguous | 9 |
| success/low_confidence_candidate | success/low_confidence_candidate | 6 |
| manual_review/ambiguous | success/verified | 5 |
| manual_review/ambiguous | success/high_confidence_candidate | 3 |

