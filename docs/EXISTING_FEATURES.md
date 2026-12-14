# Existing Features (verified working at baseline)

Baseline evidence: 277 pytest tests passing, ruff/mypy clean (see TEST_BASELINE.md).

## Backend API (`/api/v1`, standard envelope, `meta.data_source="mock"`)

- Health: `GET /`, `GET /health`, `/health/live`, `/health/ready`
- Routes: list (search/district/source/destination/type/verification/
  completeness/prototype filters), detail, ordered stops (duplicates preserved),
  geometry (derived/unavailable, `official_geometry=false` always), route services
- Stops: list, `/stops/search`, detail with coordinate provenance
  (`verified|provisional|quarantined|unavailable`; quarantined never returned as location)
- Journey search: `GET /search?from=&to=` — boarding must precede destination;
  reverse journeys only when an explicit reverse route exists
- Services: detail (services are single-date observations; `operating_days`
  reported unknown, never assumed daily)
- Fares: list/detail of observed fares (never extrapolated)
- Districts/depots/divisions: list/detail + district routes/depots,
  division depots, depot routes (honestly unsupported — dataset has no depot→route link)
- Auth: register (passenger-only, role injection rejected), login (generic
  errors, timing-equalised), `/auth/me` GET/PATCH, change-password, logout
  (stateless; client discards token)
- Admin (administrator role only): user list/get/update, status, role
  (last-active-admin protected), dashboard counts
- Security: Argon2id hashing, JWT allow-listed alg + issuer check, RFC 6750
  `WWW-Authenticate: Bearer` on 401s, dev secret refused outside local env,
  request IDs, redacted query logging, CORS wildcard never with credentials

## Test clients (`client-testing/`)

Passenger + conductor HTML/JS clients over real HTTP, plus a Playwright
harness with screenshots. Preserved unchanged as regression tools.

## Dataset (`Data Collection/msrtc-maharashtra-dataset/`)

Full audit in DATA_ASSESSMENT.md. Canonical `json/` (mirrored by `csv/`):
2,440 routes, 25,603 route-stops, 8,116 stops, 4,319 services, 2,214 fares,
278 depots, 36 districts, 46 sources. Prototype export splits routes into
450 group-A (ready) + 1,990 group-B. GeoJSON layers are derived/provisional;
zero official geometry exists.

## Not present at baseline

PostgreSQL/persistence (Phase 4), dataset-backed serving (Phase 3/4),
multi-leg journey planning (Phase 5), trips/tickets/occupancy (Phase 5),
Flutter app (Phase 6), live GPS, payments, push notifications.
