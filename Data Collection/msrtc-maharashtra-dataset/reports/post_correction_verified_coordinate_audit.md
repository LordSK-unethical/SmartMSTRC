# MSRTC — Post-Correction Verified Coordinate Audit

- Generated: `2026-12-02T12:52:08.980428+00:00`
- Scope: **isolated, read-only QA audit** of the corrected local-matching outputs.
- No network. No geocoding. No OSRM. No change to any match, coordinate, district label or app code.
- Inputs (read-only): `raw/geographic/local_osm_matches.json` (original), `raw/geographic/local_osm_matches_corrected.json` (corrected), `raw/geographic/local_matching_fp_audit.json`, `json/stops.json`, `json/depots.json`, `json/routes.json`, `json/route_stops.json`, `raw/geographic/osm_features_local.json`, `raw/geographic/osrm_route_cache.json`, `raw/geographic/osrm_route_cache_corrected.json`.
- Additive audit outputs produced by this audit (new files; nothing overwritten):
  - `raw/geographic/verified_matches_audit.json`
  - `raw/geographic/district_classification.json`
  - `raw/geographic/route_eligibility_corrected.json`

## 1. Classification changes — complete before/after delta (all 5,173 records)

Every one of the 5,173 target records (4,895 priority stops + 278 depots) was reconciled original vs corrected, on both the **status** and the **confidence** axis.

| Delta measure | Count |
|---|---|
| records compared | 5173 |
| newly promoted **to** `verified` | 117 |
| demoted **from** `verified` | 112 |
| matched OSM object changed | 423 |
| coordinates changed | 423 |
| newly promoted from `unresolved`/`ambiguous` (to any matched class) | 211 |
| still `verified`, same object | 67 |

**Demotions from `verified` — destination class**

| demoted to | count |
|---|---|
| unresolved | 73 |
| ambiguous | 37 |
| low_confidence_candidate | 2 |

**New promotions to `verified` — origin class**

| promoted from | count |
|---|---|
| unresolved | 112 |
| ambiguous | 5 |

### Why `verified` rose 179 → 184 despite quarantining 47 false positives

The headline total is a **net** figure that hides three large, opposing movements:

- **+117 newly promoted to `verified`** — records the corrected Devanagari-aware tokenizer could now match (the old ASCII-only matcher could not see Marathi spellings).
- **−47 confirmed false positives removed** from `verified` (all 47 are in the FP audit; 0 remain `verified`, 0 remain `high`, none still point at the audited object).
- **−65 legitimate demotions** (part of the 112 demotions): matches that were `verified` before but are no longer strictly valid under the corrected rules (e.g. district-gazetteer / district-HQ-conflict rules).

Net = 117 − 47 − 65 = **+5 → 179 + 5 = 184**. No verification rule was weakened to lift the count; the increase is entirely the corrected tokenizer now *seeing* Marathi names, partially offset by stricter district rules and the FP quarantine.

> ⚠️ **Important caveat surfaced by §2:** of the 117 new promotions, **20 are geometrically inconsistent** with their target district (they matched a same-named place in the *wrong* district). The net +5 therefore overstates the genuine gain. See §2.3.

## 2. Audit of all 184 verified matches

The full, per-record audit of all 184 verified matches is written to **`raw/geographic/verified_matches_audit.json`** (fields: stop_id, original name, matched OSM name, OSM type+id, lat/lon, facility type, target district, matched locality, name-matching evidence, district-matching evidence, source provenance, confidence rationale, flags). It reproduces the table in §2.5 below. **Nothing here changes any match.**

### 2.1 Flag summary

| flag | count |
|---|---|
| coordinate_inconsistent_with_target_district | 23 |
| nearby_names_other_district | 18 |
| non_maharashtra_district | 1 |

Union of flagged records: **39 of 184** (the flags overlap; e.g. a Khardi record is both a name-collision hint and a coordinate outlier).

### 2.2 `nearby_names_other_district` (18) — largely benign heuristic artifacts

This flag fires when a named OSM feature ≤3 km away happens to contain a **token** of another Maharashtra district. Inspection shows **most of the 18 are artifacts of generic / honorific tokens**, not real district conflicts:

- *Generic token `CITY`* (from district name “Mumbai City”): “Maruti Mandir **City** bus stop”, “Sitabuldi **City** Bus Stand”, “**City** Light Cinema”, “**City** Post”, “Tapovan **City** Bus Depot”, “Khopoli **City** Bus Terminal”, “Bus Stand **City** Bus”.
- *Honorific token `CHHATRAPATI`* (from “Chhatrapati Sambhajinagar”): “**Chhatrapati** Shivaji Maharaj Chowk / Statue”.
- *Highway/road names containing a place token*: “**Mumbai**-Agra Road” (NH-3, runs through many districts), “**Nashik** phata” (a locality *inside* Pimpri-Chinchwad, Pune).

**Conclusion:** the `nearby_names_other_district` flag, as implemented, is **not evidence of a bad match** and should be treated as informational only. It is reported for transparency and is **not** counted as a true positive. (Recommendation for a later task — *not done here* — would be to exclude generic tokens such as CITY and honorifics such as CHHATRAPATI from the district token set.)

### 2.3 `coordinate_inconsistent_with_target_district` (23) — **material findings**

Independent geometric check (district-headquarters distance, curated locally, no network): a verified coordinate is flagged when it is **>150 km from its own district HQ**, or **>100 km away and clearly closer to a different district's HQ**. Maharashtra districts are far smaller than these distances, so a verified coordinate that far from its claimed district cannot be that facility. Each of these matched a **same-named place in the wrong district**.

Provenance of these 23: **20 were newly promoted by the correction (18 from `unresolved`, 2 from `ambiguous`); 3 were already `verified` before** and were not caught by the FP audit. This is a *new* false-positive class the correction introduced, plus 3 pre-existing misses.

| stop_id | target district | original name | matched OSM name | OSM id | matched lat,lon | km from own HQ | closer to | was (orig) |
|---|---|---|---|---|---|---|---|---|
| DEPOT_PUNE_TALEGAON | Pune | Talegaon Depot | Talegaon | node/1632586987 | 21.1057,78.2028 | 537.9 | Amravati (50.6) | ambiguous |
| STOP_NP_30828_TALEGAON_RLY_STN | Pune | TALEGAON RLY. STN. | Talegaon | node/1632586987 | 21.1057,78.2028 | 537.9 | Amravati (50.6) | unresolved |
| STOP_TALEGAON_BS | Pune | Talegaon | Talegaon | node/1632586987 | 21.1057,78.2028 | 537.9 | Amravati (50.6) | ambiguous |
| STOP_NP_34027_PRIMARY_HEALTH_CENTRE | Sangli | PRIMARY HEALTH CENTRE | Primary Health Centre, Agar | node/7655922216 | 20.8198,76.9520 | 506.8 | Akola (14.5) | verified |
| STOP_NP_8470_AMBOLI | Sindhudurg | AMBOLI | amboli | node/3026704800 | 20.0475,72.9187 | 443.9 | Palghar (42.2) | unresolved |
| STOP_NP_87890_LONI | Yavatmal | LONI | Loni Bus Stand | node/3679865419 | 19.5777,74.4683 | 392.1 | Ahilyanagar (61.2) | unresolved |
| STOP_NP_29331_LONI | Amravati | LONI | Loni Bus Stand | node/3679865419 | 19.5777,74.4683 | 374.2 | Ahilyanagar (61.2) | unresolved |
| STOP_NP_39248_KHANDALA | Chhatrapati Sambhajinagar | KHANDALA | Khandala | way/1068993941 | 17.2364,73.2692 | 366.0 | Ratnagiri (27.1) | unresolved |
| STOP_NP_43806_KHARDI | Solapur | KHARDI | Khardi Bus Stop | way/388843845 | 19.5858,73.3883 | 341.0 | Thane (59.3) | unresolved |
| STOP_NP_47565_KHARDI | Solapur | KHARDI | Khardi Bus Stop | way/388843845 | 19.5858,73.3883 | 341.0 | Thane (59.3) | unresolved |
| STOP_NP_33329_SHIVAJI_NAGAR | Sangli | SHIVAJI NAGAR | Shivaji Nagar Bus Depot | way/395230147 | 19.0660,72.9291 | 301.9 | Mumbai Suburban (8.2) | unresolved |
| STOP_NP_55016_JAMB | Buldhana | JAMB. | Jamb | node/2070578569 | 20.6174,78.9314 | 286.1 | Wardha (37.1) | unresolved |
| STOP_NP_22773_MALEGAON | Washim | MALEGAON | Malegaon Bus Depot | node/2202914276 | 20.5547,74.5346 | 275.4 | Dhule (46.2) | unresolved |
| STOP_NP_26880_MALEGAON | Washim | MALEGAON | Malegaon Bus Depot | node/2202914276 | 20.5547,74.5346 | 275.4 | Dhule (46.2) | unresolved |
| STOP_NP_45725_SELU | Wardha | SELU | Selu Bus Stand | way/1162006902 | 19.4515,76.4326 | 268.4 | Parbhani (41.2) | verified |
| STOP_NP_17097_KHANDALA | Ahilyanagar | KHANDALA | Khandala | way/1068993941 | 17.2364,73.2692 | 259.1 | Ratnagiri (27.1) | unresolved |
| STOP_NP_22197_KHANDALA | Ahilyanagar | KHANDALA | Khandala | way/1068993941 | 17.2364,73.2692 | 259.1 | Ratnagiri (27.1) | unresolved |
| STOP_NP_11172_SHIVAJI_NAGAR | Ratnagiri | SHIVAJI NAGAR | Shivaji Nagar Bus Depot | way/395230147 | 19.0660,72.9291 | 233.7 | Mumbai Suburban (8.2) | unresolved |
| STOP_NP_16994_CHIKHLI | Ahilyanagar | CHIKHLI | Chikhli | way/1246963198 | 20.3466,76.2606 | 210.8 | Buldhana (21.8) | unresolved |
| STOP_NP_19070_WADALA | Ahilyanagar | WADALA | Wadala Depot | node/1640942358 | 19.0148,72.8524 | 199.4 | Mumbai City (8.6) | unresolved |
| STOP_NP_16416_PALI | Ratnagiri | PALI | Pali ST Stand | way/1456452358 | 18.5405,73.2179 | 172.1 | Raigad (38.1) | unresolved |
| STOP_NP_42504_NATEPUTE | Solapur | NATEPUTE | Natepute ST Stand | way/823760104 | 17.9021,74.7522 | 125.1 | Satara (81.5) | unresolved |
| DEPOT_PUNE_SHIVAJIN | Pune | Shivajinagar Depot | Shivajinagar Bus Stand | way/189924611 | 17.5256,73.5229 | 116.1 | Satara (55.3) | verified |

Worked example — **`DEPOT_PUNE_SHIVAJIN`** (“Shivajinagar Depot”, district **Pune**) matched `way/189924611` “Shivajinagar Bus Stand” at `17.5256, 73.5229`. That point is ~0.8 km from the OSM nodes **“Chiplun”** and **“Chiplun Bus Stand”** (i.e. in **Ratnagiri** district) and ~112 km from Pune's Shivajinagar. The matched object is genuinely tagged MSRTC, but it is not the Pune depot — the coordinate is in the wrong district. **Flagged, not changed.**

⚠️ These 23 remain `verified` in the corrected file and therefore **currently count toward route eligibility** (§5). They are flagged for the human reviewer; no automatic change was made.

### 2.4 `non_maharashtra_district` (1)

- `STOP_NP_74102_SANKESHWAR` — “SANKESHWAR” matched OSM “Sankeshwar Bus stand” (`way/1019349499`), district `Kar` (=Karnataka). The *match* is plausibly correct (Sankeshwar is a town in Belagavi, Karnataka, served by MSRTC interstate services); the issue is the **district label** being a non-Maharashtra value, handled in §4.

### 2.5 Full per-record table (184 verified)

Name evidence `=`: exact distinctive-token set equality across a name variant. District-ev kind: `ID` = internal-dataset gazetteer attests token in own district; `ID!` = attested only outside own district; `uns` = unsupported (label only).

| stop_id | original name | matched OSM | OSM id | lat | lon | facility | district | locality | name-ev | dist-ev | provider | flags |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DEPOT_KOLHAPUR_KAGAL | Kagal | Kagal Msrtc Bus Stand | way/917520141 | 16.5792 | 74.3129 | depot | Kolhapur | Kagal Bus Stop | exact | ID | osm_pbf_local | ok |
| DEPOT_KOLHAPUR_KOLHAPUR | Kolhapur | Kolhapur Central Bus Stand | way/433843059 | 16.7034 | 74.2433 | depot | Kolhapur | Depot | exact | ID | osm_pbf_local | ok |
| DEPOT_MUMBAI_MUMBAI | Mumbai | Mumbai Central Bus Station | way/49685673 | 18.9693 | 72.8220 | depot | Mumbai City | BST buses | exact | ID | osm_pbf_local | ok |
| DEPOT_MUMBAI_URAN | Uran | Uran ST Depot | node/4585486002 | 18.8734 | 72.9406 | depot | Mumbai City | Depot | exact | ID | osm_pbf_local | ok |
| DEPOT_PALGHAR_NALASOPARA | Nalasopara | Nalasopara | way/431447437 | 19.4174 | 72.8174 | depot | Palghar | Depot | exact | uns | osm_pbf_local | ok |
| DEPOT_PALGHAR_PALGHAR | Palghar | Palghar bus depot | node/13007875523 | 19.7041 | 72.7696 | depot | Palghar | Palghar bus stand | exact | ID | osm_pbf_local | ok |
| DEPOT_PALGHAR_VASAI | Vasai | Vasai | way/439559691 | 19.3445 | 72.8057 | depot | Palghar | Bus Depot | exact | ID | osm_pbf_local | ok |
| DEPOT_PUNE_BARAMATI | Baramati Depot | Baramati Bus Stand | way/222604212 | 18.1455 | 74.5754 | depot | Pune | Baramati Bus Stand | exact | ID | osm_pbf_local | ok |
| DEPOT_PUNE_BARAMATI_MIDC | Baramati MIDC Depot | Baramati Bus Stand | way/222604212 | 18.1455 | 74.5754 | depot | Pune | Baramati Bus Stand | exact | ID | osm_pbf_local | ok |
| DEPOT_PUNE_INDAPUR | Indapur Depot | Indapur MSRTC Bus Stand | way/1452021203 | 18.1168 | 75.0284 | depot | Pune | — | exact | ID | osm_pbf_local | ok |
| DEPOT_PUNE_MANCHAR | Manchar Depot | Manchar ST Stand | node/2383665107 | 19.0011 | 73.9440 | depot | Pune | — | exact | ID | osm_pbf_local | ok |
| DEPOT_PUNE_PIMPRI_CHINCHWAD | Pimpri - Chinchwad Depot | Pimpri-Chinchwad Bus Stand | way/242682734 | 18.6155 | 73.8161 | depot | Pune | Vallabh Nagar Bus Stop | exact | ID | osm_pbf_local | near |
| DEPOT_PUNE_SASWAD | Saswad Depot | Saswad ST Stand | way/823069798 | 18.3508 | 74.0294 | depot | Pune | MSRTC Bus Station | exact | ID | osm_pbf_local | ok |
| DEPOT_PUNE_SHIVAJIN | Shivajinagar Depot | Shivajinagar Bus Stand | way/189924611 | 17.5256 | 73.5229 | depot | Pune | Chiplun | exact | ID | osm_pbf_local | coord! |
| DEPOT_PUNE_TALEGAON | Talegaon Depot | Talegaon | node/1632586987 | 21.1057 | 78.2028 | depot | Pune | — | exact | ID | osm_pbf_local | coord! |
| DEPOT_RAIGAD_ALIBAG | Alibag | Alibag Bus Station | way/1001495911 | 18.6475 | 72.8750 | depot | Raigad | — | exact | ID | osm_pbf_local | ok |
| DEPOT_RAIGAD_MANGAON | Mangaon | Mangaon Bus Station | node/4306123992 | 18.2393 | 73.2807 | depot | Raigad | — | exact | ID | osm_pbf_local | ok |
| DEPOT_RATNAGIRI_DAPOLI | Dapoli | Dapoli ST | way/177239295 | 17.7569 | 73.1913 | depot | Ratnagiri | — | exact | ID | osm_pbf_local | ok |
| DEPOT_RATNAGIRI_GUH | Guhagar | Guhagar Bus Station | way/257603884 | 17.4830 | 73.1916 | depot | Ratnagiri | Khatu Masale | exact | ID | osm_pbf_local | ok |
| DEPOT_RATNAGIRI_KHED | Khed | Khed ST Bus Stand | node/12828376622 | 17.7195 | 73.3979 | depot | Ratnagiri | — | exact | ID | osm_pbf_local | ok |
| DEPOT_RATNAGIRI_RATNAGIRI | Ratnagiri | Ratnagiri Bus Depot | node/9794474590 | 16.9916 | 73.2888 | depot | Ratnagiri | Gita Bhavan | exact | ID | osm_pbf_local | near |
| DEPOT_SANGLI_ISLAMPUR | Islampur | Islampur Bus Station | way/1202248195 | 17.0462 | 74.2603 | depot | Sangli | Ashta naka | exact | ID | osm_pbf_local | ok |
| DEPOT_SANGLI_SANGLI | Sangli | Sangli Bus Stand | way/231692403 | 16.8530 | 74.5631 | depot | Sangli | Workshop Laboratory No. 2 | exact | uns | osm_pbf_local | ok |
| DEPOT_SANGLI_SHIRALA | Shirala | SHIRALA BUS STAND | node/4376876114 | 16.9903 | 74.1421 | depot | Sangli | — | exact | ID | osm_pbf_local | ok |
| DEPOT_SATARA_PHALTAN | Phaltan | Phaltan ST Stand | way/823768564 | 17.9910 | 74.4374 | depot | Satara | — | exact | ID | osm_pbf_local | ok |
| DEPOT_SATARA_SATARA | Satara | Satara MSRTC Bus Stand | way/1216451966 | 17.6929 | 74.0046 | depot | Satara | Main Bus Stand, Satara | exact | ID | osm_pbf_local | ok |
| DEPOT_SATARA_WAI | Wai | Wai ST Stand | node/5994707290 | 17.9497 | 73.8836 | depot | Satara | ST Stand Depot | exact | ID | osm_pbf_local | ok |
| DEPOT_SINDHUDURG_VENGURLA | Vengurla | Vengurla Bus Stand | way/1426431242 | 15.8559 | 73.6329 | depot | Sindhudurg | — | exact | ID | osm_pbf_local | ok |
| DEPOT_SOLAPUR_AKKALKOT | Akkalkot | Akkalkot Bus Stand | way/1079842608 | 17.5268 | 76.2037 | depot | Solapur | — | exact | ID | osm_pbf_local | ok |
| DEPOT_SOLAPUR_MANGALWEDHA | Mangalwedha | Mangalwedha  Bus Station | node/10603315160 | 17.5158 | 75.4461 | depot | Solapur | — | exact | ID | osm_pbf_local | ok |
| DEPOT_SOLAPUR_SOLAPUR | Solapur | solapur Bus Stand | way/1079839425 | 17.6809 | 75.8981 | depot | Solapur | Shivaji Maharaj Chowk | exact | ID | osm_pbf_local | ok |
| DEPOT_THANE_BHIWANDI | Bhiwandi | Bhiwandi ST Stand | way/1079706850 | 19.3026 | 73.0654 | depot | Thane | Bhiwandi ST Bus Stand | exact | ID | osm_pbf_local | near |
| DEPOT_THANE_KALYAN | Kalyan | Kalyan Bus Stand | node/630755945 | 19.2364 | 73.1304 | depot | Thane | Vitthalwadi | exact | ID | osm_pbf_local | ok |
| DEPOT_THANE_MURBAD | Murbad | Murbad | way/638820832 | 19.2579 | 73.3898 | depot | Thane | Bus Depot | exact | ID | osm_pbf_local | ok |
| STOP_BSD_KOLHAPUR_KOLHAPUR_MAIN_STATION | Kolhapur Main Station | Kolhapur Central Bus Stand | way/433843059 | 16.7034 | 74.2433 | bus_station | Kolhapur | Depot | exact | ID | osm_pbf_local | ok |
| STOP_BSD_MUMBAI_MUMBAI_CENTRAL_AGAR | Mumbai Central Agar | Mumbai Central Bus Station | way/49685673 | 18.9693 | 72.8220 | bus_station | Mumbai City | BST buses | exact | ID | osm_pbf_local | ok |
| STOP_BSD_MUMBAI_URAN | Uran | Uran ST Depot | node/4585486002 | 18.8734 | 72.9406 | bus_station | Mumbai City | Depot | exact | ID | osm_pbf_local | ok |
| STOP_BSD_MUMBAI_VASHI_HIGHWAY | Vashi highway | Vashi Highway | way/1080713426 | 19.0684 | 72.9963 | bus_station | Mumbai City | Vashi | exact | uns | osm_pbf_local | ok |
| STOP_BSD_MUMBAI_VASHI_SECTOR_9 | Vashi Sector 9 | Vashi Sector-6 Bus Depot | way/574007908 | 19.0705 | 72.9871 | bus_station | Mumbai City | Vashi Gaon | exact | uns | osm_pbf_local | ok |
| STOP_BSD_SANGLI_ISLAMPUR | Islampur | Islampur Bus Station | way/1202248195 | 17.0462 | 74.2603 | bus_station | Sangli | Ashta naka | exact | ID | osm_pbf_local | ok |
| STOP_BSD_SATARA_SATARA_MAIN_STATION | Satara Main Station' | Satara MSRTC Bus Stand | way/1216451966 | 17.6929 | 74.0046 | bus_station | Satara | Main Bus Stand, Satara | exact | ID | osm_pbf_local | ok |
| STOP_BSD_SINDHUDURG_VENGURLA | Vengurla | Vengurla Bus Stand | way/1426431242 | 15.8559 | 73.6329 | bus_station | Sindhudurg | — | exact | ID | osm_pbf_local | ok |
| STOP_BSD_SOLAPUR_MANGALWEDHA | Mangalwedha | Mangalwedha  Bus Station | node/10603315160 | 17.5158 | 75.4461 | bus_station | Solapur | — | exact | ID | osm_pbf_local | ok |
| STOP_BSD_THANE_BHIWANDI | Bhiwandi | Bhiwandi ST Stand | way/1079706850 | 19.3026 | 73.0654 | bus_station | Thane | Bhiwandi ST Bus Stand | exact | ID | osm_pbf_local | near |
| STOP_INDAPUR_BS | Indapur | Indapur MSRTC Bus Stand | way/1452021203 | 18.1168 | 75.0284 | bus_station | Pune | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_11172_SHIVAJI_NAGAR | SHIVAJI NAGAR | Shivaji Nagar Bus Depot | way/395230147 | 19.0660 | 72.9291 | bus_station | Ratnagiri | Shivaji Nagar BEST Bus Depot | exact | uns | osm_pbf_local | coord! |
| STOP_NP_11572_DAPOLI | DAPOLI | Dapoli ST | way/177239295 | 17.7569 | 73.1913 | bus_stand | Ratnagiri | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_12363_GUHAGAR | GUHAGAR | Guhagar Bus Station | way/257603884 | 17.4830 | 73.1916 | bus_station | Ratnagiri | Khatu Masale | exact | ID | osm_pbf_local | ok |
| STOP_NP_1428_POLADPUR | POLADPUR | Poladpur Bus station | way/1545029078 | 17.9832 | 73.4654 | bus_stand | Raigad | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_15808_GANPATIPULE | GANPATIPULE | Ganpatipule MSRTC Bus Stand | node/6240046988 | 17.1507 | 73.2714 | bus_stand | Ratnagiri | Nevre Phata MSRTC Bus Stop | exact | uns | osm_pbf_local | ok |
| STOP_NP_16416_PALI | PALI | Pali ST Stand | way/1456452358 | 18.5405 | 73.2179 | bus_stand | Ratnagiri | — | exact | uns | osm_pbf_local | coord! |
| STOP_NP_16522_PAWAS | PAWAS | Pawas | node/9794519919 | 16.8737 | 73.3218 | bus_stand | Ratnagiri | Golap Nridgey | exact | uns | osm_pbf_local | ok |
| STOP_NP_16597_RATNAGIRI_RLY_STN | RATNAGIRI RLY. STN. | Ratnagiri Bus Depot | node/9794474590 | 16.9916 | 73.2888 | bus_station | Ratnagiri | Gita Bhavan | exact | ID | osm_pbf_local | near |
| STOP_NP_16599_RATNAGIRI | RATNAGIRI | Ratnagiri Bus Depot | node/9794474590 | 16.9916 | 73.2888 | bus_stand | Ratnagiri | Gita Bhavan | exact | ID | osm_pbf_local | near |
| STOP_NP_16994_CHIKHLI | CHIKHLI | Chikhli | way/1246963198 | 20.3466 | 76.2606 | bus_stand | Ahilyanagar | — | exact | uns | osm_pbf_local | coord! |
| STOP_NP_17097_KHANDALA | KHANDALA | Khandala | way/1068993941 | 17.2364 | 73.2692 | bus_stand | Ahilyanagar | Khandala | exact | uns | osm_pbf_local | coord! |
| STOP_NP_17330_TARAKPUR | TARAKPUR | Tarakpur Bus Stand | way/260916326 | 19.1066 | 74.7403 | bus_stand | Ahilyanagar | AC Depot | exact | uns | osm_pbf_local | ok |
| STOP_NP_17_ALIBAG | ALIBAG | Alibag Bus Station | way/1001495911 | 18.6475 | 72.8750 | bus_stand | Raigad | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_19070_WADALA | WADALA | Wadala Depot | node/1640942358 | 19.0148 | 72.8524 | bus_stand | Ahilyanagar | Wadala Depot | exact | uns | osm_pbf_local | near,coord! |
| STOP_NP_19426_SUPA | SUPA | Supa Bus Station | node/9816864805 | 18.3375 | 74.3797 | bus_stand | Ahilyanagar | — | exact | uns | osm_pbf_local | ok |
| STOP_NP_19910_AKKALKOT | AKKALKOT | Akkalkot Bus Stand | way/1079842608 | 17.5268 | 76.2037 | bus_stand | Solapur | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_20549_LONI | LONI | Loni Bus Stand | node/3679865419 | 19.5777 | 74.4683 | bus_stand | Ahilyanagar | ITI Bus Stop | exact | uns | osm_pbf_local | ok |
| STOP_NP_20550_LONI_I_T_I | LONI I.T.I. | Loni Bus Stand | node/3679865419 | 19.5777 | 74.4683 | bus_stand | Ahilyanagar | ITI Bus Stop | exact | uns | osm_pbf_local | ok |
| STOP_NP_20618_SHIRDI | SHIRDI | Shirdi Bus Stand | node/1806196323 | 19.7630 | 74.4767 | bus_stand | Ahilyanagar | — | exact | uns | osm_pbf_local | ok |
| STOP_NP_20854_RAHURI | RAHURI | Rahuri Bus Station | way/602557280 | 19.3914 | 74.6484 | bus_stand | Ahilyanagar | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_21321_SANGAMNER | SANGAMNER | Sangamner Bus Stand | node/10807151967 | 19.5734 | 74.2072 | bus_stand | Ahilyanagar | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_22197_KHANDALA | KHANDALA | Khandala | way/1068993941 | 17.2364 | 73.2692 | bus_stand | Ahilyanagar | Khandala | exact | uns | osm_pbf_local | coord! |
| STOP_NP_22206_KOLHAR | KOLHAR | Kolhar Bus Stand | node/6901878986 | 19.5386 | 74.5358 | bus_stand | Ahilyanagar | Kolhar Bust Stand | exact | uns | osm_pbf_local | ok |
| STOP_NP_22227_LONI | LONI | Loni Bus Stand | node/3679865419 | 19.5777 | 74.4683 | bus_stand | Ahilyanagar | ITI Bus Stop | exact | uns | osm_pbf_local | ok |
| STOP_NP_22773_MALEGAON | MALEGAON | Malegaon Bus Depot | node/2202914276 | 20.5547 | 74.5346 | bus_stand | Washim | Patra Depot | exact | ID | osm_pbf_local | coord! |
| STOP_NP_24283_KAGAL | KAGAL | Kagal Msrtc Bus Stand | way/917520141 | 16.5792 | 74.3129 | bus_stand | Kolhapur | Kagal Bus Stop | exact | ID | osm_pbf_local | ok |
| STOP_NP_24359_KOLHAPUR | KOLHAPUR | Kolhapur Central Bus Stand | way/433843059 | 16.7034 | 74.2433 | bus_stand | Kolhapur | Depot | exact | ID | osm_pbf_local | ok |
| STOP_NP_24429_KOLHAPUR_RLY_STN | KOLHAPUR RLY. STN. | Kolhapur Central Bus Stand | way/433843059 | 16.7034 | 74.2433 | bus_station | Kolhapur | Depot | exact | ID | osm_pbf_local | ok |
| STOP_NP_25400_RANKALA | RANKALA | Rankala Bus Stand | way/163569071 | 16.6957 | 74.2183 | bus_stand | Kolhapur | Sambhaji Nagar Bus Stand | exact | uns | osm_pbf_local | ok |
| STOP_NP_25700_SHIROL | SHIROL | Shirol Bus Stand | node/4323046200 | 16.7363 | 74.6017 | bus_stand | Kolhapur | Dharangutti | exact | ID | osm_pbf_local | ok |
| STOP_NP_26880_MALEGAON | MALEGAON | Malegaon Bus Depot | node/2202914276 | 20.5547 | 74.5346 | bus_stand | Washim | Patra Depot | exact | ID | osm_pbf_local | coord! |
| STOP_NP_27053_PARATWADA | PARATWADA | Paratwada Bus Stand | way/1000831166 | 21.2867 | 77.5199 | bus_stand | Amravati | — | exact | uns | osm_pbf_local | ok |
| STOP_NP_27096_BADNERA | BADNERA | Badnera Bus Stand | way/1389705765 | 20.8549 | 77.7248 | bus_stand | Amravati | — | exact | uns | osm_pbf_local | ok |
| STOP_NP_28765_PANCHGANI | PANCHGANI | Panchgani Bus Stand | way/1216423374 | 17.9233 | 73.7982 | bus_stand | Satara | — | exact | uns | osm_pbf_local | ok |
| STOP_NP_29331_LONI | LONI | Loni Bus Stand | node/3679865419 | 19.5777 | 74.4683 | bus_stand | Amravati | ITI Bus Stop | exact | uns | osm_pbf_local | coord! |
| STOP_NP_29678_KOYANANAGAR | KOYANANAGAR | Koyananagar ST Stand | way/863082557 | 17.3931 | 73.7421 | bus_station | Satara | — | exact | uns | osm_pbf_local | ok |
| STOP_NP_29871_TARALE | TARALE | Tarale ST Stand | way/1216572343 | 17.4984 | 73.9806 | bus_stand | Satara | — | exact | uns | osm_pbf_local | ok |
| STOP_NP_30199_PHALTAN | PHALTAN | Phaltan ST Stand | way/823768564 | 17.9910 | 74.4374 | bus_stand | Satara | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_30828_TALEGAON_RLY_STN | TALEGAON RLY. STN. | Talegaon | node/1632586987 | 21.1057 | 78.2028 | bus_station | Pune | — | exact | ID | osm_pbf_local | coord! |
| STOP_NP_30896_ATIT | ATIT | Atit ST Stand | way/1331589268 | 17.5269 | 74.0689 | bus_stand | Satara | — | exact | uns | osm_pbf_local | ok |
| STOP_NP_31298_SATARA | SATARA | Satara MSRTC Bus Stand | way/1216451966 | 17.6929 | 74.0046 | bus_stand | Satara | Main Bus Stand, Satara | exact | ID | osm_pbf_local | ok |
| STOP_NP_32620_SATARA_RLY_STN | SATARA RLY. STN. | Satara MSRTC Bus Stand | way/1216451966 | 17.6929 | 74.0046 | bus_station | Satara | Main Bus Stand, Satara | exact | ID | osm_pbf_local | ok |
| STOP_NP_33329_SHIVAJI_NAGAR | SHIVAJI NAGAR | Shivaji Nagar Bus Depot | way/395230147 | 19.0660 | 72.9291 | bus_station | Sangli | Shivaji Nagar BEST Bus Depot | exact | uns | osm_pbf_local | coord! |
| STOP_NP_3352_KALYAN | KALYAN | Kalyan Bus Stand | node/630755945 | 19.2364 | 73.1304 | bus_stand | Thane | Vitthalwadi | exact | ID | osm_pbf_local | ok |
| STOP_NP_33617_WAI | WAI | Wai ST Stand | node/5994707290 | 17.9497 | 73.8836 | bus_stand | Satara | ST Stand Depot | exact | ID | osm_pbf_local | ok |
| STOP_NP_34027_PRIMARY_HEALTH_CENTRE | PRIMARY HEALTH CENTRE | Primary Health Centre, Agar | node/7655922216 | 20.8198 | 76.9520 | bus_stand | Sangli | Agar | exact | uns | osm_pbf_local | coord! |
| STOP_NP_34093_SANGLI | SANGLI | Sangli Bus Stand | way/231692403 | 16.8530 | 74.5631 | bus_stand | Sangli | Workshop Laboratory No. 2 | exact | uns | osm_pbf_local | ok |
| STOP_NP_3450_VITTHALWADI | VITTHALWADI | Vitthalwadi | way/31499695 | 19.2273 | 73.1489 | bus_stand | Thane | Kalyan Bus Stand | exact | uns | osm_pbf_local | ok |
| STOP_NP_34749_SHIRALA | SHIRALA | SHIRALA BUS STAND | node/4376876114 | 16.9903 | 74.1421 | bus_stand | Sangli | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_35054_VADUJ | VADUJ | Vaduj Bus Depot | way/227914612 | 17.5953 | 74.4503 | bus_stand | Satara | — | exact | uns | osm_pbf_local | ok |
| STOP_NP_357_KHOPOLI | KHOPOLI | Khopoli Msrtc Bus Stand | node/7598651182 | 18.7856 | 73.3433 | bus_stand | Raigad | Khopoli City Bus Terminal | exact | uns | osm_pbf_local | near |
| STOP_NP_35977_AMBAJOGAI | AMBAJOGAI | Ambajogai Bus Station | way/822075503 | 18.7312 | 76.3900 | bus_stand | Beed | bus stand | exact | ID | osm_pbf_local | ok |
| STOP_NP_36410_CIDCO_BUS_STAND | CIDCO BUS STAND | CIDCO Bus Station | way/452849738 | 19.8754 | 75.3670 | bus_station | Chhatrapati Sambhajinagar | Bus Depot | exact | uns | osm_pbf_local | ok |
| STOP_NP_36412_CIDCO | CIDCO | CIDCO Bus Station | way/452849738 | 19.8754 | 75.3670 | bus_stand | Chhatrapati Sambhajinagar | Bus Depot | exact | uns | osm_pbf_local | ok |
| STOP_NP_38494_PAITHAN | PAITHAN | Paithan Bus Station | way/257876373 | 19.4752 | 75.3865 | bus_stand | Chhatrapati Sambhajinagar | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_38938_SILLOD | SILLOD | Sillod | node/3306485847 | 20.3027 | 75.6529 | bus_stand | Chhatrapati Sambhajinagar | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_39248_KHANDALA | KHANDALA | Khandala | way/1068993941 | 17.2364 | 73.2692 | bus_stand | Chhatrapati Sambhajinagar | Khandala | exact | uns | osm_pbf_local | coord! |
| STOP_NP_40106_BALLARPUR | BALLARPUR | Ballarpur | node/4339753798 | 19.8558 | 79.3476 | bus_stand | Chandrapur | Ballarpur Bus station | exact | ID | osm_pbf_local | ok |
| STOP_NP_4031_KHARDI | KHARDI | Khardi Bus Stop | way/388843845 | 19.5858 | 73.3883 | bus_stand | Thane | Mumbai-Agra Road | exact | uns | osm_pbf_local | near |
| STOP_NP_42049_UDGIR | UDGIR | Bus Stand Udgir | way/361745218 | 18.3864 | 77.1196 | bus_stand | Latur | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_42504_NATEPUTE | NATEPUTE | Natepute ST Stand | way/823760104 | 17.9021 | 74.7522 | bus_stand | Solapur | — | exact | uns | osm_pbf_local | coord! |
| STOP_NP_4332_GHANSOLI | GHANSOLI | Ghansoli Bus Depot | way/576984048 | 19.1218 | 72.9917 | bus_stand | Thane | राजीव गांधी कॉलेज | exact | uns | osm_pbf_local | ok |
| STOP_NP_43806_KHARDI | KHARDI | Khardi Bus Stop | way/388843845 | 19.5858 | 73.3883 | bus_stand | Solapur | Mumbai-Agra Road | exact | uns | osm_pbf_local | near,coord! |
| STOP_NP_44672_BRAMHAPURI | BRAMHAPURI | MSRTC Bus Stand Bramhapuri | way/389043153 | 20.6153 | 79.8553 | bus_stand | Chandrapur | MSRTC Depot | exact | uns | osm_pbf_local | ok |
| STOP_NP_4476_TURBHE | TURBHE | Turbhe Bus Depot | way/35460864 | 19.0740 | 73.0170 | bus_stand | Thane | Turbhe Naka | exact | uns | osm_pbf_local | ok |
| STOP_NP_44870_HINGANGHAT | HINGANGHAT | Hinganghat Bus Stand | way/1000260268 | 20.5527 | 78.8427 | bus_stand | Wardha | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_4488_VASHI_HIGHWAY | VASHI HIGHWAY | Vashi Highway | way/1080713426 | 19.0684 | 72.9963 | bus_stand | Thane | Vashi | exact | uns | osm_pbf_local | ok |
| STOP_NP_45725_SELU | SELU | Selu Bus Stand | way/1162006902 | 19.4515 | 76.4326 | bus_stand | Wardha | — | exact | ID | osm_pbf_local | coord! |
| STOP_NP_46319_WARDHA | WARDHA | Bus Stand Wardha | way/398186016 | 20.7354 | 78.5997 | bus_stand | Wardha | S. T. Depot | exact | ID | osm_pbf_local | ok |
| STOP_NP_46510_AHERI | AHERI | Bus Stand Aheri | node/6909620247 | 19.4123 | 79.9988 | bus_stand | Gadchiroli | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_47565_KHARDI | KHARDI | Khardi Bus Stop | way/388843845 | 19.5858 | 73.3883 | bus_stand | Solapur | Mumbai-Agra Road | exact | uns | osm_pbf_local | near,coord! |
| STOP_NP_47739_BEED | BEED | Beed Bus Stand | way/240974995 | 18.9930 | 75.7536 | bus_stand | Beed | S.T Bus Divisional Workshop | exact | ID | osm_pbf_local | ok |
| STOP_NP_48400_GADCHIROLI | GADCHIROLI | Gadchiroli Main Bus Stand | way/1002506392 | 20.1865 | 80.0129 | bus_stand | Gadchiroli | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_48932_SOLAPUR | SOLAPUR | solapur Bus Stand | way/1079839425 | 17.6809 | 75.8981 | bus_stand | Solapur | Shivaji Maharaj Chowk | exact | ID | osm_pbf_local | ok |
| STOP_NP_50636_GEORAI | GEORAI | Bus Station Georai | way/1274646085 | 19.2682 | 75.7462 | bus_stand | Beed | गेवराई बस स्थानक | exact | ID | osm_pbf_local | ok |
| STOP_NP_5269_ANUSHAKTI_NAGAR | ANUSHAKTI NAGAR | Anushakti Nagar Bus Stand | way/121371138 | 19.0427 | 72.9264 | bus_station | Mumbai Suburban | Anushakti Nagar Bus Depot Entry Gate | exact | uns | osm_pbf_local | ok |
| STOP_NP_53061_GONDIA | GONDIA | Gondia Bus Stand | way/467494434 | 21.4699 | 80.2012 | bus_stand | Gondia | Gondia Bus Depot Marar toli | exact | ID | osm_pbf_local | ok |
| STOP_NP_5443_MUMBAI_CENTRAL | MUMBAI CENTRAL | Mumbai Central Bus Station | way/49685673 | 18.9693 | 72.8220 | bus_station | Mumbai City | BST buses | exact | ID | osm_pbf_local | ok |
| STOP_NP_5455_MALAD_W | MALAD (W) | Malad Depot | node/10257947691 | 19.1837 | 72.8357 | bus_stand | Mumbai Suburban | Malad BEST Bus Depot | exact | uns | osm_pbf_local | ok |
| STOP_NP_5491_POISAR_DEPOT | POISAR DEPOT | Poisar Bus Depot | node/10257959918 | 19.2137 | 72.8507 | bus_stand | Mumbai City | Poisar | exact | uns | osm_pbf_local | ok |
| STOP_NP_55016_JAMB | JAMB. | Jamb | node/2070578569 | 20.6174 | 78.9314 | bus_stand | Buldhana | — | exact | uns | osm_pbf_local | coord! |
| STOP_NP_5568_WADALA | WADALA | Wadala Depot | node/1640942358 | 19.0148 | 72.8524 | bus_stand | Mumbai City | Wadala Depot | exact | uns | osm_pbf_local | ok |
| STOP_NP_55977_LONAR | LONAR | Lonar Bus Stand | way/415858036 | 19.9874 | 76.5233 | bus_stand | Buldhana | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_5609_BELAPUR | BELAPUR | Belapur Bus Depot | way/603568803 | 19.0210 | 73.0399 | bus_stand | Raigad | C.B.D.Belapur Railway Station | exact | uns | osm_pbf_local | ok |
| STOP_NP_56113_MALKAPUR | MALKAPUR | Bus Stand Malkapur | node/4439277489 | 20.8810 | 76.2036 | bus_stand | Buldhana | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_56604_NANDURA | NANDURA | Nandura | way/490423099 | 20.8366 | 76.4535 | bus_stand | Buldhana | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_56799_SHEGAON | SHEGAON | Shegaon | way/475122313 | 20.7956 | 76.6935 | bus_stand | Buldhana | MECH WORKSHOP | exact | ID | osm_pbf_local | ok |
| STOP_NP_5757_KALAMBOLI | KALAMBOLI | Kalamboli Bus Depot | way/604590800 | 19.0275 | 73.1009 | bus_stand | Raigad | Buss stop | exact | uns | osm_pbf_local | ok |
| STOP_NP_58652_PUSAD | PUSAD | Pusad | way/656078224 | 19.9080 | 77.5674 | bus_stand | Yavatmal | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_59272_WANI | WANI | Wani bus stand | way/494624436 | 20.0596 | 78.9516 | bus_stand | Yavatmal | Bus stand garage | exact | ID | osm_pbf_local | ok |
| STOP_NP_60272_NANDURBAR | NANDURBAR | Nandurbar ST Stand | way/254134921 | 21.3711 | 74.2431 | bus_stand | Nandurbar | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_6081_URAN | URAN | Uran ST Depot | node/4585486002 | 18.8734 | 72.9406 | bus_stand | Raigad | Depot | exact | ID | osm_pbf_local | ok |
| STOP_NP_62432_SHIKRAPUR | SHIKRAPUR | Shikrapur Bus Stand | way/907026943 | 18.6918 | 74.1341 | bus_stand | Pune | Shikrapur Bus Stand | exact | uns | osm_pbf_local | ok |
| STOP_NP_62627_BADNAPUR | BADNAPUR | Badnapur | way/1548823480 | 19.8692 | 75.7148 | bus_stand | Jalna | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_62634_BADNAPUR | BADNAPUR | Badnapur | way/1548823480 | 19.8692 | 75.7148 | bus_stand | Jalna | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_68511_DINDORI | DINDORI | Dindori Bus Station | node/8000925105 | 20.2017 | 73.8308 | bus_stand | Nashik | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_68_KARLEKHIND | KARLEKHIND | Karlekhind Bus Station | way/262972501 | 18.6953 | 72.9310 | bus_stand | Raigad | — | exact | uns | osm_pbf_local | ok |
| STOP_NP_69397_MALEGAON | MALEGAON | Malegaon Bus Depot | node/2202914276 | 20.5547 | 74.5346 | bus_stand | Nashik | Patra Depot | exact | ID | osm_pbf_local | ok |
| STOP_NP_69826_MANMAD | MANMAD | Manmad Bus Depot | way/342966754 | 20.2567 | 74.4412 | bus_stand | Nashik | — | exact | uns | osm_pbf_local | ok |
| STOP_NP_70431_NIMANI | NIMANI | Nimani Bus Station | way/229989219 | 20.0117 | 73.7968 | bus_stand | Nashik | nimani bus stop | exact | uns | osm_pbf_local | near |
| STOP_NP_70550_SATPUR | SATPUR | Satpur Bus Stand | way/1466135608 | 19.9910 | 73.7316 | bus_stand | Nashik | Satpur Municipal Corporation | exact | uns | osm_pbf_local | ok |
| STOP_NP_70556_TRIMBAKESHWAR | TRIMBAKESHWAR | Trimbakeshwar Bus Depot | node/11907115857 | 19.9382 | 73.5363 | bus_stand | Nashik | బస్టేషన్ | exact | uns | osm_pbf_local | ok |
| STOP_NP_74102_SANKESHWAR | SANKESHWAR | Sankeshwar Bus stand | way/1019349499 | 16.2591 | 74.4851 | bus_stand | Kar | — | exact | ? | osm_pbf_local | nonMH |
| STOP_NP_77014_SANGAMESHWAR | SANGAMESHWAR | Sangameshwar | node/13568659622 | 17.1691 | 73.5342 | bus_stand | Ratnagiri | Lovale | exact | ID | osm_pbf_local | ok |
| STOP_NP_77639_KHED_RLY_STN | KHED RLY. STN. | Khed ST Bus Stand | node/12828376622 | 17.7195 | 73.3979 | bus_station | Ratnagiri | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_77646_KHED | KHED | Khed ST Bus Stand | node/12828376622 | 17.7195 | 73.3979 | bus_stand | Ratnagiri | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_80167_PARBHANI | PARBHANI | Parbhani Bus Station | node/6387832288 | 19.2601 | 76.7703 | bus_stand | Parbhani | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_8041_BOISAR | BOISAR | Boisar Bus Stand | way/839028609 | 19.8021 | 72.7585 | bus_stand | Palghar | — | exact | uns | osm_pbf_local | ok |
| STOP_NP_81839_KANDHAR | KANDHAR | Kandhar Bus Stop | way/1162005021 | 18.8745 | 77.1838 | bus_stand | Nanded | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_82051_KINWAT | KINWAT | Kinwat Bus Stand | way/1493069910 | 19.6260 | 78.2010 | bus_stand | Nanded | MSRTC Bus Depot Workshop, Kinwat | exact | ID | osm_pbf_local | ok |
| STOP_NP_8236_PALGHAR | PALGHAR | Palghar bus depot | node/13007875523 | 19.7041 | 72.7696 | bus_stand | Palghar | Palghar bus stand | exact | ID | osm_pbf_local | ok |
| STOP_NP_84007_WARORA | WARORA | Warora | node/1632520359 | 20.2347 | 79.0097 | bus_stand | Chandrapur | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_84365_KALMESHWAR | KALMESHWAR | Kalmeshwar Bus Stand MSRTC | node/13686160393 | 21.2323 | 78.9175 | bus_stand | Nagpur | Bus Stand City Bus | exact | ID | osm_pbf_local | near |
| STOP_NP_8470_AMBOLI | AMBOLI | amboli | node/3026704800 | 20.0475 | 72.9187 | bus_stand | Sindhudurg | — | exact | uns | osm_pbf_local | coord! |
| STOP_NP_8486_BANDA | BANDA | BANDA BUS STAND | node/342119338 | 15.8189 | 73.8625 | bus_stand | Sindhudurg | — | exact | uns | osm_pbf_local | ok |
| STOP_NP_84940_MAUDA | MAUDA | Bus Stand Mauda | way/927005222 | 21.1472 | 79.4019 | bus_stand | Nagpur | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_85069_NAGPUR | NAGPUR | Nagpur Main Bus Stand | way/27059966 | 21.1389 | 79.0967 | bus_stand | Nagpur | Sitabuldi City Bus Stand | exact | ID | osm_pbf_local | near |
| STOP_NP_85585_SAONER | SAONER | Saoner Bus Stand | way/708593610 | 21.3837 | 78.9250 | bus_stand | Nagpur | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_85761_UMRED | UMRED | Umred | node/4348288506 | 20.8453 | 79.3280 | bus_stand | Nagpur | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_86273_BALAPUR | BALAPUR | Balapur Bus Stand | node/4418411491 | 20.6632 | 76.7732 | bus_stand | Akola | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_86379_NALASOPARA | NALASOPARA | Nalasopara | way/431447437 | 19.4174 | 72.8174 | bus_stand | Palghar | Depot | exact | uns | osm_pbf_local | ok |
| STOP_NP_86381_VASAI | VASAI | Vasai | way/439559691 | 19.3445 | 72.8057 | bus_stand | Palghar | Bus Depot | exact | ID | osm_pbf_local | ok |
| STOP_NP_86394_DHARAVI | DHARAVI | Dharavi Depot | node/4583600393 | 19.0511 | 72.8582 | bus_stand | Mumbai City | Dharavi BEST Bus Depot | exact | uns | osm_pbf_local | ok |
| STOP_NP_8663_SAWANTWADI | SAWANTWADI | Sawantwadi Bus Stand | way/1426570347 | 15.9100 | 73.8219 | bus_stand | Sindhudurg | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_8730_BALEWADI | BALEWADI | Balewadi Bus Depot | way/677812023 | 18.5742 | 73.7653 | bus_stand | Pune | MITCON Bus Stop | exact | uns | osm_pbf_local | ok |
| STOP_NP_87396_OMERGA | OMERGA | Omerga Bus Stand | node/12398199069 | 17.8397 | 76.6189 | bus_stand | Dharashiv | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_87397_OMERGA | OMERGA | Omerga Bus Stand | node/12398199069 | 17.8397 | 76.6189 | bus_stand | Dharashiv | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_87824_YEDSHI | YEDSHI | Yedshi Bus Stand | way/695817698 | 18.3188 | 75.9644 | bus_stand | Dharashiv | — | exact | uns | osm_pbf_local | ok |
| STOP_NP_87890_LONI | LONI | Loni Bus Stand | node/3679865419 | 19.5777 | 74.4683 | bus_stand | Yavatmal | ITI Bus Stop | exact | uns | osm_pbf_local | coord! |
| STOP_NP_879_MANGAON | MANGAON | Mangaon Bus Station | node/4306123992 | 18.2393 | 73.2807 | bus_stand | Raigad | — | exact | ID | osm_pbf_local | ok |
| STOP_NP_9291_VAIBHAVWADI | VAIBHAVWADI | Vaibhavwadi | node/5109507721 | 16.4973 | 73.7461 | bus_stand | Sindhudurg | — | exact | ID | osm_pbf_local | ok |
| STOP_PAREL_PORTAL_5528_BS | PAREL | MSRTC Depot - Parel | way/151842115 | 19.0099 | 72.8317 | bus_station | Mumbai City | Sant Rohidas Chowk | exact | ID | osm_pbf_local | ok |
| STOP_PAUD_BS | Paud | Paud Bus Stand | way/1268084423 | 18.5239 | 73.6190 | bus_station | Pune | Paud Bus Stand Ticket Office | exact | ID | osm_pbf_local | ok |
| STOP_PIMPRI_CHINCHWAD_BS | Pimpri Chinchwad | Pimpri-Chinchwad Bus Stand | way/242682734 | 18.6155 | 73.8161 | bus_station | Pune | Vallabh Nagar Bus Stop | exact | ID | osm_pbf_local | near |
| STOP_PUNE_BS | PUNE | Pune Station Bus Stand | way/1531434079 | 18.5275 | 73.8728 | bus_station | Pune | Pune Station Bus Stand | exact | ID | osm_pbf_local | near |
| STOP_PUNE_RLY_STN_BS | PUNE RLY. STN. | Pune Station Bus Stand | way/1531434079 | 18.5275 | 73.8728 | bus_station | Pune | Pune Station Bus Stand | exact | ID | osm_pbf_local | near |
| STOP_PUNE_STATION_BS | Pune Station | Pune Station Bus Stand | way/1531434079 | 18.5275 | 73.8728 | bus_station | Pune | Pune Station Bus Stand | exact | ID | osm_pbf_local | near |
| STOP_SASWAD_BS | Saswad | Saswad ST Stand | way/823069798 | 18.3508 | 74.0294 | bus_station | Pune | MSRTC Bus Station | exact | ID | osm_pbf_local | ok |
| STOP_TALEGAON_BS | Talegaon | Talegaon | node/1632586987 | 21.1057 | 78.2028 | bus_station | Pune | — | exact | ID | osm_pbf_local | coord! |

## 3. District corroboration audit

District assignments are corroborated from three separated evidentiary levels. **Multiple records sharing the same (possibly wrong) district label are NOT treated as independent proof.**

### (a) Internal corroboration — from other records in *this dataset*

Corroboration-kind distribution across the 184 verified records:
  - **118** — internal_dataset (gazetteer attests token in own district)
  - **65** — unsupported (no token-level corroboration; district label only)
  - **1** — unknown

This bucket is the district-**place gazetteer** built from the dataset's own `taluka` / `city_or_town` fields: a matched token (e.g. a locality name) that appears in the dataset under the *same* district. It is **internal** evidence — it cannot detect a systematic district error shared across records. `ID!` (attested only outside own district) entries are flagged as should-have-been-demoted.

### (b) Independent external geographic evidence (already available locally)

Only two locally-available external signals exist, and both are weak:
1. The **OSM object itself** — its name, `amenity`/`public_transport` class, and (for a few) `operator=MSRTC` / `network=MSRTC` / `wikidata` tags. This confirms the object is a real bus facility but does **not** confirm the district.
2. **Co-located OSM place names** near the matched coordinate (e.g. “Chiplun”, “Chiplun Bus Stand”, “Saswad ST Stand”). This is the only signal that can expose a wrong-district coordinate — and it is exactly what §2.3 exploits.

⚠️ **No Maharashtra district boundary polygons are available locally** (the OSM extract contains only one administrative relation, “Agar”, `admin_level=9`; no district polygons). Therefore a fully independent, polygon-based district test is **not possible offline** and was **not attempted**. The HQ-distance test in §2.3 is the strongest offline proxy used.

### (c) Unknown / unsupported district assignments

- **65** verified records have **no token-level corroboration** — the district is asserted only by the source label (no gazetteer token, no conflicting/corroborating place evidence).
- **1** verified records fall in the `unknown` bucket (non-Maharashtra district label, so the Maharashtra gazetteer cannot corroborate).

**Rule applied:** records were not promoted to `verified` merely because several other records carry the same district string. Corroboration required a *token-level* attestation (a locality name that the dataset itself places in that district) or a passing district-conflict rule.

## 4. Clean district classification (original values preserved)

A **separate normalised classification** was introduced for every record; **original `district` values are untouched** (no delete, no silent rewrite). Taxonomy:

| class | meaning |
|---|---|
| maharashtra_district | recognised Maharashtra district (canonical, alias, or Devanagari spelling) |
| interstate_location | place outside Maharashtra (neighbouring state or its district) |
| unknown_district | district field empty / null |
| invalid_unrecognized | non-empty but not resolvable to any known place |

Full per-stop and per-depot classification: **`raw/geographic/district_classification.json`**.

| class | records |
|---|---|
| maharashtra_district | 6236 |
| interstate_location | 155 |
| unknown_district | 2003 |
| invalid_unrecognized | 0 |
| **total** | 8394 |

### Investigation of the specified values

| raw district value | stops | depots | state field | class | reason |
|---|---|---|---|---|---|
| Kar | 35 | 0 | Karnataka | interstate_location | interstate location in KARNATAKA (raw 'Kar') |
| Guj | 29 | 0 | Gujarat | interstate_location | interstate location in GUJARAT (raw 'Guj') |
| Mp | 32 | 0 | Madhya Pradesh | interstate_location | interstate location in MADHYA PRADESH (raw 'Mp') |
| Betul | 1 | 0 | Madhya Pradesh | interstate_location | interstate location in MADHYA PRADESH (raw 'Betul') |
| Burhanpur | 2 | 0 | Madhya Pradesh | interstate_location | interstate location in MADHYA PRADESH (raw 'Burhanpur') |
| Telangana | 24 | 0 | Telangana | interstate_location | interstate location in TELANGANA (raw 'Telangana') |
| Goa | 6 | 0 | Goa | interstate_location | interstate location in GOA (raw 'Goa') |
| Chattisgarh | 5 | 0 | Chhattisgarh | interstate_location | interstate location in CHHATTISGARH (raw 'Chattisgarh') |
| Mancherial | 7 | 0 | Maharashtra | interstate_location | interstate location in TELANGANA (raw 'Mancherial'); CONTRADICTION: st |
| Karimnager | 2 | 0 | Maharashtra | interstate_location | interstate location in TELANGANA (raw 'Karimnager'); CONTRADICTION: st |
| Uttara Kannada | 4 | 0 | Karnataka | interstate_location | interstate location in KARNATAKA (raw 'Uttara Kannada') |
| Kumuram Bheem Asifabad | 2 | 0 | Telangana | interstate_location | interstate location in TELANGANA (raw 'Kumuram Bheem Asifabad') |
| Siddipet | 2 | 0 | Telangana | interstate_location | interstate location in TELANGANA (raw 'Siddipet') |
| Khandwa | 1 | 0 | Madhya Pradesh | interstate_location | interstate location in MADHYA PRADESH (raw 'Khandwa') |
| Adilabad | 1 | 0 | Telangana | interstate_location | interstate location in TELANGANA (raw 'Adilabad') |
| Peddapalli | 1 | 0 | Telangana | interstate_location | interstate location in TELANGANA (raw 'Peddapalli') |
| Karimnagar | 1 | 0 | Telangana | interstate_location | interstate location in TELANGANA (raw 'Karimnagar') |
| सोलापुर | 2 | 0 | Maharashtra | maharashtra_district | recognised Maharashtra district (incl. alias/Devanagari) |
| औरंगाबाद | 2 | 0 | Maharashtra | maharashtra_district | recognised Maharashtra district (incl. alias/Devanagari) |
| None | 2003 | 0 | Maharashtra | unknown_district | empty district value |

**Key findings from the investigation:**
- `Kar`, `Guj`, `Mp`, `Telangana`, `Goa`, `Chattisgarh` are **state-level abbreviations/names**, not districts → classified `interstate_location` (their `state` field correctly names the neighbouring state).
- `Betul`, `Burhanpur`, `Khandwa`, `Adilabad`, `Peddapalli`, `Karimnagar`, `Kumuram Bheem Asifabad`, `Siddipet`, `Uttara Kannada` are **districts of neighbouring states** → `interstate_location`; `Betul`/`Burhanpur`/`Khandwa` are Madhya Pradesh, the rest Telangana / Karnataka.
- ⚠️ **Two contradictions:** `Mancherial` (7 stops) and `Karimnager` (2 stops) are Telangana districts but their `state` field says **“Maharashtra”**. The district value is kept as-is; the class is `interstate_location` (Telangana) and the contradiction is recorded in the `reason`. This is a source data inconsistency (state field wrong, or district value wrong) — **not silently corrected**.
- `सोलापुर` (Devanagari for Solapur) and `औरंगाबाद` (Aurangabad / Chhatrapati Sambhajinagar) are **Maharashtra districts in Devanagari script** → `maharashtra_district`, not unknown. These would be mis-bucketed by an ASCII-only normaliser.
- `None` (2,003 stops) → `unknown_district` (empty source value; all carry `state=Maharashtra`).
- **No `invalid_unrecognized` values were found** — every non-empty district value resolved to either a Maharashtra district, a neighbouring-state district, or a known interstate place.

## 5. Recalculated route eligibility (corrected verified coordinates only)

Method is identical to `scripts/derive_route_geometry.py` (`build_verified_stop_coords`): the verified coordinate pool = seed stop coordinates present in `stops.json` **plus** corrected matches with `status=success AND confidence=verified`. A route is a target only if its completeness_status is `complete_verified` and it has **≥2 verified-coordinate stops**. **OSRM was NOT run.**

| metric | value |
|---|---|
| seed stop coordinates in `stops.json` | 10 |
| verified matches added | 184 |
| **total verified coordinate pool** | 194 |
| routes with `completeness_status=complete_verified` | 552 |
| **eligible routes (≥2 verified stops)** | 479 |
| excluded (operationally unusable) | 4 |
| **eligible after excluding unusable** | 475 |

Operationally unusable routes excluded (from the prior OSRM correction): `RTE_NP_KOLHAPUR_DADAR_EAST_0AF242`, `RTE_NP_KOLHAPUR_DADAR_EAST_C3CF6F`, `RTE_NP_KOLHAPUR_DADAR_EAST_FDD6D4`, `RTE_NP_KOLHAPUR_RATNAGIRI_58AB4B`.

### Routes whose eligibility changed vs the original pool

- **Newly eligible because of the correction: 234 routes.** (These gained a 2nd verified stop that only the corrected matcher produced.)
- **No longer eligible: 2 routes** — `RTE_NP_AMRAVATI_NAGPUR_A681AC`, `RTE_NP_SOLAPUR_HYDERABAD_75420C`. (These lost the 2nd verified stop when the correction demoted it.)
- Full list in `raw/geographic/route_eligibility_corrected.json`.

### Prior OSRM test batch (context only)

The earlier `osrm_route_cache.json` held only **12** entries — a limited test batch, **not** the full eligible set. Two cache entries (`RTE_NP_BARAMATI_SWARGATE_PUNE_650DEA`, `..._F99F07`) are not in the current eligible target set.

### Sensitivity — if the §2.3 implausible coordinates were withheld

This is a **what-if** only; the headline number above is unchanged.

| scenario | eligible (≥2 verified) | after excluding unusable | routes lost |
|---|---|---|---|
| headline (as corrected) | 479 | 475 | 0 |
| withhold 23 implausible coords | 450 | 446 | 29 |

So up to **29 routes** are currently eligible *only* because of the 23 implausible verified coordinates from §2.3. Resolving those 23 records would change eligibility for these routes.

## 6. Integrity and safety

- ✅ Original source JSON untouched: `json/stops.json`, `json/depots.json`, `json/routes.json`, `json/route_stops.json`, `json/districts.json`.
- ✅ Previous outputs/backups preserved: `raw/geographic/local_osm_matches.json`, `raw/geographic/local_matching_fp_audit.json`, `raw/geographic/osrm_route_cache.json`, `raw/geographic/geocoded_cache.json`. Nothing was overwritten; all new files are additive.
- ✅ No call to Geoapify / Nominatim / Overpass; **no network requests** of any kind.
- ✅ No new geocoding or geometry generation; **OSRM not run**.
- ✅ No application, backend or frontend code modified.
- ✅ No match, coordinate or district label was automatically changed — suspicious records are **flagged only**.

### Files produced by this audit

| file | contents |
|---|---|
| `raw/geographic/verified_matches_audit.json` | all 184 verified records, enriched + flagged |
| `raw/geographic/district_classification.json` | normalised district class per stop/depot |
| `raw/geographic/route_eligibility_corrected.json` | route eligibility from corrected verified coords |
| `reports/post_correction_verified_coordinate_audit.md` | this report |

---

## ⏸ STOP — awaiting approval

This audit is **complete and read-only**. Recommended follow-ups (for a *separate, approved* task — none performed here):
1. Review the **23 `coordinate_inconsistent_with_target_district`** records (§2.3); most are cross-district same-name collisions. Decide whether to demote or re-match them.
2. Tighten the `nearby_names_other_district` heuristic to drop generic/honorific tokens (§2.2) — it currently produces misleading flags.
3. Add an explicit district-plausibility gate to the matcher so new promotions cannot land in the wrong district.

