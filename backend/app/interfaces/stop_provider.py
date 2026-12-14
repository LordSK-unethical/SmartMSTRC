"""Stop provider contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Collection

from app.domain.models import CoordinateStatus, Page, Stop, StopType


class StopProvider(ABC):
    """Read-only access to stops and their (possibly missing) locations."""

    @abstractmethod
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
        """Return a filtered, paginated page of stops in a stable order."""

    @abstractmethod
    def get_stop(self, stop_id: str) -> Stop | None:
        """Return a single stop, or ``None`` when it does not exist."""

    @abstractmethod
    def find_stops_by_name(self, query: str) -> tuple[Stop, ...]:
        """Return every stop whose name matches ``query`` (case-insensitive).

        Used to resolve free-text place names during journey search. Matching is
        substring based and never falls back to an external geocoding service.
        """

    @abstractmethod
    def get_stops(self, stop_ids: Collection[str]) -> dict[str, Stop]:
        """Return the stops for the given ids, keyed by ``stop_id``."""
