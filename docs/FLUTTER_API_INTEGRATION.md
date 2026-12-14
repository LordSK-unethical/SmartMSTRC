# Flutter API Integration

All calls go through `ApiClient` (`lib/core/network/api_client.dart`):
base URL + path join, JSON, optional Bearer (secure-storage token),
20s timeout, envelope unwrap (`{success, data, meta}`), errors mapped to
`ApiException{message,statusCode,code}` with passenger-safe `userMessage`.
No automatic retries (UI exposes explicit Retry on read failures).

## Base URL configuration (priority order)

1. `--dart-define=API_BASE_URL=http://…` at build/run time
2. Runtime override saved in Profile → Backend connection (shared_preferences)
3. Platform default: Android emulator → `http://10.0.2.2:8000/api/v1`
   (emulator-localhost alias for the dev host — plain `localhost` inside an
   Android emulator would mean the emulator itself, hence 10.0.2.2);
   other platforms → `http://127.0.0.1:8000/api/v1`

Android manifest permits cleartext HTTP for dev LAN/emulator hosts
(`usesCleartextTraffic`) — production must serve HTTPS and remove it.
Web builds need the backend's CORS allow-list to include the web origin
(default `http://localhost:3000`).

## Endpoints consumed (verified against live OpenAPI)

| Feature | Endpoint(s) | Auth |
|---|---|---|
| Health/connection test | GET /health | public |
| Journey planning | GET /journeys?from&to&legs&limit | public |
| Direct search (home legacy path not used; /journeys supersedes) | GET /search | public |
| Routes | GET /routes, /routes/{id}, /routes/{id}/stops, /geometry, /services | public |
| Stops | GET /stops, /stops/search?q=, /stops/{id} | public |
| Services / fares | GET /services, /services/{id}, /fares?route_id= | public |
| Tickets | GET /tickets/mine, POST /tickets, GET /tickets/{id}, PATCH /tickets/{id}/cancel | Bearer |
| Occupancy | GET /trips/{id}/occupancy/latest | Bearer |
| Auth (pre-existing milestone) | POST /auth/register, /auth/login, GET+PATCH /auth/me, POST /auth/change-password, /auth/logout | Bearer* |

## Pagination note

`ApiClient` unwraps `data` only, so list screens infer "has more" from a
full page (`items.length == limit`) rather than `meta.pagination.total`.
Works correctly for current list sizes; exposing meta is a future refinement.

## Known API gaps (documented, app stays honest)

- **No routes-by-stop endpoint** — Stop detail cannot list serving routes;
  it states the gap and offers journey planning from that stop instead.
- **No live vehicle positions** — tracking screen is an explicit unavailable state.
- **No notification source** — notifications screen is a genuine empty state.
- **No refresh-token endpoint** — session expiry returns to guest state.
- Services have no operating days in the dataset (`operating_days=null`);
  UI renders "Not recorded", never "daily".
