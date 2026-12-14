# Geographic Matching Quality Report

**Date:** 2026-12-02
**Subject:** Matching rules, confidence classification, and the false positives
found and fixed during validation.

---

## 1. Confidence taxonomy

| Class | Meaning |
|---|---|
| `verified` | unique, exact, transit-type object (bus station/depot) with matching operator context — safe to promote |
| `high_confidence_candidate` | exact name + transit type, or MSRTC-tagged, but not unique enough to auto-promote |
| `low_confidence_candidate` | plausible name match on a transit object; requires review |
| `ambiguous` | two or more equally-good candidates at different locations → never promoted |
| `unresolved` | no acceptable object |

Candidates are kept **separate** from verified records: only
`status=success` **and** `confidence=verified` coordinates are consumed by the
geometry stage; nothing candidate-level is promoted into the dataset.

**Current confidence distribution:**

| Confidence | Count |
|---|---|
| `verified` | 0 |
| `high_confidence_candidate` | 0 |
| `low_confidence_candidate` | 5 |
| `ambiguous` | 0 |
| `unresolved` | 12 |

---

## 2. Matching rules

A candidate is accepted only if **all** hold:

1. Object class ∈ {`bus_station`, `bus_stop`, `platform`, `stop_position`,
   `depot`}.
2. Not `operator`/`network` = **PMPML** (Pune municipal infra is never MSRTC).
3. Coordinates inside the Maharashtra bbox.
4. Name overlap ≥ 0.5 (token overlap of EN / MR / alias names, generic words
   removed).

Confidence is then assigned; "exact" requires total overlap (≥ 0.999) with every
distinctive stop token aligning to an OSM name token (prefix-aware). A purely
generic OSM name (`BUS STAND`, `DEPOT`, …) can never be `verified`.

### Hard rejections (Section 8 rules)

- `railway` / `public_transport=station` objects — a railway station is never a
  bus stand.
- `place=*` settlements (`city`, `town`, `village`, `suburb`, `hamlet`,
  `neighbourhood`, `locality`, `quarter`, `administrative`,
  `isolated_dwelling`) — settlement centroids are never bus-stop coordinates.
- Unknown/unrelated objects.
- Ambiguous results (multiple equally-good, different-location candidates).

---

## 3. Defects found and fixed

### 3.1 Nominatim `category` vs legacy `class` (critical)

`format=jsonv2` reports the object class in **`category`**, not `class`. The old
code read `class`, so it never recognised `amenity/bus_station`, `place/*` or
`railway/*`. Two consequences:

- **Settlement centres and railway stations were not explicitly classified**
  (they happened to fall through to "unrelated", but the safety check was not
  actually being applied).
- **Genuine `amenity/bus_station` results were rejected** as "unrelated",
  producing false no-matches.

**Fix:** read `category` (with `class` fallback) and map it. This is why the
earlier live batch produced only a single — and wrong — "success".

### 3.2 Depot detection matched "**nagar**" via "**agar**" (critical)

`classify_osm_object` used a substring test for `AGAR`, so any place ending in
"nagar" (e.g. **Walchandnagar**) was classified as a depot. Combined with bug
3.1 this produced a **false `verified` match**:

```
STOP_WALCHANDNAGAR_BS  ->  osm node/2822533453 "Walchandnagar"
                           osm_class=depot  (WRONG)  confidence=verified
```

Live re-probe shows the object is `category=place, type=suburb` — a **settlement**,
not a depot.

**Fix:** token-based depot detection (`{"DEPOT","WORKSHOP","AGAR"} & name_tokens`),
so "nagar" no longer matches. `Walchandnagar` now correctly evaluates to
`place/suburb` → rejected → `no_match`. The original entry is preserved under
`original_entry`.

### 3.3 Network failures masquerading as no-matches

Covered in `geocoding_error_recovery_report.md` (995 records).

### 3.4 Legacy unverified successes

The 5 `SRC_PHOTON_OSM` successes carry no confidence and no validation. Live
re-probe shows **KATRAJ** sits on the Katraj `place/suburb` centroid
(18.4536792, 73.8563196) and **PUNE STATION** coincides with the rail station.
These are flagged (see `manual_review_required.md`) and downgraded — coordinates
preserved, never presented as verified.

---

## 4. Live-sample comparison against known stops

15 known stops re-queried against live Nominatim; every decision was checked
manually against the returned object:

| Stop | OSM object returned | Decision | Correct? |
|---|---|---|---|
| Walchandnagar | `place/suburb` | reject → `no_match` | ✅ (settlement) |
| Daund | `boundary/administrative`, `place/town` | reject → `no_match` | ✅ |
| Jejuri | `place/town` | reject → `no_match` | ✅ |
| Saswad | `place/town` | reject → `no_match` | ✅ |
| Narayangaon | `place/town`, `landuse/residential` | reject → `no_match` | ✅ |
| Indapur | `boundary/administrative`, `place/town` | reject → `no_match` | ✅ |
| Nira | `place/town`, `waterway/river` | reject → `no_match` | ✅ |
| Ghodegaon | `place/village` | reject → `no_match` | ✅ |
| Alephata | *(none)* | `no_match` | ✅ |
| Paud | `place/town` | reject → `no_match` | ✅ |
| Shivajinagar (Pune) | `office/association`, `amenity/bank` | reject → `no_match` | ✅ |
| Pune Station–Shivneri | *(none)* | `no_match` | ✅ |
| Shivajinagar (Nashik) | *(none)* | `no_match` | ✅ |
| Katraj | `place/suburb` | reject → `no_match` | ✅ |
| Pune Station | **`highway/bus_stop`** "Pune Station" | `low_confidence_candidate` | ✅ (real bus stop; not auto-promoted) |

**No false promotions. No settlement/railway object promoted.**

---

## 5. Guarantees (proven by the test suite)

- Ambiguous matches are never promoted (`test_ambiguous_not_promoted`).
- A settlement centroid is rejected (`test_settlement_centroid_rejected`).
- A railway object is rejected (`test_railway_category_rejected`).
- A PMPML object is rejected (`test_pmpml_object_rejected`).
- A unique exact bus station is the only case promoted to `verified`
  (`test_unique_exact_bus_station_is_verified`).
- A genuine `amenity/bus_station` candidate is verified
  (`test_bus_station_category_verified`).
- A generic stop name yields `manual_review`, not a fabricated `no_match`
  (`test_generic_name_is_manual_review_not_no_match`).
- Duplicate OSM objects are dropped (`test_duplicate_osm_objects_removed`).

---

## 6. Unresolved record counts

| Bucket | Count |
|---|---|
| `unresolved` (protocol-level) | 12 |
| `connection_error` (never queried successfully) | 983 |
| awaiting a real provider response (total) | 995 |

---

## 7. Known limitations

- A bus stand whose name has no matching OSM transit object stays unresolved;
  a settlement centroid is **not** an acceptable substitute.
- Marathi-only names are not auto-transliterated.
- Operator tags are sparse in OSM; most MSRTC stands are not operator-tagged, so
  operator identity is a bonus, not a requirement, for candidacy — but it is
  required to promote PMPML-adjacent Pune infra to MSRTC (which we refuse).
- Ambiguity detection treats same-name/different-location as ambiguous by
  default, which is conservative (favours accuracy over coverage).
