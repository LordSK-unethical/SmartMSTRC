"""District provider contract."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.models import District, Page


class DistrictProvider(ABC):
    """Read-only access to district records."""

    @abstractmethod
    def list_districts(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
    ) -> Page[District]:
        """Return a filtered, paginated page of districts in a stable order."""

    @abstractmethod
    def get_district(self, district_id: str) -> District | None:
        """Return a single district, or ``None`` when it does not exist."""
