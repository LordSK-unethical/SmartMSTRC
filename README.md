# Smart MSRTC

A Maharashtra State Road Transport (MSRTC) passenger information system: a **FastAPI + PostgreSQL backend** serving real route/stop/journey/fare data, and a **Flutter passenger app** that consumes it — journey planning (direct + one transfer), routes, stops, districts, observed fares, JWT authentication, ticket records, and a clearly-labelled demo headcount preview.

> Status: local integration is complete and verified end-to-end (Flutter web + Android on a physical device against the local PostgreSQL backend). Not yet deployed: no EC2/staging host or production environment exists yet. Notifications, live GPS tracking, payments, and real seat availability are **not** connected — the app shows honest unavailable states for them instead of fabricated data.

## Repository layout

| Path | What it is |
|---|---|
| `backend/` | FastAPI API → Service → Provider architecture. In-memory mock provider or PostgreSQL (`DATA_PROVIDER=mock\|postgres`). See [`backend/README.md`](backend/README.md). |
| `passenger_app/` | Flutter app (Android + Web). Monochrome Material 3 UI, five-tab shell (Home, Explore, Tickets, Alerts, Profile), Provider state. See [`passenger_app/README.md`](passenger_app/README.md). |
| `Data Collection/` | MSRTC dataset collection/cleaning/import tooling (OSM enrichment, prototype dataset). |
| `docs/` | Audits, API contracts, architecture, and the integration/headcount runbooks linked below. |

## Backend quick start

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Mock mode (default): in-memory data, operations endpoints answer 503
uvicorn app.main:app --reload            # http://127.0.0.1:8000/docs

# PostgreSQL mode (imported dataset + persistent users/tickets):
DATA_PROVIDER=postgres \
DATABASE_URL="postgresql+psycopg://<user>:<password>@127.0.0.1:5432/smart_msrtc" \
ENVIRONMENT=local \
uvicorn app.main:app --port 8000
```

API base: `/api/v1`. All responses use the standard envelope
(`{success, message, data, meta}`; errors carry `error.code`/`error.details`).

Key passenger endpoints: `GET /routes`, `/routes/{id}`, `/routes/{id}/stops`, `GET /stops`, `/stops/search`, `/stops/{id}`, `GET /journeys?from=&to=&legs=2`, `GET /fares`, `GET /districts`, `GET /headcount`, `/headcount/demo-preview?route_id=`, JWT auth at `/auth/*`, ticket records at `/tickets/*` (**no payment is taken** — `payment_status: not_integrated`).

Tests: `python -m pytest tests/ -q` (311 collected).

## Passenger app quick start

Prerequisites: Flutter 3.24.5 / Dart 3.5, Android SDK 34 + JDK 17 for APKs, Chrome for web. Backend must be running (see above).

```bash
cd passenger_app

# Web (laptop backend; default URL http://127.0.0.1:8000/api/v1)
flutter run -d chrome --web-port=5555 --dart-define=APP_ENV=development

# Android emulator (defaults to http://10.0.2.2:8000/api/v1)
flutter run --dart-define=APP_ENV=development

# Physical Android device over USB
adb reverse tcp:8000 tcp:8000
flutter run --profile \
  --dart-define=APP_ENV=development \
  --dart-define=API_BASE_URL=http://127.0.0.1:8000/api/v1

# Builds
flutter build web --release --dart-define=APP_ENV=staging \
  --dart-define=API_BASE_URL=https://<staging-host>/api/v1
flutter build apk --profile   # (with the defines above)
```

Environment selection is explicit (`APP_ENV=development|staging`, production reserved) — there is **no silent fallback**: staging requires an HTTPS `API_BASE_URL`, release builds require `APP_ENV` + HTTPS, and cleartext HTTP is allowed only in debug/profile Android builds. Invalid configuration shows an error screen instead of guessing a server.

Checks: `flutter analyze` (clean) · `flutter test` (103 tests, fixtures captured from the live backend).

## Headcount (demo milestone)

`GET /headcount` serves three fixed, simulated snapshots (`DEMO_TRIP_001–003`, low/moderate/high) behind a provider interface, with a deterministic per-route demo preview. The app's journey-details screen displays it under an unmistakable **DEMO** badge. This is **not** live data and not seat availability — see [`docs/HEADCOUNT_SYSTEM_IMPLEMENTATION.md`](docs/HEADCOUNT_SYSTEM_IMPLEMENTATION.md) for the contract, thresholds, and the plan to replace the dummy provider with real conductor-based headcounts.

## Documentation

- **Integration audit** — [`docs/FLUTTER_BACKEND_INTEGRATION_AUDIT.md`](docs/FLUTTER_BACKEND_INTEGRATION_AUDIT.md)
- **Runbook** (environments, CORS, EC2 staging steps, security notes) — [`docs/FLUTTER_BACKEND_INTEGRATION_RUNBOOK.md`](docs/FLUTTER_BACKEND_INTEGRATION_RUNBOOK.md)
- **Headcount system** — [`docs/HEADCOUNT_SYSTEM_IMPLEMENTATION.md`](docs/HEADCOUNT_SYSTEM_IMPLEMENTATION.md)
- **Passenger API contract** — [`docs/PASSENGER_API_CONTRACT.md`](docs/PASSENGER_API_CONTRACT.md)
- **Backend** — [`backend/README.md`](backend/README.md) · **App** — [`passenger_app/README.md`](passenger_app/README.md)
- Design/motion — [`docs/app-animation-skill.md`](docs/app-animation-skill.md)

## Honest limitations

- Journey planning resolves places by **exact stop name**; much of the dataset is Marathi-named with sparse stop sequences — missing distances/durations/coords render as "not recorded", never invented.
- Fares/tickets exist only where the backend recorded an observed fare; issuing a ticket record takes **no payment** and reserves no seat.
- No notifications backend, live tracking/GPS, or nearby-distance (no location integration) yet.
- Production is reserved and refuses to start; EC2 staging is documented but not provisioned.
