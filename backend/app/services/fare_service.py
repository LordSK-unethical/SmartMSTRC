"""Observed fare business logic.

Only observed fares are returned, with their observation date and currency.
No fare is estimated, extrapolated or converted.
"""

from __future__ import annotations

from datetime import date

from app.core.exceptions import NotFoundError
from app.domain.models import Fare, Page
from app.interfaces.fare_provider import FareProvider


class FareService:
    """Expose observed fare listing and detail."""

    def __init__(self, provider: FareProvider) -> None:
        self._provider = provider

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
        return self._provider.list_fares(
            page=page,
            page_size=page_size,
            route_id=_clean(route_id),
            origin=_clean(origin),
            destination=_clean(destination),
            observation_date=observation_date,
        )

    def get_fare(self, fare_id: str) -> Fare:
        fare = self._provider.get_fare(fare_id)
        if fare is None:
            raise NotFoundError(
                f"Fare '{fare_id}' was not found.",
                details={"fare_id": fare_id},
            )
        return fare


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
