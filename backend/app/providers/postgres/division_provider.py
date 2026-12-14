"""PostgreSQL division provider.

Divisions have no canonical dataset table: they are derived from the
division values the dataset actually carries (``depots.division`` and
``districts.msrtc_division``), exactly as the mock builder derives them.
``division_id`` is a stable slug of the division name.
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.database.models import DepotRow, DistrictRow
from app.domain.models import Division, Page
from app.interfaces.division_provider import DivisionProvider


def _slug(value: str) -> str:
    cleaned = [ch if ch.isalnum() else "_" for ch in value.upper()]
    return "".join(cleaned).strip("_")


def division_id_for(name: str) -> str:
    return f"DIV_{_slug(name)}"


class PostgresDivisionProvider(DivisionProvider):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def list_divisions(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
    ) -> Page[Division]:
        divisions = self._all_divisions()
        if search is not None and search.strip():
            needle = search.casefold().strip()
            divisions = [
                d
                for d in divisions
                if needle in d.name.casefold()
                or needle in d.division_id.casefold()
                or (d.region is not None and needle in d.region.casefold())
            ]
        start = (page - 1) * page_size
        return Page(items=tuple(divisions[start : start + page_size]), total=len(divisions))

    def get_division(self, division_id: str) -> Division | None:
        for division in self._all_divisions():
            if division.division_id == division_id:
                return division
        return None

    def _all_divisions(self) -> list[Division]:
        with self._sessions() as session:
            depot_names = session.scalars(
                select(DepotRow.division).where(DepotRow.division.is_not(None)).distinct()
            ).all()
            district_rows = session.scalars(
                select(DistrictRow).order_by(DistrictRow.district_id.asc())
            ).all()
            depot_counts = dict(
                session.execute(
                    select(DepotRow.division, func.count())
                    .where(DepotRow.division.is_not(None))
                    .group_by(DepotRow.division)
                ).all()
            )
        names = {name for name in depot_names if name}
        names.update(row.msrtc_division for row in district_rows if row.msrtc_division)
        divisions: list[Division] = []
        for name in sorted(names, key=str.casefold):
            members = [
                row
                for row in district_rows
                if row.msrtc_division and _same(row.msrtc_division, name)
            ]
            divisions.append(
                Division(
                    division_id=division_id_for(name),
                    name=name,
                    region=next((r.msrtc_region for r in members if r.msrtc_region), None),
                    state=next((r.state for r in members if r.state), None),
                    district_count=len(members),
                    depot_count=sum(
                        count
                        for depot_name, count in depot_counts.items()
                        if _same(depot_name, name)
                    ),
                    source_ids=(),
                    notes="Derived from the dataset's own division fields.",
                )
            )
        divisions.sort(key=lambda d: d.division_id)
        return divisions


def _same(value: str | None, name: str) -> bool:
    return value is not None and value.casefold() == name.casefold()
