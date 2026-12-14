"""Division provider contract."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.models import Division, Page


class DivisionProvider(ABC):
    """Read-only access to MSRTC division records.

    A division is a distinct entity from a district; it is exposed here on its
    own terms and never treated as interchangeable with a district.
    """

    @abstractmethod
    def list_divisions(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
    ) -> Page[Division]:
        """Return a filtered, paginated page of divisions in a stable order."""

    @abstractmethod
    def get_division(self, division_id: str) -> Division | None:
        """Return a single division, or ``None`` when it does not exist."""
