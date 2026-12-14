"""District business logic.

A route can belong to more than one district (origin, destination or a
traversed district), so district-route listing reuses the existing route
provider and never assumes a route belongs exclusively to one district. A
district-depot association is taken only from a depot's recorded ``district``
field; it is never inferred from a depot's name.
"""

from __future__ import annotations

from app.core.exceptions import NotFoundError
from app.domain.models import Depot, District, Page, Route
from app.interfaces.depot_provider import DepotProvider
from app.interfaces.district_provider import DistrictProvider
from app.interfaces.route_provider import RouteProvider


class DistrictService:
    """Expose district listing, detail, routes and depots."""

    def __init__(
        self,
        provider: DistrictProvider,
        *,
        route_provider: RouteProvider | None = None,
        depot_provider: DepotProvider | None = None,
    ) -> None:
        self._provider = provider
        self._route_provider = route_provider
        self._depot_provider = depot_provider

    def list_districts(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
    ) -> Page[District]:
        return self._provider.list_districts(
            page=page,
            page_size=page_size,
            search=_clean(search),
        )

    def get_district(self, district_id: str) -> District:
        district = self._provider.get_district(district_id)
        if district is None:
            raise NotFoundError(
                f"District '{district_id}' was not found.",
                details={"district_id": district_id},
            )
        return district

    def list_district_routes(
        self,
        district_id: str,
        *,
        page: int,
        page_size: int,
    ) -> Page[Route]:
        """Return routes touching the district, preserving cross-district routes."""
        district = self.get_district(district_id)
        if self._route_provider is None:  # pragma: no cover - wired by DI
            raise NotFoundError(
                f"Routes for district '{district_id}' are unavailable.",
                details={"district_id": district_id},
            )
        return self._route_provider.list_routes(
            page=page,
            page_size=page_size,
            district=district.district_name,
        )

    def list_district_depots(
        self,
        district_id: str,
        *,
        page: int,
        page_size: int,
    ) -> Page[Depot]:
        """Return depots whose recorded district matches the given district."""
        district = self.get_district(district_id)
        if self._depot_provider is None:  # pragma: no cover - wired by DI
            raise NotFoundError(
                f"Depots for district '{district_id}' are unavailable.",
                details={"district_id": district_id},
            )
        return self._depot_provider.list_depots(
            page=page,
            page_size=page_size,
            district=district.district_name,
        )


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
