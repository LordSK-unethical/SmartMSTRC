"""Operational provider contracts (trips, tickets, occupancy).

Phase 5 foundations backed by PostgreSQL. The mock provider intentionally
does not implement these: in mock mode the operations endpoints answer 503
so no fake operational records are ever presented as real.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from app.domain.models import (
    OccupancyKind,
    OccupancyObservation,
    Page,
    Ticket,
    TicketStatus,
    Trip,
    TripStatus,
)


class TripProvider(ABC):
    """Persistence for trips and their lifecycle."""

    @abstractmethod
    def create_trip(
        self,
        *,
        route_id: str,
        service_id: str | None = None,
        vehicle_registration: str | None = None,
        conductor_user_id: str | None = None,
        planned_departure_at: datetime | None = None,
        created_by: str | None = None,
    ) -> Trip:
        """Create a trip in the ``scheduled`` state."""

    @abstractmethod
    def get_trip(self, trip_id: str) -> Trip | None:
        """Return a trip, or ``None`` when it does not exist."""

    @abstractmethod
    def list_trips(
        self,
        *,
        page: int,
        page_size: int,
        route_id: str | None = None,
        status: TripStatus | None = None,
    ) -> Page[Trip]:
        """Return a filtered, paginated page of trips."""

    @abstractmethod
    def update_status(
        self,
        trip_id: str,
        status: TripStatus,
        *,
        actual_departure_at: datetime | None = None,
    ) -> Trip | None:
        """Set the trip status (transition validity is the service's job)."""


class TicketProvider(ABC):
    """Persistence for ticket records."""

    @abstractmethod
    def create_ticket(
        self,
        *,
        passenger_user_id: str,
        route_id: str,
        origin_stop_id: str | None = None,
        destination_stop_id: str | None = None,
        trip_id: str | None = None,
        fare_id: str | None = None,
        adult_count: int = 1,
        total_fare: float | None = None,
        currency: str | None = None,
    ) -> Ticket:
        """Create an ``issued`` ticket record (payment never simulated)."""

    @abstractmethod
    def get_ticket(self, ticket_id: str) -> Ticket | None:
        """Return a ticket, or ``None`` when it does not exist."""

    @abstractmethod
    def list_tickets_for_passenger(
        self, passenger_user_id: str, *, page: int, page_size: int
    ) -> Page[Ticket]:
        """Return one passenger's tickets, newest first."""

    @abstractmethod
    def update_status(self, ticket_id: str, status: TicketStatus) -> Ticket | None:
        """Set the ticket status."""


class OccupancyProvider(ABC):
    """Persistence for passenger-count observations."""

    @abstractmethod
    def record_observation(
        self,
        *,
        trip_id: str,
        occupancy_count: int,
        kind: OccupancyKind = OccupancyKind.OBSERVED,
        boarded_count: int | None = None,
        alighted_count: int | None = None,
        source: str = "conductor_manual",
        recorded_by: str | None = None,
    ) -> OccupancyObservation:
        """Record one headcount observation."""

    @abstractmethod
    def list_observations(
        self, trip_id: str, *, page: int, page_size: int
    ) -> Page[OccupancyObservation]:
        """Return observations for a trip, oldest first."""

    @abstractmethod
    def latest_observation(self, trip_id: str) -> OccupancyObservation | None:
        """Return the most recent observation for a trip, if any."""
