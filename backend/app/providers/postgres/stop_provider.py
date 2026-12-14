"""PostgreSQL stop provider (implements the StopProvider contract)."""

from __future__ import annotations

from collections.abc import Collection

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.database.models import StopRow
from app.domain.models import CoordinateStatus, Page, Stop, StopType
from app.interfaces.stop_provider import StopProvider
from app.providers.postgres.common import any_contains, json_text_contains, lower_eq
from app.providers.postgres.mapping import paginate, stop_to_domain


def _name_clause(needle: str | None):
    """Mock-equivalent stop-name match across name fields and aliases."""
    if needle is None or not needle.strip():
        return None
    from sqlalchemy import or_

    fields = any_contains(
        [
            StopRow.stop_id,
            StopRow.official_name,
            StopRow.name_en,
            StopRow.name_mr,
            StopRow.stop_code,
        ],
        needle,
    )
    aliases = json_text_contains(StopRow.aliases, needle)
    if fields is not None and aliases is not None:
        return or_(fields, aliases)
    return fields if fields is not None else aliases


class PostgresStopProvider(StopProvider):
    """Serve stops from PostgreSQL with mock-identical filter semantics."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def list_stops(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        district: str | None = None,
        stop_type: StopType | None = None,
        coordinate_status: CoordinateStatus | None = None,
    ) -> Page[Stop]:
        stmt = select(StopRow)
        clause = _name_clause(search.casefold().strip() if search else search)
        if clause is not None:
            stmt = stmt.where(clause)
        clause = lower_eq(StopRow.district, district)
        if clause is not None:
            stmt = stmt.where(clause)
        if stop_type is not None:
            stmt = stmt.where(StopRow.stop_type == stop_type.value)
        if coordinate_status is not None:
            stmt = stmt.where(StopRow.coordinate_status == coordinate_status.value)
        stmt = stmt.order_by(StopRow.stop_id.asc())
        with self._sessions() as session:
            return paginate(session, stmt, page=page, page_size=page_size, mapper=stop_to_domain)

    def get_stop(self, stop_id: str) -> Stop | None:
        with self._sessions() as session:
            row = session.get(StopRow, stop_id)
            return stop_to_domain(row) if row is not None else None

    def find_stops_by_name(self, query: str) -> tuple[Stop, ...]:
        needle = query.casefold().strip()
        if not needle:
            return ()
        clause = _name_clause(needle)
        assert clause is not None
        stmt = select(StopRow).where(clause).order_by(StopRow.stop_id.asc())
        with self._sessions() as session:
            return tuple(stop_to_domain(row) for row in session.scalars(stmt).all())

    def get_stops(self, stop_ids: Collection[str]) -> dict[str, Stop]:
        wanted = set(stop_ids)
        if not wanted:
            return {}
        with self._sessions() as session:
            rows = session.scalars(select(StopRow).where(StopRow.stop_id.in_(wanted))).all()
            return {row.stop_id: stop_to_domain(row) for row in rows}
