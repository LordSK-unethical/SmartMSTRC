"""PostgreSQL route provider (implements the RouteProvider contract)."""

from __future__ import annotations

from collections.abc import Collection

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, sessionmaker

from app.database.models import RouteGeometryRow, RouteRow, RouteStopRow
from app.domain.models import (
    CompletenessStatus,
    Page,
    PrototypeStatus,
    Route,
    RouteGeometry,
    RouteStop,
    RouteType,
    VerificationStatus,
)
from app.interfaces.route_provider import RouteProvider
from app.providers.postgres.common import contains
from app.providers.postgres.mapping import (
    geometry_to_domain,
    paginate,
    route_stop_to_domain,
    route_to_domain,
    unavailable_geometry,
)


class PostgresRouteProvider(RouteProvider):
    """Serve routes from PostgreSQL with mock-identical filter semantics."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def list_routes(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        district: str | None = None,
        source: str | None = None,
        destination: str | None = None,
        route_type: RouteType | None = None,
        verification_status: VerificationStatus | None = None,
        completeness_status: CompletenessStatus | None = None,
        prototype_status: PrototypeStatus | None = None,
    ) -> Page[Route]:
        stmt = select(RouteRow)
        if search is not None:
            from sqlalchemy import or_

            needle_text = func.concat(
                func.coalesce(RouteRow.route_id, ""),
                " ",
                func.coalesce(RouteRow.route_name, ""),
                " ",
                func.coalesce(RouteRow.origin_name, ""),
                " ",
                func.coalesce(RouteRow.destination_name, ""),
            )
            clause = contains(needle_text, search)
            assert clause is not None
            stmt = stmt.where(clause)
        if district is not None:
            from sqlalchemy import String, or_
            from sqlalchemy import cast as sa_cast

            wanted = district.strip().casefold()
            stmt = stmt.where(
                or_(
                    func.lower(RouteRow.origin_district) == wanted,
                    func.lower(RouteRow.destination_district) == wanted,
                    sa_cast(RouteRow.districts_traversed, String).ilike(
                        f'%"{wanted.replace(chr(34), "")}%"'
                    ),
                )
            )
        clause = contains(RouteRow.origin_name, source)
        if clause is not None:
            stmt = stmt.where(clause)
        clause = contains(RouteRow.destination_name, destination)
        if clause is not None:
            stmt = stmt.where(clause)
        if route_type is not None:
            stmt = stmt.where(RouteRow.route_type == route_type.value)
        if verification_status is not None:
            stmt = stmt.where(RouteRow.verification_status == verification_status.value)
        if completeness_status is not None:
            stmt = stmt.where(RouteRow.completeness_status == completeness_status.value)
        if prototype_status is not None:
            stmt = stmt.where(RouteRow.prototype_status == prototype_status.value)
        stmt = stmt.order_by(RouteRow.route_id.asc())
        with self._sessions() as session:
            return paginate(session, stmt, page=page, page_size=page_size, mapper=route_to_domain)

    def get_route(self, route_id: str) -> Route | None:
        with self._sessions() as session:
            row = session.get(RouteRow, route_id)
            return route_to_domain(row) if row is not None else None

    def get_route_stops(self, route_id: str) -> tuple[RouteStop, ...] | None:
        with self._sessions() as session:
            if session.get(RouteRow, route_id) is None:
                return None
            stmt = (
                select(RouteStopRow)
                .options(joinedload(RouteStopRow.stop))
                .where(RouteStopRow.route_id == route_id)
                .order_by(RouteStopRow.stop_sequence.asc())
            )
            rows = session.scalars(stmt).all()
            return tuple(route_stop_to_domain(row) for row in rows)

    def get_route_geometry(self, route_id: str) -> RouteGeometry | None:
        with self._sessions() as session:
            if session.get(RouteRow, route_id) is None:
                return None
            row = session.get(RouteGeometryRow, route_id)
            if row is not None:
                return geometry_to_domain(row)
            return unavailable_geometry(route_id)

    def find_route_stop_sequences(
        self, *, stop_ids: Collection[str]
    ) -> tuple[tuple[Route, tuple[RouteStop, ...]], ...]:
        wanted = set(stop_ids)
        if not wanted:
            return ()
        with self._sessions() as session:
            route_ids = session.scalars(
                select(RouteStopRow.route_id).where(RouteStopRow.stop_id.in_(wanted)).distinct()
            ).all()
            if not route_ids:
                return ()
            routes = {
                row.route_id: route_to_domain(row)
                for row in session.scalars(
                    select(RouteRow).where(RouteRow.route_id.in_(route_ids))
                ).all()
            }
            stmt = (
                select(RouteStopRow)
                .options(joinedload(RouteStopRow.stop))
                .where(RouteStopRow.route_id.in_(route_ids))
                .order_by(RouteStopRow.route_id.asc(), RouteStopRow.stop_sequence.asc())
            )
            sequences: dict[str, list[RouteStop]] = {}
            for row in session.scalars(stmt).all():
                sequences.setdefault(row.route_id, []).append(route_stop_to_domain(row))
            return tuple(
                (routes[route_id], tuple(sequences.get(route_id, ())))
                for route_id in sorted(routes)
            )
