"""PostgreSQL observed-service provider."""

from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.database.models import ServiceRow
from app.domain.models import Page, Service
from app.interfaces.service_provider import ServiceProvider
from app.providers.postgres.mapping import paginate, service_to_domain


class PostgresServiceProvider(ServiceProvider):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def list_services(
        self,
        *,
        page: int,
        page_size: int,
        route_id: str | None = None,
        observation_date: date | None = None,
    ) -> Page[Service]:
        stmt = select(ServiceRow)
        if route_id is not None:
            stmt = stmt.where(ServiceRow.route_id == route_id)
        if observation_date is not None:
            stmt = stmt.where(ServiceRow.observation_date == observation_date)
        stmt = stmt.order_by(ServiceRow.service_id.asc())
        with self._sessions() as session:
            return paginate(session, stmt, page=page, page_size=page_size, mapper=service_to_domain)

    def get_service(self, service_id: str) -> Service | None:
        with self._sessions() as session:
            row = session.get(ServiceRow, service_id)
            return service_to_domain(row) if row is not None else None
