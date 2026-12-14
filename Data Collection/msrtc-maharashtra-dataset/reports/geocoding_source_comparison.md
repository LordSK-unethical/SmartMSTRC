# Geocoding Source Comparison

**Date:** 2026-12-02
**Subject:** Independent evaluation of OSM/Overpass, Nominatim, Photon and
alternatives for resolving MSRTC stops, depots and route geometry.

---

## 1. Availability (probed 2026-12-02 from this environment)

| Provider | Endpoint | Probe result |
|---|---|---|
| Nominatim | `nominatim.openstreetmap.org` | **HTTP 200** — status page + a 1-result search, 0.1–0.9 s |
| Photon | `photon.komoot.io` | **ConnectionError** (host unreachable) |
| Overpass | `overpass-api.de/api/interpreter` | **HTTP 502** |
| Overpass | `overpass.kumi.systems/api/interpreter` | **ReadTimeout** (12 s) |
| Overpass | `overpass.openstreetmap.ru/api/interpreter` | **ConnectTimeout** (12 s) |

Only **Nominatim** is currently usable. Photon is out. Overpass mirrors are all
failing right now and must be retried before the bulk OSM pass.

---

## 2. A. OpenStreetMap / Overpass — bulk feature discovery

**Purpose:** retrieve OSM transit objects *in bulk* so stop names can be matched
against an offline spatial index instead of querying per-name.

**Target objects**

```
highway=bus_stop
public_transport=platform  (bus=yes)
public_transport=stop_position  (bus=yes)
amenity=bus_station  (node/way/relation)
operator~"MSRTC|Maharashtra State Road"  (route relations & objects)
route=bus relations, network metadata
depot-like objects (name ~ Depot|Agar, excluding amenity=bus_station)
```

**Batching strategy**

- Query by **district / bbox tile**, never one Maharashtra-wide query
  (`tile_bboxes()` splits the state bbox into 1° tiles with a 0.02° overlap).
- Throttle: ≥2 s between queries; retry 429/504/5xx with backoff.
- Detect partial results via `remark` and reject `runtime error / timed out /
  out of memory` responses (classified `invalid_response`, retried).
- Deduplicate by **`(osm_type, osm_id)`**.

**Important limit:** Overpass only returns objects **already mapped in OSM**. It
does not geocode arbitrary station names. A name that has no OSM object cannot be
resolved by Overpass.

**Preserved per object:** OSM type, OSM id, coordinates, tags, source tile,
fetch timestamp, source attribution.

**Status:** implementation complete and tested
(`test_duplicate_osm_objects_removed`, `test_missing_coordinates_dropped`).
Execution is **blocked** by current Overpass unavailability.

---

## 3. B. Nominatim — name resolution for unmatched stops

**Suitability:** good for turning a stop name into candidate OSM objects; returns
`category`/`type` (e.g. `place/suburb`, `amenity/bus_station`, `railway/station`)
which the matcher uses to reject non-transit objects.

**Policy compliance**

- ≤ **1 request per second**; **no parallel bulk** requests.
- Identifiable `User-Agent` (`MSRTC-Research-Dataset/1.0 …`).
- Results cached; sequential only; 1.2 s spacing in the pipeline.

**Request budget:** 4,895 stops + 278 depots treated sequentially at 1.2 s ≈
**≥ 1.7 h** minimum, longer with retries. Nominatim is a *fallback*, not a bulk
engine — Overpass should resolve the majority where objects exist.

**Risk:** many town-named stands resolve only to `place`/`boundary` objects,
which cannot be promoted (see `geographic_matching_quality_report.md`).

**Status:** reachable and working.

---

## 4. C. Photon

**Suitability:** originally intended as a fast per-name geocoder.

**Status:** **unavailable** — connection refused during task-142 and still
unreachable on 2026-12-02. **Must not be resumed.** Kept out of the pipeline.

---

## 5. D. Alternatives

| Source | Coverage | Limits / ToS | Introduced cost | Verdict |
|---|---|---|---|---|
| **OSM Overpass** | authoritative for mapped transit infra | capacity-limited, no SLA | none | primary (when reachable) |
| **Nominatim** | OSM name index | ≤1 req/s, no bulk | none | fallback |
| **Photon** | OSM-derived | currently down | none | excluded |
| **GeoNames** | settlement gazetteer | needs free account; settlement-level only | none (free tier) | **not used** — settlement centroids violate the coordinate-quality rules |
| **Commercial geocoders** (Google, Mapbox, HERE) | high | paid, per-request | **cost** | out of scope — will not be added without explicit cost approval |

No paid API dependency was introduced.

---

## 6. Selected strategy

1. **Primary:** Overpass bulk discovery → build a local OSM transit feature
   index → match stops offline by name + district + proximity + object type.
   *(Run when Overpass is reachable.)*
2. **Fallback:** Nominatim, sequential and throttled, for stops still unresolved
   after the bulk pass.
3. **Never:** Photon; settlement/railway/administrative objects; PMPML infra
   matched to MSRTC by name.
4. **Geometry:** OSRM is a *separate* stage and uses only `verified` coordinates
   (see `osrm_geometry_readiness_report.md`).

---

## 7. Planned request rates

| Provider | Rate | Notes |
|---|---|---|
| Nominatim | 1 req / 1.2 s, sequential | complies with ≤1 req/s policy |
| Overpass | 1 query / ≥2 s per tile | 1° tiles with overlap |
| OSRM | 1 req / 1 s | demo server |

---

## 8. Known limitations / provenance

- Every result records its `provider` and OSM `osm_id`/`osm_key`.
- Mapping-derived matches are **candidates**, never confirmed MSRTC stops.
- Overpass and Nominatim share OSM as the underlying dataset; a name absent from
  OSM cannot be resolved by either.
