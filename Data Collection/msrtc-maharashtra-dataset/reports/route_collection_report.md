# Route Collection Report (Phase 2)

- **Date:** 2026-12-02 · **Scope:** reconciliation and assessment of the existing route catalogue. No source file modified.
- **Inputs (read-only):** `json/routes.json`, `json/route_stops.json`, `json/stops.json`.
- **Tool:** `scripts/reconcile_catalogue.py routes`.
- **Rule followed:** existing route IDs preserved; no route created or deleted; the same route appearing with different spellings/variants was **not** merged.

---

## 1. Catalogue size and completeness

| metric | value |
|---|---:|
| total routes | 2,440 |
| `complete_verified` (full ordered stop sequence) | 552 |
| `partial_verified` (some stops) | 965 |
| `endpoint_only` (origin + destination only) | 805 |
| `candidate_unverified` (third-party) | 118 |

| route_type | count | | verification_status | count |
|---|---:|---|---|---:|
| interdistrict | 1,778 | | official_verified | 853 |
| intradistrict | 159 | | official_observed | 1,469 |
| interstate | 84 | | third_party_verified | 118 |
| ac_express | 301 | | | |
| candidate_third_party | 118 | | | |

- Operator: MSRTC **2,322**, third-party listed **118**.
- **84** routes cross a state boundary (interstate connections).

## 2. Ordered stop sequences — preserved

- **0** routes have a non-contiguous / out-of-order `stop_sequence` (sequences are contiguous 1..N).
- Stop order was **never** alphabetically sorted; the original ordering is intact (confirmed against `route_stops.json`).
- `complete_verified` routes have between **3 and 131** ordered stops (median 35).
- `stop_sequence_complete = true` for exactly the 552 complete routes.

## 3. Duplicate-route check (no merges, no deletions)

- **No exact duplicate routes exist.** Under a strict signature (same origin + destination + **non-empty** recorded via + operator + route_type + stop_count) there are **0** duplicate groups.
- **257** origin–destination pairs are served by more than one route id (2,008 routes). These are **legitimate variants** — different directions, service categories (Ordinary / Semi-Luxury / Shivshahi / Shivneri / Electric), stopping patterns or completeness levels — **not** duplicates. They are retained as separate ids.
- **0** groups mix an official MSRTC route with a third-party candidate.
- The 118 `candidate_unverified` third-party routes are kept separate and are **excluded from verified counts**.

## 4. Attribute completeness (gaps)

| attribute | missing in |
|---|---:|
| `route_distance_km` | 1,888 routes |
| `via_stops_text` | 923 routes |
| `estimated_duration` | 421 routes |
| `districts_traversed` | 50 routes |
| origin/destination name vs linked stop name (soft mismatch, incl. language/spelling variance) | 699 routes |

- Missing distances are concentrated in `endpoint_only` / partial routes; all **552 complete routes carry per-stage `distance_from_origin_km`** in `route_stops.json` (obtainable there when a single-number distance is needed).
- The 699 name mismatches are a **soft signal** (Marathi vs English spelling, parenthetical locality qualifiers such as `पुणे (शिवाजीनगर)`). They are recorded as review items, not errors, and no name was rewritten.

## 5. Referential integrity of the route catalogue

- Every `origin_stop_id` / `destination_stop_id` resolves to an existing stop (**0 missing**).
- Every route referenced by `route_stops` exists (**0 missing**).
- 0 duplicate `route_id`.

## 6. Coverage

- Route origins/destinations span **all 36 districts** plus interstate endpoints (Telangana, Karnataka, Gujarat, Madhya Pradesh, Chhattisgarh, Goa).
- All **552** complete routes have ≥1 service and ≥1 fare record (see Phases 4–5).
- **450** complete routes have ≥2 geolocated stops (see Phase 6).

## 7. Assessment

The route catalogue is **structurally sound** (unique ids, valid FKs, ordered sequences, no duplicates) but **attribute-incomplete**: roughly a third of routes lack a distance, ~38 % lack a via string, and many are endpoint-only. For the prototype, the **552 `complete_verified` routes** are the reliable route backbone; the rest are preserved as Group B (incomplete).

No route was added, merged, deleted or renamed in this phase.
