"""PostgreSQL district provider."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.database.models import DistrictRow
from app.domain.models import District, Page
from app.interfaces.district_provider import DistrictProvider
from app.providers.postgres.common import any_contains, json_text_contains
from app.providers.postgres.mapping import district_to_domain, paginate


class PostgresDistrictProvider(DistrictProvider):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def list_districts(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
    ) -> Page[District]:
        stmt = select(DistrictRow)
        if search is not None and search.strip():
            needle = search.casefold().strip()
            clause = any_contains(
                [DistrictRow.district_id, DistrictRow.district_name, DistrictRow.msrtc_division],
                needle,
            )
            hist = json_text_contains(DistrictRow.historical_names, needle)
            if clause is not None and hist is not None:
                from sqlalchemy import or_

                stmt = stmt.where(or_(clause, hist))
            elif hist is not None:
                stmt = stmt.where(hist)
        stmt = stmt.order_by(DistrictRow.district_id.asc())
        with self._sessions() as session:
            return paginate(
                session, stmt, page=page, page_size=page_size, mapper=district_to_domain
            )

    def get_district(self, district_id: str) -> District | None:
        with self._sessions() as session:
            row = session.get(DistrictRow, district_id)
            return district_to_domain(row) if row is not None else None
