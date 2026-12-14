# Defect Register

Severity: C=Critical, H=High, M=Medium, L=Low. "Fix" = phase that repairs it.

| ID | Sev | Location | Defect | Impact | Fix |
|---|---|---|---|---|---|
| D-C1 | C | `api/deps.py:55-61`, `core/config.py`, `pyproject.toml` | No persistence; mock providers hard-wired, no `database_url`, no DB driver | Data/users vanish on restart; per-worker divergence | Phase 4: SQLAlchemy 2.0 sync + Alembic + psycopg; `DATA_PROVIDER` switch |
| D-C2 | C | `domain/models.py` Stop/Depot/RouteStop; `schemas/*` pass-through | Quarantined/unavailable coordinates not stripped outside mock builders | DB row could expose quarantined point as valid location | Phase 2: `__post_init__` stripping in domain records |
| D-H1 | H | `api/deps.py:63`, middleware, `health.py` | Endpoints/middleware use cached `get_settings()`; `create_app(settings)` mostly ignored; `_USER_PROVIDER` seeded once from first settings | Custom Settings silently diverge | Phase 2: SettingsDep reads `request.app.state.settings`; middleware/handlers capture factory settings |
| D-H2 | H | all endpoints `async def` + sync services | Argon2id hashing (64 MiB, t=3) blocks event loop; no threadpool use | Login/register serialise all concurrent requests | Phase 2: endpoints become sync `def` (threadpool) |
| D-H3 | H | `services/auth_service.py`, `user_service.py` | No token revocation; password change doesn't invalidate tokens | Compromised token valid until expiry (30 min) | Deferred PG-phase (documented): needs token-version store; logout semantics already disclosed client-side |
| D-H4 | H | auth endpoints | No rate limiting on login/register/change-password | Credential stuffing / CPU DoS on Argon2 | Deferred (documented): needs shared-store design across workers |
| D-H5 | H | `services/search_service.py:57-75`, `endpoints/search.py` | Per-match service count before sort/slice; `limit` uncapped | At 2,440 routes: full-scan cost, `?limit=1000000` DoS surface | Phase 2: cap at `search_max_results`; count only returned matches |
| D-H6 | H | domain/services | District/division linkage by free-text name | Renames/spelling variants return empty results | Accepted design (dataset refs are text); DB preserves text verbatim; documented in DATA_MAPPING |
| D-M1 | M | `endpoints/admin.py:197-204` | Direct dict indexing of role/status counts | 500 if provider returns sparse dict | Phase 2: `.get(enum, 0)` |
| D-M2 | M | `endpoints/health.py:83-94` | Readiness hard-codes database `not_configured` | Lies forever after PG lands | Phase 4: real `SELECT 1` ping when postgres provider selected |
| D-M3 | M | `endpoints/admin.py` data_source, `User.source` default | `mock_provider` hard-coded in shared code | PG responses mislabelled | Phase 2/4: derive from settings/provider |
| D-M4 | M | `services/admin_service.py:103,132` | `assert` guards provider returns | 500 instead of 404 on race; stripped under `python -O` | Phase 2: explicit NotFoundError |
| D-M5 | M | `providers/mock/user_provider.py` seed path | Seed admin password bypasses password policy | 1-char local seed password works (local only) | Phase 2: validate seed password before hashing (local dev only) |
| D-M6 | M | `.env.example:37` | `DOCS_ENABLED=true` defeats safe default | Docs exposed in staging if copied verbatim | Phase 2: comment it out |
| D-L1 | L | various | Dead surface: `StopProvider.get_stops` unused, no `GET /services` list, `require_conductor` unused, `Settings.debug` unread, `GeoPoint` unused | Confusion only | Phase 2: add `GET /api/v1/services` list (uses existing `TimetableService.list_services`); leave guards (documented) |
| D-L2 | L | `middleware/error_handling.py:121` | HTTPException handler drops `exc.headers` (e.g. `Allow` on 405) | Minor HTTP correctness | Phase 2: forward headers |
| D-E1 | — | `backend/.venv` (environment) | Venv copied from another machine; hardcodes `/run/media/lordsk/DriveX/...`; CPython 3.14 binaries | Nothing runs on this machine (`No module named pytest`) | Phase 1: recreated venv (documented in PROJECT_AUDIT); reproducible setup in DATABASE_SETUP/README |

Verification for each fix: existing 277 tests stay green + new targeted tests
(Phase 2 regression tests; Phase 4/5 integration tests against real PostgreSQL).
