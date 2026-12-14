# Passenger API Contract

Authoritative machine-readable contract: the OpenAPI document served at
`/openapi.json` (Swagger UI at `/docs` in local/development). This page is the
human-readable map for the Flutter passenger app. Backend base URL is
configurable in the app (never hardcode localhost as production; Android
emulator reaches the dev host at `10.0.2.2`).

## Envelope (all endpoints)

Success: `{success:true, message, data, meta}` — `meta` may carry
`request_id`, `pagination {page,page_size,total,total_pages}` and
`data_source` (`mock`|`database`).
Error: `{success:false, message, error:{code, details}}` with the real HTTP
status (400/401/403/404/409/422/503/500). `X-Request-ID` is echoed on responses.

## Passenger-facing endpoints

| Method & path | Auth | Purpose / key params |
|---|---|---|
| GET `/routes?page&limit&search&district&route_type&…` | public | Route list (filters documented in OpenAPI) |
| GET `/routes/{id}` · `/routes/{id}/stops` · `/routes/{id}/geometry` · `/routes/{id}/services` | public | Detail, ordered stops, geometry (derived/unavailable, never official), observed services |
| GET `/stops?search&district&…`, `/stops/search?q=`, `/stops/{id}` | public | Stop search/detail; coordinates carry `coordinate_status` — handle missing gracefully |
| GET `/search?from=&to=&limit=` | public | Direct journeys only (legacy) |
| GET `/journeys?from=&to=&limit=&legs=1\|2` | public | Direct + one-transfer plans; empty result includes explanatory `note` |
| GET `/services`, `/services/{id}` | public | Observed (single-date) services; `operating_days` may be null = unknown |
| GET `/fares?route_id&origin&destination`, `/fares/{id}` | public | Observed fares only; never estimated |
| GET `/districts`, `/districts/{id}`, `/districts/{id}/routes`, `/districts/{id}/depots` | public | Reference data |
| GET `/depots`, `/depots/{id}` | public | Depot reference data (`/{id}/routes` honestly reports unsupported) |
| GET `/divisions`, `/divisions/{id}`, `/divisions/{id}/depots` | public | Derived divisions |
| POST `/auth/register` `{email,password,full_name?,phone?}` | public | Passenger only; role injection rejected (422) |
| POST `/auth/login` `{email,password}` | public | → `{access_token, token_type, expires_in, user}`; failures generic 401 |
| GET/PATCH `/auth/me` | Bearer | Profile read/update (full_name, phone only) |
| POST `/auth/change-password` `{current_password,new_password}` | Bearer | New password must differ from current |
| POST `/auth/logout` | Bearer | Stateless: client must discard token (server cannot revoke yet) |
| POST `/tickets` `{fare_id} \| {route_id,origin_stop_id,destination_stop_id}`, `adult_count`, `trip_id?` | Bearer | Ticket record priced from observed fare; `payment_status="not_integrated"` — no payment taken |
| GET `/tickets/mine`, GET `/tickets/{id}`, PATCH `/tickets/{id}/cancel` | Bearer | Own tickets (passengers); cancel issued tickets |
| GET `/trips`, `/trips/{id}`, `/trips/{id}/occupancy`, `/trips/{id}/occupancy/latest` | Bearer | Operational read foundation; occupancy is labelled observed/estimated, never seat availability |
| POST/PATCH `/trips…` (create, status, occupancy record) | Bearer conductor/admin | Staff operations (future conductor app) |
| GET `/health`, `/health/live`, `/health/ready` | public | App must surface connection state from `/health` test |

## Behaviour rules the app must honour

- 401 → clear session, route to login. 403 → authenticated but not permitted.
- Collections: always render empty states; `total` drives pagination.
- Missing coordinates/services/fares/geometry are normal: show
  "not recorded / unavailable", never placeholders that look like real data.
- Live tracking & notifications have **no backend source yet**: the app shows
  an honest unavailable state (no fabricated movement/alerts).
- In mock mode (`data_source="mock"`) trips/tickets return 503; the app must
  handle that gracefully (dev only).
