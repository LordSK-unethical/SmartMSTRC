"""Route provider contract.

Services depend on this abstraction, never on a concrete storage backend. The
mock provider implemented in :mod:`app.providers.mock.route_provider` satisfies
it today; a PostgreSQL provider will satisfy it later without any change to the
service or endpoint layers.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Collection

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


class RouteProvider(ABC):
    """Read-only access to route records, stop sequences and geometry."""

    @abstractmethod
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
        """Return a filtered, paginated page of routes in a stable order."""

    @abstractmethod
    def get_route(self, route_id: str) -> Route | None:
        """Return a single route, or ``None`` when it does not exist."""

    @abstractmethod
    def get_route_stops(self, route_id: str) -> tuple[RouteStop, ...] | None:
        """Return the route's ordered stop sequence, preserving duplicates.

        Returns ``None`` when the route itself does not exist, and an empty
        tuple when the route exists but holds no ordered stops.
        """

    @abstractmethod
    def get_route_geometry(self, route_id: str) -> RouteGeometry | None:
        """Return the route's geometry record, or ``None`` when unknown.

        When the route exists but the dataset holds no geometry, an unavailable
        :class:`RouteGeometry` (``available=False``) is returned rather than
        ``None``; the endpoint never fabricates geometry.
        """

    @abstractmethod
    def find_route_stop_sequences(
        self, *, stop_ids: Collection[str]
    ) -> tuple[tuple[Route, tuple[RouteStop, ...]], ...]:
        """Return ``(route, ordered stops)`` for routes touching any ``stop_ids``.

        Used by journey search. A route is included when at least one of its
        stops is in ``stop_ids``. Sequences are returned in their stored order.
        """
