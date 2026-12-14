# Manual Review Required

**Date:** 2026-12-02
**Subject:** Records that must NOT be treated as verified until a human checks
them. Nothing here has been deleted; all coordinates and provenance are
preserved.

---

## 1. Legacy `SRC_PHOTON_OSM` successes (5)

These pre-date the task-142 run and carry no confidence field. They are the "5
successful matches" the previous agent reported. Live re-probe shows at least two
are demonstrably wrong. Each has been flagged in the cache
(`review_required: true`, `review_reason`, `confidence` downgraded to
`low_confidence_candidate`, `coordinate_verification_status =
unverified_legacy_photon_name_match`). **Coordinates were not removed.**

| stop_id | lat, lon | OSM id | Concern |
|---|---|---|---|
| `STOP_KATRAJ_BS` | 18.4536792, 73.8563196 | n/245645249 | **Coordinates are the Katraj `place/suburb` centroid — a settlement, not a bus stop.** Live Nominatim confirms the same coords are `place/suburb`. |
| `STOP_PUNE_STATION_BS` | 18.5276102, 73.8729670 | n/2864314871 | Coordinates coincide with **Pune railway station**. Live probe did find a real `highway=bus_stop` "Pune Station" nearby (18.5271719, 73.8729107) — the legacy point may be the rail station, not the bus stop. |
| `STOP_PIMPRI_CHINCHWAD_BS` | 18.6149624, 73.8162152 | w/242682734 | Verify the object is an **MSRTC** stand, not PMPML/PCMC municipal infrastructure. |
| `STOP_SHIVAJINAGAR_NASHIK_BUS_STAND_BS` | 17.5257978, 73.5229022 | w/189924611 | Verify the OSM object is a bus stand (not a settlement/road/area). |
| `STOP_TALEGAON_BS` | 18.6918766, 74.1341024 | n/8422639017 | Verify object type and operator. |

**Question for review:** is the stop's "verified" status justified by the OSM
object it was matched to? For KATRAJ and PUNE STATION, evidence says **no**.

---

## 2. Corrected false positive (resolved, kept for the record)

| stop_id | Was | Now |
|---|---|---|
| `STOP_WALCHANDNAGAR_BS` | `success`, `confidence=verified`, matched OSM `node/2822533453` "Walchandnagar" mis-classified as a **depot** | `no_match`, `confidence=unresolved`; object is `place/suburb`. Original preserved under `original_entry`. |

No action needed — listed so the correction is auditable.

---

## 3. Candidate requiring verification (1)

| stop_id | OSM object | Confidence |
|---|---|---|
| `STOP_PUNE_STATION_BS` (new probe) | `node/13598402094`, `highway=bus_stop`, "Pune Station" (18.5271719, 73.8729107) | `low_confidence_candidate` — a plausible bus stop near Pune Station; confirm it is the MSRTC stand and not a city/local stop. |

---

## 4. Records awaiting a real provider response (995)

| Bucket | Count | Why review is needed |
|---|---|---|
| `connection_error` | 983 | Never received a valid provider response (task-142 Photon outage). Must be re-queried once the provider strategy is approved. |
| `unresolved` / genuine `no_match` | 12 | Nominatim responded with only settlement/boundary objects; confirm no OSM transit object exists and decide whether manual/field data is needed. |

---

## 5. Handling rules

- Do **not** promote any record above to `verified` without an OSM transit
  object (bus stand / bus stop / platform / depot) at the cited coordinates.
- Do **not** use settlement centroids or railway stations as bus-stop
  coordinates.
- Do **not** delete the flagged records — they are evidence; supersede them with
  a verified entry instead.
- Backups hold the original state: `raw/geographic/geocoded_cache.backup-20261202T1544.json`
  (pre-repair) and `…backup-20261202T103627Z.json` (pre Phase-4).
