"""Operational business logic: trips, tickets, occupancy.

Rules enforced here (not in endpoints or providers):

* Trip lifecycle is an explicit state machine; invalid transitions are 400.
* A ticket is priced **only** from an observed fare record. Without one the
  request is rejected — fares are never calculated from guessed formulas.
* Ticket issuance never claims payment: ``payment_status`` stays
  ``not_integrated`` (no payment integration exists).
* Occupancy observations are labelled ``observed`` or ``estimated``; neither
  is ever presented as confirmed seat availability.

In mock mode (``DATA_PROVIDER=mock``) every method raises 503: operational
records are PostgreSQL-backed only, by design rather than by omission.
"""

from __future__ import annotations

from datetime import UTC, datetime

from app.core.exceptions import (
    BadRequestError,
    ForbiddenError,
    NotFoundError,
    ServiceUnavailableError,
)
from app.domain.models import (
    OccupancyKind,
    OccupancyObservation,
    Page,
    Ticket,
    TicketStatus,
    Trip,
    TripStatus,
    User,
    UserRole,
)
from app.interfaces.fare_provider import FareProvider
from app.interfaces.operations_provider import (
    OccupancyProvider,
    TicketProvider,
    TripProvider,
)
from app.interfaces.route_provider import RouteProvider

#: Allowed trip transitions (authoritative; DB check constraint mirrors values).
TRIP_TRANSITIONS: dict[TripStatus, frozenset[TripStatus]] = {
    TripStatus.SCHEDULED: frozenset({TripStatus.BOARDING, TripStatus.CANCELLED}),
    TripStatus.BOARDING: frozenset(
        {TripStatus.DEPARTED, TripStatus.CANCELLED, TripStatus.BREAKDOWN}
    ),
    TripStatus.DEPARTED: frozenset({TripStatus.COMPLETED, TripStatus.BREAKDOWN}),
    TripStatus.BREAKDOWN: frozenset({TripStatus.DEPARTED, TripStatus.CANCELLED}),
    TripStatus.COMPLETED: frozenset(),
    TripStatus.CANCELLED: frozenset(),
}

_MOCK_MODE_MESSAGE = (
    "Operational endpoints (trips/tickets/occupancy) require the PostgreSQL "
    "provider (DATA_PROVIDER=postgres); they are unavailable in mock mode."
)


class OperationsService:
    """Trips, ticket records and occupancy observations."""

    def __init__(
        self,
        *,
        trips: TripProvider | None = None,
        tickets: TicketProvider | None = None,
        occupancy: OccupancyProvider | None = None,
        routes: RouteProvider | None = None,
        fares: FareProvider | None = None,
    ) -> None:
        self._trips = trips
        self._tickets = tickets
        self._occupancy = occupancy
        self._routes = routes
        self._fares = fares

    # -- guards --------------------------------------------------------------

    def _require_trips(self) -> TripProvider:
        if self._trips is None:
            raise ServiceUnavailableError(_MOCK_MODE_MESSAGE)
        return self._trips

    def _require_tickets(self) -> TicketProvider:
        if self._tickets is None:
            raise ServiceUnavailableError(_MOCK_MODE_MESSAGE)
        return self._tickets

    def _require_occupancy(self) -> OccupancyProvider:
        if self._occupancy is None:
            raise ServiceUnavailableError(_MOCK_MODE_MESSAGE)
        return self._occupancy

    # -- trips -----------------------------------------------------------------

    def create_trip(
        self,
        *,
        actor: User,
        route_id: str,
        service_id: str | None = None,
        vehicle_registration: str | None = None,
        conductor_user_id: str | None = None,
        planned_departure_at: datetime | None = None,
    ) -> Trip:
        trips = self._require_trips()
        if self._routes is None or self._routes.get_route(route_id) is None:
            raise NotFoundError(
                f"Route '{route_id}' was not found.", details={"route_id": route_id}
            )
        return trips.create_trip(
            route_id=route_id,
            service_id=service_id,
            vehicle_registration=vehicle_registration,
            conductor_user_id=conductor_user_id,
            planned_departure_at=planned_departure_at,
            created_by=actor.user_id,
        )

    def get_trip(self, trip_id: str) -> Trip:
        trip = self._require_trips().get_trip(trip_id)
        if trip is None:
            raise NotFoundError(f"Trip '{trip_id}' was not found.", details={"trip_id": trip_id})
        return trip

    def list_trips(
        self, *, page: int, page_size: int, route_id: str | None, status: TripStatus | None
    ) -> Page[Trip]:
        return self._require_trips().list_trips(
            page=page, page_size=page_size, route_id=route_id, status=status
        )

    def transition_trip(self, trip_id: str, new_status: TripStatus) -> Trip:
        """Move a trip along the lifecycle, rejecting invalid transitions."""
        trips = self._require_trips()
        trip = self.get_trip(trip_id)
        allowed = TRIP_TRANSITIONS[trip.status]
        if new_status not in allowed:
            raise BadRequestError(
                f"Trip cannot move from '{trip.status.value}' to '{new_status.value}'.",
                details={
                    "trip_id": trip_id,
                    "current_status": trip.status.value,
                    "requested_status": new_status.value,
                    "allowed_statuses": sorted(s.value for s in allowed),
                },
            )
        return (
            trips.update_status(
                trip_id,
                new_status,
                actual_departure_at=datetime.now(UTC)
                if new_status is TripStatus.DEPARTED
                else None,
            )
            or trip
        )  # pragma: no cover - existence checked above

    # -- tickets -----------------------------------------------------------------

    def issue_ticket(
        self,
        *,
        passenger: User,
        fare_id: str | None = None,
        route_id: str | None = None,
        origin_stop_id: str | None = None,
        destination_stop_id: str | None = None,
        trip_id: str | None = None,
        adult_count: int = 1,
    ) -> Ticket:
        tickets = self._require_tickets()
        if adult_count < 1 or adult_count > 50:
            raise BadRequestError(
                "adult_count must be between 1 and 50.", details={"adult_count": adult_count}
            )
        fare = None
        if fare_id is not None:
            if self._fares is None:
                raise ServiceUnavailableError(_MOCK_MODE_MESSAGE)
            fare = self._fares.get_fare(fare_id)
            if fare is None:
                raise NotFoundError(
                    f"Fare '{fare_id}' was not found.", details={"fare_id": fare_id}
                )
            route_id = fare.route_id or route_id
            origin_stop_id = fare.origin_stop_id or origin_stop_id
            destination_stop_id = fare.destination_stop_id or destination_stop_id
        elif (
            route_id is not None and origin_stop_id is not None and destination_stop_id is not None
        ):
            if self._fares is None:
                raise ServiceUnavailableError(_MOCK_MODE_MESSAGE)
            page = self._fares.list_fares(page=1, page_size=1, route_id=route_id)
            fare = next(
                (
                    candidate
                    for candidate in page.items
                    if candidate.origin_stop_id == origin_stop_id
                    and candidate.destination_stop_id == destination_stop_id
                ),
                None,
            )
            if fare is None:
                # Widen the search beyond the first page before giving up.
                fare = self._find_fare(route_id, origin_stop_id, destination_stop_id)
        else:
            raise BadRequestError(
                "Provide either fare_id, or route_id with origin_stop_id and "
                "destination_stop_id, so the ticket can be priced from an "
                "observed fare.",
                details={"fare_id": fare_id, "route_id": route_id},
            )
        if fare is None or fare.adult_fare is None or route_id is None:
            raise BadRequestError(
                "No observed fare exists for this journey, so a ticket "
                "cannot be priced. Fares are never estimated.",
                details={
                    "route_id": route_id,
                    "origin_stop_id": origin_stop_id,
                    "destination_stop_id": destination_stop_id,
                },
            )
        if trip_id is not None:
            self.get_trip(trip_id)
        return tickets.create_ticket(
            passenger_user_id=passenger.user_id,
            route_id=route_id,
            origin_stop_id=origin_stop_id,
            destination_stop_id=destination_stop_id,
            trip_id=trip_id,
            fare_id=fare.fare_id,
            adult_count=adult_count,
            total_fare=fare.adult_fare * adult_count,
            currency=fare.currency.value if fare.currency else None,
        )

    def _find_fare(self, route_id: str, origin: str, destination: str):
        assert self._fares is not None
        page_size = 100
        page_number = 1
        while True:
            page = self._fares.list_fares(page=page_number, page_size=page_size, route_id=route_id)
            for candidate in page.items:
                if (
                    candidate.origin_stop_id == origin
                    and candidate.destination_stop_id == destination
                ):
                    return candidate
            if page_number * page_size >= page.total:
                return None
            page_number += 1

    def get_ticket(self, *, actor: User, ticket_id: str) -> Ticket:
        ticket = self._require_tickets().get_ticket(ticket_id)
        if ticket is None:
            raise NotFoundError(
                f"Ticket '{ticket_id}' was not found.", details={"ticket_id": ticket_id}
            )
        if actor.role is UserRole.PASSENGER and ticket.passenger_user_id != actor.user_id:
            raise ForbiddenError("This ticket belongs to another passenger.")
        return ticket

    def list_my_tickets(self, *, passenger: User, page: int, page_size: int) -> Page[Ticket]:
        return self._require_tickets().list_tickets_for_passenger(
            passenger.user_id, page=page, page_size=page_size
        )

    def cancel_ticket(self, *, actor: User, ticket_id: str) -> Ticket:
        ticket = self.get_ticket(actor=actor, ticket_id=ticket_id)
        if ticket.status is not TicketStatus.ISSUED:
            raise BadRequestError(
                f"A ticket in status '{ticket.status.value}' cannot be cancelled.",
                details={"ticket_id": ticket_id, "status": ticket.status.value},
            )
        updated = self._require_tickets().update_status(ticket_id, TicketStatus.CANCELLED)
        return updated or ticket  # pragma: no cover - existence checked above

    # -- occupancy ---------------------------------------------------------------

    def record_occupancy(
        self,
        *,
        actor: User,
        trip_id: str,
        occupancy_count: int,
        kind: OccupancyKind = OccupancyKind.OBSERVED,
        boarded_count: int | None = None,
        alighted_count: int | None = None,
        source: str = "conductor_manual",
    ) -> OccupancyObservation:
        occupancy = self._require_occupancy()
        self.get_trip(trip_id)
        if occupancy_count < 0:
            raise BadRequestError(
                "occupancy_count must not be negative.",
                details={"occupancy_count": occupancy_count},
            )
        return occupancy.record_observation(
            trip_id=trip_id,
            occupancy_count=occupancy_count,
            kind=kind,
            boarded_count=boarded_count,
            alighted_count=alighted_count,
            source=source,
            recorded_by=actor.user_id,
        )

    def list_occupancy(
        self, trip_id: str, *, page: int, page_size: int
    ) -> Page[OccupancyObservation]:
        self.get_trip(trip_id)
        return self._require_occupancy().list_observations(trip_id, page=page, page_size=page_size)

    def latest_occupancy(self, trip_id: str) -> OccupancyObservation | None:
        self.get_trip(trip_id)
        return self._require_occupancy().latest_observation(trip_id)
