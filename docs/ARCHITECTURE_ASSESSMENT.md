# Architecture Assessment (as-is, verified in code)

## Layering (preserved — it is sound)

```
HTTP → app/api/v1/endpoints/*        (validate input, build envelope only)
     → app/services/*                (business rules, NotFound mapping)
     → app/interfaces/*_provider.py  (ABC contracts, sync methods)
     → app/providers/mock/*          (in-memory; PostgreSQL added in Phase 4)
     → app/domain/models.py          (frozen dataclasses, Page[T])
     → app/schemas/*                 (Pydantic response models, from_domain)
```

- Wiring lives only in `app/api/deps.py`. Tests override `get_user_provider`
  via `dependency_overrides`; read providers are import-time singletons.
- `main.create_app(settings)` builds the app; `app.main:app` is the ASGI entry.
- Middleware: `RequestLoggingMiddleware` (request-id contextvar, redacted
  query logging) + global exception handlers returning the standard envelope.
  CORS disables credentials when `*` is configured. Stack traces never client-visible.
- Auth: Argon2id (t=3, 64 MiB), JWT HS256/384/512 allow-list pinned from
  config, claims `sub,exp,iat,type,iss`, per-request user reload + ACTIVE check.

## Contract semantics a second provider must replicate (from mock code)

These are load-bearing but were previously undocumented; Phase 4 PG providers
implement exactly these, and parity tests pin them:

- Lists sorted ascending by primary id; `Page.total` counts **after filters,
  before slicing**.
- Route `search`: casefold substring over id/name/origin/destination joined.
  Route `district`: exact casefold membership in {origin_district,
  destination_district, districts_traversed} — *not* route-stop districts.
  `source`/`destination`: casefold substring on origin/destination name.
- Stop search (`list_stops.search`, `find_stops_by_name`): casefold substring
  over stop_id, official_name, name_en, name_mr, stop_code, aliases.
  Stop/district/depot filters: exact casefold equality (district service
  passes the district's canonical name).
- Fare `origin`/`destination`: casefold substring on the fare's origin/destination names.
- `get_route_geometry`: known route without geometry → synthesized
  `RouteGeometry(available=False, geometry_class=unavailable,
  official_geometry=False)`, never `None`. Geometry `coordinates` tuples are
  **(lon, lat)** pairs.
- `count_by_role/status`: mocks return dense dicts (all enum keys). PG
  providers return dense dicts too; admin endpoint also hardened with `.get(...,0)`.
- Journey search: `find_route_stop_sequences(stop_ids)` returns routes
  touching any given stop with stored order; service matches only when
  boarding precedes destination; results sorted by (boarding sequence, route_id).

## Known structural limits carried into design

- Provider methods are **sync** → Phase 4 uses sync SQLAlchemy 2.0 sessions;
  endpoints become plain `def` so FastAPI runs them in the threadpool (Phase 2 fix H2).
- No session/UoW contract existed → PG providers receive a `sessionmaker`
  explicitly; selection via `DATA_PROVIDER=mock|postgres` + `DATABASE_URL`.
- District/division are free-text in domain records → DB keeps the text
  columns verbatim (dataset district references are names, incl. non-Maharashtra
  values for interstate routes); no FK guessing. See DATA_MAPPING.md.
- `data_source` label comes from `Settings.data_source` (meta envelope) —
  set to `database` when the postgres provider is selected; per-user
  `User.source` defaults to the provider's label (`mock_provider` /
  `postgres`).
