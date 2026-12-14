# Stage E — MSRTC Geographic Pilot Report (100 records)

Date: 2026-12-02 · Scope: p3 pilot (matching only) + Stage-A legacy cleanup + Stage-D OSRM eligibility
Status: **STOPPED at the approval gate.** No statewide bulk geocoding and no large OSRM batch were launched.

> This report is the deliverable required by the approval gate (user restrictions §E).
> It contains: actual matching accuracy, geographic source coverage, unresolved records,
> provider/licensing limitations, estimated full processing time, and routes eligible for OSRM.

---

## 1. What was run (and what was deliberately NOT run)

| Run | Input | Network | Result |
|---|---|---|---|
| Stage A — legacy cleanup | 5 legacy coordinates | none | 2 rejected (with provenance), 3 kept in `manual_review` |
| Stage B — local OSM extract | Maharashtra OSM PBF (166,964,406 B, dated 2026-12-01) | download only | 5,454 transit features + 494 relations indexed locally |
| Stage C — 100-record pilot | 100 representative records vs local index | **none** | 15 promoted, 5 manual_review, 80 unresolved |
| Stage D — OSRM test batch | **only the 2 verified-eligible routes** | OSRM public router | 2 / 2 geometry derived |

Not run (per approval gate): the **5,173-record** bulk (4,895 priority stops + 278 depots),
and geometry for the remaining 2,438 routes.

---

## 2. Geographic source coverage

Local index built from the Maharashtra OSM extract (`osm_features_local.json`):

| Class | Objects | Notes |
|---|---|---|
| `highway=bus_stop` | 4,221 | most are untagged rural boarding points |
| `amenity=bus_station` | 606 | includes MSRTC bus stands and private stands |
| `name~depot/bus-stand` | 272 | name-based selection (roads excluded) |
| `public_transport=platform + bus=yes` | 269 | |
| `public_transport=stop_position + bus=yes` | 75 | |
| `operator/network~MSRTC` | 11 | explicit MSRTC tagging is rare in OSM |
| **Total features** | **5,454** | + 494 route relations |

Key finding: OSM `route=bus` relations in Maharashtra are **municipal** (BEST 776, TMT 60,
PMPML 19–22) — MSRTC route relations are effectively absent in OSM, so route relations are
**not** a usable discovery source. MSRTC objects must be found by tags/names, not by relation membership.

---

## 3. Pilot results (100 records, deterministic seed 20261202)

| Outcome | Count |
|---|---|
| Promoted (any confidence) | 15 |
| — `verified` | 10 |
| — `high_confidence_candidate` | 4 |
| — `low_confidence_candidate` | 1 |
| `ambiguous` → `manual_review` | 5 |
| `unresolved` → `no_match` | 80 |

By category (promotions / total in category):

| Category | Success | Manual review | No match |
|---|---|---|---|
| urban_bus_stand | 1 | 1 | 13 |
| rural_stop | 0 | 0 | 20 |
| **depot** | **8** | 2 | 5 |
| marathi_name | 0 | 1 | 14 |
| english_name | 0 | 0 | 10 |
| duplicate_name | 4 | 0 | 11 |
| ambiguous | 2 | 1 | 7 |

Observations:
- **Depots match far better (8/15 ≈ 53%)** — they carry distinctive names and often an explicit
  `operator=MSRTC` / `network=Maharashtra State Road Transport Corporation` tag.
- **Bare rural boarding points almost never match (0/20)** — OSM simply does not map most of them.
  This is a coverage gap in OSM, not a matcher defect.
- The sample is deliberately weighted toward hard cases (duplicate / ambiguous / Marathi names),
  so the 15% overall hit rate is a **lower bound**, not a statewide average.

---

## 4. Matching-accuracy fix found by manual inspection

Manual inspection surfaced a **genuine false positive**: the Nashik depot and the Nashik bus stand
were being promoted to **`verified`** against `Nashik Road Railway Station` (~6 km away), because the
old `exact` rule accepted a mere *prefix/subset* name match (`NASHIK` ⊆ `NASHIK ROAD RAILWAY STATION`).

Fix applied (`scripts/geocode_and_geometry.py`, `assess_candidate`): `exact` now requires
**distinctive-token set equality** between the stop name and the OSM name (generic words filtered),
so an OSM name carrying an extra distinctive token (e.g. `RAILWAY`) can no longer be `verified`.
A regression test was added (`test_prefix_extended_name_is_not_verified`); the full suite is 27/27 green.

Effect on the pilot: the two Nashik records moved from `verified` → `ambiguous` / `manual_review`,
and `YAVATMAL` moved from `verified` → `low_confidence_candidate`.

---

## 5. Manual inspection — 20 matched / non-matched records

| # | Record | Stop name | Matched OSM object | Class | Conf. | Verdict |
|---|---|---|---|---|---|---|
| 1 | STOP_PUNE_BS | PUNE | way/1531434079 `Pune Station Bus Stand` | bus_station | verified | **Risk** — bus station at the Pune railway-station forecourt; PMPML variants rejected; confirm it is the intended MSRTC stand |
| 2 | DEPOT_SINDHUDURG_VENGURLA | Vengurla | way/1426431242 `Vengurla Bus Stand` (network=MSRTC) | bus_station | verified | OK |
| 3 | DEPOT_THANE_KALYAN | Kalyan | node/630755945 `Kalyan Bus Stand` | bus_station | verified | OK |
| 4 | DEPOT_MUMBAI_URAN | Uran | node/4585486002 `Uran ST Depot` (operator=MSRTC) | bus_station | verified | OK (strong) |
| 5 | DEPOT_BEED_E048B1 | Beed | way/240974995 `Beed Bus Stand` (operator=MSRTC) | bus_station | verified | OK (strong) |
| 6 | DEPOT_SATARA_SATARA | Satara | way/1216451966 `Satara MSRTC Bus Stand` | bus_station | verified | OK |
| 7 | DEPOT_KOLHAPUR_7F0E91 | Kolhapur | way/433843059 `Kolhapur Central Bus Stand` | bus_station | verified | OK |
| 8 | DEPOT_PUNE_PIMPRI_CHINCHWAD | Pimpri–Chinchwad | way/242682734 `Pimpri-Chinchwad Bus Stand` | bus_station | verified | OK — PMPML `Chinchwad Bus Station` rejected |
| 9 | DEPOT_MUMBAI_CITY_3F61DA | Mumbai Central | way/49685673 `Mumbai Central Bus Station` (operator=MSRTC) | bus_station | high | OK — PMPML Katraj objects rejected |
| 10 | STOP_OBS_BRANLG_BF34AA | BORGAON | node/4376877991 `BORGAON` (operator=msrtc) | bus_stop | high | OK (strong) |
| 11 | STOP_BSD_SATARA_SHINGNAPUR | Shingnapur | node/9818906755 `Shingnapur ST Stand` | bus_stop | high | OK |
| 12 | STOP_OBS_WDAFTSP_AFDC37 | WADGAON FATA | node/12272232167 `Wadgaon Rd` | bus_stop | high | **Risk** — many "Wadgaon"; settlement `Agar Wadgaon` correctly rejected |
| 13 | STOP_OBS_MKPR_F8709C | MALKAPUR | node/4439277489 `Bus Stand Malkapur` | bus_station | verified | OK |
| 14 | STOP_NP_59524_YAVATMAL | YAVATMAL | way/988445987 `MINI BUS STATION YAVATMAL` | bus_station | low | **Demoted** by new rule (was `verified`) |
| 15 | STOP_NP_59272_WANI | WANI | way/494624436 `Wani bus stand` | bus_station | verified | OK |
| 16 | DEPOT_NASHIK_FC9DDD | Nashik | *(ambiguous)* | — | ambiguous | **Fixed** — no longer verified as a railway station |
| 17 | STOP_BSD_NASHIK_D0889F | Nashik | *(ambiguous)* | — | ambiguous | **Fixed** — no longer verified as a railway station |
| 18 | STOP_BSD_THANE_DOMBIVLI_RAILWAY_STA | Dombivli Railway Sta. | *(none)* | — | unresolved | OK — railway-named stop not promoted |
| 19 | STOP_NP_37341_LASUR_RLY_STN | LASUR RLY. STN. | *(none)* | — | unresolved | OK — railway-named stop not promoted |
| 20 | STOP_BSD_SOLAPUR_SOLAPUR_KUMATHENAKA | Solapur Kumathenaka | *(ambiguous)* | — | ambiguous | Kept unresolved |

**Name-based accuracy of the 15 promotions:** ~12/15 appear correct; 3 are flagged (rows 1, 12, 14).
Of the 10 `verified`, 9 look correct and 1 (row 1) is location-risky → **verified precision ≈ 90% by name**.

---

## 6. Safety confirmation (restriction §C)

| Requirement | Result | Evidence |
|---|---|---|
| No settlement centroid promoted to a verified stop | **PASS** | `Agar Wadgaon` (settlement) rejected for WADGAON FATA; classifier rejects `place=*` |
| No railway station promoted to a verified stop | **PASS** | all matched classes are `bus_station`/`bus_stop`; railway-named stops unresolved; classifier now requires a `railway` tag |
| No PMPML-only facility promoted to a verified stop | **PASS** | PMPML candidates rejected for STOP_PUNE_BS, DEPOT_PUNE_PIMPRI_CHINCHWAD, DEPOT_MUMBAI_CITY; pilot assertions on rejected-class and PMPML both `true` |

The pilot asserts `no_rejected_class_promoted == true` and `no_pmpml_promoted == true`.

---

## 7. Unresolved records

- 80 / 100 pilot records are `unresolved` → `no_match` (provider-index response was valid; no acceptable
  candidate existed in the local index). Note: for local-index matching there is **no network
  `no_match`** concept — an absent object simply has no candidate.
- Non-zero `unresolved` is expected and honest: OSM coverage of rural MSRTC boarding points is sparse.
- 5 / 100 are `ambiguous` → `manual_review` (never promoted).

---

## 8. Provider & licensing limitations (summary)

Full comparison in `geocoding_provider_investigation.md`. Headline constraints:

- **Nominatim public server** — usable only for a small, policy-compliant set of individual lookups;
  **not** for systematic statewide collection (1 req/s, no bulk). It was **not** used for any batch here.
- **Google** — cannot be used for this dataset: lat/lng may be cached only 30 consecutive days and there
  is no redistribution right. Rejected.
- **OpenCage** — free tier 2,500 req/day; **permanent storage explicitly allowed**, even after you stop
  being a customer. Suitable, with OSM attribution.
- **Geoapify** — free tier 3,000 credits/day (1 credit = 1 geocode); permissive terms allow
  cache/store/**redistribute**. Suitable, with attribution.
- **LocationIQ** — free tier 5,000 req/day **but free accounts may cache responses only 48 hours**;
  permanent storage requires a paid plan. Not suitable on the free tier for a permanent dataset.

All OSM-derived data carries attribution **© OpenStreetMap contributors, ODbL 1.0**.

---

## 9. Estimated full processing time (5,173 records)

| Step | Volume | Rate | Estimated time | Network |
|---|---|---|---|---|
| Local OSM matching (all 5,173 vs 5,454-feature index) | 5,173 × 5,454 comparisons | in-process | **single-digit minutes** | none |
| Hosted geocoding of the unresolved remainder (~80% ⇒ ≈ 4,100) | ≈ 4,100 | OpenCage 2,500/day · Geoapify 3,000/day | **≈ 2 days** (free tier) or minutes–hours on a paid tier | yes |
| OSRM geometry | eligible routes only | 1 req/s polite | scales with eligible count | yes |

Local matching is effectively free; **the only real time cost is the hosted provider for the ~80%
remainder**, and that is capped by the chosen provider's daily quota.

---

## 10. Routes eligible for OSRM (restriction §D)

- Verified stop coordinates available today: **10** (10 seed); the pilot did **not** write to the
  production cache, so no new verified coordinates were persisted.
- Routes total 2,440 (of which 552 `complete_verified`) — but `complete_verified` here means the
  **stop list** is verified, **not** that the stops have coordinates.
- Routes with **both endpoints + full stop sequence** carrying verified coordinates: **2**
  - `RTE_NP_BARAMATI_SWARGATE_PUNE_650DEA`
  - `RTE_NP_BARAMATI_SWARGATE_PUNE_F99F07`
- **Small OSRM test batch (these 2 only): 2/2 derived** — Baramati → Swargate (Pune), ≈ 101.7 km,
  ≈ 73.6 min, 15 simplified geometry points each, labelled `derived_osrm` (never "official").

Geometry reaches scale **only after** geocoding produces many verified coordinates; today just 2 routes
qualify.

---

## 11. Backups & data preservation

- Legacy originals preserved verbatim under `original_entry` / `rejected_coordinate`
  (`raw/geographic/geocoded_cache.json`).
- Backups retained: `geocoded_cache.backup-20261202T103627Z.json`, `geocoded_cache.backup-20261202T1544.json`.
- The pilot ran entirely against `/tmp` copies and the local index — **no production stop/route/depot
  records were modified** by Stages C–D.

---

## 12. Decision requested

Approve, reject, or amend before any of the following proceed:
1. Statewide local matching of the 5,173 records (no network).
2. Selection + paid/free tier of a hosted provider for the unresolved remainder (needs the licensing
   choice above).
3. Bulk OSRM geometry, gated on accumulating verified coordinates.
