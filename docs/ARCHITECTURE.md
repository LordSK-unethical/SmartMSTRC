# Smart MSRTC — Final Architecture

```
Flutter Passenger App (Android, Provider, Material 3)
        │  REST/JSON, Bearer JWT, standard envelope
        ▼
FastAPI backend  /api/v1  (49 operations incl. journeys, trips, tickets)
        │
   endpoints → services → provider interfaces ─┬─ mock providers (dev/tests)
        │                                       └─ PostgreSQL providers (SQLAlchemy sync)
   domain records (frozen dataclasses)              │
        └────────────────────────────────────────────┤
                                                     ▼
                                   PostgreSQL 17 (Alembic-managed)
                                   dataset tables + users + trips/tickets/occupancy
                                                     ▲
                                   importer (idempotent upsert)
                                                     │
                                   Data Collection/msrtc-maharashtra-dataset/json
                                   (+ geojson sidecars for derived geometry)
```

- **Backend-authoritative**: journey planning, fare pricing (observed only),
  trip state machine, ticket/occupancy rules live in FastAPI services.
  Flutter never reimplements them.
- **Storage-swappable**: `DATA_PROVIDER=mock|postgres` selects providers in
  `app/api/deps.py`; services/endpoints/schemas unchanged. Responses label
  origin via `meta.data_source` (`mock`|`database`).
- **Data honesty**: imported classifications preserved (verified/provisional/
  unavailable coordinates, derived geometry with `official_geometry=false`,
  single-date service/fare observations, unknown operating days).
- **Clients**: Flutter passenger app (primary), preserved HTML test clients
  (regression tools), OpenAPI at `/docs` (local/dev). Conductor/admin apps
  are future clients against the same contracts.
- **Security**: Argon2id, allow-listed JWT alg + issuer check, per-request
  user reload, role guards, env-only secrets, redacted request logging.
  Known deferred hardening: rate limiting, token revocation (see
  REMAINING_LIMITATIONS.md).
