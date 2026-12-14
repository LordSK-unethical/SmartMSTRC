# Phase 4 — Service & Timetable Collection Report

- Scope: `json/services.json` (4,319), the official timetable PDF sources, and the
  service↔route↔stop relationships.
- Mode: **review / reconciliation only.** No service record was created, edited,
  merged or deleted. No departure/arrival time, day pattern or service number was
  invented.
- Tooling: `scripts/reconcile_catalogue.py services`.

---

## 1. Service catalogue

| metric | value |
|---|---:|
| total services | 4,319 |
| distinct routes with ≥1 service | 2,019 |
| `complete_verified` routes with services | 552 / 552 (100 %) |
| services with departure_time | 4,319 (100 %) |
| services with arrival_time | 4,319 (100 %) |
| services with fare | 4,319 (100 %) |
| services with operating_days | **0** |
| malformed departure/arrival time | 0 |
| duplicate `service_id` | 0 |
| broken route FK | 0 |
| broken departure/arrival stop FK | 0 |
| departure ≠ route origin | 0 |
| arrival ≠ route destination | 0 |
| fare range (INR) | 30 – 1,665 |

Every service references a valid route and a valid origin/destination stop, and the
origin/destination match the route's own endpoints — the service layer is
referentially consistent with the route catalogue.

## 2. Service categories (values taken from the source `bus_type`, not invented)

| service_category | count |
|---|---:|
| ORDINARY | 2,662 |
| ELECTRIC BUS 12 | 678 |
| SEMI LUXURY | 276 |
| AC-SHIVNERI | 256 |
| ORDINARY INTERSTATE EXPRESS | 137 |
| ELECTRIC SHIVAI | 112 |
| AJ-SHIVNERI | 65 |
| SHIVSHAHI | 50 |
| SLEEPER SEATER ORDINARY | 38 |
| SLEEPER ORDINARY | 28 |
| RAJMATA JIJAU | 10 |
| ELECTRIC BUS 9 | 7 |

These labels are copied verbatim from the source response; no category was added or
re-labelled.

---

## 3. Provenance and — critically — what these timetables ARE and ARE NOT

- **Source:** `SRC_NPUBLIC_RESERVATION` — the official MSRTC online reservation portal
  (`npublic.msrtcors.com`), an MSRTC-operated system → `reliability_level =
  tier_1_official`. 4,315 services come from this source; 4 come from
  `SRC_SEED_REPAIRED`.
- **`observation_date`:** 2026-12-03 (4,315) / 2026-12-02 (4).
- **`schedule_type`:** `date_specific_observed` for all 4,319.
- **`verification_status`:** `official_observed` for all 4,319.

⚠️ **Honest labelling (per §7):** these are **date-specific observations** of services
that were bookable for travel date **2026-12-03**, accessed **2026-12-02**. They are
**not** established permanent daily schedules. The record `notes` field states this on
every row. A service observed for one date cannot be claimed to run daily, weekly or
seasonally without further evidence.

⚠️ **Operating days are unknown.** `operating_days` is `null` for all 4,319 services —
the source search did not return a day-of-week pattern. Per §7, operating days were
**not** inferred. Any prototype feature that shows "runs daily" would be unsupported by
this data and must instead show "observed for 2026-12-03".

⚠️ **`service_no` values are raw source strings** (e.g. `"M13311/1 });"`) preserved
verbatim, including source artefacts. They were not "cleaned", because the digits are
the only authentic service identifier the source provides.

---

## 4. The official timetable PDFs — retrieved but not machine-readable

The source registry holds 31 official division timetable PDFs
(`SRC_MSRTC_PDF_01..31`, `SRC_MSRTC_TIMETABLE_INDEX`). Sampled PDFs (Pune, Nagpur,
Chh. Sambhajinagar, Amravati, Nashik) yielded **0 text characters** via `pdftotext` —
they are **image scans requiring OCR**. They are therefore **retained as source
references but contributed no parsed timetable rows**. This is recorded as a coverage
limitation, not a failure to be hidden. No OCR was run in this phase (no new bulk
extraction was required for the prototype sample).

---

## 5. Prototype-priority services (Group A)

The brief (§7) prioritises services on routes that have (1) complete ordered stop
sequences, (2) usable coordinates, (3) geometry, (4) good source coverage.

| metric | value |
|---|---:|
| `complete_verified` routes | 552 |
| of those, with ≥2 geolocated stops (geographically eligible) | **450** |
| services operating on those 450 priority routes | **1,154** |
| distinct priority routes with services | 450 |

**Prototype-ready service sample = 1,154 services across 450 routes** (each with a
complete ordered stop sequence and ≥2 known stop locations). This is a genuine, sourced
sample and is sufficient to demonstrate the passenger journey-search concept:
origin → destination search, service listing, departure/arrival time and fare.

The remaining 3,165 services sit on routes that are complete at the sequence level but
have fewer than 2 geolocated stops — they remain valid **Group B** records (usable for
lists and relationships, not for map rendering).

---

## 6. Assessment & remaining work

**Strengths:** full referential integrity; 100 % coverage of the 552 complete routes;
a 1,154-service prototype sample on 450 map-able routes; honest per-row provenance.

**Limitations (documented, not hidden):**
- Single travel-date observation (2026-12-03) — not a recurring timetable.
- No operating-day / day-of-week pattern for any service.
- No intermediate timing (only endpoint departure/arrival times).
- 31 official PDF timetables are image scans and contributed 0 rows without OCR.
- Service numbers are raw source strings.

No service record was invented, edited or deleted in this phase.
