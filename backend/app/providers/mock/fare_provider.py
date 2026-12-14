"""Mock observed-fare provider backed by the in-memory mock dataset."""

from __future__ import annotations

from datetime import date

from app.domain.models import Fare, Page
from app.interfaces.fare_provider import FareProvider
from app.providers.mock.dataset import MockDataset, get_dataset


class MockFareProvider(FareProvider):
    """Serve date-specific observed fares from the mock dataset."""

    def __init__(self, dataset: MockDataset | None = None) -> None:
        self._dataset = dataset or get_dataset()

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
        matches = [
            fare
            for fare in self._dataset.fares
            if (route_id is None or fare.route_id == route_id)
            and (observation_date is None or fare.observation_date == observation_date)
            and _contains(fare.origin_name, origin)
            and _contains(fare.destination_name, destination)
        ]
        matches.sort(key=lambda fare: fare.fare_id)
        start = (page - 1) * page_size
        return Page(items=tuple(matches[start : start + page_size]), total=len(matches))

    def get_fare(self, fare_id: str) -> Fare | None:
        for fare in self._dataset.fares:
            if fare.fare_id == fare_id:
                return fare
        return None


def _contains(value: str | None, needle: str | None) -> bool:
    if needle is None:
        return True
    if value is None:
        return False
    return needle.casefold() in value.casefold()
