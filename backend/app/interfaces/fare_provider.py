"""Observed-fare provider contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from app.domain.models import Fare, Page


class FareProvider(ABC):
    """Read-only access to date-specific observed fares."""

    @abstractmethod
    def list_fares(
        self,
        *,
        page: int,
        page_size: int,
        route_id: str | None = None,
        origin: str | None = None,
        destination: str | None = None,
        observation_date: date | None = None,
    ) -> Page[Fare]:
        """Return a filtered, paginated page of observed fares."""

    @abstractmethod
    def get_fare(self, fare_id: str) -> Fare | None:
        """Return a single fare, or ``None`` when it does not exist."""
