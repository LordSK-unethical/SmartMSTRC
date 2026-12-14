"""API schemas for routes."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.domain.models import (
    CompletenessStatus,
    CoordinateStatus,
    GeometryClass,
    PrototypeGroup,
    PrototypeStatus,
    Route,
    RouteGeometry,
    RouteStop,
    RouteType,
    StopType,
    VerificationStatus,
)


class RouteSummary(BaseModel):
    """Compact route representation used in listings."""

    route_id: str = Field(description="Stable route identifier.")
    route_name: str | None = Field(default=None, description="Human readable route name.")
    origin_name: str | None = Field(default=None, description="Origin place name.")
    destination_name: str | None = Field(default=None, description="Destination place name.")
    origin_district: str | None = Field(default=None, description="Origin district, when known.")
    destination_district: str | None = Field(
        default=None, description="Destination district, when known."
    )
    route_type: RouteType | None = Field(default=None, description="Route category.")
    route_distance_km: float | None = Field(default=None, description="Distance in km, if known.")
    estimated_duration: str | None = Field(
        default=None, description="Estimated duration (HH:MM), if known."
    )
    stop_count: int | None = Field(default=None, description="Number of stops, if known.")
    verification_status: VerificationStatus | None = Field(
        default=None, description="How strongly the record is sourced."
    )
    completeness_status: CompletenessStatus | None = Field(
        default=None, description="Completeness of the ordered stop sequence."
    )
    prototype_status: PrototypeStatus | None = Field(
        default=None, description="Prototype readiness classification."
    )
    prototype_group: PrototypeGroup | None = Field(
        default=None, description="Prototype dataset group."
    )

    @classmethod
    def from_domain(cls, route: Route) -> RouteSummary:
        return cls(
            route_id=route.route_id,
            route_name=route.route_name,
            origin_name=route.origin_name,
            destination_name=route.destination_name,
            origin_district=route.origin_district,
            destination_district=route.destination_district,
            route_type=route.route_type,
            route_distance_km=route.route_distance_km,
            estimated_duration=route.estimated_duration,
            stop_count=route.stop_count,
            verification_status=route.verification_status,
            completeness_status=route.completeness_status,
            prototype_status=route.prototype_status,
            prototype_group=route.prototype_group,
        )


class RouteDetail(RouteSummary):
    """Full route representation, including provenance and metadata."""

    origin_stop_id: str | None = Field(default=None, description="Origin stop identifier.")
    destination_stop_id: str | None = Field(
        default=None, description="Destination stop identifier."
    )
    direction: str | None = Field(
        default=None, description="Directed label, e.g. 'PUNE -> NASHIK'."
    )
    operator: str | None = Field(default=None, description="Operator, when known.")
    operating_status: str | None = Field(default=None, description="Operating status, if known.")
    crosses_state_boundary: bool | None = Field(
        default=None, description="Whether the route leaves Maharashtra."
    )
    districts_traversed: list[str] = Field(
        default_factory=list, description="Districts the route passes through."
    )
    geometry_status: str | None = Field(
        default=None, description="Geometry availability as recorded in the dataset."
    )
    source_ids: list[str] = Field(
        default_factory=list, description="Provenance identifiers for the record."
    )
    notes: str | None = Field(default=None, description="Free-form provenance note.")

    @classmethod
    def from_domain(cls, route: Route) -> RouteDetail:
        return cls(
            route_id=route.route_id,
            route_name=route.route_name,
            origin_name=route.origin_name,
            destination_name=route.destination_name,
            origin_district=route.origin_district,
            destination_district=route.destination_district,
            route_type=route.route_type,
            route_distance_km=route.route_distance_km,
            estimated_duration=route.estimated_duration,
            stop_count=route.stop_count,
            verification_status=route.verification_status,
            completeness_status=route.completeness_status,
            prototype_status=route.prototype_status,
            prototype_group=route.prototype_group,
            origin_stop_id=route.origin_stop_id,
            destination_stop_id=route.destination_stop_id,
            direction=route.direction,
            operator=route.operator,
            operating_status=route.operating_status,
            crosses_state_boundary=route.crosses_state_boundary,
            districts_traversed=list(route.districts_traversed),
            geometry_status=route.geometry_status,
            source_ids=list(route.source_ids),
            notes=route.notes,
        )


class RouteStopItem(BaseModel):
    """One entry of a route's ordered stop sequence."""

    stop_sequence: int = Field(description="Original 1-based position; never re-sorted.")
    stop_id: str = Field(description="Stop identifier.")
    stop_name: str | None = Field(default=None, description="Stop name, when known.")
    stop_code: str | None = Field(default=None, description="Short stop code, when known.")
    stop_type: StopType | None = Field(default=None, description="Stop classification.")
    stage_no: int | None = Field(default=None, description="Stage number, when known.")
    district: str | None = Field(default=None, description="Stop district, when known.")
    distance_from_origin_km: float | None = Field(
        default=None, description="Distance from origin in km, when known."
    )
    arrival_time_offset: str | None = Field(
        default=None, description="Arrival offset relative to departure, when known."
    )
    departure_time_offset: str | None = Field(
        default=None, description="Departure offset relative to service start, when known."
    )
    boarding_allowed: bool | None = Field(default=None, description="Whether boarding is allowed.")
    alighting_allowed: bool | None = Field(
        default=None, description="Whether alighting is allowed."
    )
    is_origin: bool = Field(description="True for the first stop of the sequence.")
    is_destination: bool = Field(description="True for the final stop of the sequence.")
    verification_status: str | None = Field(
        default=None, description="How strongly the stop-in-route entry is sourced."
    )
    latitude: float | None = Field(
        default=None, description="Latitude, only when a usable coordinate exists."
    )
    longitude: float | None = Field(
        default=None, description="Longitude, only when a usable coordinate exists."
    )
    coordinate_status: CoordinateStatus | None = Field(
        default=None,
        description=(
            "How the coordinate is classified: verified, provisional, quarantined "
            "(never returned) or unavailable."
        ),
    )
    coordinate_verification_status: str | None = Field(
        default=None, description="How the coordinate was obtained (dataset vocabulary)."
    )

    @classmethod
    def from_domain(cls, stop: RouteStop) -> RouteStopItem:
        return cls(
            stop_sequence=stop.stop_sequence,
            stop_id=stop.stop_id,
            stop_name=stop.stop_name,
            stop_code=stop.stop_code,
            stop_type=stop.stop_type,
            stage_no=stop.stage_no,
            district=stop.district,
            distance_from_origin_km=stop.distance_from_origin_km,
            arrival_time_offset=stop.arrival_time_offset,
            departure_time_offset=stop.departure_time_offset,
            boarding_allowed=stop.boarding_allowed,
            alighting_allowed=stop.alighting_allowed,
            is_origin=stop.is_origin,
            is_destination=stop.is_destination,
            verification_status=stop.verification_status,
            latitude=stop.latitude,
            longitude=stop.longitude,
            coordinate_status=stop.coordinate_status,
            coordinate_verification_status=stop.coordinate_verification_status,
        )


class RouteStopsData(BaseModel):
    """Ordered stop sequence for a route."""

    route_id: str = Field(description="Route identifier the sequence belongs to.")
    stop_count: int = Field(description="Number of entries in the returned sequence.")
    stops: list[RouteStopItem] = Field(
        description="Ordered stops; repeated stops keep their own sequence numbers."
    )


class GeometryCoordinate(BaseModel):
    """A single coordinate of a route geometry."""

    latitude: float = Field(description="Latitude (WGS84).")
    longitude: float = Field(description="Longitude (WGS84).")


class RouteGeometryData(BaseModel):
    """Route geometry with explicit, honest provenance."""

    route_id: str = Field(description="Route identifier.")
    available: bool = Field(description="False when no geometry exists for the route.")
    geometry_class: GeometryClass = Field(
        description="Provenance class of the geometry (derived, approximate or unavailable)."
    )
    official_geometry: bool = Field(
        description="Always false: the dataset contains no official MSRTC geometry."
    )
    geometry_type: str | None = Field(default=None, description="GeoJSON geometry type.")
    coordinates: list[GeometryCoordinate] = Field(
        default_factory=list, description="Ordered geometry coordinates (may be empty)."
    )
    source: str | None = Field(default=None, description="Geometry source, when known.")
    note: str | None = Field(default=None, description="Human readable provenance caveat.")
    geolocated_stops_used: int | None = Field(
        default=None, description="Number of geolocated stops that produced the geometry."
    )
    total_stops: int | None = Field(default=None, description="Total stops on the route.")
    derived_at: str | None = Field(default=None, description="When the geometry was derived.")

    @classmethod
    def from_domain(cls, geometry: RouteGeometry) -> RouteGeometryData:
        return cls(
            route_id=geometry.route_id,
            available=geometry.available,
            geometry_class=geometry.geometry_class,
            official_geometry=geometry.official_geometry,
            geometry_type=geometry.geometry_type,
            coordinates=[
                GeometryCoordinate(latitude=lat, longitude=lon) for lon, lat in geometry.coordinates
            ],
            source=geometry.source,
            note=geometry.note,
            geolocated_stops_used=geometry.geolocated_stops_used,
            total_stops=geometry.total_stops,
            derived_at=geometry.derived_at,
        )
