# Geocoding Error Recovery Report

**Date:** 2026-12-02
**Subject:** Repair of the 995 false `no_match` records left by task-142.

---

## 1. Problem

The task-142 run wrote **995 `no_match` records** that were not geographic
findings. The old pipeline mapped every `requests` exception and every non-200
HTTP response to `no_match`, so a refused connection was indistinguishable from a
real "no such place".

---

## 2. How the false no-matches were identified

Distinguishing genuine no-matches from connection artefacts used several signals,
not a blanket assumption:

1. **Timestamps** — the 995 records were all written during the aborted
   task-142 window; the 5 `success` records pre-date it.
2. **The abort log** — `task-142-aborted.log` shows `hits=5` held constant from
   250 → 1000 records: no new matches were ever produced.
3. **Provider state** — Photon was refusing connections (Errno 111), so no
   `no_match` in that window could be a real provider response.
4. **Entry shape** — the 995 records carried no provider evidence.

Result of the classification pass:

| Class | Count | Action |
|---|---|---|
| Genuine earlier no-matches | 0 | none |
| Failed Photon connection attempts | 995 | reclassified `connection_error` (retryable) |
| Unknown / ambiguous historical | 0 | — |
| Successful matches | 5 | **preserved untouched** |

---

## 3. What the repair did

`reclassify_false_no_matches()`:

- Leaves every `success` record completely untouched.
- Rewrites confirmed connection-related `no_match` records to `connection_error`,
  sets `attempts = 0` and `next_retry_at = null` so they are eligible again, and
  **preserves the original value** under `previous_status` and `original_entry`.
- Leaves a plain `no_match` (provider responded, no acceptable match) as
  `no_match`.

Run result (idempotent — safe to re-run):

```
reclassify: changed=995, untouched_success=5, by_status={'connection_error': 995}
```

---

## 4. Post-recovery cache state

| Status | Count |
|---|---|
| `success` | 5 (legacy, flagged for review) |
| `no_match` | 12 (genuine) |
| `connection_error` | 983 |
| **Total** | **1,000** |

The 12 remaining `no_match` records are genuine: they were produced by a live
Nominatim probe that returned only settlements/boundaries (see
`geographic_matching_quality_report.md`).

`connection_error` = 983 (not 995) because 12 records were subsequently
re-queried during Phase-4 validation and resolved to a definitive provider
response (11 genuine no-match + 1 false positive corrected to no-match).

---

## 5. Phase-4 correctness check on a live sample

15 known stops were re-queried against live Nominatim (sequential, 1.5 s
spacing). Outcome:

| Group | Stops | Result |
|---|---|---|
| Pune-district town-named stands (Daund, Jejuri, Saswad, Narayangaon, Indapur, Nira, Ghodegaon, Alephata, Paud) | 9 | genuine `no_match` — only `place`/`boundary` objects returned |
| KATRAJ | 1 | genuine `no_match` — settlement centroid rejected |
| WALCHANDNAGAR | 1 | corrected false positive → `no_match` |
| Shivajinagar (Pune), Pune Station–Shivneri, Shivajinagar (Nashik) | 3 | genuine `no_match` — irrelevant objects |
| Pune Station | 1 | real `highway=bus_stop` → `low_confidence_candidate` |

No existing verified coordinate was lost; the 5 legacy matches retain their
coordinates (flagged, not deleted).

---

## 6. Guarantees now enforced (proven by tests)

- A network error can never become `no_match`
  (`test_network_error_is_connection_error_not_no_match`).
- HTTP 429 → `rate_limited`; HTTP 5xx → `server_error`; malformed JSON →
  `invalid_response`.
- A genuine empty provider response → `no_match`
  (`test_successful_empty_provider_response_is_no_match`).
- Failed records are retryable; `no_match`/`manual_review` are terminal but not
  permanently blocking.
- Reclassification preserves success records and the original value.

---

## 7. Residual work

- 983 `connection_error` records still need a live re-query once a working
  provider strategy is approved (Nominatim sequential and/or Overpass bulk).
- 5 legacy `success` records need manual verification (see
  `manual_review_required.md`).
