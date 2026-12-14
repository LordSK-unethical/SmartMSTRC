# Data Import Guide

Prerequisites: PostgreSQL running, schema created (see DATABASE_SETUP.md).

```bash
cd "Smart MSRTC/backend"
.venv/bin/python -m app.providers.postgres.importer \
  --database-url "postgresql+psycopg://smartmsrtc:CHANGE_ME@127.0.0.1:5432/smart_msrtc" \
  --dataset-dir "../Data Collection/msrtc-maharashtra-dataset"
```

- Reads only `json/*.json` + `geojson/routes_derived_geometry.geojson` +
  `geojson/routes_straightline.geojson`. Never reads backups, checkpoints,
  `raw/`, or `prototype/` (the prototype rule is reproduced by the importer).
- **Idempotent:** upserts by stable dataset ids (`session.merge`). Running it
  twice on unchanged input produces identical counts and no duplicates
  (verified). Safe to re-run after dataset updates; rows removed from the
  dataset are *not* deleted from the DB (append/update semantics — flag if
  deletions are ever required, that needs an explicit decision).
- Prints a JSON report: per-entity imported counts, rejected records with
  reasons (capped list), and source totals. On the current dataset:
  0 rejected — every ID foreign reference resolves.
- `--no-geometry` skips the GeoJSON sidecars.
- Commit batches of 1,000 rows; a full import takes ~1–2 minutes locally.
- Afterwards verify: `GET /api/v1/routes` meta pagination total = 2,440 and
  `meta.data_source = "database"` with `DATA_PROVIDER=postgres`.
