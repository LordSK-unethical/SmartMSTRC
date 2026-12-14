# Implementation Status

States: NOT_STARTED · INVESTIGATING · PLANNED · IMPLEMENTING · IMPLEMENTED ·
TESTING · VERIFIED · BLOCKED · DEFERRED. Evidence links test runs/docs.

| Phase | Item | State | Evidence / next action |
|---|---|---|---|
| 1 | Repo discovery + checkpoint | VERIFIED | git `2cdd8e4`; PROJECT_AUDIT.md |
| 1 | Backend audit | VERIFIED | ARCHITECTURE_ASSESSMENT, DEFECT_REGISTER |
| 1 | Dataset audit | VERIFIED | DATA_ASSESSMENT (executed counts) |
| 1 | Security audit | VERIFIED | SECURITY_ASSESSMENT |
| 1 | Test baseline | VERIFIED | TEST_BASELINE: 277 passed, ruff/mypy clean |
| 2 | Domain quarantine stripping (D-C2) | PLANNED | models `__post_init__` + tests |
| 2 | Settings propagation (D-H1) | PLANNED | deps/middleware read `app.state.settings` |
| 2 | Sync endpoints (D-H2) | PLANNED | `async def`→`def` in endpoints; tests |
| 2 | Search cap + count-after-slice (D-H5) | PLANNED | search_service/endpoint |
| 2 | Admin dense counts, assert removal, headers fwd, .env.example (D-M1/4/6,L2) | PLANNED | targeted fixes |
| 2 | `GET /services` list (D-L1) | PLANNED | timetable endpoint |
| 3 | Dataset importer (idempotent) | PLANNED | `app/providers/postgres/importer.py` + CLI |
| 4 | SQLAlchemy models + Alembic initial migration | PLANNED | `app/database/`, `migrations/` |
| 4 | PostgreSQL providers (all interfaces + users) | PLANNED | `app/providers/postgres/` |
| 4 | Provider selection + readiness ping | PLANNED | config/deps/health |
| 5 | Multi-leg journey planner | PLANNED | `GET /journeys` + service tests |
| 5 | Trips/tickets/occupancy foundations | PLANNED | PG tables + endpoints (mock mode: 503) |
| 5 | Passenger API contract doc | PLANNED | docs/PASSENGER_API_CONTRACT.md |
| 6 | Flutter passenger app | PLANNED | `passenger_app/`; SDK in /tmp/opencode |
| 6 | Android build/run verification | PLANNED | APK build if SDK install succeeds; emulator if available |
| — | Token revocation / rate limiting | DEFERRED | needs token-version + shared-counter design (DEFECT D-H3/D-H4) |
| — | Live GPS, payments, push | DEFERRED | external integrations; honest unavailable states in app |
