# Database Setup

Two supported modes. The app itself only needs `DATABASE_URL`; how PostgreSQL
is provided is your choice.

## Option A — system PostgreSQL (production-like, recommended)

```bash
# Debian/Ubuntu example (adjust to your distribution)
sudo apt install postgresql
sudo -u postgres psql -c "CREATE USER smartmsrtc WITH PASSWORD '…' ;"
sudo -u postgres createdb -O smartmsrtc smart_msrtc
```

## Option B — portable binaries in /tmp (used for this project's verification)

No sudo/docker was available on the dev machine, so the official Debian
PostgreSQL 17 packages were downloaded (`apt-get download postgresql-17
postgresql-client-17 libpq5`), extracted with `dpkg-deb -x` to
`/tmp/opencode/pg`, and run unprivileged:

```bash
export PGBIN=/tmp/opencode/pg/usr/lib/postgresql/17/bin
export LD_LIBRARY_PATH=/tmp/opencode/pg/usr/lib/x86_64-linux-gnu
$PGBIN/initdb -D /tmp/opencode/pgdata -A trust --locale=C.UTF-8
$PGBIN/pg_ctl -D /tmp/opencode/pgdata -l /tmp/opencode/pg.log \
  -o "-k /tmp/opencode/pgsock -p 5433 -h 127.0.0.1" start
$PGBIN/psql -h 127.0.0.1 -p 5433 -U "$USER" -d postgres \
  -c "CREATE USER smartmsrtc WITH PASSWORD 'devonly';"
$PGBIN/createdb -h 127.0.0.1 -p 5433 -U "$USER" -O smartmsrtc smart_msrtc
```

## Migrate + import + run

```bash
cd "Smart MSRTC/backend"
export DATABASE_URL="postgresql+psycopg://smartmsrtc:devonly@127.0.0.1:5433/smart_msrtc"
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m app.providers.postgres.importer \
  --database-url "$DATABASE_URL" \
  --dataset-dir "../Data Collection/msrtc-maharashtra-dataset"
DATA_PROVIDER=postgres DATABASE_URL="$DATABASE_URL" \
  .venv/bin/python -m uvicorn app.main:app --port 8000
# verify: GET /api/v1/health/ready → database check "ready"; /routes total 2440
```

## Tests

Mock suite (default): `pytest` — 290 tests, no database.
PostgreSQL integration: create a scratch DB and run

```bash
SMARTMSRTC_TEST_DATABASE_URL="postgresql+psycopg://smartmsrtc:devonly@127.0.0.1:5433/smart_msrtc_test" \
  .venv/bin/python -m pytest tests/test_postgres_integration.py
```

Without the env var the module is skipped. The dev database used for
verification was created via `create_all` then stamped to head
(`alembic stamp head`, schema identical — `alembic check` clean); fresh
databases must use `alembic upgrade head` (verified on an empty DB).

Never commit a real `.env` or credentials; `.env.example` shows placeholders.
