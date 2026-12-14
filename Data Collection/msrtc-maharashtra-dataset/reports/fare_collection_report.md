# Phase 5 — Fare Collection Report

- Scope: `json/fares.json` (2,214) and the `fare` field carried on `json/services.json`.
- Mode: **review / reconciliation only.** No fare was created, edited or deleted.
  No fare was estimated and stored as an official fare.
- Tooling: `scripts/reconcile_catalogue.py fares`.

---

## 1. Fare catalogue

| metric | value |
|---|---:|
| total fare records | 2,214 |
| distinct routes with fares | 2,019 |
| currency | INR (2,214 / 2,214) |
| adult fare range | ₹30 – ₹1,665 |
| invalid / non-positive `adult_fare` | 0 |
| duplicate `fare_id` | 0 |
| broken origin-stop FK | 0 |
| broken destination-stop FK | 0 |
| fare O/D ≠ route O/D | 0 |
| records with `validity_period` | 2,214 (100 %) |
| `child_fare` populated | 0 |
| `reservation_charges` populated | 0 |

Each fare record is a **route origin→destination** pair with a service category,
matching the route's own endpoints exactly.

## 2. Provenance and status

- **Source:** `SRC_NPUBLIC_RESERVATION` (100 %) — the official MSRTC online reservation
  portal → `tier_1_official`.
- **`verification_status`:** `official_observed` for all 2,214.
- **`validity_period`:** `date_specific_observation` for all 2,214.
- **`observation_date`:** 2026-12-03.
- Each row carries a note stating the fare was observed on the MSRTC reservation portal
  for 2026-12-03.

⚠️ **Honest labelling (per §8):** these are **observed** fares for a specific date, not
a published official fare table. They are the price quotable on the reservation portal
for travel on 2026-12-03. They must not be presented as a permanent fare schedule.

## 3. By service category (values taken from the source)

| service_category | count |
|---|---:|
| ORDINARY | 1,654 |
| SEMI LUXURY | 164 |
| ELECTRIC BUS 12 | 138 |
| ORDINARY INTERSTATE EXPRESS | 112 |
| SLEEPER SEATER ORDINARY | 38 |
| SHIVSHAHI | 29 |
| SLEEPER ORDINARY | 28 |
| ELECTRIC SHIVAI | 19 |
| AC-SHIVNERI | 16 |
| RAJMATA JIJAU | 7 |
| AJ-SHIVNERI | 7 |
| ELECTRIC BUS 9 | 2 |

## 4. Official vs estimated fares — kept strictly separate

Per §8, official and estimated fares must never be mixed. **This dataset contains only
sourced, observed fares.** There is **no** estimated or model-derived fare stored in
`fares.json`, and no fare is marked `verified` on the basis of a calculation.

If the prototype needs a fare for an origin→destination pair that was not observed, that
value must be produced as a **separate, clearly-marked derived artifact** (e.g. a
`fare_estimates_derived` layer with `verification_status = derived_estimate`), never
written into `fares.json`. **No such estimates were generated in this phase.**

The `fare` field on `services.json` (4,319 services, all populated) is the same observed
source value and carries the same `official_observed` status — it is consistent with
`fares.json` and is not a second, independent estimate.

## 5. Prototype-priority fares (Group A)

| metric | value |
|---|---:|
| fares on the 450 geographically-eligible priority routes | **508** |
| distinct priority routes with ≥1 sourced fare | 450 |

So every one of the 450 prototype-priority routes has at least one genuine, sourced fare
example — sufficient to demonstrate the fare-display element of the passenger journey
search.

## 6. Assessment & limitations

**Strengths:** 100 % sourced (official portal); 100 % referentially consistent; no
estimated fare mixed with official fare; every priority route has a sourced example.

**Limitations (documented):**
- Single-date observation (2026-12-03); not a permanent fare table.
- `child_fare` and `reservation_charges` were not returned by the source (null on every
  row) — left null, not inferred.
- Fares exist only for the 2,019 routes the reservation portal returned; other routes
  have no sourced fare.

No fare record was invented, edited or deleted in this phase.
