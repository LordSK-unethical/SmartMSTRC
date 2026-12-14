"""PostgreSQL schema (SQLAlchemy 2.0 declarative models).

Tables mirror the canonical MSRTC dataset (``Data Collection/.../json/*.json``)
plus persistent users and the Phase 5 operational foundations (trips,
tickets, occupancy observations). Design rules:

* Dataset string ids are primary keys (stable source identifiers; the
  importer upserts on them, making re-imports idempotent).
* District/division references stay **text** exactly as recorded in the
  dataset (they are names, include non-Maharashtra values for interstate
  routes, and are frequently null) — see docs/DATA_MAPPING.md.
* Quality/provenance columns (``verification_status``,
  ``coordinate_verification_status``, ``source_ids``, …) are preserved
  verbatim; nothing is upgraded from provisional to verified.
* List-typed dataset fields are stored as JSON arrays.
* Coordinate pair columns are plain floats in ``stops``/``depots``;
  ``coordinate_status`` is the API-facing derivation stored at import time
  (``verified|provisional|unavailable``; quarantined points are never
  imported as stop locations).
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Double,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Declarative base for all Smart MSRTC tables."""


def _text_pk() -> Mapped[str]:
    return mapped_column(String, primary_key=True)


class SourceRow(Base):
    __tablename__ = "sources"

    source_id: Mapped[str] = _text_pk()
    source_name: Mapped[str | None] = mapped_column(Text)
    source_type: Mapped[str | None] = mapped_column(String)
    organization: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    document_title: Mapped[str | None] = mapped_column(Text)
    publication_date: Mapped[str | None] = mapped_column(String)
    access_date: Mapped[str | None] = mapped_column(String)
    page_number: Mapped[str | None] = mapped_column(String)
    relevant_section: Mapped[str | None] = mapped_column(Text)
    license_or_usage_notes: Mapped[str | None] = mapped_column(Text)
    reliability_level: Mapped[str | None] = mapped_column(String)
    access_status: Mapped[str | None] = mapped_column(String)
    notes: Mapped[str | None] = mapped_column(Text)


class DistrictRow(Base):
    __tablename__ = "districts"

    district_id: Mapped[str] = _text_pk()
    district_name: Mapped[str] = mapped_column(String, unique=True)
    historical_names: Mapped[list[Any]] = mapped_column(JSON, default=list)
    msrtc_division: Mapped[str | None] = mapped_column(String)
    msrtc_region: Mapped[str | None] = mapped_column(String)
    state: Mapped[str | None] = mapped_column(String)
    # Stored rollups exactly as supplied by the dataset (a snapshot; some
    # counts are known-stale — see docs/DATA_ASSESSMENT.md). Never recomputed
    # silently by the importer.
    depot_count: Mapped[int | None] = mapped_column(Integer)
    stop_count: Mapped[int | None] = mapped_column(Integer)
    stops_with_coords_count: Mapped[int | None] = mapped_column(Integer)
    routes_originating_count: Mapped[int | None] = mapped_column(Integer)
    routes_terminating_count: Mapped[int | None] = mapped_column(Integer)
    routes_traversing_count: Mapped[int | None] = mapped_column(Integer)
    complete_routes_count: Mapped[int | None] = mapped_column(Integer)
    partial_or_endpoint_routes_count: Mapped[int | None] = mapped_column(Integer)
    services_count: Mapped[int | None] = mapped_column(Integer)
    coverage_status: Mapped[str | None] = mapped_column(String)
    last_research_date: Mapped[date | None] = mapped_column(Date)
    source_ids: Mapped[list[Any]] = mapped_column(JSON, default=list)
    notes: Mapped[str | None] = mapped_column(Text)


class StopRow(Base):
    __tablename__ = "stops"
    __table_args__ = (
        UniqueConstraint("stop_code", name="uq_stops_stop_code"),
        UniqueConstraint("portal_stop_id", name="uq_stops_portal_stop_id"),
        Index("ix_stops_district", "district"),
    )

    stop_id: Mapped[str] = _text_pk()
    official_name: Mapped[str | None] = mapped_column(Text)
    name_en: Mapped[str | None] = mapped_column(Text)
    name_mr: Mapped[str | None] = mapped_column(Text)
    stop_code: Mapped[str | None] = mapped_column(String)
    aliases: Mapped[list[Any]] = mapped_column(JSON, default=list)
    merged_from: Mapped[list[Any]] = mapped_column(JSON, default=list)
    stop_type: Mapped[str | None] = mapped_column(String)
    district: Mapped[str | None] = mapped_column(String)
    raw_district_name: Mapped[str | None] = mapped_column(String)
    taluka: Mapped[str | None] = mapped_column(String)
    city_or_town: Mapped[str | None] = mapped_column(String)
    state: Mapped[str | None] = mapped_column(String)
    latitude: Mapped[float | None] = mapped_column(Double)
    longitude: Mapped[float | None] = mapped_column(Double)
    coordinate_source: Mapped[str | None] = mapped_column(String)
    coordinate_accuracy: Mapped[str | None] = mapped_column(String)
    coordinate_verification_status: Mapped[str | None] = mapped_column(String)
    # API-facing derivation stored at import (verified|provisional|unavailable).
    coordinate_status: Mapped[str] = mapped_column(String, default="unavailable")
    osm_id: Mapped[str | None] = mapped_column(String)
    address: Mapped[str | None] = mapped_column(Text)
    phone: Mapped[str | None] = mapped_column(String)
    std_code: Mapped[str | None] = mapped_column(String)
    portal_stop_id: Mapped[str | None] = mapped_column(String)
    portal_label: Mapped[str | None] = mapped_column(String)
    source_ids: Mapped[list[Any]] = mapped_column(JSON, default=list)
    verification_status: Mapped[str | None] = mapped_column(String)
    is_passenger_stop: Mapped[bool | None] = mapped_column(Boolean)
    is_depot: Mapped[bool | None] = mapped_column(Boolean)
    is_seed_record: Mapped[bool | None] = mapped_column(Boolean)
    manual_review: Mapped[bool | None] = mapped_column(Boolean)
    notes: Mapped[str | None] = mapped_column(Text)


class DepotRow(Base):
    __tablename__ = "depots"
    __table_args__ = (
        Index("ix_depots_district", "district"),
        Index("ix_depots_division", "division"),
    )

    depot_id: Mapped[str] = _text_pk()
    depot_name_en: Mapped[str | None] = mapped_column(Text)
    depot_name_mr: Mapped[str | None] = mapped_column(Text)
    division: Mapped[str | None] = mapped_column(String)
    district: Mapped[str | None] = mapped_column(String)
    state: Mapped[str | None] = mapped_column(String)
    std_code: Mapped[str | None] = mapped_column(String)
    phone: Mapped[str | None] = mapped_column(String)
    mobile: Mapped[str | None] = mapped_column(String)
    latitude: Mapped[float | None] = mapped_column(Double)
    longitude: Mapped[float | None] = mapped_column(Double)
    coordinate_source: Mapped[str | None] = mapped_column(String)
    coordinate_accuracy: Mapped[str | None] = mapped_column(String)
    coordinate_status: Mapped[str] = mapped_column(String, default="unavailable")
    osm_id: Mapped[str | None] = mapped_column(String)
    linked_stop_id: Mapped[str | None] = mapped_column(ForeignKey("stops.stop_id"), index=True)
    historical_stop_ids: Mapped[list[Any]] = mapped_column(JSON, default=list)
    source_ids: Mapped[list[Any]] = mapped_column(JSON, default=list)
    verification_status: Mapped[str | None] = mapped_column(String)
    manual_review: Mapped[bool | None] = mapped_column(Boolean)
    notes: Mapped[str | None] = mapped_column(Text)


class RouteRow(Base):
    __tablename__ = "routes"
    __table_args__ = (
        Index("ix_routes_origin_stop", "origin_stop_id"),
        Index("ix_routes_destination_stop", "destination_stop_id"),
        Index("ix_routes_type", "route_type"),
    )

    route_id: Mapped[str] = _text_pk()
    route_name: Mapped[str | None] = mapped_column(Text)
    origin_name: Mapped[str | None] = mapped_column(Text)
    destination_name: Mapped[str | None] = mapped_column(Text)
    origin_stop_id: Mapped[str | None] = mapped_column(ForeignKey("stops.stop_id"), index=True)
    destination_stop_id: Mapped[str | None] = mapped_column(ForeignKey("stops.stop_id"), index=True)
    origin_district: Mapped[str | None] = mapped_column(String)
    destination_district: Mapped[str | None] = mapped_column(String)
    origin_state: Mapped[str | None] = mapped_column(String)
    destination_state: Mapped[str | None] = mapped_column(String)
    direction: Mapped[str | None] = mapped_column(String)
    districts_traversed: Mapped[list[Any]] = mapped_column(JSON, default=list)
    crosses_state_boundary: Mapped[bool | None] = mapped_column(Boolean)
    via_stops_text: Mapped[list[Any]] = mapped_column(JSON, default=list)
    stop_count: Mapped[int | None] = mapped_column(Integer)
    route_distance_km: Mapped[float | None] = mapped_column(Double)
    estimated_duration: Mapped[str | None] = mapped_column(String)
    route_type: Mapped[str | None] = mapped_column(String)
    operating_status: Mapped[str | None] = mapped_column(String)
    operator: Mapped[str | None] = mapped_column(String)
    completeness_status: Mapped[str | None] = mapped_column(String)
    stop_sequence_complete: Mapped[bool | None] = mapped_column(Boolean)
    geometry_status: Mapped[str | None] = mapped_column(String)
    geometry_source: Mapped[str | None] = mapped_column(String)
    # Derived at import by the documented prototype rule (see importer).
    prototype_status: Mapped[str | None] = mapped_column(String)
    prototype_group: Mapped[str | None] = mapped_column(String)
    source_ids: Mapped[list[Any]] = mapped_column(JSON, default=list)
    verification_status: Mapped[str | None] = mapped_column(String)
    notes: Mapped[str | None] = mapped_column(Text)


class RouteStopRow(Base):
    __tablename__ = "route_stops"
    __table_args__ = (
        UniqueConstraint("route_id", "stop_sequence", name="uq_route_stops_route_seq"),
        Index("ix_route_stops_stop", "stop_id"),
        Index("ix_route_stops_route", "route_id", "stop_sequence"),
    )

    route_stop_id: Mapped[str] = _text_pk()
    route_id: Mapped[str] = mapped_column(
        ForeignKey("routes.route_id", ondelete="CASCADE"), index=True
    )
    stop_id: Mapped[str] = mapped_column(ForeignKey("stops.stop_id"), index=True)
    stop_name: Mapped[str | None] = mapped_column(Text)
    stop_code: Mapped[str | None] = mapped_column(String)
    stop_sequence: Mapped[int] = mapped_column(Integer)
    direction: Mapped[str | None] = mapped_column(String)
    district: Mapped[str | None] = mapped_column(String)
    state: Mapped[str | None] = mapped_column(String)
    stage_no: Mapped[str | None] = mapped_column(String)
    distance_from_origin_km: Mapped[float | None] = mapped_column(Double)
    duration_from_prev: Mapped[str | None] = mapped_column(String)
    halt_time: Mapped[str | None] = mapped_column(String)
    arrival_time_offset: Mapped[str | None] = mapped_column(String)
    departure_time_offset: Mapped[str | None] = mapped_column(String)
    boarding_allowed: Mapped[bool | None] = mapped_column(Boolean)
    alighting_allowed: Mapped[bool | None] = mapped_column(Boolean)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("sources.source_id"))
    verification_status: Mapped[str | None] = mapped_column(String)
    sequence_complete: Mapped[bool | None] = mapped_column(Boolean)
    is_origin: Mapped[bool | None] = mapped_column(Boolean)
    is_destination: Mapped[bool | None] = mapped_column(Boolean)
    notes: Mapped[str | None] = mapped_column(Text)

    stop: Mapped[StopRow | None] = relationship()


class ServiceRow(Base):
    __tablename__ = "services"
    __table_args__ = (Index("ix_services_route_date", "route_id", "observation_date"),)

    service_id: Mapped[str] = _text_pk()
    route_id: Mapped[str | None] = mapped_column(
        ForeignKey("routes.route_id", ondelete="CASCADE"), index=True
    )
    service_no: Mapped[str | None] = mapped_column(String)
    service_name: Mapped[str | None] = mapped_column(Text)
    service_category: Mapped[str | None] = mapped_column(String)
    bus_type: Mapped[str | None] = mapped_column(String)
    departure_stop_id: Mapped[str | None] = mapped_column(ForeignKey("stops.stop_id"))
    departure_time: Mapped[str | None] = mapped_column(String)
    arrival_stop_id: Mapped[str | None] = mapped_column(ForeignKey("stops.stop_id"))
    arrival_time: Mapped[str | None] = mapped_column(String)
    duration: Mapped[str | None] = mapped_column(String)
    operating_days: Mapped[str | None] = mapped_column(String)
    schedule_type: Mapped[str | None] = mapped_column(String)
    valid_from: Mapped[date | None] = mapped_column(Date)
    valid_until: Mapped[date | None] = mapped_column(Date)
    fare: Mapped[float | None] = mapped_column(Double)
    currency: Mapped[str | None] = mapped_column(String)
    service_status: Mapped[str | None] = mapped_column(String)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("sources.source_id"))
    observation_date: Mapped[date | None] = mapped_column(Date)
    verification_status: Mapped[str | None] = mapped_column(String)
    notes: Mapped[str | None] = mapped_column(Text)


class FareRow(Base):
    __tablename__ = "fares"
    __table_args__ = (Index("ix_fares_route", "route_id"),)

    fare_id: Mapped[str] = _text_pk()
    route_id: Mapped[str | None] = mapped_column(
        ForeignKey("routes.route_id", ondelete="CASCADE"), index=True
    )
    origin_stop_id: Mapped[str | None] = mapped_column(ForeignKey("stops.stop_id"))
    origin_name: Mapped[str | None] = mapped_column(Text)
    destination_stop_id: Mapped[str | None] = mapped_column(ForeignKey("stops.stop_id"))
    destination_name: Mapped[str | None] = mapped_column(Text)
    service_category: Mapped[str | None] = mapped_column(String)
    bus_type: Mapped[str | None] = mapped_column(String)
    adult_fare: Mapped[float | None] = mapped_column(Double)
    child_fare: Mapped[float | None] = mapped_column(Double)
    concession_category: Mapped[str | None] = mapped_column(String)
    reservation_charges: Mapped[float | None] = mapped_column(Double)
    other_surcharges: Mapped[float | None] = mapped_column(Double)
    currency: Mapped[str | None] = mapped_column(String)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("sources.source_id"))
    observation_date: Mapped[date | None] = mapped_column(Date)
    validity_period: Mapped[str | None] = mapped_column(String)
    verification_status: Mapped[str | None] = mapped_column(String)
    notes: Mapped[str | None] = mapped_column(Text)


class RouteGeometryRow(Base):
    """Derived route geometry imported from the dataset GeoJSON sidecars.

    ``official_geometry`` is always false in the source data and is stored as
    supplied; no official MSRTC geometry exists.
    """

    __tablename__ = "route_geometries"

    route_id: Mapped[str] = mapped_column(
        ForeignKey("routes.route_id", ondelete="CASCADE"), primary_key=True
    )
    available: Mapped[bool] = mapped_column(Boolean, default=True)
    geometry_class: Mapped[str] = mapped_column(String)
    official_geometry: Mapped[bool] = mapped_column(Boolean, default=False)
    geometry_type: Mapped[str | None] = mapped_column(String)
    #: GeoJSON-order ``[lon, lat]`` pairs (stored as lists; mapped to tuples).
    coordinates: Mapped[list[Any]] = mapped_column(JSON, default=list)
    source: Mapped[str | None] = mapped_column(String)
    note: Mapped[str | None] = mapped_column(Text)
    geolocated_stops_used: Mapped[int | None] = mapped_column(Integer)
    total_stops: Mapped[int | None] = mapped_column(Integer)
    derived_at: Mapped[str | None] = mapped_column(String)


class UserRow(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('passenger','conductor','administrator')", name="ck_users_role"),
        CheckConstraint("status IN ('active','suspended','disabled')", name="ck_users_status"),
    )

    user_id: Mapped[str] = _text_pk()
    email: Mapped[str] = mapped_column(String)
    full_name: Mapped[str | None] = mapped_column(Text)
    phone: Mapped[str | None] = mapped_column(String)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="active")
    source: Mapped[str] = mapped_column(String, default="postgres")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


# Case-insensitive email uniqueness (functional index on the column itself).
# Defined at module level so ``func.lower`` receives the mapped column, not a
# string literal (lower('email') would index a constant and reject user #2).
Index("uq_users_email_lower", func.lower(UserRow.email), unique=True)


# --- Phase 5 operational foundations -------------------------------------- #

#: Valid trip lifecycle states (enforced again in the service layer).
TRIP_STATUSES = ("scheduled", "boarding", "departed", "completed", "cancelled", "breakdown")


class TripRow(Base):
    __tablename__ = "trips"
    __table_args__ = (
        CheckConstraint(
            "status IN ('scheduled','boarding','departed','completed','cancelled','breakdown')",
            name="ck_trips_status",
        ),
        Index("ix_trips_route_status", "route_id", "status"),
    )

    trip_id: Mapped[str] = _text_pk()
    route_id: Mapped[str] = mapped_column(ForeignKey("routes.route_id"), index=True)
    service_id: Mapped[str | None] = mapped_column(ForeignKey("services.service_id"))
    vehicle_registration: Mapped[str | None] = mapped_column(String)
    conductor_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.user_id"))
    status: Mapped[str] = mapped_column(String, default="scheduled")
    planned_departure_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    actual_departure_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.user_id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class TicketRow(Base):
    """A ticket *record*. ``payment_status='not_integrated'`` always: no
    payment has been taken and none is simulated."""

    __tablename__ = "tickets"
    __table_args__ = (
        CheckConstraint("status IN ('issued','cancelled','used')", name="ck_tickets_status"),
        Index("ix_tickets_passenger", "passenger_user_id"),
        Index("ix_tickets_trip", "trip_id"),
    )

    ticket_id: Mapped[str] = _text_pk()
    passenger_user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id"), index=True)
    trip_id: Mapped[str | None] = mapped_column(ForeignKey("trips.trip_id"))
    fare_id: Mapped[str | None] = mapped_column(ForeignKey("fares.fare_id"))
    route_id: Mapped[str] = mapped_column(ForeignKey("routes.route_id"), index=True)
    origin_stop_id: Mapped[str | None] = mapped_column(ForeignKey("stops.stop_id"))
    destination_stop_id: Mapped[str | None] = mapped_column(ForeignKey("stops.stop_id"))
    adult_count: Mapped[int] = mapped_column(Integer, default=1)
    total_fare: Mapped[float | None] = mapped_column(Float)
    currency: Mapped[str | None] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="issued")
    payment_status: Mapped[str] = mapped_column(String, default="not_integrated")
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class OccupancyObservationRow(Base):
    """A conductor-reported (observed) or derived (estimated) headcount.

    ``kind`` distinguishes observed counts from estimates; neither is ever
    presented as confirmed seat availability.
    """

    __tablename__ = "occupancy_observations"
    __table_args__ = (
        CheckConstraint("kind IN ('observed','estimated')", name="ck_occupancy_kind"),
        Index("ix_occupancy_trip_time", "trip_id", "recorded_at"),
    )

    observation_id: Mapped[str] = _text_pk()
    trip_id: Mapped[str] = mapped_column(
        ForeignKey("trips.trip_id", ondelete="CASCADE"), index=True
    )
    boarded_count: Mapped[int | None] = mapped_column(Integer)
    alighted_count: Mapped[int | None] = mapped_column(Integer)
    occupancy_count: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String, default="observed")
    source: Mapped[str] = mapped_column(String, default="conductor_manual")
    recorded_by: Mapped[str | None] = mapped_column(ForeignKey("users.user_id"))
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
