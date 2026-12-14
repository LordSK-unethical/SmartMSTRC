# Phase 1 — Project Audit

Date: 2026-12-15 (system date). Method: direct code inspection of every backend
module, independent dataset audit with executed Python checks, baseline test
execution. README claims were treated as unverified until grepped in code.

## Repository state found

- **Not a git repository** on arrival. Root of `Capstone Project/` contains two
  dataset ZIPs and `TRAE-linux-x64.deb` (416 MB IDE installer) — not source.
- Actual project: `Smart MSRTC/` with `backend/`, `client-testing/`,
  `Data Collection/`, `osm_work/`, `Idea.txt`.
- **Recovery checkpoint established (Phase 1.5):** `git init` inside
  `Smart MSRTC/`, root `.gitignore` (venvs, caches, `.env`, OSM `.pbf`, backup
  snapshot, ZIPs), baseline commit `2cdd8e4` — 659 tracked files. No existing
  work was modified by the checkpoint. The dataset backup directory
  (`Data Collection/msrtc-maharashtra-dataset-backup-20261202T102246Z/`) and all
  raw source material were left untouched.

## Environment found

| Tool | State |
|---|---|
| Python | 3.13.5 system; backend `.venv` was **broken** (copied from another machine; scripts hardcode `/run/media/lordsk/DriveX/...`, `python3.14` binary). Recreated with `python3 -m venv --without-pip` + get-pip bootstrap (no sudo available for `python3-venv`). Broken venv preserved at `/tmp/opencode/backend-venv-broken-backup`. |
| Flutter/Dart | Not installed. SDK tarball 3.24.5 (661 MB) downloaded to `/tmp/opencode` for Phase 6. |
| PostgreSQL | Not installed; no Docker; no sudo (`sudo -n` fails). Dev verification will use the `pgserver` pip package (bundled PG binaries); production path is a standard `DATABASE_URL` (see `DATABASE_SETUP.md`). |
| Java/Android SDK | Not installed. Required only for APK build in Phase 6. |
| Network | Available (PyPI, Google storage reachable). |
| Disk/RAM | 32 GB free, 13 GB RAM, 16 cores. |

## Verified baseline (before any repair)

- Backend tests: **277 passed** (`pytest`, 32 s, 1 Starlette deprecation warning).
- `ruff check .`: clean. `ruff format --check .`: 91 files formatted.
- `mypy app tests`: clean (90 source files).
- Dataset validation report (`validation/validation_report.json`): 0 errors,
  5 documented warnings (see `DATA_ASSESSMENT.md`).

## Top-level findings (detail in DEFECT_REGISTER.md)

Architecture is genuinely layered (endpoint → service → provider interface →
mock provider) and the interface/mock method signatures match exactly
(AST-verified, 30 abstract methods). The gaps are persistence and a handful of
integrity/robustness defects, not structural failure:

1. **No persistence at all** (Critical): mock providers hard-wired in
   `app/api/deps.py:55-61`, no `database_url` setting, no SQLAlchemy/psycopg.
2. **Quarantined-coordinate invariant enforced only in mock builders**
   (Critical): `Stop`/`Depot`/`RouteStop` domain records accept coordinates
   regardless of `coordinate_status`; schemas pass them through. A future DB
   row could leak a quarantined point as a valid location.
3. `create_app(settings)` partially ignored — endpoints/middleware call the
   cached `get_settings()` (High).
4. Async endpoints calling sync Argon2/SQL work on the event loop (High).
5. Journey search computes per-match service counts before slicing and the
   `limit` query param is uncapped despite `search_max_results` (High).
6. District/division linkage is free-text name matching (High, by existing
   design; dataset district references are text — see DATA_ASSESSMENT).
7. Token revocation absent; logout is client-side only; password change does
   not invalidate existing tokens (High, previously disclosed in backend README).
8. No rate limiting on auth endpoints (High, previously disclosed).
9. Smaller items: hard-coded readiness `not_configured`, hard-coded
   `data_source="mock_provider"` in admin dashboard, `assert` guards in
   `AdminService`, seed-admin password bypassing policy, `.env.example`
   setting `DOCS_ENABLED=true`, unused `GET /services` list path and
   `require_conductor` guard, HTTPException handler dropping `Allow` header.

## What already works (verified by tests)

All 37 v1 endpoints + root: health/liveness/readiness, routes (list/detail/
stops/geometry/services), stops (list/search/detail), journey search (direct,
order-respecting), services detail, fares, districts/depots/divisions,
auth register/login/me/change-password/logout, admin user management +
dashboard. Response envelope, request IDs, redacted logging, JWT issuer/
algorithm pinning, Argon2id, generic login errors with timing equalisation —
all present and test-covered.

## Phase 1 acceptance

Repository structure documented (this file + ARCHITECTURE_ASSESSMENT),
backend and dataset understood, baseline executed (277 passing), defects
classified (DEFECT_REGISTER), working features recorded (EXISTING_FEATURES),
recovery checkpoint committed. No safety/owner blocker for Phase 2.
