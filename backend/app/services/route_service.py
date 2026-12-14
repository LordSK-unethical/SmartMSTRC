"""Route business logic."""

from __future__ import annotations

from app.core.exceptions import NotFoundError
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


class RouteService:
    """Expose route listing, detail, ordered stops and geometry."""

    def __init__(self, provider: RouteProvider) -> None:
        self._provider = provider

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
        return self._provider.list_routes(
            page=page,
            page_size=page_size,
            search=_clean(search),
            district=_clean(district),
            source=_clean(source),
            destination=_clean(destination),
            route_type=route_type,
            verification_status=verification_status,
            completeness_status=completeness_status,
            prototype_status=prototype_status,
        )

    def get_route(self, route_id: str) -> Route:
        route = self._provider.get_route(route_id)
        if route is None:
            raise NotFoundError(
                f"Route '{route_id}' was not found.",
                details={"route_id": route_id},
            )
        return route

    def get_route_stops(self, route_id: str) -> tuple[RouteStop, ...]:
        """Return the ordered stop sequence, preserving order and duplicates."""
        stops = self._provider.get_route_stops(route_id)
        if stops is None:
            raise NotFoundError(
                f"Route '{route_id}' was not found.",
                details={"route_id": route_id},
            )
        return stops

    def get_route_geometry(self, route_id: str) -> RouteGeometry:
        geometry = self._provider.get_route_geometry(route_id)
        if geometry is None:
            raise NotFoundError(
                f"Route '{route_id}' was not found.",
                details={"route_id": route_id},
            )
        return geometry


def _clean(value: str | None) -> str | None:
    """Strip a query value; treat blank strings as "not provided"."""
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
