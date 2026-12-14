"""API schemas for trips, tickets and occupancy observations."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.domain.models import (
    Currency,
    OccupancyKind,
    OccupancyObservation,
    Ticket,
    TicketStatus,
    Trip,
    TripStatus,
)


class TripPublic(BaseModel):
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

    @classmethod
    def from_domain(cls, trip: Trip) -> TripPublic:
        return cls(**{f: getattr(trip, f) for f in cls.model_fields if hasattr(trip, f)})


class CreateTripRequest(BaseModel):
    route_id: str = Field(min_length=1)
    service_id: str | None = None
    vehicle_registration: str | None = None
    conductor_user_id: str | None = None
    planned_departure_at: datetime | None = None


class UpdateTripStatusRequest(BaseModel):
    status: TripStatus


class TicketPublic(BaseModel):
    ticket_id: str
    passenger_user_id: str
    route_id: str
    status: TicketStatus
    origin_stop_id: str | None = None
    destination_stop_id: str | None = None
    trip_id: str | None = None
    fare_id: str | None = None
    adult_count: int
    total_fare: float | None = None
    currency: Currency | None = None
    payment_status: str = Field(
        description=(
            "'not_integrated': no payment was taken; issuing a ticket record claims no payment."
        )
    )
    issued_at: datetime | None = None

    @classmethod
    def from_domain(cls, ticket: Ticket) -> TicketPublic:
        data = {
            field: getattr(ticket, field) for field in cls.model_fields if hasattr(ticket, field)
        }
        return cls(**data)


class CreateTicketRequest(BaseModel):
    fare_id: str | None = None
    route_id: str | None = None
    origin_stop_id: str | None = None
    destination_stop_id: str | None = None
    trip_id: str | None = None
    adult_count: int = Field(default=1, ge=1, le=50)


class OccupancyPublic(BaseModel):
    observation_id: str
    trip_id: str
    occupancy_count: int
    kind: OccupancyKind = Field(
        description=(
            "'observed' is a reported headcount; 'estimated' is a derived "
            "figure. Neither is confirmed seat availability."
        )
    )
    boarded_count: int | None = None
    alighted_count: int | None = None
    source: str
    recorded_by: str | None = None
    recorded_at: datetime | None = None

    @classmethod
    def from_domain(cls, obs: OccupancyObservation) -> OccupancyPublic:
        return cls(**{f: getattr(obs, f) for f in cls.model_fields if hasattr(obs, f)})


class RecordOccupancyRequest(BaseModel):
    occupancy_count: int = Field(ge=0)
    kind: OccupancyKind = OccupancyKind.OBSERVED
    boarded_count: int | None = Field(default=None, ge=0)
    alighted_count: int | None = Field(default=None, ge=0)
    source: str | None = Field(default=None, max_length=100)
