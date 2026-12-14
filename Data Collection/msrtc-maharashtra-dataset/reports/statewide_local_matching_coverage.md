# Statewide Local OSM Matching — District-wise Coverage Report

Run `20261202T111523Z` · source **local Maharashtra OSM extract** (`raw/geographic/osm_features_local.json`, 5,454 features + 494 relations) · **network: none** · results file `raw/geographic/local_osm_matches.json`.

Targets **5,173** = 4,895 priority stops (no coordinate — route endpoints, complete_verified-route stops, bus stations) + 278 depots. Matcher: the un-weakened `match_stop_against_features`.

> ⚠️ **QA caveat.** An audit of the 179 `verified` matches (see `raw/geographic/local_matching_fp_audit.json`) found **47 confirmed false positives (26.3%)**. They are excluded from any usable-coordinate count below. Root cause: the tokenizer is ASCII-only, so depot/bus-station names of the form *"District - <Devanagari town>"* (e.g. `Beed - परळी` = Parli depot) collapse to the district token and match the **district-HQ** stand. Dashboard figures below are the *raw* matcher output; the corrected totals appear in the final report.

Legend — **V**=verified, **H**=high candidate, **L**=low candidate, **MR**=manual review (ambiguous, held), **NM**=no-match, **rate**=success/targets.

| District | Targets | Success | V | H | L | MR | No-match | Rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| UNKNOWN | 1999 | 131 | 57 | 55 | 19 | 125 | 1743 | 6.6% |
| Pune | 185 | 20 | 14 | 6 | 0 | 11 | 154 | 10.8% |
| Yavatmal | 75 | 17 | 1 | 1 | 15 | 0 | 58 | 22.7% |
| Nagpur | 62 | 15 | 15 | 0 | 0 | 1 | 46 | 24.2% |
| Satara | 162 | 12 | 9 | 2 | 1 | 5 | 145 | 7.4% |
| Beed | 93 | 12 | 12 | 0 | 0 | 1 | 80 | 12.9% |
| Mumbai City | 48 | 12 | 6 | 6 | 0 | 10 | 26 | 25.0% |
| Wardha | 52 | 11 | 10 | 0 | 1 | 0 | 41 | 21.2% |
| Parbhani | 34 | 11 | 10 | 0 | 1 | 0 | 23 | 32.4% |
| Ratnagiri | 292 | 9 | 7 | 1 | 1 | 4 | 279 | 3.1% |
| Solapur | 141 | 8 | 6 | 1 | 1 | 1 | 132 | 5.7% |
| Thane | 75 | 8 | 4 | 4 | 0 | 12 | 55 | 10.7% |
| Kolhapur | 231 | 6 | 5 | 0 | 1 | 2 | 223 | 2.6% |
| Sangli | 81 | 6 | 5 | 1 | 0 | 1 | 74 | 7.4% |
| Palghar | 68 | 6 | 5 | 1 | 0 | 2 | 60 | 8.8% |
| Mumbai Suburban | 34 | 6 | 0 | 5 | 1 | 0 | 28 | 17.6% |
| Gadchiroli | 30 | 5 | 4 | 1 | 0 | 0 | 25 | 16.7% |
| Raigad | 200 | 2 | 2 | 0 | 0 | 5 | 193 | 1.0% |
| Sindhudurg | 31 | 2 | 2 | 0 | 0 | 1 | 28 | 6.5% |
| Hingoli | 19 | 2 | 2 | 0 | 0 | 0 | 17 | 10.5% |
| Nashik | 131 | 1 | 0 | 1 | 0 | 39 | 91 | 0.8% |
| Ahilyanagar | 128 | 1 | 0 | 0 | 1 | 5 | 122 | 0.8% |
| Dharashiv | 49 | 1 | 1 | 0 | 0 | 0 | 48 | 2.0% |
| Nandurbar | 26 | 1 | 1 | 0 | 0 | 1 | 24 | 3.8% |
| Gondia | 18 | 1 | 1 | 0 | 0 | 0 | 17 | 5.6% |
| Amravati | 169 | 0 | 0 | 0 | 0 | 1 | 168 | 0.0% |
| Chhatrapati Sambhajinagar | 130 | 0 | 0 | 0 | 0 | 13 | 117 | 0.0% |
| Dhule | 76 | 0 | 0 | 0 | 0 | 2 | 74 | 0.0% |
| Chandrapur | 75 | 0 | 0 | 0 | 0 | 20 | 55 | 0.0% |
| Jalgaon | 70 | 0 | 0 | 0 | 0 | 0 | 70 | 0.0% |
| Buldhana | 66 | 0 | 0 | 0 | 0 | 1 | 65 | 0.0% |
| Akola | 61 | 0 | 0 | 0 | 0 | 20 | 41 | 0.0% |
| Jalna | 43 | 0 | 0 | 0 | 0 | 0 | 43 | 0.0% |
| Latur | 43 | 0 | 0 | 0 | 0 | 13 | 30 | 0.0% |
| Nanded | 38 | 0 | 0 | 0 | 0 | 10 | 28 | 0.0% |
| Washim | 29 | 0 | 0 | 0 | 0 | 4 | 25 | 0.0% |
| Bhandara | 23 | 0 | 0 | 0 | 0 | 0 | 23 | 0.0% |
| Telangana | 19 | 0 | 0 | 0 | 0 | 1 | 18 | 0.0% |
| Guj | 18 | 0 | 0 | 0 | 0 | 0 | 18 | 0.0% |
| Mp | 18 | 0 | 0 | 0 | 0 | 0 | 18 | 0.0% |
| Kar | 11 | 0 | 0 | 0 | 0 | 0 | 11 | 0.0% |
| Chattisgarh | 5 | 0 | 0 | 0 | 0 | 0 | 5 | 0.0% |
| Goa | 3 | 0 | 0 | 0 | 0 | 0 | 3 | 0.0% |
| Burhanpur | 2 | 0 | 0 | 0 | 0 | 0 | 2 | 0.0% |
| Kumuram Bheem Asifabad | 2 | 0 | 0 | 0 | 0 | 0 | 2 | 0.0% |
| Mancherial | 2 | 0 | 0 | 0 | 0 | 0 | 2 | 0.0% |
| औरंगाबाद | 2 | 0 | 0 | 0 | 0 | 2 | 0 | 0.0% |
| सोलापुर | 2 | 0 | 0 | 0 | 0 | 2 | 0 | 0.0% |
| Betul | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0.0% |
| Karimnagar | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0.0% |
| **TOTAL** | **5,173** | **306** | **179** | **85** | **42** | **315** | **4552** | **5.9%** |

Districts represented: **50** — with ≥1 match: **25**, zero-match: **25**. The `UNKNOWN` row is stops whose `district` field is null (1999 targets, 131 matches).

Highest-verified districts: UNKNOWN (57), Nagpur (15), Pune (14), Beed (12), Wardha (10), Parbhani (10), Satara (9), Ratnagiri (7).

