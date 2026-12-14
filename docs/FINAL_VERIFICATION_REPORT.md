# Final Verification Report — Phases 1–6

Date: 2026-12-15 (system date). All results below were executed in this
session; counts are from actual test output, not projections.

## A. Executive summary

Existed: layered FastAPI backend on in-memory mock data (277 tests green
after recreating a broken venv), curated MSRTC dataset (44k rows) not wired
to any serving code, HTML test clients, no mobile app, no database, not a
git repo. Now: audited + repaired backend, canonical dataset imported into
PostgreSQL (0 rejections, idempotent), SQLAlchemy+Alembic persistence with
persistent users, multi-leg journey planner, trips/tickets/occupancy
foundations, and a working Flutter passenger app (analyze clean, 8 tests
pass, debug APK built, launched + rendered in a real Chrome runtime;
Android emulator launch blocked by a stalled SDK image download — see §G).

## B. Phase completion

| Phase | State | Evidence |
|---|---|---|
| 1 Audit | VERIFIED | PROJECT_AUDIT, ARCHITECTURE_ASSESSMENT, DEFECT_REGISTER, DATA_ASSESSMENT, SECURITY_ASSESSMENT, TEST_BASELINE; git checkpoint `2cdd8e4` |
| 2 Repair | VERIFIED | Domain quarantine stripping, settings propagation, sync endpoints, search cap/count-after-slice, admin hardening, GET /services; 9 regression tests; commit `d981426` |
| 3 Dataset integration | VERIFIED | Importer (JSON canonical): 46/36/8,116/278/2,440/25,603/4,319/2,214 + 452 geometries, **0 rejected**, rerun identical; prototype split reproduced exactly (450/1,990) |
| 4 PostgreSQL | VERIFIED | SQLAlchemy models + Alembic `25560430cdec`; fresh-DB upgrade, `alembic check` clean, downgrade→upgrade clean; users persist across server restarts (login verified after restart); readiness pings PG |
| 5 Business logic | VERIFIED | Direct + one-transfer planner (real Baramati→Pune→Nashik plan; reverse rejected); trip state machine (invalid → 400); tickets priced only from observed fares (`payment_status=not_integrated`); occupancy observed/estimated labelling; PASSENGER_API_CONTRACT.md |
| 6 Flutter passenger app | IMPLEMENTED (runtime caveat §G) | `flutter analyze` clean; `flutter test` 8/8; `flutter build apk --debug` succeeded (89 MB); same Dart code launched in headless Chrome against the live API and rendered the home UI (screenshot inspected) |

## C/D. Architecture & backend

Layered endpoint→service→interface→provider preserved. `DATA_PROVIDER=mock|postgres`
switches providers in `deps.py`; PG providers are sync SQLAlchemy (one session
per call). 49 OpenAPI operations (incl. `/journeys`, `/services`, trips/
tickets/occupancy). Auth: Argon2id + allow-listed JWT, role guards; seed admin
env-gated (local only) with policy-validated password. Deferred hardening:
rate limiting, token revocation (documented).

## E. Dataset

Imported counts == source totals for all 8 entities; rejected = 0.
Coordinate derivation: verified 129 / provisional 10 / unavailable 7,977.
Geometry: OSRM-derived 7 + straight-line 445 (official: none).
Limitations unchanged and labelled (see DATA_QUALITY_POLICY).

## F. Database

14 tables (13 + alembic_version). Constraints verified live: PK/FK integrity
(0 orphans in source), UNIQUE(route_id, stop_sequence), case-insensitive
unique email (a literal-expression index bug was caught in smoke testing,
fixed, and is covered by registration tests), status check constraints.
Migrations apply/downgrade/upgrade cleanly on an empty database.

## G. Flutter

Screens: Home (planner + stop autocomplete + recents), Journey results
(direct/transfer cards), Routes browser, Route detail (stops/geometry/
services/fares + fare-based ticket issuance), Tickets, Live tracking
(honest unavailable), Occupancy lookup, Notifications (honest empty),
Auth (login/register), Profile (edit, change password, backend connection).
SDKs were provisioned locally in /tmp (Flutter 3.24.5, Temurin JDK 17,
Android SDK 34) — no system changes. **Emulator runtime: BLOCKED in this
environment** — the `system-images;android-34` download stalled (~19%,
0 bytes written after relocation off the small tmpfs) and was stopped; the
APK itself builds correctly and the identical Dart app was verified running
in Chrome against the live PostgreSQL-backed API. Re-running on an
emulator/device remains a one-command follow-up (`flutter run`).

## H. Tests (executed)

- Backend mock suite: **290 passed** (277 baseline + 13 new).
- Backend + PostgreSQL integration (env-gated): **296 passed** total
  (290 + 6 PG: import/idempotency, DB-backed routes, two-leg + reverse,
  persistence via independent engine, trip/ticket/occupancy workflow).
- Ruff: clean. Mypy: clean (114 files).
- Flutter: analyze clean; **8/8 tests passed**; debug APK built.
- Live API workflow (PostgreSQL mode): readiness ready/ready; routes total
  2,440 `data_source=database`; stop search; services (11 observed, operating
  days null); fares (₹590 Dadar East→Pune); journeys incl. two-leg plans;
  unknown place → structured 404; register 201 + login passenger.

## I. Remaining work

Live GPS, real payments, push notifications, confirmed seat availability,
conductor/admin Flutter apps, token revocation/refresh, rate limiting,
durable audit, iOS/web targets, emulator/device runtime pass — see
REMAINING_LIMITATIONS.md. None of these are claimed as done anywhere in
the app or docs; unavailable states are explicit in the UI.
