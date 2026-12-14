"""PostgreSQL providers for trips, tickets and occupancy observations."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.database.models import OccupancyObservationRow, TicketRow, TripRow
from app.domain.models import (
    OccupancyKind,
    OccupancyObservation,
    Page,
    Ticket,
    TicketStatus,
    Trip,
    TripStatus,
)
from app.interfaces.operations_provider import (
    OccupancyProvider,
    TicketProvider,
    TripProvider,
)
from app.providers.postgres.mapping import (
    occupancy_to_domain,
    paginate,
    ticket_to_domain,
    trip_to_domain,
)


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16].upper()}"


class PostgresTripProvider(TripProvider):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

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
        row = TripRow(
            trip_id=_new_id("TRIP"),
            route_id=route_id,
            service_id=service_id,
            vehicle_registration=vehicle_registration,
            conductor_user_id=conductor_user_id,
            status=TripStatus.SCHEDULED.value,
            planned_departure_at=planned_departure_at,
            created_by=created_by,
        )
        with self._sessions() as session, session.begin():
            session.add(row)
            session.flush()
            session.refresh(row)
            return trip_to_domain(row)

    def get_trip(self, trip_id: str) -> Trip | None:
        with self._sessions() as session:
            row = session.get(TripRow, trip_id)
            return trip_to_domain(row) if row is not None else None

    def list_trips(
        self,
        *,
        page: int,
        page_size: int,
        route_id: str | None = None,
        status: TripStatus | None = None,
    ) -> Page[Trip]:
        stmt = select(TripRow)
        if route_id is not None:
            stmt = stmt.where(TripRow.route_id == route_id)
        if status is not None:
            stmt = stmt.where(TripRow.status == status.value)
        stmt = stmt.order_by(TripRow.trip_id.asc())
        with self._sessions() as session:
            return paginate(session, stmt, page=page, page_size=page_size, mapper=trip_to_domain)

    def update_status(
        self,
        trip_id: str,
        status: TripStatus,
        *,
        actual_departure_at: datetime | None = None,
    ) -> Trip | None:
        with self._sessions() as session, session.begin():
            row = session.get(TripRow, trip_id)
            if row is None:
                return None
            row.status = status.value
            if actual_departure_at is not None:
                row.actual_departure_at = actual_departure_at
            session.flush()
            session.refresh(row)
            return trip_to_domain(row)


class PostgresTicketProvider(TicketProvider):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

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
        row = TicketRow(
            ticket_id=_new_id("TKT"),
            passenger_user_id=passenger_user_id,
            route_id=route_id,
            origin_stop_id=origin_stop_id,
            destination_stop_id=destination_stop_id,
            trip_id=trip_id,
            fare_id=fare_id,
            adult_count=adult_count,
            total_fare=total_fare,
            currency=currency,
            status=TicketStatus.ISSUED.value,
            payment_status="not_integrated",
        )
        with self._sessions() as session, session.begin():
            session.add(row)
            session.flush()
            session.refresh(row)
            return ticket_to_domain(row)

    def get_ticket(self, ticket_id: str) -> Ticket | None:
        with self._sessions() as session:
            row = session.get(TicketRow, ticket_id)
            return ticket_to_domain(row) if row is not None else None

    def list_tickets_for_passenger(
        self, passenger_user_id: str, *, page: int, page_size: int
    ) -> Page[Ticket]:
        stmt = (
            select(TicketRow)
            .where(TicketRow.passenger_user_id == passenger_user_id)
            .order_by(TicketRow.created_at.desc(), TicketRow.ticket_id.asc())
        )
        with self._sessions() as session:
            return paginate(session, stmt, page=page, page_size=page_size, mapper=ticket_to_domain)

    def update_status(self, ticket_id: str, status: TicketStatus) -> Ticket | None:
        with self._sessions() as session, session.begin():
            row = session.get(TicketRow, ticket_id)
            if row is None:
                return None
            row.status = status.value
            session.flush()
            session.refresh(row)
            return ticket_to_domain(row)


class PostgresOccupancyProvider(OccupancyProvider):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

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
        row = OccupancyObservationRow(
            observation_id=_new_id("OCC"),
            trip_id=trip_id,
            occupancy_count=occupancy_count,
            kind=kind.value,
            boarded_count=boarded_count,
            alighted_count=alighted_count,
            source=source,
            recorded_by=recorded_by,
        )
        with self._sessions() as session, session.begin():
            session.add(row)
            session.flush()
            session.refresh(row)
            return occupancy_to_domain(row)

    def list_observations(
        self, trip_id: str, *, page: int, page_size: int
    ) -> Page[OccupancyObservation]:
        stmt = (
            select(OccupancyObservationRow)
            .where(OccupancyObservationRow.trip_id == trip_id)
            .order_by(
                OccupancyObservationRow.recorded_at.asc(),
                OccupancyObservationRow.observation_id.asc(),
            )
        )
        with self._sessions() as session:
            return paginate(
                session, stmt, page=page, page_size=page_size, mapper=occupancy_to_domain
            )

    def latest_observation(self, trip_id: str) -> OccupancyObservation | None:
        stmt = (
            select(OccupancyObservationRow)
            .where(OccupancyObservationRow.trip_id == trip_id)
            .order_by(
                OccupancyObservationRow.recorded_at.desc(),
                OccupancyObservationRow.observation_id.desc(),
            )
            .limit(1)
        )
        with self._sessions() as session:
            row = session.scalars(stmt).first()
            return occupancy_to_domain(row) if row is not None else None
