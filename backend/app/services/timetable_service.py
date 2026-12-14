"""Observed service (timetable) business logic.

Only observed, date-specific services are exposed. Operating days are unknown
in the dataset and are never inferred; a single observation is never presented
as a recurring schedule.
"""

from __future__ import annotations

from datetime import date

from app.core.exceptions import NotFoundError
from app.domain.models import Page, Service
from app.interfaces.route_provider import RouteProvider
from app.interfaces.service_provider import ServiceProvider


class TimetableService:
    """Expose observed services for a route and individual service details."""

    def __init__(self, service_provider: ServiceProvider, route_provider: RouteProvider) -> None:
        self._services = service_provider
        self._routes = route_provider

    def list_route_services(
        self,
        route_id: str,
        *,
        page: int,
        page_size: int,
        observation_date: date | None = None,
    ) -> Page[Service]:
        """Return observed services for a route, 404 when the route is unknown."""
        if self._routes.get_route(route_id) is None:
            raise NotFoundError(
                f"Route '{route_id}' was not found.",
                details={"route_id": route_id},
            )
        return self._services.list_services(
            page=page,
            page_size=page_size,
            route_id=route_id,
            observation_date=observation_date,
        )

    def list_services(
        self,
        *,
        page: int,
        page_size: int,
        route_id: str | None = None,
        observation_date: date | None = None,
    ) -> Page[Service]:
        return self._services.list_services(
            page=page,
            page_size=page_size,
            route_id=route_id,
            observation_date=observation_date,
        )

    def get_service(self, service_id: str) -> Service:
        service = self._services.get_service(service_id)
        if service is None:
            raise NotFoundError(
                f"Service '{service_id}' was not found.",
                details={"service_id": service_id},
            )
        return service
