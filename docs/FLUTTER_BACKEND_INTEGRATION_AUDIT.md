# Flutter Backend Integration Audit

## Scope
Audited actual backend source under `backend/app/` (FastAPI) for Flutter passenger-app integration. No endpoints invented.

## Environment / runtime (from backend code)
- App: FastAPI (`app.main:app`), API prefix `/api/v1` (`settings.api_v1_prefix`).
- Data provider: `DATA_PROVIDER=mock|postgres` (`settings.data_provider`). Default is `mock`.
- Auth: JWT access token (HS256 default), Bearer `Authorization` header. Stateless logout (client-side). `POST /auth/register` creates passenger only (`extra=forbid`).
- CORS: configured from `CORS_ORIGINS` CSV (default `http://localhost:3000,http://127.0.0.1:3000`); allows credentials/methods/headers.
- Health: `GET /api/v1/health`, `/health/live`, `/health/ready` (reports postgres ready/failed/not_configured depending on provider).
- Error envelope (all errors): `{ "success": false, "message": "...", "error": { "code": "...", "details": ... }, "meta": { "request_id" } }`.
- Success envelope: `{ "success": true, "message": "...", "data": ..., "meta": ... }`. List endpoints include pagination meta (`page,page_size,total,total_pages`); mock/postgres meta carries `data_source`.

## Contract audit (actual endpoints)

| Passenger feature | Backend endpoint(s) | Auth | Request / response (actual) | Integration status |
|---|---|---|---|---|
| Health/connectivity | `GET /api/v1/health`, `/api/v1/health/live`, `/api/v1/health/ready` | None | `SuccessResponse<HealthData/LivenessData/ReadinessData>` | Ready |
| Routes list | `GET /api/v1/routes` | None | Query: `search, district, route_type, verification_status, prototype_status, completeness_status, page, limit` (page/limit via PageParams). Response: `SuccessResponse<list<RouteSummary>>` + pagination/data_source meta | Ready (primary) |
| Route detail | `GET /api/v1/routes/{route_id}` | None | `SuccessResponse<RouteDetail>` | Ready |
| Route stops | `GET /api/v1/routes/{route_id}/stops` | None | `SuccessResponse<RouteStopsData{route_id,total_stops,stops[]}>` (ordered, repeats preserved) | Ready |
| Route geometry | `GET /api/v1/routes/{route_id}/geometry` | None | `SuccessResponse<RouteGeometryData>` (derived/approx; never official) | Available; UI must label non-official |
| Route services (observed) | `GET /api/v1/routes/{route_id}/services` | None | Query `observation_date,page,limit`. `SuccessResponse<list<ServiceSummary>>` | Available (observed, date-specific) |
| Stops list | `GET /api/v1/stops` | None | Query `search,district,stop_type,coordinate_status,has_coordinates,page,limit`. `SuccessResponse<list<StopSummary>>` | Ready |
| Stop search | `GET /api/v1/stops/search?q=&limit=` | None | q min 1 max 120, limit <= SEARCH_MAX_RESULTS. `SuccessResponse<list<StopSummary>>` | Ready (used for picker/search) |
| Stop detail | `GET /api/v1/stops/{stop_id}` | None | `SuccessResponse<StopDetail>` | Ready |
| Journey search (direct) | `GET /api/v1/search?from=&to=&limit=` | None | from/to min 1 max 120; validates same-text. `SuccessResponse<SearchData{query,limit,total,matches[]}>`; matches include route + boarding/alighting + stops_between/stop_count + observed_service_count/observation_dates | Ready |
| Journey planner (direct+transfer) | `GET /api/v1/journeys?from=&to=&max_transfers=&limit=` | None | max_transfers 0-1 (default 1). `SuccessResponse<JourneysData{query,max_transfers,limit,total,plans[]}>`; plans have legs (each leg observed_service_count). No times/walking/fare invented | Ready (richer than /search) |
| Fares list | `GET /api/v1/fares` | None | Query `route_id,origin_stop_id,destination_stop_id,observation_date,page,limit`. `SuccessResponse<list<FareSummary>>` | Ready (observed only) |
| Fare detail | `GET /api/v1/fares/{fare_id}` | None | `SuccessResponse<FareDetail>` | Ready |
| Services detail | `GET /api/v1/services/{service_id}` | None | `SuccessResponse<ServiceDetail>` (date-specific observed) | Ready (optional) |
| Districts/depots/divisions | `/api/v1/districts*`, `/depots*`, `/divisions*` | None | Read-only browse | Available (not required for core passenger flow) |
| Auth register | `POST /api/v1/auth/register` | None | Body `{email,password,full_name?,phone?}` extra forbidden. 201 `SuccessResponse<UserPublic>` (passenger only) | Ready |
| Auth login | `POST /api/v1/auth/login` | None | Body `{email,password}`. `SuccessResponse<AuthTokenData{access_token,token_type,expires_in,expires_at,user}>` | Ready |
| Auth me/profile | `GET /api/v1/auth/me`, `PATCH /api/v1/auth/me` | Bearer | PATCH `{full_name?,phone?}` only. `SuccessResponse<UserPublic>` | Ready |
| Change password / logout | `POST /api/v1/auth/change-password`, `POST /api/v1/auth/logout` | Bearer | change-password `{current_password,new_password}`. logout returns honest client-side note | Ready (logout client-side) |
| Admin | `/api/v1/admin/*` | Bearer admin | user management/dashboard | Not passenger-facing |
| Trips (ops) | `POST/GET /api/v1/trips*` | Bearer (admin/conductor for create/transition) | Trip lifecycle; 503 in mock mode | Not usable for passenger in mock mode |
| Tickets (ops) | `POST/GET/PATCH /api/v1/tickets*` | Bearer | Issue/list/get/cancel. Priced ONLY from observed fare; 503 in mock mode; `payment_status=not_integrated` | Real but limited; requires postgres + auth + observed fare |
| Occupancy | `GET/POST /api/v1/trips/{id}/occupancy*` | GET auth; POST conductor/admin | Observed/estimated counts, never confirmed availability; 503 in mock mode | Not for passenger availability claims |
| Notifications | (none) | n/a | No notification endpoint exists | **Missing backend capability** - keep local demo/unavailable |
| Live tracking / GPS | (none) | n/a | No GPS/tracking endpoint exists | **Missing backend capability** - keep unavailable (no fake GPS) |
| Payments/booking | (none) | n/a | No payment integration; tickets explicitly `not_integrated` | **Missing** - do not fabricate |

## Key data/behavior constraints
- Coordinates may be missing/provisional/quarantined/unavailable; never invent. `has_coordinates`/`coordinate_status` authoritative.
- Services/fares are observed, date-specific; operating days unknown (null) — never assume daily. Never extrapolate fares.
- Journey plans are route/sequence based: no departure times, no walking times, no fares invented. Reverse not assumed.
- Ticket issuance requires observed fare and (per service) postgres-backed ops provider; payment not integrated.
- No live seat availability / GPS / notifications in backend.

## Integration decisions
- Use existing Provider architecture. (Superseded during implementation: `DemoRepository` was removed; guest tickets now show a sign-in prompt instead of sample records. See Final implementation status.)
- Env selection explicit via `--dart-define=APP_ENV=development|staging|production` and `--dart-define=API_BASE_URL=...` (no silent fallback). Android emulator host = `10.0.2.2`; physical device/LAN uses explicit API_BASE_URL.
- Connect public read features first: routes/stops/journey plans/fares. Auth/profile next. Tickets only if postgres ops available; otherwise show honest unavailable state.
- Do not expose PostgreSQL; keep secrets server-side.

## Final implementation status (supersedes "Pending" above)

Implemented and verified against the local PostgreSQL-backed backend; details
and run instructions: `docs/FLUTTER_BACKEND_INTEGRATION_RUNBOOK.md`.

| Passenger feature | Integration status |
|---|---|
| Routes / route detail + stops | Connected (public reads; loading/empty/error+retry) |
| Stops / stop detail | Connected; coordinates only when usable |
| Journey search/planning | Connected via `GET /journeys` (`legs=2`); direct + one-transfer, backend `note` on empty |
| Fares | Connected in journey details; observed only (backend filters by place names; UI re-checks exact stop IDs) |
| Authentication / profile | Connected (register/login/me/PATCH me/change-password/logout); 401 ends the session |
| Tickets | Connected (`/tickets/mine`, issue by observed fare, cancel); `payment_status: not_integrated`; guests get a sign-in prompt, no sample tickets |
| Districts browse | Connected from Explore |
| Notifications | No backend endpoint — local sample alerts, labelled as such |
| Tracking / GPS / nearby distance | No backend capability — honest unavailable states |
| Password reset | No backend endpoint — explained in-app; signed-in users change password in Profile |
| Payments / seat availability | Not integrated by design; never claimed |

Corrections made against the earlier draft audit: the planner parameter is
`legs` (not `max_transfers`), its payload is `results[]` with `leg_count`, and
`/fares` filters by `origin`/`destination` names (not stop IDs). The EC2 staging
environment described in the task does not exist in this repository yet; the
exact provisioning steps are in the runbook. Production remains reserved and
refuses to start.

## Headcount milestone (dummy provider)

`GET /api/v1/headcount`, `GET /api/v1/headcount/demo-preview?route_id=`, and
`GET /api/v1/headcount/{trip_id}` now serve fixed simulated demo snapshots
behind `HeadcountProvider` (`DummyHeadcountProvider` today; PostgreSQL later).
The passenger app's journey details show the route preview labelled DEMO.
Contract, thresholds and migration path: `docs/HEADCOUNT_SYSTEM_IMPLEMENTATION.md`.
