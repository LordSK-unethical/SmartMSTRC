"""Mock stop provider backed by the in-memory mock dataset."""

from __future__ import annotations

from collections.abc import Collection

from app.domain.models import CoordinateStatus, Page, Stop, StopType
from app.interfaces.stop_provider import StopProvider
from app.providers.mock.dataset import MockDataset, get_dataset


class MockStopProvider(StopProvider):
    """Serve stops from the mock dataset with filtering and pagination."""

    def __init__(self, dataset: MockDataset | None = None) -> None:
        self._dataset = dataset or get_dataset()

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
        matches = [
            stop
            for stop in self._dataset.stops
            if self._matches(
                stop,
                search=search,
                district=district,
                stop_type=stop_type,
                coordinate_status=coordinate_status,
            )
        ]
        matches.sort(key=lambda stop: stop.stop_id)
        start = (page - 1) * page_size
        return Page(items=tuple(matches[start : start + page_size]), total=len(matches))

    def get_stop(self, stop_id: str) -> Stop | None:
        for stop in self._dataset.stops:
            if stop.stop_id == stop_id:
                return stop
        return None

    def find_stops_by_name(self, query: str) -> tuple[Stop, ...]:
        needle = query.casefold().strip()
        if not needle:
            return ()
        matches = [stop for stop in self._dataset.stops if _matches_name(stop, needle)]
        matches.sort(key=lambda stop: stop.stop_id)
        return tuple(matches)

    def get_stops(self, stop_ids: Collection[str]) -> dict[str, Stop]:
        wanted = set(stop_ids)
        return {stop.stop_id: stop for stop in self._dataset.stops if stop.stop_id in wanted}

    @staticmethod
    def _matches(
        stop: Stop,
        *,
        search: str | None,
        district: str | None,
        stop_type: StopType | None,
        coordinate_status: CoordinateStatus | None,
    ) -> bool:
        if search is not None and not _matches_name(stop, search.casefold().strip()):
            return False
        if district is not None and (
            stop.district is None or stop.district.casefold() != district.casefold()
        ):
            return False
        if stop_type is not None and stop.stop_type is not stop_type:
            return False
        return coordinate_status is None or stop.coordinate_status is coordinate_status


def _matches_name(stop: Stop, needle: str) -> bool:
    """Return True when ``needle`` (case-folded) occurs in any stop name field."""
    if not needle:
        return False
    candidates = [
        stop.stop_id,
        stop.official_name,
        stop.name_en,
        stop.name_mr,
        stop.stop_code,
        *stop.aliases,
    ]
    return any(value is not None and needle in value.casefold() for value in candidates)
