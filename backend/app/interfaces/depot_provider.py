"""Depot provider contract."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.models import CoordinateStatus, Depot, Page


class DepotProvider(ABC):
    """Read-only access to depot records.

    A depot's coordinates are frequently missing in the dataset, so a depot is
    returned with an explicit :class:`~app.domain.models.CoordinateStatus` rather
    than an assumed location.
    """

    @abstractmethod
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
        """Return a filtered, paginated page of depots in a stable order."""

    @abstractmethod
    def get_depot(self, depot_id: str) -> Depot | None:
        """Return a single depot, or ``None`` when it does not exist."""
