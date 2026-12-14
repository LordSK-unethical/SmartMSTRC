# Smart MSRTC — Stage 4 test clients

Temporary browser clients used to exercise and validate the existing FastAPI
backend through **real HTTP requests**. They are plain HTML + CSS + vanilla
JavaScript with no build step, no framework, and no backend changes.

> These are **API-validation clients**, not the final product UI. Every value shown
> comes from a live backend response; nothing is hardcoded and no failed request is
> silently replaced with dummy data. Values the backend does not supply are shown as
> an explicit *Unknown / not recorded* marker rather than guessed.
>
> The backend currently serves **mock** data (`data_source: "mock"`). It is not
> verified real MSRTC information.

---

## 1. What the two interfaces do

### Passenger client (`passenger/index.html`)
* **Search** — from/to route search with loading, empty and error states.
* **Browse routes** — paginated route list with search + district filters.
* **Route details** — ordered stops (with coordinate status), derived route
  geometry (clearly marked approximate), observed services and observed fares.
* **Account** — passenger registration, login, profile view/update, password
  change and logout.
* **Backend connection** — configurable base URL + a connection test.

### Conductor client (`conductor/index.html`)
* **Role-gated sign-in** — only an account whose backend role is `conductor`
  reaches the dashboard; other roles are rejected and the local session is cleared.
* **Dashboard** — account details, authentication status, and available-data counts.
  The **Assignments** panel is explicitly labelled *not implemented by the backend*.
* **Routes** — browse, filter and inspect routes, ordered stops, services and fares.
* **Authorization** — runs five real probes and reports the backend's actual status
  codes (see §8).

The two clients are independent but share the scripts in `shared/`.

---

## 2. Directory structure

```
client-testing/
├── README.md
├── shared/
│   ├── css/common.css          # shared design tokens + components
│   └── js/
│       ├── config.js           # configurable API base URL
│       ├── helpers.js          # DOM/format helpers (incl. "Unknown" markers)
│       ├── api.js              # fetch() wrapper: JSON, Bearer, error envelopes
│       └── auth.js             # session (sessionStorage) + auth calls
├── passenger/
│   ├── index.html
│   ├── css/passenger.css
│   └── js/passenger.js
├── conductor/
│   ├── index.html
│   ├── css/conductor.css
│   └── js/conductor.js
└── tests/
    ├── browser_test.py         # Playwright integration harness (dev-only)
    └── screenshots/            # generated test screenshots
```

---

## 3. Running the backend (Ubuntu, current dev environment)

The repository venv contains Python 3.14 and all runtime dependencies. There is no
`python` on `PATH`; always use the venv interpreter.

```bash
cd "/run/media/lordsk/DriveX/Smart MSRTC/backend"

# An administrator is only seeded when BOTH variables are set.
# NOTE: use a real TLD — email-validator rejects reserved TLDs such as .test/.local.
SEED_ADMIN_EMAIL=dev.admin@example.com \
SEED_ADMIN_PASSWORD='AdminLocal!2345' \
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

* API root: `http://127.0.0.1:8000/api/v1`
* OpenAPI spec: `http://127.0.0.1:8000/openapi.json` (docs UI at `/docs` when
  `docs_enabled` is true — it is disabled by default in local settings).

---

## 4. Opening the HTML clients

Serve the `client-testing` directory over HTTP **from a CORS-allowed origin**. The
backend's default `CORS_ORIGINS` is `http://localhost:3000,http://127.0.0.1:3000`,
so serve on port 3000:

```bash
cd "/run/media/lordsk/DriveX/Smart MSRTC/client-testing"
python3 -m http.server 3000 --bind 127.0.0.1
```

Then open:

* Passenger — <http://127.0.0.1:3000/passenger/index.html>
* Conductor — <http://127.0.0.1:3000/conductor/index.html>

**Do not open the files with `file://`.** A `file://` page sends `Origin: null`,
which the backend CORS policy does not allow, so every API call is blocked by the
browser. Serve over HTTP instead. (No backend security was weakened to make this
work; the origin used is already in the default allow-list.)

---

## 5. API base URL configuration

Default: `http://127.0.0.1:8000/api/v1`. Change it without editing files:

1. Query string: `.../passenger/index.html?api=http://127.0.0.1:8000/api/v1`
2. The **Backend connection** panel in either client (persisted in `localStorage`
   under `msrtc.apiBase`).

"Test connection" calls `GET /health` and shows the backend's own status/environment.

---

## 6. Authentication workflow

* Tokens come from `POST /auth/login` (`data.access_token`, type `Bearer`).
* The token and the safe user profile (`data.user`) are stored in **sessionStorage**
  (`msrtc.token`, `msrtc.user`). They are cleared when the tab closes.
* **Passwords are never stored, logged or persisted.**
* Authenticated requests send `Authorization: Bearer <token>` via the shared client.
* `POST /auth/logout` is called on logout, but the backend documents that stateless
  tokens are **not** server-revoked — the client therefore always clears its local
  session. On load, a stored token is re-validated with `GET /auth/me`; an expired or
  invalid token is discarded and the user is told to sign in again.
* `GET /admin/*` requires an administrator token; a non-admin token receives `403`.

---

## 7. Provisioning a conductor test account

The mock user provider seeds **no conductor**. Provision one through the backend's
own supported mechanism (no bypass, no security change):

1. Register a passenger (e.g. in the passenger client's **Account** tab, or via
   `POST /api/v1/auth/register`). Note the returned `user_id`.
2. As an administrator, promote it:

   ```bash
   TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/v1/auth/login \
     -H 'Content-Type: application/json' \
     -d '{"email":"dev.admin@example.com","password":"AdminLocal!2345"}' \
     | python3 -c "import sys,json;print(json.load(sys.stdin)['data']['access_token'])")

   curl -s -X PATCH "http://127.0.0.1:8000/api/v1/admin/users/<USER_ID>/role" \
     -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
     -d '{"role":"conductor"}'
   ```

3. Sign in to the conductor client with that account.

Mock accounts live only in the running server's memory and are lost on restart.
The automated harness in `tests/` performs steps 1–2 for you.

---

## 8. Authorization probes (conductor client)

The conductor client's **Authorization** tab issues five real requests and reports
the exact status returned:

| Probe | Endpoint | Expected |
|---|---|---|
| Unauthenticated | `GET /auth/me` | `401` |
| Conductor token | `GET /auth/me` | `200` |
| Conductor token | `GET /admin/users` | `403` |
| Invalid token | `GET /auth/me` | `401` |
| Unauthenticated | `GET /routes` | `200` (public data) |

**Finding:** the backend declares a `require_conductor` guard in `app/api/deps.py`,
but **no route uses it**. Every read endpoint except `/auth/*` and `/admin/*` is
public, so there is currently **no conductor-only endpoint** to test against. The
client reports this rather than fabricating a restricted endpoint.

---

## 9. Endpoint inventory (discovered from the live `/openapi.json`)

| Feature | Endpoint | Authentication | Required role |
|---|---|---|---|
| Health | `GET /health`, `/health/live`, `/health/ready` | Public | None |
| Route search | `GET /routes` (`page`,`limit`,`search`,`district`) | Public | None |
| Route details | `GET /routes/{route_id}` | Public | None |
| Ordered stops | `GET /routes/{route_id}/stops` | Public | None |
| Route geometry | `GET /routes/{route_id}/geometry` | Public | None |
| Route services | `GET /routes/{route_id}/services` | Public | None |
| Journey search | `GET /search?from&to&limit` | Public | None |
| Stop search | `GET /stops`, `GET /stops/search`, `GET /stops/{stop_id}` | Public | None |
| Service detail | `GET /services/{service_id}` | Public | None |
| Fares | `GET /fares`, `GET /fares/{fare_id}` | Public | None |
| Districts | `GET /districts`, `/districts/{id}`, `/{id}/routes`, `/{id}/depots` | Public | None |
| Depots | `GET /depots`, `/depots/{id}`, `/{id}/routes` | Public | None |
| Divisions | `GET /divisions`, `/divisions/{id}`, `/{id}/depots` | Public | None |
| Register | `POST /auth/register` | Public (passenger only) | None |
| Login | `POST /auth/login` | Public | None |
| Current profile | `GET /auth/me` | Bearer | Any authenticated |
| Update profile | `PATCH /auth/me` | Bearer | Any authenticated |
| Change password | `POST /auth/change-password` | Bearer | Any authenticated |
| Logout | `POST /auth/logout` | Bearer | Any authenticated |
| Admin: list/get user | `GET /admin/users`, `GET /admin/users/{id}` | Bearer | Administrator |
| Admin: update user | `PATCH /admin/users/{id}`, `/{id}/status`, `/{id}/role` | Bearer | Administrator |
| Admin: dashboard | `GET /admin/dashboard` | Bearer | Administrator |

---

## 10. Known mock-provider / backend limitations

* All data is in-memory and resets on restart; `data_source` is always `mock`.
* No conductor account is seeded; no **conductor assignment** data or endpoint exists.
* There is **no global service-list endpoint** — services are only reachable per route.
* `GET /search` returns **404** (`RESOURCE_NOT_FOUND`) when a location cannot be
  resolved; it returns **200 with `result_count: 0`** only when both stops resolve but
  no route connects them in that direction (reverse journeys are not inferred).
* Route geometry is a **straight-line approximation**: `official_geometry` is `false`
  and `geometry_class` is `route_geometry_straight_line_approximation` (or
  `unavailable`). It is never presented as official MSRTC geometry.
* `operating_days` is `null` with `operating_days_known: false`; the UI shows
  *Unknown / not recorded* instead of inventing days or timings.
* Mock data sets vary per route: some routes have services/fares/geometry, others do not.

---

## 11. Endpoints successfully tested against the live backend

`GET /health`, `GET /routes`, `GET /routes/{id}`, `GET /routes/{id}/stops`,
`GET /routes/{id}/geometry`, `GET /routes/{id}/services`, `GET /stops`, `GET /search`,
`GET /fares`, `GET /districts`, `POST /auth/register`, `POST /auth/login`,
`GET /auth/me`, `PATCH /auth/me`, `POST /auth/change-password`, `POST /auth/logout`,
`GET /admin/users` (403 probe), `PATCH /admin/users/{id}/role`.

---

## 12. Features not implemented (backend does not support them)

* Conductor route/service **assignments** — no endpoint or data.
* Conductor-only authorisation checks — the `require_conductor` guard is unused.
* Recurring timetables / known operating days.
* Official (non-approximate) route geometry.
* Global service search; fare search beyond `route_id`/`fare_id`.

---

## 13. Running the automated browser tests

A Playwright harness drives the running backend + served clients with the system
Google Chrome. Playwright is a **development-only** dependency installed outside the
backend env; nothing in the backend is modified.

```bash
# 1. Backend running (see §3) and clients served on :3000 (see §4)

# 2. Install Playwright (once) into an isolated target dir
python3 -m pip install --quiet --target /tmp/msrtc-bt-libs playwright

# 3. Run
PYTHONPATH=/tmp/msrtc-bt-libs python3 \
  "/run/media/lordsk/DriveX/Smart MSRTC/client-testing/tests/browser_test.py"
```

The harness provisions its own conductor account (register + admin role change),
runs the passenger, conductor and general scenarios, prints a PASS/FAIL summary, and
writes screenshots to `tests/screenshots/`. It uses `channel="chrome"`, so no browser
download is required.

---

## 14. Backend quality gates (must stay green)

```bash
cd "/run/media/lordsk/DriveX/Smart MSRTC/backend"
.venv/bin/python -m pytest
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy app tests
```

These clients add no backend code and do not alter any backend test.
