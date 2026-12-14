"""Row → domain-record mapping for the PostgreSQL providers.

Enum conversion is defensive: a stored value outside the API vocabulary
maps to ``None`` rather than crashing a read (dataset vocabularies were
audited to match, so this should never trigger on imported data).
"""

from __future__ import annotations

from enum import StrEnum
from typing import TypeVar

from app.database.models import (
    DepotRow,
    DistrictRow,
    FareRow,
    OccupancyObservationRow,
    RouteGeometryRow,
    RouteRow,
    RouteStopRow,
    ServiceRow,
    StopRow,
    TicketRow,
    TripRow,
    UserRow,
)
from app.domain.models import (
    CompletenessStatus,
    CoordinateStatus,
    Currency,
    Depot,
    District,
    Fare,
    GeometryClass,
    LocationConfidence,
    OccupancyKind,
    OccupancyObservation,
    Page,
    PrototypeGroup,
    PrototypeStatus,
    Route,
    RouteGeometry,
    RouteStop,
    RouteType,
    ScheduleType,
    Service,
    Stop,
    StopType,
    Ticket,
    TicketStatus,
    Trip,
    TripStatus,
    User,
    UserRole,
    UserStatus,
    ValidityPeriod,
    VerificationStatus,
)

_E = TypeVar("_E", bound=StrEnum)


def _enum(cls: type[_E], value: str | None) -> _E | None:
    if value is None:
        return None
    try:
        return cls(value)
    except ValueError:
        return None


def _tuple_strs(value: object) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(str(item) for item in value)
    return ()


def stop_to_domain(row: StopRow) -> Stop:
    return Stop(
        stop_id=row.stop_id,
        official_name=row.official_name,
        name_en=row.name_en,
        name_mr=row.name_mr,
        stop_code=row.stop_code,
        stop_type=_enum(StopType, row.stop_type),
        district=row.district,
        taluka=row.taluka,
        city_or_town=row.city_or_town,
        state=row.state,
        latitude=row.latitude,
        longitude=row.longitude,
        coordinate_source=row.coordinate_source,
        coordinate_accuracy=row.coordinate_accuracy,
        coordinate_verification_status=row.coordinate_verification_status,
        coordinate_status=_enum(CoordinateStatus, row.coordinate_status)
        or CoordinateStatus.UNAVAILABLE,
        location_confidence=(
            LocationConfidence.VERIFIED
            if row.coordinate_status == CoordinateStatus.VERIFIED.value
            else None
        ),
        verification_status=_enum(VerificationStatus, row.verification_status),
        is_passenger_stop=row.is_passenger_stop,
        is_depot=row.is_depot,
        aliases=_tuple_strs(row.aliases),
        source_ids=_tuple_strs(row.source_ids),
        notes=row.notes,
    )


def route_to_domain(row: RouteRow) -> Route:
    return Route(
        route_id=row.route_id,
        route_name=row.route_name,
        origin_name=row.origin_name,
        destination_name=row.destination_name,
        origin_stop_id=row.origin_stop_id,
        destination_stop_id=row.destination_stop_id,
        origin_district=row.origin_district,
        destination_district=row.destination_district,
        direction=row.direction,
        route_type=_enum(RouteType, row.route_type),
        route_distance_km=row.route_distance_km,
        estimated_duration=row.estimated_duration,
        stop_count=row.stop_count,
        operating_status=row.operating_status,
        operator=row.operator,
        completeness_status=_enum(CompletenessStatus, row.completeness_status),
        verification_status=_enum(VerificationStatus, row.verification_status),
        prototype_status=_enum(PrototypeStatus, row.prototype_status),
        prototype_group=_enum(PrototypeGroup, row.prototype_group),
        geometry_status=row.geometry_status,
        crosses_state_boundary=row.crosses_state_boundary,
        districts_traversed=_tuple_strs(row.districts_traversed),
        source_ids=_tuple_strs(row.source_ids),
        notes=row.notes,
    )


def route_stop_to_domain(row: RouteStopRow) -> RouteStop:
    stop = row.stop
    return RouteStop(
        stop_sequence=row.stop_sequence,
        stop_id=row.stop_id,
        stop_name=row.stop_name,
        stop_code=row.stop_code,
        stage_no=int(row.stage_no)
        if row.stage_no is not None and _is_int_text(row.stage_no)
        else None,
        district=row.district,
        distance_from_origin_km=row.distance_from_origin_km,
        arrival_time_offset=row.arrival_time_offset,
        departure_time_offset=row.departure_time_offset,
        boarding_allowed=row.boarding_allowed,
        alighting_allowed=row.alighting_allowed,
        is_origin=bool(row.is_origin),
        is_destination=bool(row.is_destination),
        verification_status=row.verification_status,
        stop_type=_enum(StopType, stop.stop_type) if stop else None,
        latitude=stop.latitude if stop else None,
        longitude=stop.longitude if stop else None,
        coordinate_status=(
            (_enum(CoordinateStatus, stop.coordinate_status) or CoordinateStatus.UNAVAILABLE)
            if stop
            else None
        ),
        coordinate_verification_status=(stop.coordinate_verification_status if stop else None),
    )


def _is_int_text(value: str | None) -> bool:
    if value is None:
        return False
    try:
        int(value)
        return True
    except ValueError:
        return False


def geometry_to_domain(row: RouteGeometryRow) -> RouteGeometry:
    coordinates = tuple(
        (float(pair[0]), float(pair[1]))
        for pair in (row.coordinates or [])
        if isinstance(pair, (list, tuple)) and len(pair) == 2
    )
    return RouteGeometry(
        route_id=row.route_id,
        available=bool(row.available),
        geometry_class=_enum(GeometryClass, row.geometry_class) or GeometryClass.UNAVAILABLE,
        official_geometry=bool(row.official_geometry),
        geometry_type=row.geometry_type,
        coordinates=coordinates,
        source=row.source,
        note=row.note,
        geolocated_stops_used=row.geolocated_stops_used,
        total_stops=row.total_stops,
        derived_at=row.derived_at,
    )


def unavailable_geometry(route_id: str) -> RouteGeometry:
    """Mock-parity synthesized record: known route, no geometry on file."""
    return RouteGeometry(
        route_id=route_id,
        available=False,
        geometry_class=GeometryClass.UNAVAILABLE,
        official_geometry=False,
        geometry_type=None,
        coordinates=(),
        note="No geometry is available for this route in the dataset.",
    )


def service_to_domain(row: ServiceRow) -> Service:
    return Service(
        service_id=row.service_id,
        route_id=row.route_id,
        service_no=row.service_no,
        service_name=row.service_name,
        service_category=row.service_category,
        bus_type=row.bus_type,
        departure_stop_id=row.departure_stop_id,
        departure_time=row.departure_time,
        arrival_stop_id=row.arrival_stop_id,
        arrival_time=row.arrival_time,
        duration=row.duration,
        operating_days=row.operating_days,
        schedule_type=_enum(ScheduleType, row.schedule_type),
        service_status=row.service_status,
        currency=_enum(Currency, row.currency),
        fare=row.fare,
        observation_date=row.observation_date,
        verification_status=_enum(VerificationStatus, row.verification_status),
        source_id=row.source_id,
        notes=row.notes,
    )


def fare_to_domain(row: FareRow) -> Fare:
    return Fare(
        fare_id=row.fare_id,
        route_id=row.route_id,
        origin_stop_id=row.origin_stop_id,
        origin_name=row.origin_name,
        destination_stop_id=row.destination_stop_id,
        destination_name=row.destination_name,
        service_category=row.service_category,
        bus_type=row.bus_type,
        adult_fare=row.adult_fare,
        child_fare=row.child_fare,
        concession_category=row.concession_category,
        currency=_enum(Currency, row.currency),
        observation_date=row.observation_date,
        validity_period=_enum(ValidityPeriod, row.validity_period),
        verification_status=_enum(VerificationStatus, row.verification_status),
        source_id=row.source_id,
        notes=row.notes,
    )


def depot_to_domain(row: DepotRow) -> Depot:
    return Depot(
        depot_id=row.depot_id,
        depot_name_en=row.depot_name_en,
        depot_name_mr=row.depot_name_mr,
        division=row.division,
        district=row.district,
        state=row.state,
        std_code=row.std_code,
        phone=row.phone,
        mobile=row.mobile,
        latitude=row.latitude,
        longitude=row.longitude,
        coordinate_status=_enum(CoordinateStatus, row.coordinate_status)
        or CoordinateStatus.UNAVAILABLE,
        coordinate_source=row.coordinate_source,
        coordinate_accuracy=row.coordinate_accuracy,
        coordinate_identity_confirmed=None,
        osm_id=row.osm_id,
        linked_stop_id=row.linked_stop_id,
        historical_stop_ids=_tuple_strs(row.historical_stop_ids),
        verification_status=_enum(VerificationStatus, row.verification_status),
        manual_review=row.manual_review,
        source_ids=_tuple_strs(row.source_ids),
        notes=row.notes,
    )


def district_to_domain(row: DistrictRow) -> District:
    return District(
        district_id=row.district_id,
        district_name=row.district_name,
        msrtc_division=row.msrtc_division,
        msrtc_region=row.msrtc_region,
        state=row.state,
        depot_count=row.depot_count,
        stop_count=row.stop_count,
        stops_with_coords_count=row.stops_with_coords_count,
        routes_originating_count=row.routes_originating_count,
        routes_terminating_count=row.routes_terminating_count,
        routes_traversing_count=row.routes_traversing_count,
        complete_routes_count=row.complete_routes_count,
        partial_or_endpoint_routes_count=row.partial_or_endpoint_routes_count,
        services_count=row.services_count,
        coverage_status=row.coverage_status,
        last_research_date=row.last_research_date,
        historical_names=_tuple_strs(row.historical_names),
        source_ids=_tuple_strs(row.source_ids),
        notes=row.notes,
    )


def user_to_domain(row: UserRow) -> User:
    return User(
        user_id=row.user_id,
        email=row.email,
        full_name=row.full_name,
        phone=row.phone,
        role=UserRole(row.role),
        status=UserStatus(row.status),
        created_at=row.created_at,
        updated_at=row.updated_at,
        source=row.source or "postgres",
    )


def paginate(session, stmt, *, page: int, page_size: int, mapper) -> Page:
    """Count-before-slice pagination with stable PK ordering applied by caller."""
    from sqlalchemy import func, select

    total = session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = session.scalars(stmt.limit(page_size).offset((page - 1) * page_size)).all()
    return Page(items=tuple(mapper(row) for row in rows), total=int(total or 0))


# --- Phase 5 operational mappings ----------------------------------------- #


def trip_to_domain(row: TripRow) -> Trip:
    return Trip(
        trip_id=row.trip_id,
        route_id=row.route_id,
        status=_enum(TripStatus, row.status) or TripStatus.SCHEDULED,
        service_id=row.service_id,
        vehicle_registration=row.vehicle_registration,
        conductor_user_id=row.conductor_user_id,
        planned_departure_at=row.planned_departure_at,
        actual_departure_at=row.actual_departure_at,
        created_by=row.created_by,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def ticket_to_domain(row: TicketRow) -> Ticket:
    return Ticket(
        ticket_id=row.ticket_id,
        passenger_user_id=row.passenger_user_id,
        route_id=row.route_id,
        status=_enum(TicketStatus, row.status) or TicketStatus.ISSUED,
        origin_stop_id=row.origin_stop_id,
        destination_stop_id=row.destination_stop_id,
        trip_id=row.trip_id,
        fare_id=row.fare_id,
        adult_count=row.adult_count,
        total_fare=row.total_fare,
        currency=_enum(Currency, row.currency),
        payment_status=row.payment_status,
        issued_at=row.issued_at,
        created_at=row.created_at,
    )


def occupancy_to_domain(row: OccupancyObservationRow) -> OccupancyObservation:
    return OccupancyObservation(
        observation_id=row.observation_id,
        trip_id=row.trip_id,
        occupancy_count=row.occupancy_count,
        kind=_enum(OccupancyKind, row.kind) or OccupancyKind.OBSERVED,
        boarded_count=row.boarded_count,
        alighted_count=row.alighted_count,
        source=row.source,
        recorded_by=row.recorded_by,
        recorded_at=row.recorded_at,
    )
