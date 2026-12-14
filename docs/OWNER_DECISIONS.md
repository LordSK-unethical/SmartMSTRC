# Owner Decisions Register

Category B = moderate architectural consequence, reversible: investigated,
least-risk option selected, documented here, proceeding. Category C items are
none so far; nothing destructive has been done or is planned without approval.

## D-01 — Recovery checkpoint via new git repo (Category B)
- Problem: no version control; uncommitted work unrecoverable.
- Selected: `git init` in `Smart MSRTC/` with root `.gitignore`; baseline
  commit `2cdd8e4` (659 files). Reversible (delete `.git/`). Owner notified via docs.

## D-02 — Recreate backend venv (Category B)
- Problem: shipped `.venv` hardcodes another machine's paths; nothing runs.
- Selected: preserve broken venv at `/tmp/opencode/backend-venv-broken-backup`,
  recreate from `pyproject.toml`. Generated artifact only; source untouched.

## D-03 — Sync SQLAlchemy 2.0 + Alembic + psycopg (Category B, reversible)
- Problem: provider interfaces are sync; async ORM would force rewriting every
  service/endpoint signature.
- Options: (a) async SQLAlchemy/asyncpg — invasive; (b) sync SQLAlchemy/psycopg with
  sync endpoints in FastAPI threadpool — additive.
- Selected: (b). One session per provider call via `sessionmaker` injected at
  construction; `pool_pre_ping`. Reversible before production data exists.

## D-04 — Provider selection by configuration (Category B)
- Selected: `DATA_PROVIDER=mock|postgres` (default `mock`, preserving all
  existing tests/clients) + `DATABASE_URL`. `data_source` meta label follows
  the selection (`mock` → `database`). Mock remains the test default.

## D-05 — Local PostgreSQL via `pgserver` pip package for dev/test (Category B)
- Problem: no sudo, no Docker, no system PostgreSQL on this machine.
- Selected: `pgserver` (dev-extra only) bundles real PostgreSQL binaries;
  app/tests connect through the same `DATABASE_URL`/psycopg path as a real
  server. Production instructions use a real PostgreSQL (DATABASE_SETUP.md).
  Reversible: remove dev-extra; no app code depends on pgserver.

## D-06 — Dataset canonical source = `json/*.json` (Category B)
- Evidence: `prototype/manifest.json` declares it; exporter/validator read JSON;
  CSV verified cell-equivalent. Importer reads JSON, upserts by stable string ids.

## D-07 — District/division kept as verbatim text (Category B)
- Dataset district references are names (2003 nulls, interstate values outside
  the 36 roster). FK-ifying would orphan legitimate rows. DB stores text as-is;
  divisions remain a derived read model (distinct names from depots+districts),
  exactly as the mock builder derives them.

## D-08 — Trips/tickets/occupancy as PG-backed foundations only (Category B)
- Implemented with explicit state machine + honest labelling
  (`payment_status=not_integrated`, occupancy `observed|estimated`).
  No payment simulation, no fabricated availability. Mock mode returns 503
  for these endpoints (recorded in contract) rather than fake in-memory success.

## D-09 — Flutter: minimal maintained deps, no router/state framework excess (Category B)
- Selected: `http`, `provider`, `shared_preferences`, `flutter_secure_storage`;
  Navigator-based routing; Material 3 theme defined in code. Journey logic
  stays server-side (backend authoritative). Android build attempted with
  locally downloaded JDK/Android SDK in `/tmp/opencode` (no system changes).

## Pending owner approvals (Category C) — none required so far.
Real payment integration, production publication, destructive migrations, and
any deletion of dataset/backup material remain approval-gated.
