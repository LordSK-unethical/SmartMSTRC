"""Depot business logic."""

from __future__ import annotations

from app.core.exceptions import NotFoundError
from app.domain.models import CoordinateStatus, Depot, Page
from app.interfaces.depot_provider import DepotProvider

#: The Smart MSRTC dataset does **not** define a depot-to-route relationship:
#: depots link to stops (``linked_stop_id``/``historical_stop_ids``), never to
#: routes. This endpoint therefore reports the relationship as unsupported
#: instead of manufacturing an association.
DEPOT_ROUTE_RELATIONSHIP_SUPPORTED = False

DEPOT_ROUTE_RELATIONSHIP_REASON = (
    "The Smart MSRTC dataset does not define a depot-to-route relationship. "
    "Depots are linked to stops, not routes, so no routes are attributed to a "
    "depot. An association is not inferred from depot or route names."
)


class DepotService:
    """Expose depot listing, detail and (unsupported) depot-route access."""

    def __init__(self, provider: DepotProvider) -> None:
        self._provider = provider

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
        return self._provider.list_depots(
            page=page,
            page_size=page_size,
            search=_clean(search),
            district=_clean(district),
            division=_clean(division),
            coordinate_status=coordinate_status,
        )

    def get_depot(self, depot_id: str) -> Depot:
        depot = self._provider.get_depot(depot_id)
        if depot is None:
            raise NotFoundError(
                f"Depot '{depot_id}' was not found.",
                details={"depot_id": depot_id},
            )
        return depot

    def list_depot_routes(self, depot_id: str) -> tuple[bool, str]:
        """Return whether depot-route listing is supported, plus the reason.

        The depot is validated first so an unknown depot still yields a 404. A
        known depot yields ``(False, reason)``: the dataset carries no
        depot-route relationship, so no routes are returned.
        """
        self.get_depot(depot_id)
        return DEPOT_ROUTE_RELATIONSHIP_SUPPORTED, DEPOT_ROUTE_RELATIONSHIP_REASON


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
