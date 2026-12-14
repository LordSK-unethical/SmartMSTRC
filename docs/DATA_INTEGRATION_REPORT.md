# Data Integration Report

Executed 2026-12-15 against a real PostgreSQL 17 database.

- Importer run 1: sources 46, districts 36, stops 8,116, depots 278,
  routes 2,440, route_stops 25,603, services 4,319, fares 2,214,
  route_geometries 452. **Rejected: 0.**
- Importer run 2 (idempotency): identical counts, no duplicates.
- Prototype derivation verified in SQL: group A = 450, group B = 1,990
  (exactly `prototype/manifest.json`). Coordinate derivation: verified 129,
  provisional 10, unavailable 7,977 (matches independent audit).
- Geometry classes: OSRM-derived 7 (win over straight-line), straight-line 445.
- API on PostgreSQL (`DATA_PROVIDER=postgres`): `/routes` total 2,440 with
  `data_source=database`; districts 36; divisions 36 (derived);
  journey search Pune→Nashik returns database-backed matches;
  `GET /journeys` Baramati→Nashik returns direct plans plus the real
  Baramati→Pune→Nashik two-leg plan.
- Provider parity: PostgreSQL providers replicate the mock providers'
  filter/pagination semantics (see ARCHITECTURE_ASSESSMENT.md §contract);
  integration tests in `tests/test_postgres_integration.py` cover routes,
  idempotent import, two-leg planning, persistence and operations.
