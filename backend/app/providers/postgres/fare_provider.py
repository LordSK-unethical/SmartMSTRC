"""PostgreSQL observed-fare provider."""

from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.database.models import FareRow
from app.domain.models import Fare, Page
from app.interfaces.fare_provider import FareProvider
from app.providers.postgres.common import contains
from app.providers.postgres.mapping import fare_to_domain, paginate


class PostgresFareProvider(FareProvider):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def list_fares(
        self,
        *,
        page: int,
        page_size: int,
        route_id: str | None = None,
        origin: str | None = None,
        destination: str | None = None,
        observation_date: date | None = None,
    ) -> Page[Fare]:
        stmt = select(FareRow)
        if route_id is not None:
            stmt = stmt.where(FareRow.route_id == route_id)
        if observation_date is not None:
            stmt = stmt.where(FareRow.observation_date == observation_date)
        clause = contains(FareRow.origin_name, origin)
        if clause is not None:
            stmt = stmt.where(clause)
        clause = contains(FareRow.destination_name, destination)
        if clause is not None:
            stmt = stmt.where(clause)
        stmt = stmt.order_by(FareRow.fare_id.asc())
        with self._sessions() as session:
            return paginate(session, stmt, page=page, page_size=page_size, mapper=fare_to_domain)

    def get_fare(self, fare_id: str) -> Fare | None:
        with self._sessions() as session:
            row = session.get(FareRow, fare_id)
            return fare_to_domain(row) if row is not None else None
