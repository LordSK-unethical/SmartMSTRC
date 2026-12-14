# Smart MSRTC — Backend

Backend API for **Smart MSRTC**, the Maharashtra State Road Transport
Corporation (MSRTC) transport information system.

**Stage 1 (backend foundation)** provides configuration, logging, standard
responses, error handling, request logging, CORS, API versioning and
health/monitoring endpoints.

**Stage 2 (core API development)** adds the first business APIs — routes,
stops/locations, journey search and observed services/fares.

**Stage 3 (supporting APIs)** adds the administrative/geographic APIs (districts,
depots and divisions) and an authentication + authorization foundation (JWT
access tokens, Argon2id password hashing, role-based access and protected
administration endpoints).

> **The business APIs are served from an in-process mock provider** while
> the PostgreSQL integration (owned by a separate workstream) is developed.
> Data returned by these endpoints is **mock data** and must not be treated as
> verified real MSRTC information. Every response reports its origin in
> `meta.data_source` (`"mock"` today).

> **Authentication is a development foundation, not production-ready.** Users
> live in an in-process mock provider and are **not persisted**; see
> [Stage 3 — authentication, roles and administration](#stage-3--authentication-roles-and-administration)
> for the exact limitations.

---

## Technology stack

| Component | Technology |
|---|---|
| Language | Python 3.11+ (verified on 3.14) |
| API framework | FastAPI |
| ASGI server | Uvicorn |
| Validation / settings | Pydantic v2, pydantic-settings |
| Testing | pytest, FastAPI TestClient |
| Lint / format | Ruff |
| Type checking | mypy |

---

## Project structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                     # create_app() factory + app entry point
│   ├── core/
│   │   ├── config.py               # centralized settings (pydantic-settings)
│   │   ├── logging.py              # logging setup + request-id aware loggers
│   │   ├── exceptions.py           # application exception hierarchy
│   │   └── security.py             # redaction + Argon2id hashing + JWT helpers
│   ├── api/
│   │   ├── deps.py                 # dependency wiring (provider -> service, auth)
│   │   ├── router.py               # aggregates versioned routers
│   │   └── v1/
│   │       ├── router.py           # /api/v1 router
│   │       └── endpoints/          # health, routes, stops, search, services,
│   │                               #   fares, districts, depots, divisions,
│   │                               #   auth, admin
│   ├── domain/
│   │   └── models.py               # immutable domain records + status vocabularies
│   ├── interfaces/                 # provider contracts (ABCs)
│   ├── providers/
│   │   └── mock/                   # in-memory mock dataset + providers + users
│   ├── schemas/                    # Pydantic request/response schemas
│   ├── services/                   # business logic
│   └── middleware/
│       ├── request_logging.py      # request id + access logging
│       └── error_handling.py       # global exception handlers
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_health.py
│   ├── test_api_errors.py
│   ├── test_configuration.py
│   ├── test_middleware.py
│   ├── test_routes.py              # Phase 4
│   ├── test_stops.py               # Phase 5
│   ├── test_search.py              # Phase 6
│   ├── test_services.py            # Phase 7
│   ├── test_fares.py               # Phase 7
│   ├── test_districts.py           # Phase 8
│   ├── test_depots.py              # Phase 8
│   ├── test_divisions.py           # Phase 8
│   ├── test_security.py            # Phase 9 (security primitives)
│   ├── test_auth.py                # Phase 9 (authentication endpoints)
│   └── test_admin.py               # Phase 9 (administration endpoints)
├── .env.example
├── .gitignore
├── pyproject.toml
└── README.md
```

### Architecture

Every business endpoint follows the same layered flow so the storage backend can
be replaced without touching the API or service contracts:

```
API endpoint  ->  Service layer  ->  Provider interface  ->  Mock provider
                                                          (later: PostgreSQL provider)
```

Endpoints only validate input, call a service and return a response envelope.
Business logic lives in `app/services/`, and storage is abstracted behind the
`app/interfaces/` provider contracts. The mock providers live in
`app/providers/mock/` and are bound in `app/api/deps.py`; tests (and the future
database provider) can replace them through `app.dependency_overrides`.

---

## Setup

All commands below are run from the `backend/` directory.

### 1. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

> If `python3 -m venv` fails with *"ensurepip is not available"* (some Debian /
> Ubuntu images ship Python without `ensurepip`), create the environment without
> pip and bootstrap it with the system pip:
>
> ```bash
> python3 -m venv --without-pip .venv
> python3 -m pip --python .venv/bin/python install --upgrade pip
> source .venv/bin/activate
> ```

### 2. Install dependencies

```bash
pip install -e ".[dev]"
```

### 3. Configure the environment (optional)

```bash
cp .env.example .env
```

The application runs with sensible defaults even if `.env` is missing.
**Never commit the real `.env` file.**

---

## Running the server

```bash
uvicorn app.main:app --reload
```

The application is importable as `app.main:app`.

Once started:

| URL | Purpose |
|---|---|
| `http://127.0.0.1:8000/` | Project identity |
| `http://127.0.0.1:8000/docs` | Swagger UI |
| `http://127.0.0.1:8000/redoc` | ReDoc |
| `http://127.0.0.1:8000/openapi.json` | OpenAPI schema |

---

## API endpoints

### Stage 1 — infrastructure

| Method | Path | Description |
|---|---|---|
| GET | `/` | Project identity |
| GET | `/api/v1/health` | General application health |
| GET | `/api/v1/health/live` | Liveness probe (does not touch the database) |
| GET | `/api/v1/health/ready` | Readiness probe (reports database as not configured) |

### Stage 2 — core business APIs

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/routes` | List routes (search + filters + pagination) |
| GET | `/api/v1/routes/{route_id}` | Route detail with provenance |
| GET | `/api/v1/routes/{route_id}/stops` | Ordered stop sequence (repeats preserved) |
| GET | `/api/v1/routes/{route_id}/geometry` | Derived geometry with explicit provenance |
| GET | `/api/v1/routes/{route_id}/services` | Observed (date-specific) services for a route |
| GET | `/api/v1/stops` | List stops (search + filters + pagination) |
| GET | `/api/v1/stops/search?q=` | Case-insensitive partial stop search |
| GET | `/api/v1/stops/{stop_id}` | Stop detail with coordinate provenance |
| GET | `/api/v1/search?from=&to=` | Journey search (source must precede destination) |
| GET | `/api/v1/services/{service_id}` | Observed service detail |
| GET | `/api/v1/fares` | List observed fares (route/origin/destination/date filters) |
| GET | `/api/v1/fares/{fare_id}` | Observed fare detail |

### Stage 3 — Phase 8: districts, depots and divisions

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/districts` | List districts (search by name/id + pagination) |
| GET | `/api/v1/districts/{district_id}` | District detail with provenance |
| GET | `/api/v1/districts/{district_id}/routes` | Routes associated with a district |
| GET | `/api/v1/districts/{district_id}/depots` | Depots associated with a district (only where the source supports it) |
| GET | `/api/v1/depots` | List depots (search + division/district/verification filters) |
| GET | `/api/v1/depots/{depot_id}` | Depot detail with coordinate status + provenance |
| GET | `/api/v1/depots/{depot_id}/routes` | Depot routes (only where a valid depot–route link exists) |
| GET | `/api/v1/divisions` | List divisions |
| GET | `/api/v1/divisions/{division_id}` | Division detail |
| GET | `/api/v1/divisions/{division_id}/depots` | Depots belonging to a division |

### Stage 3 — Phase 9: authentication

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/v1/auth/register` | — | Register a **passenger** account (201). No role may be supplied. |
| POST | `/api/v1/auth/login` | — | Exchange credentials for a JWT access token |
| GET | `/api/v1/auth/me` | Bearer | Current user's safe profile |
| PATCH | `/api/v1/auth/me` | Bearer | Update permitted profile fields (never role/status) |
| POST | `/api/v1/auth/change-password` | Bearer | Verify current password and set a new one |
| POST | `/api/v1/auth/logout` | Bearer | Client-side logout (see the honest note in the response) |

### Stage 3 — Phase 9: administration (administrator only)

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/admin/users` | List users (search + role/status filters + pagination) |
| GET | `/api/v1/admin/users/{user_id}` | User detail |
| PATCH | `/api/v1/admin/users/{user_id}` | Update permitted profile fields |
| PATCH | `/api/v1/admin/users/{user_id}/status` | Change account status (`active`/`suspended`/`disabled`) |
| PATCH | `/api/v1/admin/users/{user_id}/role` | Assign a role |
| GET | `/api/v1/admin/dashboard` | Mock-provider account statistics |

Every response uses a standard envelope.

Success:

```json
{
  "success": true,
  "message": "Request completed successfully",
  "data": {},
  "meta": null
}
```

Collection endpoints add pagination metadata and identify the data source:

```json
{
  "success": true,
  "message": "Routes retrieved successfully",
  "data": [],
  "meta": {
    "request_id": "...",
    "pagination": { "page": 1, "page_size": 20, "total": 10, "total_pages": 1 },
    "data_source": "mock"
  }
}
```

Error (HTTP status codes are preserved, e.g. 400, 404 or 422):

```json
{
  "success": false,
  "message": "Resource not found",
  "error": { "code": "RESOURCE_NOT_FOUND", "details": null }
}
```

### Data-integrity guarantees

The Stage 2 endpoints are deliberately conservative about the prototype dataset:

- **Ordered stop sequences** keep their original sequence numbers; repeated stops
  are preserved and the sequence is never re-sorted.
- **Coordinates** are never invented. Each stop/route-stop reports a
  `coordinate_status` of `verified`, `provisional`, `quarantined` or
  `unavailable`; a **quarantined** coordinate is never returned as a location.
- **Geometry** is always labelled as derived or unavailable
  (`official_geometry` is always `false`); geometry is never fabricated.
- **Services and fares** are single-date observations. Operating days are
  reported as `null` when unknown and are never assumed to be "daily"; fares are
  never extrapolated or converted.
- **Journey search** requires the boarding stop to appear *before* the
  destination stop; reverse journeys are only returned when the dataset contains
  the explicit reverse route.

### Administrative and geographic integrity (Phase 8)

The Phase 8 endpoints follow the same conservative rules as Stage 2:

- **District–route** associations are read from the dataset; a route is never
  assumed to belong to only one district.
- **District–depot** and **division–depot** links are only reported when the
  source records them. Where the relationship is unavailable, the endpoint
  returns an honest empty/unavailable result rather than guessing from names.
- **Division and district are distinct** concepts and are never interchanged.
- **Coordinates** keep the `verified` / `provisional` / `quarantined` /
  `unavailable` distinction. Quarantined coordinates are never returned as
  valid locations; missing coordinates stay `null`; verification status is never
  upgraded.

---

## Stage 3 — authentication, roles and administration

### Layered architecture

```
API endpoint  ->  AuthService / UserService / AdminService
              ->  UserProvider interface  ->  Mock user provider
                                              (later: PostgreSQL provider)
```

Token validation and role checks are centralized in `app/api/deps.py`, so
endpoints never repeat security logic.

### Roles and permissions

| Capability | Passenger | Conductor | Administrator |
|---|:--:|:--:|:--:|
| Register / log in | ✅ | ✅ (login only) | ✅ (login only) |
| Read / update own profile | ✅ | ✅ | ✅ |
| Change own password | ✅ | ✅ | ✅ |
| Access `/api/v1/admin/*` | ❌ | ❌ | ✅ |
| Manage users, roles, status | ❌ | ❌ | ✅ |

- Roles are an extensible enum (`passenger`, `conductor`, `administrator`).
- **Public registration creates passengers only.** The registration schema has
  no role field and rejects any extra field, so no public path can grant a
  conductor or administrator role.
- **Conductor and administrator accounts are provisioned by an administrator**
  (via `PATCH /api/v1/admin/users/{user_id}/role`) or a trusted seed process.

### Password policy

- Passwords are hashed with **Argon2id** (via `argon2-cffi`); the plaintext is
  never stored, logged or returned.
- Policy: non-empty, not whitespace-only, at least `PASSWORD_MIN_LENGTH` (8)
  and at most `PASSWORD_MAX_LENGTH` (128) characters. Passwords are **never
  silently truncated**.
- The policy is validated *before* hashing, and the limits are configurable.

### JWT access tokens

- Signed with an HMAC secret from configuration (`JWT_SECRET_KEY`); the
  algorithm is fixed by `JWT_ALGORITHM` (allow-list: `HS256`/`HS384`/`HS512`).
  An algorithm claimed by an untrusted token (including `alg: none`) is never
  trusted.
- Claims are minimal: `sub`, `role`, `type`, `iat`, `exp`, `iss`, `jti`. No
  password, hash or personal data is ever placed in a token.
- Verification checks the signature, expiration and issuer, and that the token
  `type` is `access` and the subject is present.
- **Failed logins are generic** (the same message for an unknown account and a
  wrong password) so accounts cannot be enumerated. A correct password on a
  suspended/disabled account returns **403** (authenticated, not permitted).
- **Failed logins are timing-equalised.** When no account matches the supplied
  email the service still performs one Argon2id verification against a fixed
  dummy hash, so an unknown account takes about as long as a known account with a
  wrong password and cannot be distinguished by response time. The dummy hash is
  never stored on a real user and never authenticates anyone; a valid account
  performs exactly one verification (its own hash) and no extra work is added.
- **Bearer challenges.** Endpoints that require a bearer token answer **401**
  with an RFC 6750 `WWW-Authenticate: Bearer` header. The challenge is only
  attached to authentication failures — never to 403 (insufficient role)
  responses, login failures or request-validation errors.
- **The default secret is a development-only placeholder.** With
  `ENVIRONMENT=staging` **or** `ENVIRONMENT=production` the application refuses
  to start unless a unique secret of at least 32 characters is supplied and no
  seed accounts are set. It is accepted only for local development
  (`local`/`development`).

### Mock user provider and development seed accounts

- Users are held by `MockUserProvider` in **process memory only**:
  registrations and password changes do **not** survive a restart, and nothing
  is written to disk.
- **The in-memory user provider must not be used as persistent, multi-worker
  account storage.** Because state lives in one process's memory:
  - the store is **per-process** — a registration handled by one worker is not
    visible to another worker;
  - running more than one worker (e.g. `uvicorn --workers N` or multiple
    containers) gives each worker its **own** independent copy of the accounts;
  - it is intended only for local development and the automated tests.
  A database-backed provider (with a shared token/session store) is required
  before any multi-worker or persistent deployment, and is a PostgreSQL-phase
  item.
- Every record is labelled `source="mock_provider"` so it can never be mistaken
  for a real MSRTC credential.
- To exercise the admin endpoints locally, set **both** `SEED_ADMIN_EMAIL` and
  `SEED_ADMIN_PASSWORD` (see `.env.example`). One administrator is then created
  on startup. These are **development-only**; the app refuses to start if they
  are set in staging or production. The automated tests use their own isolated
  provider and clearly-labelled non-production credentials.

### Security limitations (honest disclosure)

- **Logout does not revoke the token.** Access tokens are stateless and not
  stored server-side, so `POST /api/v1/auth/logout` cannot invalidate an
  already-issued token; it tells the client to discard it. Server-side
  revocation / refresh tokens require a token store, which arrives with the
  PostgreSQL integration.
- **No refresh tokens yet** for the same reason (no safe persistence).
- **No login rate limiting yet.** This hardening patch intentionally excludes
  it; a deliberate design covering proxy/client identity (trusted
  `X-Forwarded-For` handling) and shared storage (so limits hold across workers)
  is required before it can be added safely.
- **Login timing equalisation is best-effort.** It removes the *large* Argon2
  timing difference between "no such account" and "wrong password"; it does not
  aim to defeat every possible micro-timing or network-level side channel, and it
  is not a substitute for rate limiting.
- **Audit records are not durable.** Administrative actions are written to the
  `app.audit` logger (acting admin, target user, action, outcome, timestamp) and
  never include passwords, hashes, tokens or secrets. A durable audit store is a
  PostgreSQL-phase item.
- **Not production-ready.** This is a development foundation; do not treat the
  authentication subsystem as production-grade.

---

## Configuration

Configuration is read from environment variables (case-insensitive) and an
optional `.env` file. See [.env.example](.env.example) for the full list.

| Variable | Default | Notes |
|---|---|---|
| `APP_NAME` | `Smart MSRTC` | Application name |
| `APP_VERSION` | `1.0.0` | Reported API version |
| `ENVIRONMENT` | `local` | `local` / `development` / `staging` / `production` |
| `DEBUG` | `false` | Debug flag |
| `API_V1_PREFIX` | `/api/v1` | Must start with `/` |
| `CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Comma separated |
| `LOG_LEVEL` | `INFO` | `DEBUG` / `INFO` / `WARNING` / `ERROR` / `CRITICAL` |
| `REQUEST_ID_HEADER` | `X-Request-ID` | Response header for correlation |
| `DOCS_ENABLED` | env-dependent | Defaults to `true` for `local`/`development`, `false` for `staging`/`production`; set explicitly to override |
| `DEFAULT_PAGE_SIZE` | `20` | Default items per page for collections |
| `MAX_PAGE_SIZE` | `100` | Maximum accepted `limit` value |
| `SEARCH_MAX_RESULTS` | `50` | Upper bound on journey-search results |
| `DATA_SOURCE` | `mock` | Reported in `meta.data_source` |
| `JWT_SECRET_KEY` | dev placeholder | **Must be set outside local development** (staging/production): ≥ 32 chars, unique |
| `JWT_ALGORITHM` | `HS256` | `HS256` / `HS384` / `HS512` only |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access-token lifetime (minutes) |
| `JWT_ISSUER` | `smart-msrtc` | Issuer claim, validated on decode |
| `PASSWORD_MIN_LENGTH` | `8` | Minimum password length |
| `PASSWORD_MAX_LENGTH` | `128` | Maximum password length |
| `SEED_ADMIN_EMAIL` | _(unset)_ | Development-only seed administrator email (`local`/`development` only) |
| `SEED_ADMIN_PASSWORD` | _(unset)_ | Development-only seed administrator password (`local`/`development` only) |

Invalid values fail fast with a clear validation error and never echo the
offending value. This covers an unknown `LOG_LEVEL`, a non-allow-listed
`JWT_ALGORITHM`, the development secret or a short secret in **staging or
production**, and development seed credentials set outside `local`/`development`.

**Unknown settings are rejected.** An unrecognised key in `.env` (for example a
typo like `DOCS_ENABLEDD`) or an unexpected explicit setting keyword fails
validation rather than being silently ignored, so a mistyped setting name cannot
go unnoticed. Unrelated process environment variables (which are not settings)
remain tolerated.

**Local-only development secret.** The default `JWT_SECRET_KEY` is a
clearly-labelled placeholder accepted only for `local`/`development`. Every
non-local environment (`staging`, `production`) refuses to start with it, with a
secret shorter than 32 characters, or with development seed credentials set.

### Interactive API documentation

Interactive docs (`/docs`, `/redoc`, `/openapi.json`) are **enabled by default
for local development** and **disabled by default for staging and production**.
An explicit `DOCS_ENABLED` value always wins, so docs can still be enabled
deliberately (for example behind an internal network in staging) or disabled
locally.

---

## Testing

```bash
pytest
```

The suite runs entirely against the in-process mock providers — **no database
connection is attempted**.

### Local end-to-end smoke test

```bash
# Start the server with a development seed administrator.
SEED_ADMIN_EMAIL=dev.admin@example.com \
SEED_ADMIN_PASSWORD='Dev-Admin-Passw0rd!' \
  uvicorn app.main:app --port 8010

# In another shell:
BASE=http://127.0.0.1:8010/api/v1
curl -s "$BASE/health"
curl -s "$BASE/districts?limit=2"
curl -s -X POST "$BASE/auth/register" \
  -H 'Content-Type: application/json' \
  -d '{"email":"me@example.com","password":"Smoke-Passw0rd-1"}'
TOKEN=$(curl -s -X POST "$BASE/auth/login" -H 'Content-Type: application/json' \
  -d '{"email":"dev.admin@example.com","password":"Dev-Admin-Passw0rd!"}' \
  | python -c 'import sys,json;print(json.load(sys.stdin)["data"]["access_token"])')
curl -s "$BASE/admin/users" -H "Authorization: Bearer $TOKEN"
curl -s "$BASE/admin/dashboard" -H "Authorization: Bearer $TOKEN"
```

## Code quality

```bash
ruff check .
ruff format --check .
mypy app tests
```

---

## Design notes

- **Request IDs** — every request gets an `X-Request-ID` header. A safe incoming
  value is reused, otherwise a UUID is generated. The id is also attached to
  application log lines and echoed on error responses.
- **Sensitive data** — query parameters whose name looks sensitive (`token`,
  `password`, `secret`, ...) are redacted before being logged.
- **Errors** — application exceptions, HTTP errors, validation errors and
  unexpected failures all return the same envelope. Tracebacks are logged
  server-side only and never sent to clients.
- **CORS** — wildcard origins are never combined with credentials; if `*` is
  configured, credentials are automatically disabled.
- **Readiness** — the database is reported as `not_configured`. A missing
  database does **not** mark the server as not ready.
- **Mock data source** — business responses set `meta.data_source` so clients can
  tell the data came from the mock provider. A PostgreSQL provider will report
  its own value without any endpoint change.

## PostgreSQL integration (Phases 3–5, implemented)

Set `DATA_PROVIDER=postgres` and `DATABASE_URL` (see `../docs/DATABASE_SETUP.md`)
to serve the imported MSRTC dataset and persistent users from PostgreSQL
instead of the mock providers. Responses then report `meta.data_source =
"database"`. Setup: `alembic upgrade head`, then
`python -m app.providers.postgres.importer --database-url … --dataset-dir …`
(idempotent; 0 rejections on the canonical dataset), then run normally.
New endpoints: `GET /journeys` (direct + one-transfer plans),
`GET /services`, and PostgreSQL-backed `/trips`, `/tickets`, occupancy
(mock mode answers 503 for operations). Full contracts:
`../docs/PASSENGER_API_CONTRACT.md`; design: `../docs/DATABASE_DESIGN.md`.

## Out of scope

Refresh-token persistence, durable audit storage, deployment/cloud
infrastructure (AWS, EC2, Docker, Nginx), live GPS feeds and real payments
remain out of scope (see `../docs/REMAINING_LIMITATIONS.md`).

> **Mock authentication vs. production authentication.** With
> `DATA_PROVIDER=mock` (the default) authentication is served by the in-process
> mock user provider: users are non-persistent and tokens are stateless. With
> `DATA_PROVIDER=postgres` a database-backed `UserProvider` persists accounts
> in PostgreSQL. Tokens remain stateless in both modes (no server-side
> revocation store yet); endpoints, services and schemas are identical.

### Mock dataset

The Stage 2 business APIs are backed by a **small, hand-crafted mock dataset**
in [`app/providers/mock/dataset.py`](app/providers/mock/dataset.py) — **not** the
production dataset. It exists to exercise the API contract in tests and
deliberately includes awkward cases (repeated stops, missing/provisional/
quarantined coordinates, routes without geometry, date-specific
services/fares). Every mock record carries
`source_ids=("SRC_MOCK_DATASET",)`. Introducing the real PostgreSQL provider is
a matter of implementing the `app/interfaces/` contracts and rebinding them in
`app/api/deps.py`; the endpoints and services do not change.
