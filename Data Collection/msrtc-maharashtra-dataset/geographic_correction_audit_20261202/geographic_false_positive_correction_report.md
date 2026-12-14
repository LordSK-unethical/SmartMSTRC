# MSRTC — Geographic False-Positive Correction (Consolidated Audit)

- Directory: `msrtc-maharashtra-dataset/geographic_correction_audit_20261202/`
- Scope: **isolated, offline data-quality correction** of the 23 geographically-inconsistent verified matches identified in `reports/post_correction_verified_coordinate_audit.md`.
- **No network. No geocoding. No OSRM. No app/backend/frontend changes.** Original source JSON and all previous outputs/backups are untouched; every file in this directory is additive.

## 0. Recovery of prior progress & independent verification

This task resumed work already substantially produced by a previous agent. Findings on recovery:

- **No `*scratch*` file existed inside the dataset workspace**, but the prior agent's **temporary tooling was located under `/tmp`** (confirmed during this task):
  - `/tmp/msrtc_qa/fp_correct_build.py` (+32 KB) — the **correction builder**. It reads `local_osm_matches_corrected.json`, `verified_matches_audit.json`, `stops/depots/routes/route_stops.json`, `osm_features_local.json`, `osrm_route_cache_corrected.json`; computes the district-HQ plausibility gate (`hq_plausibility()`: implausible iff `own>150 km` **or** (`own>100 km` **and** `nearest_other<0.75*own`); `METRO=(Mumbai City, Mumbai Suburban, Thane, Palghar)` mutually exempt); and emits the quarantine, final candidate, risk CSV, route-eligibility JSON and `fp_digest.json`.
  - `/tmp/msrtc_qa/gen_fp_reports.py` — generates the two Markdown reports from `fp_digest.json`.
  - `/tmp/msrtc_qa/{audit_build.py,before_after.py,recon.py,gen_reports.py,gen_audit_report.py}`, plus `check_*`/`inspect_*`/`proto_*` scratch scripts, and `/tmp/msrtc_audit/{p3_pilot.py,p4_run.py,count_tags.py}` from the earlier matching phase.
  - The prior agent's scratch outputs (`fp_digest.json`, `audit_digest.json`, `recon.json`, `baseline_recompute.json`, `before_after.json`) were treated as **hints only** — every figure was re-derived from the raw inputs, not trusted from the digest.
- The prior agent **did not modify any original input** — `json/{stops,depots,routes,route_stops,districts,services,fares,sources}.json` are **byte-identical** (sha256) to the pre-geographic-work snapshot `msrtc-maharashtra-dataset-backup-20261202T102246Z/`.
- The prior artifacts were **independently recomputed from the raw inputs** during this task (see §9 Validation). Every headline figure reproduced exactly; one definitional nuance was found and documented (§7).
- The six deliverables were **consolidated into this new directory**; the data artifacts (`*.json`, `*.csv`, `route_eligibility_comparison.md`) are byte-identical copies of the verified prior artifacts. Nothing was overwritten.

## 1. Quarantine of the 23 geographically-inconsistent records

All 23 records flagged `coordinate_inconsistent_with_target_district` (verified coordinate far from the target district's HQ — >150 km, or >100 km and clearly closer to another district's HQ) were **quarantined**: excluded from the verified-coordinate pool until individually resolved. **Nothing was deleted**: original stop id, name, matched OSM object id + name, original latitude/longitude, and original status/confidence (pre- and post-correction) are preserved in `local_matches_geographic_quarantine.json`.

- Reclassified to **`manual_review` / `ambiguous`** (a same-named bus facility exists inside the target district → a human must pick the intended physical location): **5**
- Reclassified to **`no_match` / `unresolved`** (no genuine location found in the local extract): **18**

> `no_match` follows the local matcher's existing semantics: *the offline local search found no acceptable candidate*. It is **not** a provider response. No unrelated record was demoted.

| stop_id | name | target district | matched OSM | lat, lon | own-HQ km | nearest other HQ | new status/conf | in-district candidate? |
|---|---|---|---|---|---|---|---|---|
| DEPOT_PUNE_SHIVAJIN | Shivajinagar Depot | Pune | way/189924611 "Shivajinagar Bus Stand" | 17.5256, 73.5229 | 116.1 | Satara @ 55.3 km | manual_review/ambiguous | yes (weak) |
| DEPOT_PUNE_TALEGAON | Talegaon Depot | Pune | node/1632586987 "Talegaon" | 21.1057, 78.2028 | 537.9 | Amravati @ 50.6 km | manual_review/ambiguous | yes (strong) |
| STOP_NP_11172_SHIVAJI_NAGAR | SHIVAJI NAGAR | Ratnagiri | way/395230147 "Shivaji Nagar Bus Depot" | 19.0660, 72.9291 | 233.7 | Mumbai Suburban @ 8.2 km | manual_review/ambiguous | yes (weak) |
| STOP_NP_16416_PALI | PALI | Ratnagiri | way/1456452358 "Pali ST Stand" | 18.5405, 73.2179 | 172.1 | Raigad @ 38.1 km | no_match/unresolved | no |
| STOP_NP_16994_CHIKHLI | CHIKHLI | Ahilyanagar | way/1246963198 "Chikhli" | 20.3466, 76.2606 | 210.8 | Buldhana @ 21.8 km | no_match/unresolved | no |
| STOP_NP_17097_KHANDALA | KHANDALA | Ahilyanagar | way/1068993941 "Khandala" | 17.2364, 73.2692 | 259.1 | Ratnagiri @ 27.1 km | no_match/unresolved | no |
| STOP_NP_19070_WADALA | WADALA | Ahilyanagar | node/1640942358 "Wadala Depot" | 19.0148, 72.8524 | 199.4 | Mumbai City @ 8.6 km | no_match/unresolved | no |
| STOP_NP_22197_KHANDALA | KHANDALA | Ahilyanagar | way/1068993941 "Khandala" | 17.2364, 73.2692 | 259.1 | Ratnagiri @ 27.1 km | no_match/unresolved | no |
| STOP_NP_22773_MALEGAON | MALEGAON | Washim | node/2202914276 "Malegaon Bus Depot" | 20.5547, 74.5346 | 275.4 | Dhule @ 46.2 km | no_match/unresolved | no |
| STOP_NP_26880_MALEGAON | MALEGAON | Washim | node/2202914276 "Malegaon Bus Depot" | 20.5547, 74.5346 | 275.4 | Dhule @ 46.2 km | no_match/unresolved | no |
| STOP_NP_29331_LONI | LONI | Amravati | node/3679865419 "Loni Bus Stand" | 19.5777, 74.4683 | 374.2 | Ahilyanagar @ 61.2 km | no_match/unresolved | no |
| STOP_NP_30828_TALEGAON_RLY_STN | TALEGAON RLY. STN. | Pune | node/1632586987 "Talegaon" | 21.1057, 78.2028 | 537.9 | Amravati @ 50.6 km | manual_review/ambiguous | yes (strong) |
| STOP_NP_33329_SHIVAJI_NAGAR | SHIVAJI NAGAR | Sangli | way/395230147 "Shivaji Nagar Bus Depot" | 19.0660, 72.9291 | 301.9 | Mumbai Suburban @ 8.2 km | no_match/unresolved | no |
| STOP_NP_34027_PRIMARY_HEALTH_CENTRE | PRIMARY HEALTH CENTRE | Sangli | node/7655922216 "Primary Health Centre, Agar" | 20.8198, 76.9520 | 506.8 | Akola @ 14.5 km | no_match/unresolved | no |
| STOP_NP_39248_KHANDALA | KHANDALA | Chhatrapati Sambhajinagar | way/1068993941 "Khandala" | 17.2364, 73.2692 | 366.0 | Ratnagiri @ 27.1 km | no_match/unresolved | no |
| STOP_NP_42504_NATEPUTE | NATEPUTE | Solapur | way/823760104 "Natepute ST Stand" | 17.9021, 74.7522 | 125.1 | Satara @ 81.5 km | no_match/unresolved | no |
| STOP_NP_43806_KHARDI | KHARDI | Solapur | way/388843845 "Khardi Bus Stop" | 19.5858, 73.3883 | 341.0 | Thane @ 59.3 km | no_match/unresolved | no |
| STOP_NP_45725_SELU | SELU | Wardha | way/1162006902 "Selu Bus Stand" | 19.4515, 76.4326 | 268.4 | Parbhani @ 41.2 km | no_match/unresolved | no |
| STOP_NP_47565_KHARDI | KHARDI | Solapur | way/388843845 "Khardi Bus Stop" | 19.5858, 73.3883 | 341.0 | Thane @ 59.3 km | no_match/unresolved | no |
| STOP_NP_55016_JAMB | JAMB. | Buldhana | node/2070578569 "Jamb" | 20.6174, 78.9314 | 286.1 | Wardha @ 37.1 km | no_match/unresolved | no |
| STOP_NP_8470_AMBOLI | AMBOLI | Sindhudurg | node/3026704800 "amboli" | 20.0475, 72.9187 | 443.9 | Palghar @ 42.2 km | no_match/unresolved | no |
| STOP_NP_87890_LONI | LONI | Yavatmal | node/3679865419 "Loni Bus Stand" | 19.5777, 74.4683 | 392.1 | Ahilyanagar @ 61.2 km | no_match/unresolved | no |
| STOP_TALEGAON_BS | Talegaon | Pune | node/1632586987 "Talegaon" | 21.1057, 78.2028 | 537.9 | Amravati @ 50.6 km | manual_review/ambiguous | yes (strong) |

### 1.1 Decision summary (the 23)

| outcome | count | meaning |
|---|---|---|
| Confirmed plausible match (accepted) | **0** | none of the flagged coordinates was re-accepted as-is |
| Rejected geographic false positive | **18** | wrong-district object dropped; no genuine in-district location in the local extract → `no_match`/`unresolved` |
| Ambiguous — manual review required | **5** | wrong-district object dropped, but a same-named bus facility exists inside the target district → `manual_review`/`ambiguous` |
| Insufficient evidence — unresolved | **0** | (folded into the 18 rejected/unresolved) |

## 2. Per-record investigation (local OSM extract only)

For every quarantined record the investigation searched the **existing local Maharashtra OSM extract** for (a) other same-named OSM objects, (b) those same-named objects lying plausibly inside the target district (closest Maharashtra HQ == target district, ≤60 km), (c) nearby bus stations/stops at the wrong coordinate, and (d) whether a *bus* facility sharing a distinctive name token exists inside the target district. Full detail: `local_matches_geographic_quarantine.json`.

### 2.1 Records where the intended location appears to exist (→ manual_review)

These matched a cross-district same-name object, but a same-named **bus** facility does exist inside the target district — the target is probably right and the *match* wrong. Human confirmation required.

**`DEPOT_PUNE_SHIVAJIN`** (Shivajinagar Depot) — target **Pune**; wrongly matched `way/189924611` "Shivajinagar Bus Stand" at 17.5256,73.5229 (116.1 km from Pune HQ). In-district candidates: node/7822566346 & node/7822586029 "Shivajinagar Railway Station" (1.4 km, weak), node/13598401780 & node/13598401781 "Simla Office Shivajinagar" (1.5 km, weak).

**`DEPOT_PUNE_TALEGAON` / `STOP_NP_30828_TALEGAON_RLY_STN` / `STOP_TALEGAON_BS`** (Talegaon) — target **Pune**; wrongly matched `node/1632586987` "Talegaon" at 21.1057,78.2028 (537.9 km from Pune HQ). In-district candidates: node/5149282123 "Talegaon Phata S.T. Stand" (26.2 km, weak), node/5149351036 "Talegaon Phata S.T. Stand" (26.2 km, **STRONG bus_station**), way/815070255 "Talegaon Dabhade ST Stand" (30.8 km, **STRONG bus_station**).

**`STOP_NP_11172_SHIVAJI_NAGAR`** (SHIVAJI NAGAR) — target **Ratnagiri**; wrongly matched `way/395230147` "Shivaji Nagar Bus Depot" at 19.0660,72.9291 (233.7 km from Ratnagiri HQ). In-district candidate: node/13568677454 "Shivaji Chawk" (35.0 km, weak).

### 2.2 Records with no genuine location in the extract (→ no_match/unresolved)

No same-named bus facility exists inside the target district in the local extract. These cannot be resolved offline and are left **unresolved** — never substituted with a settlement centroid or a guessed coordinate.

`STOP_NP_16416_PALI`, `STOP_NP_16994_CHIKHLI`, `STOP_NP_17097_KHANDALA`, `STOP_NP_19070_WADALA`, `STOP_NP_22197_KHANDALA`, `STOP_NP_22773_MALEGAON`, `STOP_NP_26880_MALEGAON`, `STOP_NP_29331_LONI`, `STOP_NP_33329_SHIVAJI_NAGAR`, `STOP_NP_34027_PRIMARY_HEALTH_CENTRE`, `STOP_NP_39248_KHANDALA`, `STOP_NP_42504_NATEPUTE`, `STOP_NP_43806_KHARDI`, `STOP_NP_45725_SELU`, `STOP_NP_47565_KHARDI`, `STOP_NP_55016_JAMB`, `STOP_NP_8470_AMBOLI`, `STOP_NP_87890_LONI`.

## 3. District-plausibility safeguard (principle)

A *soft, non-destructive* gate. It can route a candidate to manual review — it never deletes or silently rewrites a match, and it is **not** an unconditional district-HQ rejection rule (that would wrongly kill legitimate interstate/distant route stops).

**Tests (all offline, using existing local evidence):** matched-object locality / nearby OSM place name conflicting with the target district (hard only if ≤2 km); dataset-internal gazetteer corroboration of the target district (`own_district_corroborated`); district-HQ distance — **SOFT signal only, skipped for interstate / non-Maharashtra targets**.

Applied to the 184 corrected verified matches: **152 accept / 32 manual_review**. Besides the 23 already quarantined, the gate would route a further **9** to manual review: `DEPOT_PUNE_PIMPRI_CHINCHWAD`, `DEPOT_THANE_BHIWANDI`, `STOP_BSD_THANE_BHIWANDI`, `STOP_NP_357_KHOPOLI`, `STOP_NP_4031_KHARDI`, `STOP_NP_70431_NIMANI`, `STOP_NP_84365_KALMESHWAR`, `STOP_NP_85069_NAGPUR`, `STOP_PIMPRI_CHINCHWAD_BS`.

## 4. Route eligibility after quarantine

Verified coordinate pool = seed stop coords in `stops.json` + corrected matches with `status=success & confidence=verified`, **minus the 23 quarantined records**. A route is eligible iff `completeness_status=complete_verified` **and** it has **≥2 distinct physical OSM locations** (counted by OSM object key, not stop id). Operationally-unusable routes are excluded. **OSRM was NOT run.**

| metric | value |
|---|---|
| seed stop coords | 10 |
| verified matches before quarantine | 184 |
| quarantined removed | 23 |
| total verified coordinate pool after quarantine | 171 |
| eligible before quarantine (≥2 distinct physical) | 479 |
| eligible after quarantine (≥2 distinct physical) | 450 |
| eligible after quarantine, excluding 4 unusable | 446 |
| routes losing eligibility | 29 |
| routes gaining eligibility | 0 |
| topologically complete route sequences (`complete_verified`) | 552 |

- Excluded unusable routes (4): `RTE_NP_KOLHAPUR_DADAR_EAST_0AF242`, `RTE_NP_KOLHAPUR_DADAR_EAST_C3CF6F`, `RTE_NP_KOLHAPUR_DADAR_EAST_FDD6D4`, `RTE_NP_KOLHAPUR_RATNAGIRI_58AB4B`.
- The stop-id criterion and the distinct-physical criterion give identical counts (479 before, 450 after) — no route is eligible *only* on duplicate stop-id references.

Detail: `route_eligibility_comparison.md`, `route_eligibility_after_geographic_quarantine.json`.

### 4.1 Route-category distinctions (as required)

| category | count |
|---|---|
| Topologically complete route sequences (`complete_verified`) | 552 |
| Routes with sufficient trusted geographic coordinates (≥2 distinct physical, after quarantine) | 450 |
| Routes eligible for future geometry derivation (≥2 distinct physical, excluding operationally-unusable) | 446 |
| Routes still requiring manual verification (complete but <2 trusted distinct physical locations) | 106 |

### 4.2 Reconciliation with the provisional reference figures

The brief supplied four provisional figures "for reference only" (552 / 479 / 475 / 446). They all **reproduce exactly**; the brief simply omitted the intermediate post-quarantine count.

| stage | provisional | recalculated | definition |
|---|---|---|---|
| topologically complete route sequences | 552 | **552** | `completeness_status=complete_verified` |
| eligible using corrected coordinates | 479 | **479** | complete **and** ≥2 distinct physical OSM locations, **before** quarantine |
| after excluding the 4 unusable routes | 475 | **475** | 479 − 4 unusable (pre-quarantine; no correction applied) |
| all 23 suspicious coordinates withheld | 446 | **446** | 479 − 29 routes that lost their ≥2nd location − 4 unusable = 450 − 4 |

- **Only difference from the brief:** the brief jumps from 479 (pre-quarantine) to 446 (quarantine + unusable). The intervening step is **450 = 479 − 29 lost** (post-quarantine, *before* excluding the 4 unusable). 479 − 475 = 4 (unusable), and 475 − 29 = 446 — fully consistent.
- The 4 unusable routes are eligible both before and after the quarantine, so the unusable exclusion (−4) and the quarantine exclusion (−29) are independent and subtractive: **479 − 29 − 4 = 446**.

## 5. Risk audit of the remaining 161 unflagged verified matches

The 161 verified matches that were **not** flagged are **not** auto-demoted. `verified_match_risk_audit.csv` records, per record (161 rows, 13 columns): unsupported district evidence, multiple records sharing one OSM object, depot/bus-station records sharing coordinates, facility-classification issues, and weak/incomplete OSM evidence.

| risk level | records |
|---|---|
| low | 107 |
| medium | 51 |
| high | 3 |

| category (from CSV flags) | count | note |
|---|---|---|
| unsupported district evidence | 50 | district asserted by the source label only; no dataset token corroboration |
| shared OSM object (cross-district, live) | 3 | one object used by verified records in *different* districts — investigate |
| shared OSM object (cross-district, other side quarantined) | 6 | resolved by the quarantine; remainder is the plausible user |
| shared OSM object (depot ↔ station pair) | 63 | mostly legitimate depot ↔ its bus-station stop |
| depot & bus-station records sharing coordinates | 61 | same physical facility recorded twice |
| multiple records share coordinates (non-pair group) | 13 | investigate |
| weak / incomplete OSM evidence | 2 | no amenity/public_transport class tag |
| facility classification mismatch | 0 | stop_type vs matched OSM class |

**Highest-risk live group (3 records, `high`):** `DEPOT_MUMBAI_URAN`, `STOP_BSD_MUMBAI_URAN`, `STOP_NP_6081_URAN` — all three share OSM object `node/4585486002` and identical coordinates **across districts** (`Mumbai City` vs `Raigad`). Not quarantined (the object is a genuine Uran bus facility), but flagged for human confirmation of district attribution.

### 5.1 Shared OSM objects named in the brief (all inspected; not auto-classified)

Shared objects are **classified by role**, not blanket-demoted. Every source id and relationship is preserved; nothing was merged or deleted.

| OSM object | records | districts | classification | action |
|---|---|---|---|---|
| `way/917520141` Kagal | `DEPOT_KOLHAPUR_KAGAL`, `STOP_NP_24283_KAGAL` | Kolhapur (both) | depot ↔ its bus-stand stop, **same district** | retain (legitimate facility pair) |
| `way/433843059` Kolhapur | `DEPOT_KOLHAPUR_KOLHAPUR`, `STOP_BSD_KOLHAPUR_KOLHAPUR_MAIN_STATION`, `STOP_NP_24359_KOLHAPUR`, `STOP_NP_24429_KOLHAPUR_RLY_STN` | Kolhapur (all 4) | depot ↔ station complex, **same district** | retain (one physical complex, four dataset ids) |
| `way/49685673` Mumbai Central | `DEPOT_MUMBAI_MUMBAI`, `STOP_BSD_MUMBAI_MUMBAI_CENTRAL_AGAR`, `STOP_NP_5443_MUMBAI_CENTRAL` | Mumbai City (all 3) | depot ↔ station, **same district** | retain |
| `node/4585486002` Uran | `DEPOT_MUMBAI_URAN`, `STOP_BSD_MUMBAI_URAN`, `STOP_NP_6081_URAN` | **Mumbai City** vs **Raigad** | **cross-district identity collision** | retain object, flag district attribution (**high**) |
| `way/222604212` Baramati | `DEPOT_PUNE_BARAMATI`, `DEPOT_PUNE_BARAMATI_MIDC` | Pune (both) | **two depots on one object** (not depot↔station) | retain, flag for review (possible over-share) |
| `node/9794474590` Ratnagiri | `DEPOT_RATNAGIRI_RATNAGIRI`, `STOP_NP_16597_RATNAGIRI_RLY_STN`, `STOP_NP_16599_RATNAGIRI` | Ratnagiri (all 3) | depot + 2 records, one **labelled "RLY. STN."** | retain; **railway-labelled** record flagged (§5.4) |
| `way/1216451966` Satara | `DEPOT_SATARA_SATARA`, `STOP_BSD_SATARA_SATARA_MAIN_STATION`, `STOP_NP_31298_SATARA`, `STOP_NP_32620_SATARA_RLY_STN` | Satara (all 4) | depot ↔ station complex, **same district** | retain; **railway-labelled** record flagged (§5.4) |
| `node/3679865419` Loni | `STOP_NP_20549_LONI`, `STOP_NP_20550_LONI_I_T_I`, `STOP_NP_22227_LONI` | Ahilyanagar (all 3) | shared with the **quarantined** Loni (Yavatmal/Amravati) records — Loni is a common place-name | retain, flag (`cross_district_with_quarantined`) |
| `way/388843845` Khardi | `STOP_NP_4031_KHARDI` | Thane | shared with the **quarantined** Khardi (Solapur) records — Khardi is a common place-name | retain, flag (`cross_district_with_quarantined`) |

**Reading:** most shared objects are a **depot and its adjacent bus-stand stop** (one physical facility, two dataset ids) — legitimate and retained. Three patterns are **not** legitimate-by-default: (i) **cross-district live sharing** (`Uran`, high); (ii) **two depots on one object** (`Baramati`); and (iii) **sharing with a quarantined record** (`Loni`, `Khardi`), where a common place-name collides across districts. None of these was merged, deleted, or auto-reclassified.

### 5.2 `unsupported_district_evidence` — not a proof of error

`unsupported` means the district is asserted **only by the source label**; the internal gazetteer does not independently corroborate it. It does **not** prove the OSM match is wrong, and these records are **kept distinguishable** from confirmed geographic mismatches (i.e. **not** quarantined). Named examples confirmed in `verified_match_risk_audit.csv` — all `medium`, none promoted to verified-by-fiat:

| record | matched object | district |
|---|---|---|
| `DEPOT_PALGHAR_NALASOPARA`, `STOP_NP_86379_NALASOPARA` | `way/431447437` (depot↔station pair) | Palghar |
| `DEPOT_SANGLI_SANGLI`, `STOP_NP_34093_SANGLI` | `way/231692403` (depot↔station pair) | Sangli |
| `STOP_BSD_MUMBAI_VASHI_HIGHWAY`, `STOP_NP_4488_VASHI_HIGHWAY` | `way/1080713426` (same-district share) | Mumbai Suburban |
| `STOP_BSD_MUMBAI_VASHI_SECTOR_9` | `way/574007908` | Mumbai Suburban |
| `STOP_NP_15808_GANPATIPULE` | `node/6240046988` | Ratnagiri |
| `STOP_NP_16522_PAWAS` | `node/9794519919` | Ratnagiri |
| `STOP_NP_20618_SHIRDI` | `node/1806196323` | Ahilyanagar |
| `STOP_NP_357_KHOPOLI` | `node/7598651182` (+ informational nearby-name conflict) | Raigad |
| `STOP_NP_8041_BOISAR` | `way/839028609` | Palghar |
| `STOP_NP_8486_BANDA` | `node/342119338` | Sindhudurg |
| `STOP_NP_5609_BELAPUR` | `way/603568803` | Thane |
| `STOP_NP_5757_KALAMBOLI` | `way/604590800` | Raigad |
| `STOP_NP_62432_SHIKRAPUR` | `way/907026943` | Pune |

### 5.3 Cross-district sharing — contradiction preserved

Records flagged `shared_osm_object_cross_district` / `shared_coordinates_cross_district` (and the `..._with_quarantined` variants) are **left in the candidate with the contradiction recorded**, not silently fixed: **`Uran`** (`node/4585486002`, Mumbai City vs Raigad — `high`), and **`Loni`** / **`Khardi`** (shared with a quarantined record — a common place-name collision). `Wadala` and `Malegaon` appear in the **quarantined** set as cross-district collisions (§1). The target district alone is **never** used as proof of the match.

### 5.4 Weak OSM class evidence & railway-labelled objects

- **`weak_osm_class_evidence`** (2 records): the matched object has **no `amenity`/`public_transport` class tag**, so it is not independently established as a bus facility — a **name match alone is not** MSRTC confirmation. Kept at their recorded confidence; flagged.
- **Railway-labelled objects**: `STOP_NP_16597_RATNAGIRI_RLY_STN` (on `node/9794474590`, shared with the Ratnagiri depot), `STOP_NP_24429_KOLHAPUR_RLY_STN` (on `way/433843059`) and `STOP_NP_32620_SATARA_RLY_STN` (on `way/1216451966`) are **stop records whose names denote railway stations** but which resolve to *bus/depot* objects. Not demoted (the object is a bus facility, so the coordinate is defensible), but flagged because the **name↔object class** does not match.

**Distinction preserved throughout:** an OSM object classified as bus station/depot ≠ an OSM object with weak/ambiguous class ≠ an **officially confirmed MSRTC facility**. Nothing in this audit establishes the third.

## 6. Independent vs internal corroboration

The four evidence categories are kept **strictly separate**:

1. **Internal dataset corroboration** (`internal_dataset`, 111/161): the target district is attested by another record/token *inside this dataset*. This is **self-consistency, not independent proof** — it cannot detect a dataset-wide labelling error.
2. **Independent geographic corroboration**: none is available offline. It would require an external authority — and even then an OSM/other match is **not** official MSRTC confirmation.
3. **OSM name/tag evidence** (all 161): the match rests on a name/tag similarity to a local OSM object. Useful, but weaker than (1) when the tag class is weak (§5.4) and never equal to (2).
4. **Unverified / unsupported** (`unsupported`, 49; `unknown`, 1): district asserted by the source label only, with no internal token corroboration.

A match is therefore **never** described as "officially confirmed by MSRTC" merely because it matches an OSM feature.

## 7. Duplicate physical-location findings

- **12 routes** contain ≥2 **distinct stop ids** resolving to the **same** physical OSM object / coordinates (e.g. a route listing both a depot and its adjacent bus-stand stop). These are reported in `route_eligibility_comparison.md`.
- **Definitional nuance (found during this task's independent check):** under an *occurrence-based* definition (counting a **repeated identical stop id** as a duplicate), the count is **16**, not 12. The 4 extra routes — `RTE_NP_AHERI_GADCHIROLI_B60FAB`, `RTE_NP_GADCHIROLI_NAGPUR_728ED2`, `RTE_NP_SANGLI_MIRAJ_994EEF`, `RTE_NP_SANGLI_SWARGATE_PUNE_576BC0` — each list the *same* stop id twice in their sequence (`STOP_NP_48400_GADCHIROLI`, `STOP_NP_34093_SANGLI`, `STOP_CHAKAN_BS` respectively). The prior report's 12 uses the stricter *distinct-stop-id* definition and is internally consistent; these 4 are a **route-sequence data-quality** observation, not a geographic false positive.

## 8. Integrity and safety

- ✅ Original source JSON untouched (`json/stops.json`, `json/depots.json`, `json/routes.json`, `json/route_stops.json`, `json/districts.json`, …) — **byte-identical** to the pre-work snapshot `msrtc-maharashtra-dataset-backup-20261202T102246Z/`.
- ✅ Previous matching outputs and backups preserved — nothing overwritten; all files in this directory are additive.
- ✅ No network access; no Geoapify / Nominatim / Overpass; no bulk geocoding.
- ✅ No OSRM execution; no geometry generation.
- ✅ No application / backend / frontend code modified.
- ✅ Original coordinates, OSM references, district labels and status/confidence preserved for every quarantined record; the quarantine is a *reclassification*, not a deletion.

## 9. Validation results

| check | result |
|---|---|
| JSON syntax (quarantine, final candidate, route eligibility) | ✅ valid |
| CSV structure (`verified_match_risk_audit.csv`) | ✅ 161 rows + header, 13 columns |
| Flagged count (`coordinate_inconsistent_with_target_district`) | ✅ 23 |
| All 23 flagged IDs appear exactly once in the quarantine | ✅ (set equality verified) |
| 184 − 23 = 161 verified remaining | ✅ |
| Quarantined records still marked `verified`/`success` in candidate | ✅ none |
| Non-quarantined records altered by quarantine | ✅ 0 |
| Reclassification split | ✅ 18 `no_match/unresolved`, 5 `manual_review/ambiguous` |
| Route eligibility recomputed independently | ✅ 479 → 450, excl. unusable 446, lost 29, gained 0, pool 171 |
| Duplicate OSM refs / coordinates among eligible routes | ✅ 12 (distinct-stop-id definition; +4 repeated-stop-id) |
| Original source files unchanged (sha256 vs backup) | ✅ 8/8 identical |

### 9.1 Test results

All suites are **hermetic** (no network / no OSRM / no geocoding) and were run with a **dead proxy** (`HTTPS_PROXY=http://127.0.0.1:9`, `NO_PROXY=`) to prove no outbound call occurs; `test_geocoding_pipeline` additionally injects its HTTP transport (`ScriptedTransport`) so no real request is ever made.

```
python3 -m unittest -v test_geographic_correction test_geocoding_pipeline test_matcher_repair
Ran 74 tests in 0.631s
OK
```

| suite | tests | result | covers |
|---|---|---|---|
| `scripts/test_geographic_correction.py` *(new, this task)* | 16 | ✅ pass | flagged==23 == quarantine set; preservation of originals; traceable reasons; conservative reclassification (18/5); counts reconcile (5173, 184→161); **no quarantined record left verified/success**; unaffected records byte-identical; route eligibility 552 / 479 / 450 / 446, lost 29, gained 0, 4 unusable; risk CSV 161 rows + 3 `high` |
| `scripts/test_geocoding_pipeline.py` *(existing)* | 38 | ✅ pass | HTTP error classification (connection≠no_match), retries, cache, geometry derivation |
| `scripts/test_matcher_repair.py` *(existing)* | 20 | ✅ pass | the 47 confirmed false positives stay unverified; rejected classes (railway, settlement centroid, PMPML, generic) |
| **total** | **74** | ✅ **OK** | |

The new suite imports nothing from the previous agent's `/tmp` scratch and recomputes everything from the frozen artifacts, so it **regression-locks the correction invariants** against future edits. (One initial assertion was too strict — it expected a single-valued evidence label, whereas 3 of the 23 records carry the compound label `nearby_names_other_district/coordinate_inconsistent_with_target_district`; the test now asserts the target flag is *present*, which is the correct invariant.)

## 10. Limitations & unresolved records

- **18 records unresolved** (`no_match`): no in-district bus facility exists in the *local* OSM extract. Resolution needs either a richer local extract or an approved external provider — not done here (offline task).
- **5 records ambiguous** (`manual_review`): an in-district same-name bus facility exists but the intended object cannot be picked offline.
- **49 of the 161 verified** have only **unsupported** (source-label) district evidence (111 are internally corroborated, 1 unknown); **3 (Uran group)** share one object across districts. Neither is proof of error, but both warrant human review.
- District-plausibility was assessed with existing local evidence only; **no external authority was consulted**, so "verified" here means *locally matched with adequate evidence*, **not** "officially confirmed by MSRTC".
- Route eligibility excludes the 4 operationally-unusable routes; **no geometry was derived or validated** in this task.

## 11. Exact input and output paths

**Inputs (read-only):**
- `msrtc-maharashtra-dataset/json/{stops,depots,routes,route_stops,districts}.json`
- `msrtc-maharashtra-dataset/raw/geographic/local_osm_matches.json` (original matcher output)
- `msrtc-maharashtra-dataset/raw/geographic/local_osm_matches_corrected.json` (corrected matcher output)
- `msrtc-maharashtra-dataset/raw/geographic/verified_matches_audit.json`
- `msrtc-maharashtra-dataset/raw/geographic/district_classification.json`
- `msrtc-maharashtra-dataset/raw/geographic/osm_features_local.json`
- `msrtc-maharashtra-dataset/raw/geographic/osrm_route_cache_corrected.json`
- `msrtc-maharashtra-dataset/reports/post_correction_verified_coordinate_audit.md`

**Outputs (this directory — `msrtc-maharashtra-dataset/geographic_correction_audit_20261202/`):**
- `local_matches_geographic_quarantine.json`
- `local_matches_final_candidate.json`
- `geographic_false_positive_correction_report.md` (this report)
- `verified_match_risk_audit.csv`
- `route_eligibility_after_geographic_quarantine.json`
- `route_eligibility_comparison.md`

---

## ⏸ STOP — awaiting approval

No re-matching, no OSRM, no network was performed. Recommended next steps (for a *separate, approved* task):
1. Human-review the 5 `manual_review` records and pick the intended in-district object.
2. Integrate the district-plausibility gate into the matcher's verify step (§3).
3. Decide the fate of the 3 live cross-district shared-object records (§5, `Uran` group).
4. Resolve the 18 `no_match` records with an approved external provider or a richer local extract.
