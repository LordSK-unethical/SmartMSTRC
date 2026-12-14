# Testing Strategy

| Layer | Suite | How to run | Coverage |
|---|---|---|---|
| Backend unit/API (mock) | `backend/tests/` (default) | `.venv/bin/python -m pytest` | 290 tests: every endpoint, auth/admin, envelope/errors, middleware, quarantine invariant, settings propagation, search cap, journeys (direct/empty), mock-mode 503 for operations |
| Backend PostgreSQL integration | `tests/test_postgres_integration.py` | `SMARTMSRTC_TEST_DATABASE_URL=… pytest tests/test_postgres_integration.py` | Real PG: importer (synthetic dataset) + idempotent re-import, provider parity (`data_source=database`), two-leg planning + reverse rejection, user persistence (independent engine check), trip/ticket/occupancy workflow incl. invalid transition + ownership |
| Static | ruff + mypy | `ruff check .`, `ruff format --check .`, `mypy app tests` | Clean at every phase gate |
| Dataset | importer report + validation | importer CLI output | 0 rejected on canonical dataset; counts == source totals |
| Migrations | Alembic | fresh DB upgrade / check / downgrade→upgrade | Verified on empty PostgreSQL DB |
| Flutter | `passenger_app/test/` | `flutter analyze`, `flutter test` | 8 tests: ApiClient success/error envelope mapping + auth header path, model parsing (nullable honesty), widget states + JourneyPlanCard rendering |
| Flutter build | APK | `flutter build apk --debug` | Debug APK built (89 MB) with locally provisioned JDK17/Android SDK 34 |
| Browser clients | Playwright harness | `client-testing/tests/browser_test.py` | Pre-existing; not re-run this engagement (clients unchanged, API additive-only) |

Gates: mock suite must stay green after every phase; PostgreSQL suite green
whenever PG code changes; Flutter analyze+tests green before APK/runtime claims.
Runtime-on-emulator evidence is recorded in IMPLEMENTATION_STATUS.md
(built APK ≠ launched claim).
