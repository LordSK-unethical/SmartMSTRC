"""Immutable domain records and status vocabularies.

Every enum value below is copied verbatim from the Smart MSRTC prototype
dataset dictionary (``Data Collection/msrtc-maharashtra-dataset/prototype``),
so the API never invents a status that the source data does not actually use.

The domain records intentionally keep *missing values as ``None``*. They never
substitute a guess: a stop without coordinates has ``latitude``/``longitude``
``None``; a service without a known operating-days value has
``operating_days=None`` (which is reported as "unknown", never "daily").
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from typing import Generic, TypeVar

T = TypeVar("T")


class PrototypeGroup(StrEnum):
    """Dataset readiness group (dataset dictionary §2.1)."""

    A_PROTOTYPE_READY = "A_prototype_ready"
    B_INCOMPLETE_STATEWIDE = "B_incomplete_statewide"


class PrototypeStatus(StrEnum):
    """Route readiness classification (dataset dictionary §2.2)."""

    VERIFIED = "verified"
    SOURCED_UNVERIFIED = "sourced_unverified"
    NEEDS_REVIEW = "needs_review"
    UNRESOLVED = "unresolved"


class VerificationStatus(StrEnum):
    """How strongly a record is sourced (dataset dictionary §2.3)."""

    OFFICIAL_VERIFIED = "official_verified"
    OFFICIAL_OBSERVED = "official_observed"
    THIRD_PARTY_VERIFIED = "third_party_verified"
    UNVERIFIED = "unverified"


class CompletenessStatus(StrEnum):
    """How complete a route's ordered stop sequence is (dataset dictionary §2.3)."""

    COMPLETE_VERIFIED = "complete_verified"
    PARTIAL_VERIFIED = "partial_verified"
    ENDPOINT_ONLY = "endpoint_only"
    CANDIDATE_UNVERIFIED = "candidate_unverified"


class RouteType(StrEnum):
    """Route category (dataset dictionary §3.1)."""

    INTERDISTRICT = "interdistrict"
    INTRADISTRICT = "intradistrict"
    INTERSTATE = "interstate"
    AC_EXPRESS = "ac_express"
    CANDIDATE_THIRD_PARTY = "candidate_third_party"


class StopType(StrEnum):
    """Stop classification (dataset dictionary §3.2)."""

    BUS_STAND = "bus_stand"
    BOARDING_STOP = "boarding_stop"
    BUS_STATION = "bus_station"
    DEPOT = "depot"


class GeometryClass(StrEnum):
    """Geometry provenance class (dataset dictionary §4)."""

    ROUTE_DERIVED_ROAD_NETWORK_OSRM = "route_geometry_derived_road_network_osrm"
    ROUTE_STRAIGHT_LINE_APPROXIMATION = "route_geometry_straight_line_approximation"
    STOP_POINT_VERIFIED_OSM = "stop_point_verified_osm"
    STOP_POINT_CANDIDATE = "stop_point_candidate"
    POINT_QUARANTINED_DO_NOT_USE = "point_quarantined_do_not_use"
    DEPOT_POINT_PROVISIONAL = "depot_point_provisional"
    #: Used by this API when the dataset holds no geometry for the route.
    UNAVAILABLE = "unavailable"


class CoordinateStatus(StrEnum):
    """How this API classifies a stop's coordinate.

    This is an API-facing vocabulary (documented, not a dataset field). It lets
    a client tell reliable coordinates apart from approximate ones and makes the
    handling of quarantined matches explicit:

    * ``verified`` — accepted OSM-derived point (``stop_point_verified_osm``);
    * ``provisional`` — a candidate match to investigate first;
    * ``quarantined`` — a candidate existed but was excluded because it is
      geometrically inconsistent with the stop's district; coordinates are
      therefore **not** returned;
    * ``unavailable`` — the dataset holds no coordinate for the stop.
    """

    VERIFIED = "verified"
    PROVISIONAL = "provisional"
    QUARANTINED = "quarantined"
    UNAVAILABLE = "unavailable"


class LocationConfidence(StrEnum):
    """Confidence label carried by the dataset's geographic layers (§4)."""

    VERIFIED = "verified"
    HIGH_CONFIDENCE_CANDIDATE = "high_confidence_candidate"
    LOW_CONFIDENCE_CANDIDATE = "low_confidence_candidate"
    QUARANTINED = "quarantined"


class ScheduleType(StrEnum):
    """Service scheduling basis (dataset dictionary §2.3)."""

    DATE_SPECIFIC_OBSERVED = "date_specific_observed"


class ValidityPeriod(StrEnum):
    """Fare validity basis (dataset dictionary §2.3)."""

    DATE_SPECIFIC_OBSERVATION = "date_specific_observation"


class Currency(StrEnum):
    """Currency reported alongside observed fares (dataset dictionary §3.4)."""

    INR = "INR"


@dataclass(frozen=True, slots=True)
class GeoPoint:
    """A WGS84 coordinate. ``None`` on a record means "not available"."""

    latitude: float
    longitude: float


@dataclass(frozen=True, slots=True)
class Page(Generic[T]):
    """A slice of a larger collection, with the total count for pagination."""

    items: tuple[T, ...]
    total: int


@dataclass(frozen=True, slots=True)
class Route:
    """A route record (dataset dictionary §3.1)."""

    route_id: str
    route_name: str | None
    origin_name: str | None
    destination_name: str | None
    origin_stop_id: str | None
    destination_stop_id: str | None
    origin_district: str | None
    destination_district: str | None
    direction: str | None
    route_type: RouteType | None
    route_distance_km: float | None
    estimated_duration: str | None
    stop_count: int | None
    operating_status: str | None
    operator: str | None
    completeness_status: CompletenessStatus | None
    verification_status: VerificationStatus | None
    prototype_status: PrototypeStatus | None
    prototype_group: PrototypeGroup | None
    geometry_status: str | None
    crosses_state_boundary: bool | None
    districts_traversed: tuple[str, ...] = ()
    source_ids: tuple[str, ...] = ()
    notes: str | None = None


def _strip_unusable_coordinates(
    record: object, *, status: CoordinateStatus | None, has_confidence: bool = False
) -> None:
    """Null coordinates whose status forbids exposing them as a location.

    Enforced here, in the domain layer, so *every* provider (mock today,
    PostgreSQL tomorrow) inherits the invariant: a ``quarantined`` or
    ``unavailable`` coordinate is never served as a usable location.
    """
    if status in (CoordinateStatus.QUARANTINED, CoordinateStatus.UNAVAILABLE):
        object.__setattr__(record, "latitude", None)
        object.__setattr__(record, "longitude", None)
        if has_confidence and status is CoordinateStatus.UNAVAILABLE:
            object.__setattr__(record, "location_confidence", None)


@dataclass(frozen=True, slots=True)
class RouteStop:
    """A single entry in a route's ordered stop sequence (dataset dictionary §3.3).

    ``stop_sequence`` is preserved exactly as stored (1..N); repeated stops keep
    their own sequence numbers and are never de-duplicated or re-sorted.
    """

    stop_sequence: int
    stop_id: str
    stop_name: str | None
    stop_code: str | None
    stage_no: int | None
    district: str | None
    distance_from_origin_km: float | None
    arrival_time_offset: str | None
    departure_time_offset: str | None
    boarding_allowed: bool | None
    alighting_allowed: bool | None
    is_origin: bool
    is_destination: bool
    verification_status: str | None
    #: Joined stop details (may be ``None`` when the stop is unknown).
    stop_type: StopType | None = None
    latitude: float | None = None
    longitude: float | None = None
    coordinate_status: CoordinateStatus | None = None
    coordinate_verification_status: str | None = None

    def __post_init__(self) -> None:
        _strip_unusable_coordinates(self, status=self.coordinate_status)


@dataclass(frozen=True, slots=True)
class RouteGeometry:
    """Route geometry with explicit provenance (dataset dictionary §4).

    ``official_geometry`` is always ``False``: the dataset contains no official
    MSRTC geometry. Derived and approximate geometry must never be presented as
    official or precise.
    """

    route_id: str
    available: bool
    geometry_class: GeometryClass
    official_geometry: bool
    geometry_type: str | None
    #: ``(longitude, latitude)`` pairs — GeoJSON order. Never (lat, lon).
    coordinates: tuple[tuple[float, float], ...]
    source: str | None = None
    note: str | None = None
    geolocated_stops_used: int | None = None
    total_stops: int | None = None
    derived_at: str | None = None


@dataclass(frozen=True, slots=True)
class Stop:
    """A stop / bus stand / bus station / depot-as-stop (dataset dictionary §3.2)."""

    stop_id: str
    official_name: str | None
    name_en: str | None
    name_mr: str | None
    stop_code: str | None
    stop_type: StopType | None
    district: str | None
    taluka: str | None
    city_or_town: str | None
    state: str | None
    latitude: float | None
    longitude: float | None
    coordinate_source: str | None
    coordinate_accuracy: str | None
    coordinate_verification_status: str | None
    coordinate_status: CoordinateStatus
    location_confidence: LocationConfidence | None
    verification_status: VerificationStatus | None
    is_passenger_stop: bool | None
    is_depot: bool | None
    aliases: tuple[str, ...] = ()
    source_ids: tuple[str, ...] = ()
    notes: str | None = None

    def __post_init__(self) -> None:
        _strip_unusable_coordinates(self, status=self.coordinate_status, has_confidence=True)


@dataclass(frozen=True, slots=True)
class Service:
    """An observed service for one travel date (dataset dictionary §3.4)."""

    service_id: str
    route_id: str | None
    service_no: str | None
    service_name: str | None
    service_category: str | None
    bus_type: str | None
    departure_stop_id: str | None
    departure_time: str | None
    arrival_stop_id: str | None
    arrival_time: str | None
    duration: str | None
    operating_days: str | None
    schedule_type: ScheduleType | None
    service_status: str | None
    currency: Currency | None
    fare: float | None
    observation_date: date | None
    verification_status: VerificationStatus | None
    source_id: str | None = None
    notes: str | None = None


@dataclass(frozen=True, slots=True)
class Fare:
    """An observed fare for one travel date (dataset dictionary §3.5)."""

    fare_id: str
    route_id: str | None
    origin_stop_id: str | None
    origin_name: str | None
    destination_stop_id: str | None
    destination_name: str | None
    service_category: str | None
    bus_type: str | None
    adult_fare: float | None
    child_fare: float | None
    concession_category: str | None
    currency: Currency | None
    observation_date: date | None
    validity_period: ValidityPeriod | None
    verification_status: VerificationStatus | None
    source_id: str | None = None
    notes: str | None = None


@dataclass(frozen=True, slots=True)
class Division:
    """An MSRTC administrative division (dataset dictionary §3.7).

    A division is **not** interchangeable with a district. The dataset records a
    district's ``msrtc_division`` separately from the district's own name, and
    the division that covers a district may be named after a different place.
    Divisions here are derived only from values the dataset actually carries
    (a depot's ``division`` and a district's ``msrtc_division``); none is
    invented.
    """

    division_id: str
    name: str
    region: str | None
    state: str | None
    district_count: int
    depot_count: int
    source_ids: tuple[str, ...] = ()
    notes: str | None = None


@dataclass(frozen=True, slots=True)
class District:
    """A district record (dataset dictionary §3.7).

    Counts are the dataset's own rollups. A value is ``None`` when the dataset
    does not record it — it is never estimated.
    """

    district_id: str
    district_name: str
    msrtc_division: str | None
    msrtc_region: str | None
    state: str | None
    depot_count: int | None
    stop_count: int | None
    stops_with_coords_count: int | None
    routes_originating_count: int | None
    routes_terminating_count: int | None
    routes_traversing_count: int | None
    complete_routes_count: int | None
    partial_or_endpoint_routes_count: int | None
    services_count: int | None
    coverage_status: str | None
    last_research_date: date | None
    historical_names: tuple[str, ...] = ()
    source_ids: tuple[str, ...] = ()
    notes: str | None = None


@dataclass(frozen=True, slots=True)
class Depot:
    """A depot record (dataset dictionary §3.6).

    Depot coordinates are frequently **absent** in the dataset, and the few
    provisional coordinates that exist are not identity-confirmed. This record
    therefore carries an explicit :class:`CoordinateStatus` and never presents an
    unconfirmed point as a verified location. ``district`` and ``division`` are
    ``None`` when the dataset does not record them; they are never guessed from
    a depot's name.
    """

    depot_id: str
    depot_name_en: str | None
    depot_name_mr: str | None
    division: str | None
    district: str | None
    state: str | None
    std_code: str | None
    phone: str | None
    mobile: str | None
    latitude: float | None
    longitude: float | None
    coordinate_status: CoordinateStatus
    coordinate_source: str | None
    coordinate_accuracy: str | None
    coordinate_identity_confirmed: bool | None
    osm_id: str | None
    linked_stop_id: str | None
    historical_stop_ids: tuple[str, ...]
    verification_status: VerificationStatus | None
    manual_review: bool | None
    source_ids: tuple[str, ...] = ()
    notes: str | None = None

    def __post_init__(self) -> None:
        _strip_unusable_coordinates(self, status=self.coordinate_status)


@dataclass(frozen=True, slots=True)
class JourneyPlan:
    """A complete origin→destination plan of one or two direct legs.

    ``legs`` has length 1 for a direct journey or 2 when exactly one
    transfer is required. The transfer stop is the destination of leg 1 and
    the boarding stop of leg 2 (same ``stop_id``). No departure times are
    asserted: legs are route-based suggestions over observed services.
    """

    legs: tuple[JourneyMatch, ...]

    @property
    def transfer_stop_id(self) -> str | None:
        if len(self.legs) < 2:
            return None
        return self.legs[0].destination_stop.stop_id

    @property
    def intermediate_count(self) -> int:
        return sum(len(leg.intermediate_stops) for leg in self.legs)


@dataclass(frozen=True, slots=True)
class JourneyMatch:
    """A valid journey from a boarding stop to a later destination stop.

    The boarding stop always precedes the destination stop in the route's
    ordered sequence; reverse journeys are never assumed.
    """

    route: Route
    boarding_stop: RouteStop
    destination_stop: RouteStop
    intermediate_stops: tuple[RouteStop, ...]
    total_stops: int
    #: Number of date-specific observed services on record for the route. Zero
    #: means no service was observed; it is never a timetable guarantee.
    observed_service_count: int = 0


class UserRole(StrEnum):
    """Roles a user account can hold.

    The set is intentionally small and extensible. New roles can be added here
    without changing the authentication flow; only the role checks that care
    about the new role need to be updated.
    """

    PASSENGER = "passenger"
    CONDUCTOR = "conductor"
    ADMINISTRATOR = "administrator"


#: Roles a member of the public may self-register into. Privileged roles are
#: never selectable through the public registration endpoint.
PUBLIC_REGISTRABLE_ROLES: frozenset[UserRole] = frozenset({UserRole.PASSENGER})


class UserStatus(StrEnum):
    """Account lifecycle status.

    Only :attr:`ACTIVE` accounts may authenticate. ``SUSPENDED`` and
    ``DISABLED`` accounts are rejected at login.
    """

    ACTIVE = "active"
    SUSPENDED = "suspended"
    DISABLED = "disabled"


@dataclass(frozen=True, slots=True)
class User:
    """A user account as exposed to the service layer.

    This record deliberately carries **no** password material. Password hashes
    live only inside the user provider and are never part of this public record,
    so a hash can never be serialized into an API response by accident.

    ``source`` labels where the record came from (``mock_provider`` today). It
    makes it explicit that these accounts are development data and not real
    MSRTC credentials.
    """

    user_id: str
    email: str
    full_name: str | None
    phone: str | None
    role: UserRole
    status: UserStatus
    created_at: datetime
    updated_at: datetime
    source: str = "mock_provider"


# --- Phase 5 operational foundations -------------------------------------- #
# These records are backed by PostgreSQL only. In mock mode the operations
# endpoints return 503 rather than pretending in-memory records are real.


class TripStatus(StrEnum):
    """Lifecycle states of a planned/operated trip."""

    SCHEDULED = "scheduled"
    BOARDING = "boarding"
    DEPARTED = "departed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    BREAKDOWN = "breakdown"


@dataclass(frozen=True, slots=True)
class Trip:
    """A single planned or operated run on a route."""

    trip_id: str
    route_id: str
    status: TripStatus
    service_id: str | None = None
    vehicle_registration: str | None = None
    conductor_user_id: str | None = None
    planned_departure_at: datetime | None = None
    actual_departure_at: datetime | None = None
    created_by: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class TicketStatus(StrEnum):
    """Lifecycle states of a ticket record."""

    ISSUED = "issued"
    CANCELLED = "cancelled"
    USED = "used"


@dataclass(frozen=True, slots=True)
class Ticket:
    """A ticket record priced from an observed fare.

    ``payment_status`` is ``not_integrated``: issuing a ticket record does
    not claim any payment was taken (no payment integration exists).
    """

    ticket_id: str
    passenger_user_id: str
    route_id: str
    status: TicketStatus
    origin_stop_id: str | None = None
    destination_stop_id: str | None = None
    trip_id: str | None = None
    fare_id: str | None = None
    adult_count: int = 1
    total_fare: float | None = None
    currency: Currency | None = None
    payment_status: str = "not_integrated"
    issued_at: datetime | None = None
    created_at: datetime | None = None


class OccupancyKind(StrEnum):
    """Whether a passenger count was observed or estimated."""

    OBSERVED = "observed"
    ESTIMATED = "estimated"


@dataclass(frozen=True, slots=True)
class OccupancyObservation:
    """A headcount observation for a trip (never confirmed seat availability)."""

    observation_id: str
    trip_id: str
    occupancy_count: int
    kind: OccupancyKind
    boarded_count: int | None = None
    alighted_count: int | None = None
    source: str = "conductor_manual"
    recorded_by: str | None = None
    recorded_at: datetime | None = None


# --- Headcount snapshots (dummy provider first; PostgreSQL later) ----------- #
# A snapshot is the passenger-facing "estimated passengers aboard" value for
# one trip. It is an estimate, never confirmed seat availability. The first
# implementation is served by an explicitly simulated dummy provider
# (``is_demo=True``); a real provider will compute the same record from
# conductor boarding/alighting events for real trips.


class CrowdingLevel(StrEnum):
    """Passenger-facing crowding category derived from occupancy percentage."""

    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


#: Occupancy percentage at or above which a bus counts as moderately crowded.
MODERATE_OCCUPANCY_PERCENTAGE = 40.0
#: Occupancy percentage at or above which a bus counts as highly crowded.
HIGH_OCCUPANCY_PERCENTAGE = 75.0


def crowding_level_for(occupancy_percentage: float) -> CrowdingLevel:
    """Classify an occupancy percentage (0–100) into a crowding level."""
    if occupancy_percentage >= HIGH_OCCUPANCY_PERCENTAGE:
        return CrowdingLevel.HIGH
    if occupancy_percentage >= MODERATE_OCCUPANCY_PERCENTAGE:
        return CrowdingLevel.MODERATE
    return CrowdingLevel.LOW


@dataclass(frozen=True, slots=True)
class HeadcountSnapshot:
    """Estimated passengers aboard one trip at ``updated_at``.

    ``passengers_onboard`` is an estimate of people currently on the bus. It
    is not a seat-availability figure and must never be sold or presented as
    one. ``vehicle_capacity`` is the demo-defined (later: vehicle-record)
    capacity the estimate is measured against.
    """

    trip_id: str
    passengers_onboard: int
    vehicle_capacity: int
    updated_at: datetime
    route_id: str | None = None
    source: str = "dummy_provider"
    is_demo: bool = True

    def __post_init__(self) -> None:
        if not self.trip_id.strip():
            raise ValueError("trip_id must not be empty.")
        if self.vehicle_capacity <= 0:
            raise ValueError("vehicle_capacity must be greater than zero.")
        if self.passengers_onboard < 0:
            raise ValueError("passengers_onboard must not be negative.")
        if self.passengers_onboard > self.vehicle_capacity:
            raise ValueError("passengers_onboard must not exceed vehicle_capacity.")

    @property
    def occupancy_percentage(self) -> float:
        """Occupancy as a percentage (one decimal place) of capacity."""
        return round(100.0 * self.passengers_onboard / self.vehicle_capacity, 1)

    @property
    def crowding_level(self) -> CrowdingLevel:
        return crowding_level_for(self.occupancy_percentage)
