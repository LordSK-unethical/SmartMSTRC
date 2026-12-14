#!/usr/bin/env python3
"""
MSRTC Maharashtra geographic pipeline -- REPAIRED (2026-12-02).

This module was rewritten to fix the failed task-142 run. The single most
important fix: **network / HTTP failures are never recorded as `no_match`.**

The pipeline is split into two independent stages (task section 9):

  * geocode  -> resolve stop/depot coordinates from OSM Overpass + Nominatim.
  * geometry -> derive road geometry from OSRM (see `derive_route_geometry.py`).
                Geometry MUST NOT depend on the geocoding stage completing.

Design guarantees
-----------------
  * Distinct, auditable result statuses (see RESULT_STATUSES).
  * `no_match` is produced ONLY when a provider responded successfully (HTTP 200,
    parseable body) and no acceptable candidate exists.
  * Bounded exponential backoff + jitter for transient failures.
  * Per-host rate limiting (Nominatim: polite sequential; Overpass: throttled).
  * Atomic cache writes + incremental checkpointing; resumable and idempotent.
  * Provider-specific provenance; candidates kept separate from verified data.
  * Never accept a settlement centroid, a railway station, or PMPML infra as a
    bus stop. Never invent coordinates.

The module is import-safe: no filesystem or network side effects at import time.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import urlparse

import requests

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #

DEFAULT_BASE = "/run/media/lordsk/DriveX/Smart MSRTC/Data Collection/msrtc-maharashtra-dataset"
BASE = os.environ.get("MSRTC_BASE", DEFAULT_BASE)
JSON_DIR = f"{BASE}/json"
GEO_RAW = f"{BASE}/raw/geographic"
CACHE_PATH = f"{GEO_RAW}/geocoded_cache.json"
OSM_FEATURES_PATH = f"{GEO_RAW}/osm_features_cache.json"
OSRM_CACHE_PATH = f"{GEO_RAW}/osrm_route_cache.json"

USER_AGENT = "MSRTC-Research-Dataset/1.0 (geographic data collection; OSM/Nominatim)"

# Maharashtra bounding box as (south, west, north, east). Generous, includes
# Mumbai and border districts but excludes most of neighbouring states.
MAHARASHTRA_BBOX = (15.5, 72.5, 22.35, 80.95)

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter",
]
NOMINATIM_ENDPOINT = "https://nominatim.openstreetmap.org/search"

# --------------------------------------------------------------------------- #
# Result statuses + retry policy
# --------------------------------------------------------------------------- #

STATUS_SUCCESS = "success"
STATUS_NO_MATCH = "no_match"
STATUS_CONNECTION_ERROR = "connection_error"
STATUS_TIMEOUT = "timeout"
STATUS_RATE_LIMITED = "rate_limited"
STATUS_SERVER_ERROR = "server_error"
STATUS_INVALID_RESPONSE = "invalid_response"
STATUS_PENDING = "pending"
STATUS_MANUAL_REVIEW = "manual_review"

RESULT_STATUSES = (
    STATUS_SUCCESS, STATUS_NO_MATCH, STATUS_CONNECTION_ERROR, STATUS_TIMEOUT,
    STATUS_RATE_LIMITED, STATUS_SERVER_ERROR, STATUS_INVALID_RESPONSE,
    STATUS_PENDING, STATUS_MANUAL_REVIEW,
)

# Statuses that may be retried automatically. `no_match` and `manual_review`
# are terminal for the automatic loop (but a failed request never blocks a
# future manual run, and `--retry-no-match` can force a re-query).
RETRYABLE_STATUSES = frozenset({
    STATUS_CONNECTION_ERROR, STATUS_TIMEOUT, STATUS_RATE_LIMITED,
    STATUS_SERVER_ERROR, STATUS_INVALID_RESPONSE, STATUS_PENDING,
})

# Confidence classifications (task section 8).
CONF_VERIFIED = "verified"
CONF_HIGH = "high_confidence_candidate"
CONF_LOW = "low_confidence_candidate"
CONF_AMBIGUOUS = "ambiguous"
CONF_UNRESOLVED = "unresolved"

# --------------------------------------------------------------------------- #
# Name / district normalisation
# --------------------------------------------------------------------------- #

# Tokens that do NOT help distinguish one facility from another.  Two groups
# are deliberately kept apart:
#
#   * FACILITY generics (BUS, STAND, STATION, DEPOT, ...) -- removable, because
#     they say *what* the object is, not *where* it is.
#   * LOCATION qualifiers (NAKA, FATA, GAON, ROAD, BRIDGE, चौक, ...) -- these say
#     *where* the object is and are therefore NOT removed.  Dropping them merged
#     distinct places ("Khopoli" vs "Khopoli Fata", "Kolhapur" vs "Kolhapur
#     Naka") and was a second source of false positives, so they are now treated
#     as distinctive tokens and must be corroborated by the OSM object.
STOP_WORDS = {
    # Facility-type generics (safe to drop).
    "STAND", "BUS", "ST", "MSRTC", "CBS", "CENTRAL", "RLY", "STN", "STATION",
    "DEPOT", "AGAR", "NAGAR", "COLONY", "POOL", "STOP", "MIDC",
    "EAST", "WEST", "NEW", "OLD", "MAIN", "NO", "THE", "RAILWAY",
    # Devanagari facility generics / fillers.
    "बस", "स्टँड", "स्टैंड", "स्टेशन", "रेल्वे", "आगार", "वाहतूक",
    "सी", "बी", "एस", "एसटी",
}

# Locational qualifiers retained as distinctive tokens (documentation only;
# their presence in a name must be corroborated by the OSM object):
#   FATA PHATA NAKA GAON ROAD RD BRIDGE CHOWK CROSS BYPASS CORNER GATE
#   HIGHWAY HWY DIV / नाका चौक फाटा रोड रस्ता मार्ग

DISTRICT_ALIASES = {
    "AHILYANAGAR": ["AHMADNAGAR", "AHMEDNAGAR", "AHILYANAGAR", "AHILYA NAGAR"],
    "CHHATRAPATI SAMBHAJINAGAR": ["AURANGABAD", "SAMBHAJINAGAR", "CHHATRAPATI SAMBHAJINAGAR"],
    "DHARASHIV": ["OSMANABAD", "DHARASHIV", "DHARASHIV"],
    "RAIGAD": ["RAIGAD", "RAIGARH"],
    "BULDHANA": ["BULDHANA", "BULDANA"],
    "GONDIA": ["GONDIA", "GONDIYA"],
    "MUMBAI": ["MUMBAI", "MUMBAI SUBURBAN", "MUMBAI CITY"],
    "MUMBAI SUBURBAN": ["MUMBAI", "MUMBAI SUBURBAN"],
    # Devanagari spellings that occur in the source data.
    "सोलापुर": ["SOLAPUR"],
    "औरंगाबाद": ["AURANGABAD", "CHHATRAPATI SAMBHAJINAGAR"],
}


def _ascii_upper(s):
    return (s or "").upper()


# Devanagari Unicode block. Splitting keeps Latin letters, digits AND Devanagari
# so Marathi names survive tokenisation instead of being silently discarded --
# this was the defect behind the "Beed - परळी" false positives, where the
# qualifier town was dropped and only the parent name "BEED" remained.
_DEVANAGARI = "\u0900-\u097f"
_TOKEN_SPLIT = re.compile(rf"[^A-Za-z0-9{_DEVANAGARI}]+")


def _is_devanagari(token: str) -> bool:
    return any("\u0900" <= c <= "\u097f" for c in token)


def _min_token_len(token: str) -> int:
    """Minimum length for a token to count as significant.

    Devanagari is an abugida: a complete two-akshara word ("परळी", "सेलू") is
    short but fully meaningful, whereas a two-character Latin fragment is
    usually noise. A blanket three-character minimum would discard legitimate
    Marathi place names, so the threshold differs by script.
    """
    return 2 if _is_devanagari(token) else 3


def normalize_name(name: str) -> str:
    """Uppercase, strip punctuation, collapse whitespace (Unicode-aware)."""
    s = _ascii_upper(name)
    s = _TOKEN_SPLIT.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


def name_tokens(name: str):
    """Significant (non-generic) tokens of a place name.

    Generic words in STOP_WORDS (BUS, STAND, DEPOT, रेल्वे, ...) are removed so
    only distinguishing tokens remain. Returns an empty list when the name is
    made up entirely of generic words.
    """
    raw = [t for t in _TOKEN_SPLIT.split(_ascii_upper(name)) if len(t) >= _min_token_len(t)]
    return [t for t in raw if t not in STOP_WORDS]


def clean_query_name(name: str) -> str:
    """Strip a leading service/route number but PRESERVE parent/qualifier text.

    The qualifier is often the only thing distinguishing two facilities that
    share a parent place name ("Beed - परळी" vs "Beed - धारूर"), so
    parenthetical / hyphenated qualifiers are kept rather than discarded.
    """
    return re.sub(r"^\d+\s*[A-Z0-9]*-", "", name or "").strip()


def norm_district(name: str) -> str:
    s = _ascii_upper(name).replace("CHHATRAPATI ", "").replace("CITY", "").replace("SUBURBAN", "").strip()
    return re.sub(r"\s+", " ", s)


def district_matches(expected_district: str, candidate_district: str) -> bool:
    """True if the candidate district is consistent with the expected one.

    OSM `county` is frequently a taluka, so a mismatch is NOT proof of error;
    we only reject when the candidate names a *different* known Maharashtra
    district alias family.
    """
    if not expected_district or not candidate_district:
        return True
    ed = norm_district(expected_district)
    cd = norm_district(candidate_district)
    if ed == cd or ed in cd or cd in ed:
        return True
    for key, aliases in DISTRICT_ALIASES.items():
        fam = {norm_district(key)} | {norm_district(a) for a in aliases}
        if ed in fam:
            if cd in fam or any(a in cd or cd in a for a in fam):
                return True
    return False


def in_maharashtra_bbox(lat: float, lon: float) -> bool:
    s, w, n, e = MAHARASHTRA_BBOX
    return (s <= lat <= n) and (w <= lon <= e)


def district_keys(district: str) -> set:
    """Distinctive tokens that can represent a district name (incl. aliases).

    Used to detect a stop whose entire name is just the parent district, e.g.
    "Nagpur - शहर बस वाहतूक १" reduces to {NAGPUR}.
    """
    if not district:
        return set()
    nd = norm_district(district)
    keys = set(name_tokens(district)) | set(name_tokens(nd))
    for key, aliases in DISTRICT_ALIASES.items():
        fam = [key] + list(aliases)
        if nd in {norm_district(x) for x in fam}:
            for x in fam:
                keys |= set(name_tokens(x))
    return keys


def stop_name_variant_tokens(stop: dict, include_aliases: bool = False):
    """Distinctive tokens for each of the stop's name variants, kept SEPARATE.

    English and Marathi variants are transliterations of the same place, so they
    must not be unioned: a stop "Saswad" / "सासवड" is a valid match for an OSM
    object named only "Saswad ST Stand". Each variant is compared on its own.
    """
    variants = [stop.get("name_en") or "", stop.get("official_name") or "",
                stop.get("name_mr") or ""]
    if include_aliases:
        variants += list(stop.get("aliases") or [])
    out = []
    for v in variants:
        toks = set(name_tokens(clean_query_name(v)))
        if toks and toks not in out:
            out.append(toks)
    return out


def stop_distinctive_tokens(stop: dict) -> set:
    """Union of distinctive tokens across name variants (used for reporting)."""
    toks = set()
    for vt in stop_name_variant_tokens(stop):
        toks |= vt
    return toks


def osm_name_variant_tokens(tags: dict):
    """Distinctive token sets for each OSM name variant, kept SEPARATE.

    Mirrors `stop_name_variant_tokens`. An object tagged name="सासवड" with
    name:en="Saswad ST Stand" yields both {सासवड} and {SASWAD}, so a stop whose
    English variant is "Saswad" can still be corroborated through the English
    transliteration rather than being judged against the Marathi spelling alone.
    """
    out = []
    for k in ("name", "name:en", "name:mr"):
        toks = set(name_tokens(normalize_name(tags.get(k) or "")))
        if toks and toks not in out:
            out.append(toks)
    return out


def osm_district_conflict(stop: dict, tags: dict, stop_tokens: set):
    """Return a conflicting district name if the OSM object's own address places
    it in a different district than the stop claims, else None.

    Only consulted when the stop carries a district. The address/is_in text must
    both mention one of the stop's distinctive tokens AND name a conflicting
    district, so unrelated street names (e.g. "Jalna Road" inside a Beed address)
    do not trigger a false conflict.
    """
    district = stop.get("district")
    if not district:
        return None
    blob = " ".join(str(v) for k, v in tags.items()
                    if k.startswith("addr:") or k.startswith("is_in"))
    if not blob:
        return None
    hint_tokens = set(name_tokens(blob))
    if not (hint_tokens & set(stop_tokens)):
        return None
    for key, aliases in DISTRICT_ALIASES.items():
        fam_tokens = set(re.split(r"[^A-Z]+", " ".join([key] + list(aliases)).upper()))
        if fam_tokens & hint_tokens and not district_matches(district, key):
            return key
    return None


# Canonical Maharashtra districts. Used to detect a facility named after the
# headquarters town of a district *other than* the one the stop belongs to --
# e.g. a stop in Jalna matching "Kolhapur Central Bus Stand".
MAHARASHTRA_DISTRICTS = (
    "Ahilyanagar", "Akola", "Amravati", "Beed", "Bhandara", "Buldhana",
    "Chandrapur", "Chhatrapati Sambhajinagar", "Dharashiv", "Dhule",
    "Gadchiroli", "Gondia", "Hingoli", "Jalgaon", "Jalna", "Kolhapur",
    "Latur", "Mumbai City", "Mumbai Suburban", "Nagpur", "Nanded",
    "Nandurbar", "Nashik", "Palghar", "Parbhani", "Pune", "Raigad",
    "Ratnagiri", "Sangli", "Satara", "Sindhudurg", "Solapur", "Thane",
    "Wardha", "Washim", "Yavatmal",
)


def district_hq_conflict(stop: dict, matched_variant: set):
    """Return a district name if the matched facility name carries the
    headquarters town of a *different* district than the stop's own.

    The district name of a Maharashtra district is in almost every case also the
    name of its headquarters town (Kolhapur, Nashik, Sangli, ...).  A stop whose
    matched object is named after another district's HQ town is therefore a
    cross-district match and unsafe to verify: a stop in Jalna cannot be the
    "Kolhapur Central Bus Stand", and "Sangli Fata" (Kolhapur district) cannot be
    the Sangli city bus stand.
    """
    district = stop.get("district")
    if not district or not matched_variant:
        return None
    # If the matched name carries the stop's OWN district token, it is not a
    # cross-district match (also guards against Devanagari district spellings).
    if matched_variant & district_keys(district):
        return None
    for dname in MAHARASHTRA_DISTRICTS:
        if district_matches(district, dname):
            continue
        if matched_variant & district_keys(dname):
            return dname
    return None


# Districts of the Mumbai Metropolitan Region. The source MSRTC data uses
# "MUMBAI" as the town for stops spread across Mumbai City, Mumbai Suburban and
# parts of Thane/Palghar, so a locality attested in any of these districts
# legitimately corroborates a stop in any other of them (e.g. a "Borivali"
# locality recorded under Thane still corroborates a Mumbai Suburban stop).
METRO_DISTRICTS = ("Mumbai City", "Mumbai Suburban", "Thane", "Palghar")


def _same_metro_area(a: str, b: str) -> bool:
    if not a or not b:
        return False
    a_metro = any(district_matches(a, m) for m in METRO_DISTRICTS)
    b_metro = any(district_matches(b, m) for m in METRO_DISTRICTS)
    return a_metro and b_metro


def build_district_place_gazetteer(stops):
    """Map a distinctive place token -> the districts that attest it locally.

    A token is considered attested for a district when a stop *in that district*
    records it as the whole value of its `taluka` or `city_or_town`. This yields
    a dataset-internal view of which place names actually exist where, and is the
    evidence used to disambiguate facilities whose names recur across
    Maharashtra (Malegaon, Wai, Talegaon, Selu, Indapur, ...). It deliberately
    uses location fields only -- never stop names -- so it cannot corroborate a
    stop from its own name.
    """
    gaz = {}
    for s in stops:
        district = s.get("district")
        if not district:
            continue
        nd = norm_district(district)
        for field in ("taluka", "city_or_town"):
            value = s.get(field)
            if not value:
                continue
            toks = name_tokens(normalize_name(value))
            if len(toks) != 1:  # only single, unambiguous locality names
                continue
            gaz.setdefault(toks[0], set()).add(nd)
    return gaz


_DISTRICT_PLACE_GAZETTEER = None


def district_place_gazetteer(path=None):
    """Lazily build (and cache) the district/place gazetteer from the stops."""
    global _DISTRICT_PLACE_GAZETTEER
    if _DISTRICT_PLACE_GAZETTEER is None:
        stops = load_json(path or f"{JSON_DIR}/stops.json", default=[]) or []
        _DISTRICT_PLACE_GAZETTEER = build_district_place_gazetteer(stops)
    return _DISTRICT_PLACE_GAZETTEER


def set_district_place_gazetteer(gazetteer):
    """Override the gazetteer (used by tests to inject a fixed fixture)."""
    global _DISTRICT_PLACE_GAZETTEER
    _DISTRICT_PLACE_GAZETTEER = gazetteer


def district_place_conflict(stop: dict, matched_variant: set):
    """Return the districts that attest the matched place token, when none of
    them is the stop's own district.

    Requirements section 2: use district information to disambiguate same-name
    facilities, and do not accept a match merely because it shares a parent
    district or a generic token. When the matched facility's distinctive token
    is a locality that this dataset attests *only* outside the stop's district
    (e.g. a "Malegaon" stop in Nanded matched to the Malegaon depot in Nashik,
    or a "Talegaon" stop in Wardha matched to Talegaon in Pune), the match is a
    cross-district same-name collision and must not be verified. Returns a
    sorted list of the other districts, else None.
    """
    district = stop.get("district")
    if not district or not matched_variant:
        return None
    gazetteer = district_place_gazetteer()
    if not gazetteer:
        return None
    attested = {tok: gazetteer[tok] for tok in matched_variant if tok in gazetteer}
    if not attested:
        return None
    # If any attested token is corroborated by the stop's own district (directly
    # or through the shared Mumbai-metro locality convention) the match stands.
    for districts in attested.values():
        if any(district_matches(district, d) or _same_metro_area(district, d)
               for d in districts):
            return None
    return sorted({d for districts in attested.values() for d in districts})


# --------------------------------------------------------------------------- #
# Error classification
# --------------------------------------------------------------------------- #

def classify_exception(exc: BaseException) -> str:
    """Map a raised exception to a result status. NEVER returns `no_match`."""
    if isinstance(exc, (requests.exceptions.ConnectTimeout,
                        requests.exceptions.ReadTimeout,
                        requests.exceptions.Timeout)):
        return STATUS_TIMEOUT
    if isinstance(exc, (requests.exceptions.ConnectionError,
                        requests.exceptions.SSLError)):
        return STATUS_CONNECTION_ERROR
    if isinstance(exc, json.JSONDecodeError):
        return STATUS_INVALID_RESPONSE
    if isinstance(exc, requests.exceptions.RequestException):
        return STATUS_CONNECTION_ERROR
    return STATUS_CONNECTION_ERROR


def classify_http_status(status_code: int) -> str:
    """Map an HTTP status code to a result status.

    200      -> success
    429      -> rate_limited
    5xx      -> server_error
    other    -> invalid_response (server replied but unusably)
    4xx that are not 429 are treated as invalid_response so the caller decides;
    they are retryable but bounded by max_retries.
    """
    if status_code == 200:
        return STATUS_SUCCESS
    if status_code == 429:
        return STATUS_RATE_LIMITED
    if 500 <= status_code < 600:
        return STATUS_SERVER_ERROR
    return STATUS_INVALID_RESPONSE


def is_retryable(status: str) -> bool:
    return status in RETRYABLE_STATUSES


# --------------------------------------------------------------------------- #
# Rate limiting + HTTP client
# --------------------------------------------------------------------------- #

class HostRateLimiter:
    """Minimum-interval throttle, keyed by host (substring match supported)."""

    def __init__(self, default_interval=1.0, per_host=None, sleep=time.sleep, clock=time.monotonic):
        self.default_interval = default_interval
        self.per_host = per_host or {}
        self._sleep = sleep
        self._clock = clock
        self._last = {}
        self._lock = threading.Lock()

    def interval_for(self, host):
        for key, val in self.per_host.items():
            if key in host:
                return val
        return self.default_interval

    def wait(self, url):
        host = urlparse(url).netloc
        interval = self.interval_for(host)
        with self._lock:
            now = self._clock()
            last = self._last.get(host)
            if last is not None:
                delta = interval - (now - last)
                if delta > 0:
                    self._sleep(delta)
            self._last[host] = self._clock()


@dataclass
class FetchResult:
    status: str
    response: object = None
    json_obj: object = None
    http_status: int = None
    attempts: int = 0
    error: str = None
    url: str = None


class HttpClient:
    """HTTP client with classification, backoff + jitter and rate limiting.

    `request_fn` is injectable for deterministic testing (defaults to
    ``requests.Session.request``).
    """

    def __init__(self, session=None, max_retries=4, base_delay=1.0, factor=2.0,
                 max_delay=30.0, jitter=0.3, limiter=None, sleep=time.sleep,
                 clock=time.monotonic, request_fn=None, rng=None):
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.factor = factor
        self.max_delay = max_delay
        self.jitter = jitter
        self.limiter = limiter or HostRateLimiter()
        self._sleep = sleep
        self._clock = clock
        self._rng = rng or random.Random(0)
        self._request_fn = request_fn or self.session.request

    def _backoff(self, attempt, status):
        delay = min(self.base_delay * (self.factor ** attempt), self.max_delay)
        if status == STATUS_RATE_LIMITED:
            delay = min(delay * 2.0, self.max_delay)
        delay += self._rng.uniform(0, self.jitter * delay)
        return delay

    def request(self, method, url, expect_json=False, **kwargs):
        """Perform a request with retries. Returns a FetchResult.

        The returned status is NEVER `no_match`; only a successful provider
        response can later be interpreted as a genuine no-match by the caller.
        """
        attempts = 0
        last_status = STATUS_CONNECTION_ERROR
        last_error = None
        last_resp = None
        while True:
            attempts += 1
            self.limiter.wait(url)
            try:
                resp = self._request_fn(method, url, **kwargs)
            except Exception as exc:  # noqa: BLE001 - classified below
                last_status = classify_exception(exc)
                last_error = f"{type(exc).__name__}: {exc}"
                last_resp = None
            else:
                last_resp = resp
                last_status = classify_http_status(resp.status_code)
                last_error = None
                if last_status == STATUS_SUCCESS:
                    if not expect_json:
                        return FetchResult(STATUS_SUCCESS, resp, None,
                                           resp.status_code, attempts, None, url)
                    try:
                        obj = resp.json()
                    except Exception as exc:  # noqa: BLE001
                        last_status = STATUS_INVALID_RESPONSE
                        last_error = f"json parse: {type(exc).__name__}: {exc}"
                    else:
                        return FetchResult(STATUS_SUCCESS, resp, obj,
                                           resp.status_code, attempts, None, url)

            if not is_retryable(last_status) or attempts > self.max_retries:
                return FetchResult(last_status, last_resp, None,
                                   getattr(last_resp, "status_code", None),
                                   attempts, last_error, url)
            self._sleep(self._backoff(attempts - 1, last_status))


# --------------------------------------------------------------------------- #
# Atomic cache with checkpointing
# --------------------------------------------------------------------------- #

def atomic_write_json(path, data, indent=None):
    """Write JSON atomically (temp file in the same directory + os.replace)."""
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    tmp = f"{path}.tmp.{os.getpid()}.{threading.get_ident()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class GeoCache:
    """Thread-safe, atomic, resumable cache of geographic lookups."""

    def __init__(self, path, checkpoint_every=25):
        self.path = path
        self.checkpoint_every = checkpoint_every
        self.data = load_json(path, {})
        self._lock = threading.Lock()
        self._since_checkpoint = 0

    def get(self, key):
        return self.data.get(key)

    def set(self, key, entry):
        with self._lock:
            self.data[key] = entry
            self._since_checkpoint += 1
            due = self._since_checkpoint >= self.checkpoint_every
            if due:
                self._since_checkpoint = 0
        if due:
            self.save()
        return entry

    def save(self):
        with self._lock:
            snapshot = dict(self.data)
        atomic_write_json(self.path, snapshot, indent=None)

    def __len__(self):
        return len(self.data)


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def make_entry(status, *, latitude=None, longitude=None, confidence=None,
               coordinate_source=None, coordinate_accuracy=None,
               coordinate_verification_status=None, osm_id=None, provider=None,
               provider_ids=None, attempts=0, evidence=None, notes=None,
               next_retry_at=None):
    return {
        "status": status,
        "latitude": latitude,
        "longitude": longitude,
        "confidence": confidence,
        "coordinate_source": coordinate_source,
        "coordinate_accuracy": coordinate_accuracy,
        "coordinate_verification_status": coordinate_verification_status,
        "osm_id": osm_id,
        "provider": provider,
        "provider_ids": provider_ids or {},
        "attempts": attempts,
        "last_attempt": utcnow(),
        "next_retry_at": next_retry_at,
        "evidence": evidence or {},
        "notes": notes,
    }


# --------------------------------------------------------------------------- #
# Overpass (bulk OSM discovery)
# --------------------------------------------------------------------------- #

OVERPASS_BUS_QUERY = """
[out:json][timeout:{timeout}];
(
  node["highway"="bus_stop"]({bbox});
  node["public_transport"="platform"]["bus"="yes"]({bbox});
  node["public_transport"="stop_position"]["bus"="yes"]({bbox});
  node["amenity"="bus_station"]({bbox});
  way["amenity"="bus_station"]({bbox});
  relation["amenity"="bus_station"]({bbox});
  nwr["operator"~"MSRTC|Maharashtra State Road",i]({bbox});
  nwr["name"~"Depot|Ag?ar|Bus Stand|Bus Station",i]["amenity"!="bus_station"]({bbox});
);
out center tags;
"""


def bbox_str(bbox):
    s, w, n, e = bbox
    return f"{s},{w},{n},{e}"


def tile_bboxes(bbox=MAHARASHTRA_BBOX, step=1.0, overlap=0.02):
    """Split a bbox into overlapping tiles for controlled Overpass batching."""
    s, w, n, e = bbox
    tiles = []
    lat = s
    while lat < n:
        lat2 = min(lat + step, n)
        lon = w
        while lon < e:
            lon2 = min(lon + step, e)
            tiles.append((round(lat - overlap, 4), round(lon - overlap, 4),
                          round(lat2 + overlap, 4), round(lon2 + overlap, 4)))
            lon += step
        lat += step
    return tiles


def fetch_overpass(client, bbox, timeout=180, endpoints=None):
    """Fetch OSM bus/transport features for one bbox. Returns FetchResult."""
    endpoints = endpoints or OVERPASS_ENDPOINTS
    query = OVERPASS_BUS_QUERY.format(timeout=timeout, bbox=bbox_str(bbox))
    last = None
    for url in endpoints:
        res = client.request("POST", url, expect_json=True, data={"data": query}, timeout=timeout + 20)
        if res.status == STATUS_SUCCESS:
            body = res.json_obj or {}
            remark = str(body.get("remark", "")).lower()
            if "runtime error" in remark or "timed out" in remark or "out of memory" in remark:
                last = FetchResult(STATUS_INVALID_RESPONSE, res.response, None,
                                   res.http_status, res.attempts, remark, url)
                continue
            return res
        last = res
        # try the next mirror on any transient failure
    return last or FetchResult(STATUS_CONNECTION_ERROR)


def osm_objects_from_overpass(body, source_tile=None):
    """Normalise Overpass elements; keyed by (osm_type, osm_id) for dedup."""
    out = {}
    for el in (body or {}).get("elements", []):
        otype = el.get("type")
        oid = el.get("id")
        if otype is None or oid is None:
            continue
        if otype == "node":
            lat, lon = el.get("lat"), el.get("lon")
        else:
            center = el.get("center") or {}
            lat, lon = center.get("lat"), center.get("lon")
        if lat is None or lon is None:
            continue
        key = f"{otype}/{oid}"
        out[key] = {
            "osm_type": otype,
            "osm_id": oid,
            "osm_key": key,
            "latitude": lat,
            "longitude": lon,
            "tags": el.get("tags") or {},
            "source": "overpass",
            "source_tile": source_tile,
            "fetched_at": utcnow(),
        }
    return out


def collect_osm_features(client, cache_path, tiles, progress_every=5, log=print):
    """Fetch + dedup OSM features across tiles, resumable via tile ledger."""
    store = load_json(cache_path, {"features": {}, "tiles_done": [], "tiles_failed": {}})
    features = store.setdefault("features", {})
    tiles_done = set(store.setdefault("tiles_done", []))
    tiles_failed = store.setdefault("tiles_failed", {})

    for i, tile in enumerate(tiles):
        tkey = bbox_str(tile)
        if tkey in tiles_done:
            continue
        res = fetch_overpass(client, tile)
        if res.status != STATUS_SUCCESS:
            tiles_failed[tkey] = {"status": res.status, "at": utcnow(), "error": res.error}
            log(f"  [tile {i+1}/{len(tiles)}] {tkey} -> {res.status} ({res.error})")
            continue
        got = osm_objects_from_overpass(res.json_obj, source_tile=tkey)
        for key, feat in got.items():
            features[key] = feat  # dedup by (type,id)
        tiles_done.add(tkey)
        tiles_failed.pop(tkey, None)
        if (i + 1) % progress_every == 0 or (i + 1) == len(tiles):
            store["tiles_done"] = sorted(tiles_done)
            atomic_write_json(cache_path, store)
            log(f"  [tile {i+1}/{len(tiles)}] {tkey} -> +{len(got)} features (total={len(features)})")
    store["tiles_done"] = sorted(tiles_done)
    atomic_write_json(cache_path, store)
    return store


# --------------------------------------------------------------------------- #
# Nominatim (sequential, polite name resolution)
# --------------------------------------------------------------------------- #

def fetch_nominatim(client, query, district=None):
    params = {
        "q": query,
        "format": "jsonv2",
        "addressdetails": 1,
        "limit": 5,
        "countrycodes": "in",
    }
    return client.request("GET", NOMINATIM_ENDPOINT, expect_json=True, params=params, timeout=20)


# --------------------------------------------------------------------------- #
# Matching / confidence
# --------------------------------------------------------------------------- #

GENERIC_OSM_NAMES = {"BUS STAND", "BUS STATION", "BUS STOP", "MSRTC", "DEPOT", "BUS DEPOT"}
PLACE_TYPES = {"city", "town", "village", "suburb", "hamlet", "neighbourhood",
               "locality", "quarter", "administrative", "isolated_dwelling"}


def classify_osm_object(tags: dict) -> str:
    """Return the object class used for matching decisions.

    Railway stations and settlements are hard-rejected by the caller.  Depot
    detection is token-based so that ordinary place names ending in "nagar"
    (which contains the substring "agar") are NOT treated as depots.

    Note: a *railway* tag is required to classify something as a railway
    station.  `public_transport=station` alone is NOT sufficient -- MSRTC and
    other bus stands are routinely tagged `public_transport=station` together
    with `amenity=bus_station`, and treating that as a railway station would
    discard exactly the objects we want.
    """
    amenity = (tags.get("amenity") or "").lower()
    highway = (tags.get("highway") or "").lower()
    pt = (tags.get("public_transport") or "").lower()
    railway = (tags.get("railway") or "").lower()
    place = (tags.get("place") or "").lower()
    name = _ascii_upper(tags.get("name") or tags.get("name:en") or "")
    toks = {t for t in _TOKEN_SPLIT.split(name) if t}

    if railway:
        return "railway"
    # A railway station is never a valid MSRTC bus facility, even when an
    # adjacent bus bay happens to be tagged `amenity=bus_station` (this is the
    # case for e.g. "Sanpada Railway Station", "Nashik Road Railway Station",
    # which are NMMT/railway infrastructure).  Detect it by name as well as by
    # the `railway=*` tag.
    name_blob = _ascii_upper(" ".join(filter(None, [tags.get("name") or "",
                                                    tags.get("name:en") or "",
                                                    tags.get("name:mr") or ""])))
    name_toks = {t for t in _TOKEN_SPLIT.split(name_blob) if t}
    if name_toks & {"RAILWAY", "RLY", "रेल्वे"}:
        return "railway"
    if amenity == "bus_station":
        return "bus_station"
    if highway == "bus_stop":
        return "bus_stop"
    if pt == "platform":
        return "platform"
    if pt == "stop_position":
        return "stop_position"
    if place in PLACE_TYPES:
        # A settlement (village/town/city) is a centroid, not a facility; the
        # caller hard-rejects these so a settlement centroid can never become a
        # facility coordinate.
        return "settlement"
    if {"DEPOT", "WORKSHOP", "AGAR"} & toks or {"आगार", "कार्यशाळा", "डेपो"} & toks:
        return "depot"
    return "unrelated"


ACCEPTED_BUS_CLASSES = {"bus_station", "bus_stop", "platform", "stop_position", "depot"}
REJECTED_CLASSES = {"railway", "settlement", "unrelated"}


def operator_is_msrtc_compatible(tags: dict) -> bool:
    op = _ascii_upper(tags.get("operator") or "") + " " + _ascii_upper(tags.get("network") or "")
    if "PMPML" in op:  # never match Pune municipal infra to MSRTC
        return False
    return True


def name_overlap(stop, tags: dict) -> float:
    """Best token overlap, across the stop's name variants, with the OSM object.

    Evaluated per variant (max) rather than over the union of variants, so a
    Marathi spelling that does not appear in the OSM name cannot dilute an
    otherwise exact English match. Unicode-aware throughout.
    """
    osm_text = " ".join(filter(None, [tags.get("name") or "", tags.get("name:mr") or "",
                                      tags.get("name:en") or ""]))
    osm_toks = set(name_tokens(osm_text))
    if not osm_toks:
        return 0.0
    best = 0.0
    for vt in stop_name_variant_tokens(stop, include_aliases=True):
        inter = vt & osm_toks
        if inter:
            best = max(best, len(inter) / len(vt))
    return best


def assess_candidate(stop: dict, feat: dict):
    """Return (confidence, evidence), or None if the candidate must be rejected.

    A returned confidence of CONF_AMBIGUOUS means the candidate itself is not
    acceptable AND the stop is inherently ambiguous; the caller routes such
    records to manual review instead of promoting them.
    """
    tags = feat["tags"]
    obj_class = classify_osm_object(tags)
    if obj_class in REJECTED_CLASSES:
        # railway / settlement / unrelated are never valid bus-stop or depot
        # coordinates. A settlement here is a village/town centroid, which must
        # never be used as a facility coordinate.
        return None
    if obj_class not in ACCEPTED_BUS_CLASSES:
        return None
    if not operator_is_msrtc_compatible(tags):
        return None
    if not in_maharashtra_bbox(feat["latitude"], feat["longitude"]):
        return None

    overlap = name_overlap(stop, tags)
    if overlap < 0.5:
        return None

    variants = stop_name_variant_tokens(stop)
    osm_variants = osm_name_variant_tokens(tags)

    evidence = {
        "osm_class": obj_class,
        "name_overlap": round(overlap, 3),
        "osm_name": tags.get("name") or tags.get("name:en"),
        "operator": tags.get("operator"),
        "exact_name": False,
        "osm_distinctive": sorted(osm_variants[0]) if osm_variants else [],
    }

    # A stop whose own name carries no distinctive token (e.g. "BUS STAND") can
    # never be verified by name.
    if not variants:
        evidence["rule"] = "generic_name"
        evidence["stop_distinctive"] = []
        return None

    # An object whose name carries no distinctive token at all (e.g. literally
    # "Bus Stand") cannot corroborate a specific facility.
    if not osm_variants:
        evidence["rule"] = "generic_osm_name"
        evidence["stop_distinctive"] = sorted(variants[0])
        return None

    # Residual-token rule: try every (stop variant, OSM variant) pairing and keep
    # the best one. A leftover stop token means the stop names a place the object
    # does not carry. This is the Devanagari-qualifier fix -- "Beed - परळी" now
    # yields {BEED, परळी} and can no longer collapse to {BEED} and match "Beed
    # Bus Stand". Acceptance is by distinctive-token set EQUALITY, never subset
    # or prefix, so a match is never accepted merely for sharing a parent name or
    # a generic qualifier. Comparing variants separately (rather than over their
    # union) is what lets a Marathi spelling or an English transliteration
    # corroborate the object instead of producing a phantom residual token.
    best = None
    for vt in variants:
        for ot in osm_variants:
            residual = vt - ot
            extra = ot - vt
            score = (len(residual), len(extra))
            if best is None or score < best[0]:
                best = (score, vt, ot, residual)
    _, matched_variant, matched_osm, residual = best
    evidence["stop_distinctive"] = sorted(matched_variant)
    evidence["osm_distinctive"] = sorted(matched_osm)
    if residual:
        evidence["rule"] = "residual_token"
        evidence["residual"] = sorted(residual)
        return None

    # Conflicting-district rule: the OSM object's own address places it in a
    # different district than the stop claims.
    conflict = osm_district_conflict(stop, tags, matched_variant)
    if conflict:
        evidence["rule"] = "obj_district_conflict"
        evidence["conflicting_district"] = conflict
        return None

    # Cross-district HQ rule: the matched facility is named after the HQ town of
    # a district other than the stop's own.
    hq = district_hq_conflict(stop, matched_variant)
    if hq:
        evidence["rule"] = "district_hq_conflict"
        evidence["conflicting_district"] = hq
        return None

    # Gazetteer disambiguation (dataset-internal): the matched facility's place
    # token must exist inside the stop's own district. A token attested only in
    # other districts is a cross-district same-name collision; the record is
    # referred to manual review rather than verified.
    other_districts = district_place_conflict(stop, matched_variant)
    if other_districts:
        evidence["rule"] = "cross_district_place"
        evidence["attested_districts"] = other_districts
        return CONF_AMBIGUOUS, evidence

    district = stop.get("district")

    # A single distinctive token with no district to disambiguate it is
    # ambiguous, not verified: the same name may exist in many districts. Such
    # records are referred to manual review (with the candidate retained) rather
    # than rejected outright.
    if len(matched_variant) == 1 and not district:
        evidence["rule"] = "single_token_no_district"
        return CONF_AMBIGUOUS, evidence

    exact = matched_variant == matched_osm
    generic_name = _ascii_upper(tags.get("name") or tags.get("name:en") or "") in GENERIC_OSM_NAMES
    msrtc_tagged = operator_is_msrtc_compatible(tags) and "MSRTC" in _ascii_upper(
        (tags.get("operator") or "") + (tags.get("network") or ""))
    evidence["exact_name"] = exact

    if obj_class == "bus_station" and exact and not generic_name:
        return CONF_VERIFIED, evidence
    if obj_class == "depot" and exact and not generic_name:
        return CONF_VERIFIED, evidence
    if obj_class in ("bus_station", "depot", "bus_stop") and (exact or msrtc_tagged):
        return CONF_HIGH, evidence
    if exact and not generic_name:
        return CONF_HIGH, evidence
    return CONF_LOW, evidence


def match_stop_against_features(stop: dict, features: dict):
    """Choose candidates for one stop. Returns (confidence, best_feat, evidence)."""
    scored = []
    ambiguous_only = []
    for key, feat in features.items():
        res = assess_candidate(stop, feat)
        if not res:
            continue
        conf, ev = res
        if conf == CONF_AMBIGUOUS:
            ambiguous_only.append((key, feat, ev))
            continue
        scored.append((conf, key, feat, ev))

    if not scored:
        if ambiguous_only:
            return CONF_AMBIGUOUS, None, {
                "rule": ambiguous_only[0][2].get("rule"),
                "candidates": [k for k, _, _ in ambiguous_only[:5]],
            }
        return CONF_UNRESOLVED, None, {}

    order = {CONF_VERIFIED: 0, CONF_HIGH: 1, CONF_LOW: 2}
    scored.sort(key=lambda x: (order[x[0]], -x[3]["name_overlap"]))
    best = scored[0]

    # Ambiguity: same confidence tier, similar score, but different locations.
    top_conf, top_score = best[0], best[3]["name_overlap"]
    rivals = [s for s in scored[1:]
              if s[0] == top_conf and abs(s[3]["name_overlap"] - top_score) <= 0.001
              and (s[2]["latitude"], s[2]["longitude"]) != (best[2]["latitude"], best[2]["longitude"])]
    if rivals:
        return CONF_AMBIGUOUS, None, {"rival_count": len(rivals), "candidates": [s[2]["osm_key"] for s in scored[:5]]}
    return top_conf, best[2], best[3]


# --------------------------------------------------------------------------- #
# Geocoding driver
# --------------------------------------------------------------------------- #

def stop_has_distinctive_name(stop) -> bool:
    """True if the stop name carries at least one non-generic identifying token.

    A stop whose name is empty or made only of generic words ("BUS STAND",
    "DEPOT", ...) cannot support a conclusive "this place does not exist"
    result, because the query itself was not discriminating.
    """
    variants = [stop.get("name_en") or "", stop.get("official_name") or "",
                stop.get("name_mr") or ""]
    variants += list(stop.get("aliases") or [])
    for v in variants:
        if name_tokens(clean_query_name(v)):
            return True
    return False


def entry_from_match(stop, confidence, feat, evidence, provider):
    if feat is None or confidence in (CONF_UNRESOLVED, CONF_AMBIGUOUS):
        if confidence == CONF_AMBIGUOUS:
            status, note = STATUS_MANUAL_REVIEW, "ambiguous candidates — not promoted"
        elif not stop_has_distinctive_name(stop):
            status, note = STATUS_MANUAL_REVIEW, "stop name is generic/unusable — needs manual review"
        else:
            status, note = STATUS_NO_MATCH, "provider responded; no acceptable match"
        return make_entry(status, confidence=confidence, provider=provider,
                          evidence=evidence, notes=note)
    verified = confidence == CONF_VERIFIED
    return make_entry(
        STATUS_SUCCESS,
        latitude=round(feat["latitude"], 7),
        longitude=round(feat["longitude"], 7),
        confidence=confidence,
        coordinate_source=f"SRC_OSM_{provider.upper()}",
        coordinate_accuracy=evidence.get("osm_class"),
        coordinate_verification_status=confidence,
        osm_id=feat["osm_key"],
        provider=provider,
        provider_ids={feat["osm_key"]: feat["osm_id"]},
        evidence=evidence,
        notes=None if verified else "candidate — requires review before promotion",
    )


def iter_target_stops(stops, cache, *, priority_only=True, routes=None, route_stops=None,
                      retry_no_match=False):
    route_stops = route_stops or []
    routes = routes or []
    endpoint_sids = {r["origin_stop_id"] for r in routes} | {r["destination_stop_id"] for r in routes}
    comp_rids = {r["route_id"] for r in routes if r.get("completeness_status") == "complete_verified"}
    comp_sids = {x["stop_id"] for x in route_stops if x["route_id"] in comp_rids}

    for s in stops:
        if s.get("latitude") is not None:
            continue
        entry = cache.get(s["stop_id"])
        if entry is not None:
            st = entry.get("status")
            if st == STATUS_SUCCESS:
                continue
            if st == STATUS_NO_MATCH and not retry_no_match:
                continue
            if not retry_no_match and st not in RETRYABLE_STATUSES:
                continue
        if priority_only and not (s["stop_id"] in endpoint_sids or s["stop_id"] in comp_sids
                                  or s.get("stop_type") == "bus_station"):
            continue
        yield s


def run_geocode(*, limit=None, retry_no_match=False, priority_only=True,
                tiles=None, fetch_osm=True, use_overpass=True, use_nominatim=True,
                client=None, cache_path=CACHE_PATH, features_path=OSM_FEATURES_PATH,
                log=print):
    """Run a bounded geocoding batch. Returns a summary dict.

    A failed request is recorded with a retryable status and never as `no_match`.
    """
    stops = load_json(f"{JSON_DIR}/stops.json", [])
    depots = load_json(f"{JSON_DIR}/depots.json", [])
    routes = load_json(f"{JSON_DIR}/routes.json", [])
    route_stops = load_json(f"{JSON_DIR}/route_stops.json", [])

    client = client or HttpClient(limiter=HostRateLimiter(
        default_interval=1.0,
        per_host={"nominatim": 1.2, "overpass": 2.0},
    ))
    cache = GeoCache(cache_path)

    summary = {"considered": 0, "by_status": {}, "by_confidence": {}}

    def bump(d, k):
        d[k] = d.get(k, 0) + 1

    # --- Overpass bulk features (optional, batched) ------------------------ #
    features = {}
    if fetch_osm and use_overpass:
        tiles = tiles or tile_bboxes()
        store = collect_osm_features(client, features_path, tiles, log=log)
        features = store.get("features", {})

    # --- Match stops against Overpass index -------------------------------- #
    if features:
        for s in iter_target_stops(stops, cache, priority_only=priority_only,
                                   routes=routes, route_stops=route_stops,
                                   retry_no_match=retry_no_match):
            if limit is not None and summary["considered"] >= limit:
                break
            conf, feat, evidence = match_stop_against_features(s, features)
            provider = "overpass" if feat is not None else "overpass"
            entry = entry_from_match(s, conf, feat, evidence, provider)
            entry["attempts"] = (cache.get(s["stop_id"]) or {}).get("attempts", 0) + 1
            cache.set(s["stop_id"], entry)
            summary["considered"] += 1
            bump(summary["by_status"], entry["status"])
            bump(summary["by_confidence"], conf)
        cache.save()

    # --- Nominatim fallback for unresolved names --------------------------- #
    if use_nominatim:
        for s in iter_target_stops(stops, cache, priority_only=priority_only,
                                   routes=routes, route_stops=route_stops,
                                   retry_no_match=retry_no_match):
            if limit is not None and summary["considered"] >= limit:
                break
            name = clean_query_name(s.get("name_en") or "")
            if not name or all(ord(c) > 127 for c in name):
                continue
            dist = s.get("district") or ""
            query = f"{name}, {dist}, Maharashtra, India" if dist else f"{name}, Maharashtra, India"
            res = fetch_nominatim(client, query, district=dist)
            if res.status != STATUS_SUCCESS:
                entry = make_entry(res.status, provider="nominatim",
                                   attempts=(cache.get(s["stop_id"]) or {}).get("attempts", 0) + 1,
                                   evidence={"query": query}, notes=res.error)
            else:
                conf, feat, evidence = pick_nominatim_candidate(s, res.json_obj or [])
                entry = entry_from_match(s, conf, feat, evidence, "nominatim")
                entry["attempts"] = (cache.get(s["stop_id"]) or {}).get("attempts", 0) + 1
                entry["evidence"]["query"] = query
            cache.set(s["stop_id"], entry)
            summary["considered"] += 1
            bump(summary["by_status"], entry["status"])
            bump(summary["by_confidence"], entry.get("confidence") or CONF_UNRESOLVED)
        cache.save()

    summary["cache_total"] = len(cache)
    return summary


NOMINATIM_ACCEPTED = {"bus_station", "bus_stop", "platform", "stop_position", "depot"}


def pick_nominatim_candidate(stop, results):
    """Interpret a Nominatim result list. Never returns settlement/railway."""
    scored = []
    for r in results:
        extratags = r.get("extratags") or {}
        # Nominatim jsonv2 reports the object class in `category`; the legacy
        # `class` field is kept only as a fallback.
        cls = (r.get("category") or r.get("class") or "").lower()
        typ = (r.get("type") or "").lower()
        tags = {
            "name": r.get("name") or (r.get("display_name") or "").split(",")[0],
            "amenity": r.get("amenity") or extratags.get("amenity"),
            "highway": extratags.get("highway"),
            "public_transport": extratags.get("public_transport"),
            "railway": extratags.get("railway"),
            "operator": extratags.get("operator"),
            "place": None,
            "type": r.get("type"),
        }
        # Nominatim category/type mapping
        if cls == "amenity" and typ in NOMINATIM_ACCEPTED:
            tags["amenity"] = typ
        if cls == "highway" and typ == "bus_stop":
            tags["highway"] = "bus_stop"
        if cls == "railway":
            tags["railway"] = typ
        if cls == "place":
            tags["place"] = typ
        osm_type, osm_id = r.get("osm_type"), r.get("osm_id")
        feat = {
            "osm_type": osm_type, "osm_id": osm_id,
            "osm_key": f"{(osm_type or 'n').lower()}/{osm_id}",
            "latitude": float(r["lat"]), "longitude": float(r["lon"]),
            "tags": tags, "source": "nominatim",
        }
        res = assess_candidate(stop, feat)
        if res:
            conf, ev = res
            scored.append((conf, feat, ev))
    if not scored:
        return CONF_UNRESOLVED, None, {}
    order = {CONF_VERIFIED: 0, CONF_HIGH: 1, CONF_LOW: 2}
    scored.sort(key=lambda x: order[x[0]])
    best = scored[0]
    rivals = [s for s in scored[1:] if s[0] == best[0]
              and (s[1]["latitude"], s[1]["longitude"]) != (best[1]["latitude"], best[1]["longitude"])]
    if rivals:
        return CONF_AMBIGUOUS, None, {"rival_count": len(rivals)}
    return best[0], best[1], best[2]


# --------------------------------------------------------------------------- #
# Repair of the historical false no-matches
# --------------------------------------------------------------------------- #

CONNECTION_MARKERS = ("ConnectionError", "Errno 111", "Connection refused",
                      "Max retries exceeded", "NewConnectionError", "RemoteDisconnected")


def looks_like_connection_failure(entry: dict) -> bool:
    if not isinstance(entry, dict):
        return False
    text = " ".join(str(entry.get(k) or "") for k in ("note", "notes", "error"))
    text += " " + json.dumps(entry.get("evidence") or {}, ensure_ascii=False)
    return any(m in text for m in CONNECTION_MARKERS)


def reclassify_false_no_matches(cache_path=CACHE_PATH, log=print, dry_run=False):
    """Reclassify historical connection-related false no-matches as retryable.

    Preserves every original entry under `original_entry`. Never touches a
    successful match. Idempotent.
    """
    data = load_json(cache_path, {})
    changed = 0
    kept_success = 0
    counts = {}
    for key, entry in list(data.items()):
        if not isinstance(entry, dict):
            continue
        if entry.get("latitude") is not None or entry.get("status") == STATUS_SUCCESS:
            kept_success += 1
            continue
        if entry.get("status") == STATUS_CONNECTION_ERROR:
            entry.setdefault("original_entry", {"status": entry.get("previous_status", STATUS_NO_MATCH)})
            entry.setdefault("previous_status", STATUS_NO_MATCH)
            entry["status"] = STATUS_CONNECTION_ERROR
            entry["attempts"] = 0
            entry["next_retry_at"] = None
            counts[STATUS_CONNECTION_ERROR] = counts.get(STATUS_CONNECTION_ERROR, 0) + 1
            changed += 1
        elif entry.get("status") == STATUS_NO_MATCH and (
                entry.get("previous_status") == STATUS_CONNECTION_ERROR or looks_like_connection_failure(entry)):
            entry["original_entry"] = entry.get("original_entry") or {"status": STATUS_NO_MATCH}
            entry["previous_status"] = STATUS_NO_MATCH
            entry["status"] = STATUS_CONNECTION_ERROR
            entry["attempts"] = 0
            counts[STATUS_CONNECTION_ERROR] = counts.get(STATUS_CONNECTION_ERROR, 0) + 1
            changed += 1
        else:
            counts[entry.get("status")] = counts.get(entry.get("status"), 0) + 1
    if not dry_run:
        atomic_write_json(cache_path, data, indent=None)
    log(f"reclassify: changed={changed}, untouched_success={kept_success}, by_status={counts}")
    return {"changed": changed, "kept_success": kept_success, "by_status": counts}


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def _cmd_reclassify(args):
    reclassify_false_no_matches(cache_path=args.cache, dry_run=args.dry_run)


def _cmd_geocode(args):
    tiles = None
    if args.tiles:
        tiles = [tuple(float(x) for x in t.split(",")) for t in args.tiles.split(";")]
    summary = run_geocode(limit=args.limit, retry_no_match=args.retry_no_match,
                          priority_only=not args.all_stops, tiles=tiles,
                          use_overpass=not args.no_overpass,
                          use_nominatim=not args.no_nominatim)
    print(json.dumps(summary, indent=2))


def _cmd_geometry(args):
    from derive_route_geometry import run_osrm_geometry
    run_osrm_geometry(limit=args.limit)


def build_parser():
    p = argparse.ArgumentParser(description="MSRTC geographic pipeline (repaired)")
    p.add_argument("--cache", default=CACHE_PATH)
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("reclassify", help="repair historical false no-matches")
    r.add_argument("--dry-run", action="store_true")
    r.set_defaults(func=_cmd_reclassify)

    g = sub.add_parser("geocode", help="run a bounded geocoding batch")
    g.add_argument("--limit", type=int, default=None)
    g.add_argument("--retry-no-match", action="store_true")
    g.add_argument("--all-stops", action="store_true", help="ignore priority filter")
    g.add_argument("--tiles", default=None, help="semicolon-separated 's,w,n,e' tiles")
    g.add_argument("--no-overpass", action="store_true")
    g.add_argument("--no-nominatim", action="store_true")
    g.set_defaults(func=_cmd_geocode)

    m = sub.add_parser("geometry", help="derive OSRM geometry (separate stage)")
    m.add_argument("--limit", type=int, default=None)
    m.set_defaults(func=_cmd_geometry)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
