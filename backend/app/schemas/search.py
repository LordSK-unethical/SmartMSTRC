"""API schemas for journey search."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.domain.models import (
    CoordinateStatus,
    JourneyMatch,
    JourneyPlan,
    RouteStop,
    RouteType,
)


class JourneyStop(BaseModel):
    """A stop as it appears in a journey result."""

    stop_sequence: int = Field(description="Position of the stop in the route sequence.")
    stop_id: str = Field(description="Stop identifier.")
    stop_name: str | None = Field(default=None, description="Stop name, when known.")
    district: str | None = Field(default=None, description="Stop district, when known.")
    latitude: float | None = Field(default=None, description="Latitude, when available.")
    longitude: float | None = Field(default=None, description="Longitude, when available.")
    coordinate_status: CoordinateStatus | None = Field(
        default=None, description="How the coordinate is classified, when known."
    )

    @classmethod
    def from_domain(cls, stop: RouteStop) -> JourneyStop:
        return cls(
            stop_sequence=stop.stop_sequence,
            stop_id=stop.stop_id,
            stop_name=stop.stop_name,
            district=stop.district,
            latitude=stop.latitude,
            longitude=stop.longitude,
            coordinate_status=stop.coordinate_status,
        )


class JourneyResult(BaseModel):
    """A route on which the requested journey is possible in order."""

    route_id: str = Field(description="Route identifier.")
    route_name: str | None = Field(default=None, description="Route name, when known.")
    route_type: RouteType | None = Field(default=None, description="Route category.")
    boarding_stop: JourneyStop = Field(description="Where the passenger boards.")
    destination_stop: JourneyStop = Field(description="Where the passenger alights.")
    boarding_sequence: int = Field(description="Sequence number of the boarding stop.")
    destination_sequence: int = Field(description="Sequence number of the destination stop.")
    intermediate_stops: list[JourneyStop] = Field(
        default_factory=list, description="Stops between boarding and destination, in order."
    )
    total_stops: int = Field(description="Total stops on the route sequence.")
    observed_service_count: int = Field(
        description=(
            "Number of date-specific observed services on record for the route. "
            "Zero means none was observed; this is never a timetable guarantee."
        )
    )

    @classmethod
    def from_domain(cls, match: JourneyMatch) -> JourneyResult:
        return cls(
            route_id=match.route.route_id,
            route_name=match.route.route_name,
            route_type=match.route.route_type,
            boarding_stop=JourneyStop.from_domain(match.boarding_stop),
            destination_stop=JourneyStop.from_domain(match.destination_stop),
            boarding_sequence=match.boarding_stop.stop_sequence,
            destination_sequence=match.destination_stop.stop_sequence,
            intermediate_stops=[JourneyStop.from_domain(stop) for stop in match.intermediate_stops],
            total_stops=match.total_stops,
            observed_service_count=match.observed_service_count,
        )


class JourneyPlanResult(BaseModel):
    """A one- or two-leg journey plan returned by ``GET /journeys``."""

    leg_count: int = Field(description="Number of legs (1 = direct, 2 = one transfer).")
    transfer_stop_id: str | None = Field(
        default=None, description="Stop where the passenger changes route, when applicable."
    )
    total_intermediate_stops: int = Field(
        description="Intermediate stops across all legs (transfer not counted)."
    )
    legs: list[JourneyResult] = Field(description="Ordered journey legs.")

    @classmethod
    def from_domain(cls, plan: JourneyPlan) -> JourneyPlanResult:
        return cls(
            leg_count=len(plan.legs),
            transfer_stop_id=plan.transfer_stop_id,
            total_intermediate_stops=plan.intermediate_count,
            legs=[JourneyResult.from_domain(leg) for leg in plan.legs],
        )


class JourneysData(BaseModel):
    """Payload returned by the journey planner endpoint."""

    from_place: str = Field(serialization_alias="from", description="Requested origin text.")
    to_place: str = Field(serialization_alias="to", description="Requested destination text.")
    limit: int = Field(description="Maximum number of plans returned.")
    max_legs: int = Field(description="Maximum legs considered (1 or 2).")
    result_count: int = Field(description="Number of plans returned.")
    results: list[JourneyPlanResult] = Field(description="Plans; direct journeys first.")
    note: str | None = Field(
        default=None,
        description=(
            "Set when no plan was found: the dataset may be incomplete for this "
            "pair; no journey is invented."
        ),
    )


class SearchData(BaseModel):
    """Payload returned by the journey search endpoint."""

    from_place: str = Field(serialization_alias="from", description="Requested origin text.")
    to_place: str = Field(serialization_alias="to", description="Requested destination text.")
    limit: int = Field(description="Maximum number of results that were returned.")
    result_count: int = Field(description="Number of matching routes returned.")
    results: list[JourneyResult] = Field(description="Matching routes, ordered deterministically.")
