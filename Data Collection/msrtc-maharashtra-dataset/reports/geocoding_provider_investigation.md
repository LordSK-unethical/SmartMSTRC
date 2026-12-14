# Hosted Geocoding Provider Investigation (restriction §B7)

Date: 2026-12-02 · Purpose: choose a provider for the ~80% of priority records that the **local**
OSM index cannot resolve, subject to **pricing, rate limits, licensing, and storage/redistribution rights**.

> The requirement is a **permanent, redistributable dataset**, so the decisive question is not price
> but **whether caching/storing/redistributing the result is permitted**.

---

## 1. Decision criteria

1. Permanent storage of returned coordinates.
2. Right to include the coordinates in a redistributable dataset.
3. Free-tier volume vs. the ≈4,100-record remainder.
4. Rate limits (req/s) at our concurrency.
5. Attribution obligations.
6. Data provenance (OSM-derived vs. proprietary).

---

## 2. Comparison

| Provider | Free tier | Rate limit | Permanent storage | Redistribution | Attribution | Verdict |
|---|---|---|---|---|---|---|
| **Nominatim (public server)** | free | **1 req/s**, no bulk | cache required | — | © OpenStreetMap contributors | **individual lookups only**; not for statewide batch |
| **OpenCage** | 2,500 req/day (soft) | documented polite limits | **yes, explicitly; even after cancelling** | open-data based | © OpenStreetMap contributors | **Recommended** for a redistributable dataset |
| **Geoapify** | 3,000 credits/day (1 credit = 1 geocode) | 50 req/s geocoding | yes | **yes, explicitly permitted** | required (OpenStreetMap etc.) | **Recommended**; highest concurrency |
| **LocationIQ** | 5,000 req/day | 2 req/s | paid plans: "store forever"; **free: 48-hour cache only** | restricted on free | required | Not suitable on free tier |
| **Google Geocoding API** | pay-as-you-go credit | high | **max 30 days** for lat/lng; `place_id` indefinite | **not permitted** (no export/redistribution) | required | **Rejected** — incompatible with a permanent dataset |

---

## 3. Detail and sources

### Nominatim (public instance)
Usage policy caps the public server at ~1 request/second, forbids bulk/systematic geocoding
(e.g. grids of queries), requires caching and a valid identifying `User-Agent`/Referer, and forbids
resale. **Consequence:** permitted only for a small, policy-compliant set of individual lookups —
consistent with restriction §B ("Nominatim may be used only for a small, policy-compliant set of
individual lookups"). It must **not** be used for the 5,173-record batch.
Source: OpenStreetMap Foundation, *Nominatim Usage Policy* — https://operations.osmfoundation.org/policies/nominatim/

### OpenCage
Free trial 2,500 requests/day (limits are "soft"); documentation states results may be cached/stored
**permanently, including after you stop being a customer**, with no separate "temporary vs. permanent"
storage tier. Built on open data; OSM attribution guidance provided.
Sources: https://opencagedata.com/pricing · https://opencagedata.com/api · https://opencagedata.com/faq

### Geoapify
Free plan 3,000 credits/day (1 geocoding request = 1 credit); geocoding API allows up to ~50 req/s.
Terms are explicitly permissive: results may be **cached, stored and (in many cases) redistributed**,
expressly supporting building a reusable address database.
Sources: https://www.geoapify.com/geocoding-api/ · https://www.geoapify.com/pricing/ · https://www.geoapify.com/

### LocationIQ
Free plan 5,000 requests/day at 2 req/s, attribution required; **"If you have a free account, you can
cache API request-response pairs for up to 48 hours"**, whereas paid customers "can store response data
forever". The 48-hour cap makes the free tier unusable for a permanent dataset.
Sources: https://locationiq.com/pricing · https://locationiq.com/geocoding

### Google Maps Platform (Geocoding API)
Latitude/longitude may be cached **only up to 30 consecutive calendar days**, after which they must be
deleted; `place_id` may be stored indefinitely; content may **not** be exported, extracted, or
redistributed outside the Services. Incompatible with our permanent, redistributable dataset — **rejected**.
Source: https://developers.google.com/maps/documentation/geocoding/policies

---

## 4. Recommendation (pending approval)

1. Run the **statewide local OSM matching first** (no network, no licence impact); only the unresolved
   remainder needs a provider.
2. For that remainder, use **Geoapify (preferred: redistribution + 50 req/s)** or **OpenCage
   (permanent storage, 2,500/day)**. Both permit the storage/redistribution we require; choose on the
   free-tier volume vs. desired speed.
3. **Do not** use the public Nominatim server for the batch, and **do not** use Google for any stored data.
4. Record attribution **© OpenStreetMap contributors, ODbL 1.0** on every OSM/provider-derived coordinate.
5. Confirm the chosen provider's **current** Terms of Service before the first paid/bulk call — terms
   change; the figures above were captured 2026-12-02.
