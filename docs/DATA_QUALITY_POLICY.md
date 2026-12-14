# Data Quality Policy

1. **Never upgrade certainty.** Importing preserves `verification_status`,
   `completeness_status`, `coordinate_verification_status` and source
   provenance verbatim. A record that passes structural checks is not thereby
   "verified".
2. **Coordinates:** only `verified_local_osm_name_match` points are labelled
   `verified`; other sourced points are `provisional`; missing stays
   `unavailable` with null lat/lon. Quarantined sidecar points are excluded
   from stop locations entirely. The domain layer additionally strips
   coordinates from any record whose status is quarantined/unavailable, so
   no provider can leak them (Phase 2, D-C2).
3. **Geometry:** all imported geometry is derived (`official_geometry=false`):
   7 OSRM road-network geometries, 445 straight-line approximations. Routes
   without geometry return an explicit `available=false` record.
4. **Services/fares are observations**, dated 2026-12-02/03. `operating_days`
   is null (unknown) for every service and is reported as such — never
   "daily". Fares are never extrapolated or calculated.
5. **Uncertain records are kept**, with their classifications: endpoint-only
   and candidate routes, stops without districts (2,003 null), provisional
   coordinates (10), stale district rollups (stored as supplied, flagged in
   DATA_ASSESSMENT). Rejection happens only for unresolvable ID references,
   and is always reported (currently zero).
6. **Every API response labels its origin**: `meta.data_source` is `mock` or
   `database`; user records carry `source=mock_provider|postgres`. Imported
   static data is never labelled live/real-time.
