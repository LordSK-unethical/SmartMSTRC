# Geocoding Pipeline Audit — MSRTC Maharashtra

**Date:** 2026-12-02
**Scope:** Audit of the failed task-142 geocoding run and the repaired pipeline.
**Author:** takeover agent (repaired pipeline `scripts/geocode_and_geometry.py`).

---

## 1. Summary of the failure (task-142, PID 32756)

The previous run queued a large batch and reported success while almost every
request was actually failing.

| Item | Previous agent report | Independently verified |
|---|---|---|
| Priority stops queued | 4,895 | confirmed (`stops.json` priority set) |
| Depots queued | 278 | confirmed (`json/depots.json` = 278 rows) |
| Seed stops skipped (already had coords) | 10 | confirmed (10 stops in `stops.json` carry coords) |
| Non-priority autocomplete stops excluded | 3,211 | consistent with autocomplete universe |
| Cache records written | 1,000 | confirmed (1000 keys in `geocoded_cache.json`) |
| Successful matches | 5 | confirmed — all pre-date task-142 (`SRC_PHOTON_OSM`) |
| `no_match` written | 995 | confirmed in the original cache |
| Reported rate | ~43.5 rec/min | plausible but **all requests were failing** |

### Root cause

1. **Photon endpoint `https://photon.komoot.io/api/` was refusing connections**
   (Errno 111 / connection refused). Re-probed 2026-12-02: still unavailable
   (`ConnectionError: Max retries exceeded`).
2. **The old script converted every network error and every non-200 response into
   `no_match`.** A refusal, a timeout, a 429 or a 503 all became an
   indistinguishable "the place does not exist" record. This destroyed the
   signal needed to retry.
3. **Six concurrent workers with no rate limiting or backoff** hammered a dead
   endpoint, so the failure was both total and fast.
4. The run aborted at 1,000/4,895 records. `task-142-aborted.log`:
   ```
   Geocoded 250/4895  (hits=5)
   Geocoded 500/4895  (hits=5)
   Geocoded 750/4895  (hits=5)
   Geocoded 1000/4895 (hits=5)
   ```

**Consequence:** the 995 `no_match` records are *not* geographic findings. They
are un-actioned network failures.

---

## 2. Original (pre-repair) cache counts

| Status | Count |
|---|---|
| `success` (legacy `SRC_PHOTON_OSM`) | 5 |
| `no_match` (**false — all network failures**) | 995 |
| **Total** | **1,000** |

Provenance of the 5 legacy successes: `coordinate_source = SRC_PHOTON_OSM`,
records lack the current schema fields (`confidence`, `provider`, …). They are
**unverified** and are flagged in `manual_review_required.md`.

---

## 3. Corrected (post-repair) cache counts

Reclassification (`reclassify` subcommand) moved the 995 false no-matches to a
retryable status, preserving the original value under `previous_status` /
`original_entry`. Phase-4 validation then re-queried a representative sample and
corrected one false positive.

| Status | Count | Meaning |
|---|---|---|
| `success` | 5 | legacy Photon matches — **flagged `review_required`**, confidence downgraded to `low_confidence_candidate` |
| `no_match` | 12 | genuine provider responses (11 live-probe + 1 corrected false positive) |
| `connection_error` | 983 | retryable; provider was unreachable during the original run |
| **Total** | **1,000** | |

**Confidence distribution (current cache):**

| Confidence | Count |
|---|---|
| `verified` | **0** |
| `high_confidence_candidate` | 0 |
| `low_confidence_candidate` | 5 |
| `ambiguous` | 0 |
| `unresolved` | 12 |

> No stop is currently promoted to a `verified` geographic record.

---

## 4. Dataset inventory (snapshot 2026-12-02T16:07Z)

| File | Size | mtime (UTC) |
|---|---|---|
| `json/stops.json` | 9,023,248 B | 2026-12-02T15:16:42Z |
| `json/routes.json` | 3,468,670 B | 2026-12-02T15:16:42Z |
| `json/route_stops.json` | 20,739,628 B | 2026-12-02T15:16:42Z |
| `json/depots.json` | 206,175 B | 2026-12-02T15:16:42Z |
| `raw/geographic/geocoded_cache.json` | 337,953 B | 2026-12-02T16:07:38Z |

- `stops.json`: **8,116** stops, **10** with coordinates (seed records).
- `routes.json`: **2,440** routes — `complete_verified` 552, `partial_verified` 965,
  `endpoint_only` 805, `candidate_unverified` 118.
- `route_stops.json`: **25,603** rows.
- `depots.json`: **278** depots, **0** with coordinates.
- Filesystem `/dev/nvme0n1p4`: 173 GB free; mounted read-write and writable.

### Checksums

```
current  geocoded_cache.json           9fec2ecbab8e07fb2a486243d11099c6036bb6b6e9a08acc0a7881aa3252af38
pre-P4   geocoded_cache.backup-20261202T103627Z.json  25906db687c3a4be38cc1c98b00a018941b3603f67153a4d15573d94250c042b
pre-rep  geocoded_cache.backup-20261202T1544.json     433be44903bab82778ba75a5c4b46061da066f63c0ce3730c502b4990a95cbda
script   scripts/geocode_and_geometry.py              8609eb6adf16b3b581aaa99450150853180bf93fe284b7e3c8e82013ea6201e7
script   scripts/derive_route_geometry.py             9898d70e828fcdeade972e96894dce9593b687468a250dca8c93764fb61e9da0
tests    scripts/test_geocoding_pipeline.py           972c8ddc93de894a2e0b50ac735391fd1eecbaeb8e1de604b0ca38aa22a5a416
```

---

## 5. Backup status

| Backup | Location | Purpose |
|---|---|---|
| Phase-1 snapshot | `../msrtc-maharashtra-dataset-backup-20261202T102246Z/` | full dataset; `MANIFEST.sha256.txt` (25 files), `INVENTORY.txt`, `raw/geographic/geocoded_cache.pre-repair.json` |
| Original no-match state | `raw/geographic/geocoded_cache.backup-20261202T1544.json` | cache exactly as task-142 left it (995 `no_match`) |
| Pre Phase-4 state | `raw/geographic/geocoded_cache.backup-20261202T103627Z.json` | cache after reclassify, before validation corrections |

All original information is preserved. No verified source data was overwritten;
the only edited file is the working geocoding cache.

---

## 6. Retry policy implemented

- Result statuses: `success, no_match, connection_error, timeout, rate_limited,
  server_error, invalid_response, pending, manual_review`.
- Retryable set: `connection_error, timeout, rate_limited, server_error,
  invalid_response, pending`. `no_match` and `manual_review` are terminal for the
  automatic loop but never block a later manual re-run.
- **Bounded exponential backoff with jitter**: `delay = min(1s * 2^n, 30s)`,
  ×2 for `rate_limited`, plus uniform jitter up to 30 %. Max 4 retries.
- **Per-host rate limiting**: Nominatim 1.2 s interval (public policy is ≤1 req/s);
  Overpass 2.0 s; OSRM 1.0 s. No parallel bulk requests against Nominatim.
- Atomic cache writes; checkpoint every 25 records; resumable and idempotent.

---

## 7. Provider availability (probed 2026-12-02)

| Provider | Endpoint | Result |
|---|---|---|
| Nominatim | `nominatim.openstreetmap.org` | **HTTP 200** (status + search), 0.1–0.9 s |
| Photon | `photon.komoot.io` | **ConnectionError (unavailable)** |
| Overpass | `overpass-api.de` | **HTTP 502** (overloaded) |
| Overpass | `overpass.kumi.systems` | **ReadTimeout (12 s)** |
| Overpass | `overpass.openstreetmap.ru` | **ConnectTimeout (12 s)** |

Only **Nominatim** is currently reachable. Overpass — required for bulk OSM
feature discovery — is unavailable from this network right now and must be
retried later. See `geocoding_source_comparison.md`.

---

## 8. Planned request rates and processing estimate

| Provider | Planned rate | Basis |
|---|---|---|
| Nominatim | 1 request / 1.2 s, sequential | public usage policy (≤1 req/s, no bulk parallel) |
| Overpass | 1 query / ≥2 s, per district/bbox tile | capacity errors on large queries |
| OSRM | 1 request / 1 s | demo server etiquette |

**Measured Nominatim latency:** ≈ 0.9 s / search request (live probe, n=15).

**Estimate for remaining targets** (4,895 stops + 278 depots ≈ 5,173):

- Nominatim-only, sequential at 1.2 s spacing: **≥ 5,173 × 1.2 s ≈ 1.7 hours**
  *minimum* wall-clock, before retries/backoff and before any Overpass bulk pass.
- Overpass bulk discovery (when available) reduces the per-name query count by
  matching against an offline feature index first.

These are lower bounds; a realistic run is longer (retries, throttling, provider
outages). No bulk job will start without approval.

---

## 9. Known limitations

- Nominatim name search returns **settlements, boundaries and railway stations**
  for many town-named bus stands; these are now rejected but cannot be turned
  into bus-stop coordinates — the object must exist in OSM as a transit feature.
- Overpass is currently unreachable from this environment; bulk OSM discovery
  is blocked until a mirror recovers.
- Photon is permanently unavailable in this environment and is not used.
- Marathi-only names are not auto-transliterated; such records stay `pending`/
  `manual_review`.
- No paid/API-key provider was introduced (would require cost approval).
