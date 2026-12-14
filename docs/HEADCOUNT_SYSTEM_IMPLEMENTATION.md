# Headcount System — Dummy Provider Milestone

Status: implemented and verified end-to-end (local FastAPI + Flutter web + Vivo Android device). This is a **simulated demonstration** milestone. No real headcount, conductor workflow, live data, or seat availability exists yet, and nothing in this document should be read as claiming otherwise.

## Architecture (following the existing backend pattern)

```
Endpoint  →  HeadcountService  →  HeadcountProvider (interface)
                                      ├─ DummyHeadcountProvider   (this milestone)
                                      └─ PostgresHeadcountProvider (future, not built)
```

| Layer | File(s) | Role |
|---|---|---|
| Endpoint | `backend/app/api/v1/endpoints/headcount.py` | `GET /headcount`, `GET /headcount/demo-preview`, `GET /headcount/{trip_id}` |
| Schema | `backend/app/schemas/headcount.py` | `HeadcountPublic`; validates passengers ≤ capacity |
| Service | `backend/app/services/headcount_service.py` | 404 rules, deterministic route preview association |
| Provider interface | `backend/app/interfaces/headcount_provider.py` | `list_headcounts()`, `get_headcount(trip_id)` |
| Dummy provider | `backend/app/providers/dummy/headcount_provider.py` | Three fixed simulated records |
| Domain | `backend/app/domain/models.py` | `HeadcountSnapshot`, `CrowdingLevel`, `crowding_level_for()` |
| Wiring | `backend/app/api/deps.py` (`get_headcount_provider`, `get_headcount_service`), `router.py` | Single selection point for the provider |

The dummy provider is used in both mock and PostgreSQL modes for now. `get_headcount_provider()` in `deps.py` is the one place that will later branch on settings (mirroring `_read_providers`) — endpoints, schemas and the Flutter app will not change.

## Endpoint contract

Base: `/api/v1/headcount`. Standard envelope (`success/message/data/meta`) for all responses; errors use the standard `{success:false, error:{code,details}}` envelope.

### `GET /api/v1/headcount` — list demo snapshots

### `GET /api/v1/headcount/{trip_id}` — one demo snapshot (404 `RESOURCE_NOT_FOUND` if unknown)

### `GET /api/v1/headcount/demo-preview?route_id=<id>` — deterministic preview

Resolves an explicitly supported journey context without pretending it is a real trip: the route must exist in the route dataset (else 404), and the same route always previews the same demo snapshot (SHA‑256 of the route id modulo the record count). The returned record keeps its `DEMO_TRIP_*` id and demo labelling; only `route_id` is set to the requested route.

Response record (`HeadcountPublic`):

| Field | Type | Meaning |
|---|---|---|
| `trip_id` | string | `DEMO_TRIP_001/002/003` — fictional demo identifiers only |
| `route_id` | string \| null | Null for standalone demo trips; set only on demo‑preview |
| `passengers_onboard` | int ≥ 0 | **Estimated** passengers aboard; never seat availability |
| `vehicle_capacity` | int > 0 | Demo-defined capacity (52 for every demo record) |
| `occupancy_percentage` | float 0–100 | `round(100 × passengers / capacity, 1)` |
| `crowding_level` | `low` \| `moderate` \| `high` | See thresholds below |
| `updated_at` | datetime | Fixed simulated instant `2026-12-15T00:00:00Z` for every demo record |
| `source` | string | `dummy_provider` |
| `is_demo` | bool | Always `true` in this milestone |
| `demo_note` | string | Plain-language simulation disclaimer |

Example (actual response from the local backend):

```json
{
  "trip_id": "DEMO_TRIP_002",
  "route_id": null,
  "passengers_onboard": 27,
  "vehicle_capacity": 52,
  "occupancy_percentage": 51.9,
  "crowding_level": "moderate",
  "updated_at": "2026-12-15T00:00:00Z",
  "source": "dummy_provider",
  "is_demo": true,
  "demo_note": "Simulated demonstration data from the dummy provider. …"
}
```

## Dummy data

| trip_id | Passengers | Capacity | Occupancy | Crowding |
|---|---:|---:|---:|---|
| `DEMO_TRIP_001` | 12 | 52 | 23.1% | low |
| `DEMO_TRIP_002` | 27 | 52 | 51.9% | moderate |
| `DEMO_TRIP_003` | 47 | 52 | 90.4% | high |

Behaviour: fixed values, identical on every request (only the envelope `request_id` varies); no randomness; no database tables or migrations. Validation (domain `__post_init__` + schema validator): passengers ≥ 0, passengers ≤ capacity, capacity > 0.

### Occupancy and crowding thresholds

`occupancy_percentage = round(100 × passengers_onboard / vehicle_capacity, 1)`

| Level | Occupancy |
|---|---|
| `low` | < 40% |
| `moderate` | 40% to < 75% |
| `high` | ≥ 75% |

## Flutter integration

- Model: `HeadcountSnapshot` in `lib/shared/models/models.dart` (mirrors `HeadcountPublic`; nullable/absent-safe).
- Repository (`lib/core/network/api_repository.dart`, existing `ApiClient`, no second HTTP stack, no hardcoded values):
  - `listDemoHeadcounts()` → `GET /headcount`
  - `getDemoHeadcount(tripId)` → `GET /headcount/{tripId}`
  - `getDemoHeadcountPreview(routeId)` → `GET /headcount/demo-preview?route_id=…`
- UI: `JourneyDetailScreen` gained an **"Estimated headcount"** section (`_DemoHeadcountPreview`) directly under the journey legs and above the service-information card. It uses the first leg's `route_id` for the explicit demo preview and shows: DEMO badge (when `is_demo`), estimated passengers aboard, vehicle capacity, occupancy % with a monochrome bar, crowding level, last-updated date, and the simulated-data disclaimer ("…not seat availability"). Loading shows a spinner; failure shows an error with **Retry**; the rest of the journey screen (legs, fares, service info) is unaffected if this call fails. No redesign, no booking/seat-availability actions.

## Limitations

- Demo data only: fixed counts, fixed simulated timestamp, demo trips `_001–_003`. Nothing here describes a real operating bus.
- No real trip ids exist in journey search, so the UI can only show the labelled **preview association** for a route — never a journey's "actual" headcount.
- No conductor app, boarding/alighting events, corrections, offline sync, admin monitoring, or real capacity source. The existing Postgres `/trips/{id}/occupancy` observations (conductor-recorded, authenticated) are a separate, staff-facing facility and are not used by the passenger UI.
- Preview selection is a stable hash of the route id (deterministic, arbitrary) — it must not be read as "this route is usually busy".
- Capacity 52 is demo-defined for every record; a real provider must source capacity from the vehicle/record for the trip.

## Migration path to real headcount

1. **Data model**: trips gain a vehicle/capacity source; conductor assignments link a conductor to a trip (the `Trip` domain record already has `conductor_user_id`, `vehicle_registration`, status lifecycle).
2. **Events**: conductor app records boarding/alighting events (extend the existing `OccupancyObservation` concept into an event log with corrections/audit history and offline queueing).
3. **Provider**: implement `PostgresHeadcountProvider` behind `HeadcountProvider` — current aboard estimate = initial count + Σboarded − Σalighted (with corrections applied), `updated_at` = last event time, `is_demo=False`, `source="postgres"`. Wire it in `get_headcount_provider()` by settings; no endpoint/schema/Flutter changes.
4. **Preview semantics**: `get_demo_preview_for_route` is replaced by resolving the route's currently-operating real trip; when none exists the endpoint returns the structured 404 the UI already handles (card shows unavailable + Retry).
5. **Passenger API**: keep `HeadcountPublic` shape; `crowding_level` thresholds unchanged. Admin monitoring reads the same provider/service with staff authorization.

## How to test

Backend:

```bash
cd backend
python -m pytest tests/test_headcount.py -q
python -m pytest tests/ -q   # full suite ex-postgres integration tests
```

Live endpoints:

```bash
curl http://127.0.0.1:8000/api/v1/headcount
curl "http://127.0.0.1:8000/api/v1/headcount/demo-preview?route_id=<real-route-id>"
curl http://127.0.0.1:8000/api/v1/headcount/DEMO_TRIP_002
curl -i http://127.0.0.1:8000/api/v1/headcount/DEMO_TRIP_999   # 404 RESOURCE_NOT_FOUND
```

Flutter:

```bash
cd passenger_app
flutter analyze
flutter test test/features/headcount_test.dart
flutter test
flutter build web --profile --dart-define=APP_ENV=development
flutter build apk --profile --dart-define=APP_ENV=development --dart-define=API_BASE_URL=http://127.0.0.1:8000/api/v1
```

Verified during implementation: backend suite passes; 103 Flutter tests pass (7 new headcount tests: fixture parsing, repository preview/list/404, widget DEMO display with response-only values 9/40, error→retry with the journey screen intact); web profile and Android debug/profile builds pass; on the Vivo device the journey पुणे (स्वारगेट ) → ठाणे ( सी बी एस ) details showed "Demo preview for this route" with DEMO badge, 47 aboard / 52, 90.4%, High, 2026-12-15 — from `GET /headcount/demo-preview?route_id=RTE_SHIV_36A2A9` (200 in the backend log).
