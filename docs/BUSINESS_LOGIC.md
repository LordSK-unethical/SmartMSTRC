# Business Logic (Phase 5)

Authoritative rules live in `backend/app/services/`; Flutter never
reimplements them.

## Routes / stops / services / fares
Thin service delegations over provider contracts, with the documented
conservative semantics: ordered sequences preserved (repeated stops kept),
coordinates labelled verified/provisional/quarantined/unavailable and
quarantined never exposed, geometry always labelled derived/unavailable
(`official_geometry=false`), services/fares are single-date observations
(`operating_days` unknown → null), fares never extrapolated.

## Journey planning (`SearchService`)
- `GET /search` — direct only (legacy contract preserved): boarding stop
  must precede destination in the ordered sequence; service counts computed
  only for returned matches (after sort+slice); `limit` capped by
  `search_max_results`.
- `GET /journeys?legs=1|2` — direct plans first, then one-transfer plans:
  transfer stop served by both routes in valid order, alighting/boarding
  not explicitly forbidden, same route never used twice, candidates capped
  (4,000 pairs examined) with deterministic ordering. No times/fares are
  invented; empty results carry an explanatory note. Verified on real data
  (Baramati→Pune→Nashik) and synthetic PG tests (reverse journeys rejected).

## Trips (state machine)
`scheduled → boarding → departed → completed`, with `breakdown` reachable
from boarding/departed and recoverable to departed, `cancelled` from
scheduled/boarding/breakdown. Invalid transitions → 400 with allowed set.
Creation/transitions: conductor or administrator. DB check constraint mirrors
the status vocabulary.

## Tickets
Priced **only** from an observed fare (by `fare_id`, or route+origin+
destination lookup): `total = adult_fare × adult_count`. No fare → 400, never
an estimate. `payment_status` is permanently `not_integrated` — issuing a
record claims no payment and simulates none. Passengers read/cancel only
their own; staff may read any.

## Occupancy
Conductor-recorded headcounts labelled `observed` (or `estimated` when
derived). Latest-observation endpoint returns the newest record with its
timestamp/source. Neither kind is presented as confirmed seat availability,
and the passenger app shows "unavailable" when no observation exists.
