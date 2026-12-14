"""PostgreSQL depot provider."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.database.models import DepotRow
from app.domain.models import CoordinateStatus, Depot, Page
from app.interfaces.depot_provider import DepotProvider
from app.providers.postgres.common import any_contains, lower_eq
from app.providers.postgres.mapping import depot_to_domain, paginate


class PostgresDepotProvider(DepotProvider):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def list_depots(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        district: str | None = None,
        division: str | None = None,
        coordinate_status: CoordinateStatus | None = None,
    ) -> Page[Depot]:
        stmt = select(DepotRow)
        if search is not None:
            clause = any_contains(
                [DepotRow.depot_id, DepotRow.depot_name_en, DepotRow.depot_name_mr],
                search.casefold().strip(),
            )
            if clause is not None:
                stmt = stmt.where(clause)
        clause = lower_eq(DepotRow.district, district)
        if clause is not None:
            stmt = stmt.where(clause)
        clause = lower_eq(DepotRow.division, division)
        if clause is not None:
            stmt = stmt.where(clause)
        if coordinate_status is not None:
            stmt = stmt.where(DepotRow.coordinate_status == coordinate_status.value)
        stmt = stmt.order_by(DepotRow.depot_id.asc())
        with self._sessions() as session:
            return paginate(session, stmt, page=page, page_size=page_size, mapper=depot_to_domain)

    def get_depot(self, depot_id: str) -> Depot | None:
        with self._sessions() as session:
            row = session.get(DepotRow, depot_id)
            return depot_to_domain(row) if row is not None else None
