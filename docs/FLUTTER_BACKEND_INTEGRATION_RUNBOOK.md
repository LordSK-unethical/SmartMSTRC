# Smart MSRTC — Flutter ↔ Backend Integration Runbook

Status: implemented and verified against the local PostgreSQL-backed backend.
Contract audit: `docs/FLUTTER_BACKEND_INTEGRATION_AUDIT.md`.

## Architecture

```
Screen widgets
    → ApiRepository        (typed calls, query building, shape checks)
        → ApiClient        (base URL, Bearer token, timeout, envelope unwrap, UTF-8)
            → FastAPI      (/api/v1, DATA_PROVIDER=mock|postgres)
```

- `lib/core/config/app_config.dart` — environment resolution (`ApiConfig`). Pure
  function of the build defines; unit-tested.
- `lib/core/network/api_client.dart` — transport. One overall 15 s timeout per
  request, no automatic retries, `Authorization: Bearer` only when a call is
  marked authenticated. Bodies are decoded as UTF-8 bytes because the backend
  sends `application/json` without a charset (`http` would otherwise fall back
  to Latin-1 and corrupt Marathi names). A 401 from an authenticated call ends
  the session via `onUnauthorized`.
- `lib/core/errors/api_exception.dart` — typed failures. `userMessage` is the
  only passenger-facing text; 5xx responses never expose backend details.
- `lib/core/network/api_repository.dart` — one method per endpoint, URL-encoded
  path segments, shape-checked responses (`ApiException`, never a cast error).
- `lib/shared/models/models.dart` — typed models (`RouteSummary`, `StopSummary`,
  `JourneyPlan`/`JourneyLeg`, `FareSummary`, `TicketRecord`, `DistrictSummary`,
  `AuthUser`, `AuthSession`). Missing values stay nullable.
- `lib/app/app_state.dart` — preferences, session, `ticketsVersion` (bumps when
  ticket records change so the kept-alive Tickets tab reloads), backend-address
  editing (development only).
- `lib/core/storage/auth_storage.dart` — token in `flutter_secure_storage`.
  Web note: on web that plugin stores values in `localStorage`. Treat the web
  token as exposed to any script running in the page; the backend's 30-minute
  access-token lifetime bounds the risk.
- Screens own loading / empty / error / retry UI and keep the five-tab shell,
  IndexedStack state and the monochrome design. No screen built HTTP by hand;
  no fabricated fares, schedules, distances, availability or GPS.

## Environments

Selection is explicit and never falls back silently (`ConfigErrorApp` is shown
instead of starting the app).

| `APP_ENV` | `API_BASE_URL` | Rules |
|---|---|---|
| `development` (default in debug/profile) | optional | Android emulator → `http://10.0.2.2:8000/api/v1`; web/desktop → `http://127.0.0.1:8000/api/v1`. A saved Profile-screen override applies in development only. |
| `staging` | required, `https://…/api/v1` | No local fallback. Address not editable at runtime. |
| `production` | — | Reserved: the app refuses to start. |
| unset in a release build | — | Refused: release builds must name the environment. |

Release builds (`flutter build … --release`) also require `https://`, and the
release APK blocks cleartext HTTP (verified in the merged manifest).

### Backend (laptop)

```bash
cd backend
pip install -e ".[dev]"
# PostgreSQL-backed (recommended locally):
DATA_PROVIDER=postgres \
DATABASE_URL="postgresql+psycopg://<user>:<password>@127.0.0.1:5432/smart_msrtc" \
ENVIRONMENT=local \
CORS_ORIGINS="http://localhost:3000,http://127.0.0.1:3000,http://localhost:5555,http://127.0.0.1:5555" \
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

CORS: the backend default only allows port 3000. Flutter web uses a random
port unless you pass `--web-port=3000`, so either run web on 3000 or add its
origin to `CORS_ORIGINS` as above. Do not add `*` for a deployment that carries
credentials (the backend drops `allow_credentials` when `*` is configured).

In-memory mock mode (`DATA_PROVIDER=mock`, the default) serves read-only data
and returns 503 from `/tickets`, `/trips` and occupancy.

### Flutter web (laptop)

```bash
cd passenger_app
flutter run -d chrome --web-port=5555 --dart-define=APP_ENV=development
# default base URL on web is http://127.0.0.1:8000/api/v1
```

### Android emulator

```bash
flutter run --dart-define=APP_ENV=development
# defaults to http://10.0.2.2:8000/api/v1
```

### Physical Android device (same machine, USB)

```bash
adb reverse tcp:8000 tcp:8000
flutter run --profile \
  --dart-define=APP_ENV=development \
  --dart-define=API_BASE_URL=http://127.0.0.1:8000/api/v1
```

Over Wi-Fi instead of USB, bind the backend to the LAN interface and pass the
laptop's LAN address: `--dart-define=API_BASE_URL=http://<laptop-lan-ip>:8000/api/v1`.
Debug and profile builds allow cleartext HTTP; release builds do not.

### Staging (AWS EC2) — not yet provisioned

No EC2 host, DNS name, certificate or deployment config exists in this
repository, and nothing was changed on AWS. To enable staging:

1. Run the same backend on EC2 with `ENVIRONMENT=staging`,
   `DATA_PROVIDER=postgres`, a strong `JWT_SECRET_KEY` (≥ 32 chars) and the
   database bound to loopback/private networking only (never public).
2. Terminate HTTPS in front of it (reverse proxy + certificate) and set
   `CORS_ORIGINS` to the actual web origin(s) only.
3. Build with
   `flutter run/build --dart-define=APP_ENV=staging --dart-define=API_BASE_URL=https://<host>/api/v1`.
4. Verify `GET https://<host>/api/v1/health/ready` reports the database ready.

## Feature integration matrix (final)

| Passenger feature | Backend endpoint | Auth | Status |
|---|---|---|---|
| Routes list + search | `GET /routes` | public | Connected; loading/empty/error+retry |
| Route detail + ordered stops | `GET /routes/{id}`, `…/stops` | public | Connected |
| Stops list + search | `GET /stops`, `GET /stops/search` | public | Connected (picker debounced; named stops only) |
| Stop detail | `GET /stops/{id}` | public | Connected; coordinates shown only when usable |
| Journey search/plans | `GET /journeys?from&to&legs` | public | Connected; direct + one transfer, filter chips, backend `note` on empty |
| Fares | `GET /fares` (by route + place names, exact stop IDs checked in UI) | public | Connected in journey details; observed only, labelled with observation date |
| Districts browse | `GET /districts`, `GET /districts/{id}/routes` | public | Connected from Explore |
| Authentication | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` | Bearer for `/me` | Connected; token in secure storage; 401 ends session |
| Profile | `PATCH /auth/me` (name/phone), `POST /auth/change-password`, `POST /auth/logout` | Bearer | Connected; email stays read-only |
| Tickets | `GET /tickets/mine`, `POST /tickets`, `PATCH /tickets/{id}/cancel` | Bearer | Connected; `payment_status: not_integrated`, no payment claimed; guests see a sign-in prompt (no sample tickets) |
| Notifications | — (no backend endpoint) | — | Deliberately local sample alerts, labelled as such |
| Live tracking / GPS / nearby distance | — (no backend endpoint, no location integration) | — | Honest unavailable states; no distances or positions fabricated |
| Password reset | — (no backend endpoint) | — | Screen explains reset is unavailable; signed-in users use Change password |
| Payments / seat availability / occupancy | ticket records only (`not_integrated`); occupancy is staff-facing | Bearer | Not offered to passengers; nothing claims a seat or a payment |

## Known data limitations (backend/dataset, not app bugs)

- Journey planning resolves places by **exact stop name** (case-insensitive).
  The picker therefore offers only named stops and sends the exact name.
  Partial typing works through `/stops/search`, but a name with no exact stop
  match returns 404 `RESOURCE_NOT_FOUND`, surfaced to the passenger as-is.
- Much of the dataset is Marathi-named, endpoint-only routes with sparse stop
  sequences and missing distances/durations; those fields render as
  "not recorded" instead of being invented.
- Fares exist only for stop pairs the dataset observed; most legs correctly
  show "No observed fare recorded".
- Lists load their first page (≤ 50). There is no paging UI yet.
- Coordinates are frequently unavailable/provisional; `has_coordinates`
  decides whether any coordinate is shown.

## Verification performed

- `flutter analyze`: no issues.
- `flutter test`: 96 passing, including new suites for config resolution,
  transport (headers, envelopes, errors, timeouts, UTF-8), repository parsing
  against fixtures captured from the running backend, session/expiry state,
  and widget flows (retry, empty states, picker, tickets gate/reload,
  navigation with and without reduced motion). Fixtures under
  `test/fixtures/backend` are redacted and scanned by a test for JWT-shaped
  strings and passwords.
- Builds: `flutter build web --release` (development defines) and
  `--release --dart-define=APP_ENV=staging --dart-define=API_BASE_URL=https://…`,
  `flutter build apk --debug`, `--profile` (development, loopback URL) and
  `--release` (staging https URL). Release manifest verified to block cleartext.
- Local runtime (profile web build against `127.0.0.1:8000`, Postgres provider):
  Home loaded suggested stops; the picker searched बोरीवली and स्वारगेट via
  `/stops/search`; `/journeys?legs=2` returned direct and transfer plans; the
  1-transfer filter and details (two legs, transfer stop, observed fares
  INR 815.00 / INR 110.00) rendered; sign-in against the real backend switched
  fare actions to "Create record"; creating a record returned
  `TKT_00E32B500F9C4B04` with "No payment was taken"; after reload the session
  restored and My Tickets showed that issued record (INR 815.00) under Upcoming.
  Backend request log confirmed each call and status.
- Physical Android device verified afterwards (Vivo V2339, Android 16,
  1080x2400): the profile APK (`APP_ENV=development`,
  `API_BASE_URL=http://127.0.0.1:8000/api/v1`) was installed over USB with
  `adb reverse tcp:8000 tcp:8000`. On device: Home rendered (light theme,
  saved recent searches), Explore showed backend Marathi routes, the origin
  picker listed and selected पुणे (स्वारगेट ), the destination picker selected
  ठाणे ( सी बी एस ), search returned the 1-transfer plan via KOLHAPUR B, details
  showed both legs with honest "No observed fare recorded" states (per-leg
  `/fares` calls in the backend log), and Tickets showed the guest sign-in
  prompt. Screenshots confirmed each step.
- Not verified: EC2 staging (no host provisioned). Use the commands above.

## Security notes

- No secrets, passwords or tokens in source or fixtures; the JWT secret and
  `DATABASE_URL` stay server-side. PostgreSQL is never exposed to the app.
- Passwords are sent only to `/auth/register`, `/auth/login` and change-password
  over the configured transport and are never logged or stored by the app.
- Profile updates cannot change email, role or status (backend rejects them).
- Fare/ticket issuing is priced by the backend from observed fares only;
  `payment_status: not_integrated` is shown wherever a ticket appears.
- Remaining web caveat: `flutter_secure_storage` on web uses `localStorage`
  (see Architecture). Prefer a short-lived token (already the case) and
  serve staging over HTTPS only.
