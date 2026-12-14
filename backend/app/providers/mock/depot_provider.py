"""Mock depot provider backed by the in-memory mock dataset."""

from __future__ import annotations

from app.domain.models import CoordinateStatus, Depot, Page
from app.interfaces.depot_provider import DepotProvider
from app.providers.mock.dataset import MockDataset, get_dataset


class MockDepotProvider(DepotProvider):
    """Serve depots from the mock dataset with filtering and pagination."""

    def __init__(self, dataset: MockDataset | None = None) -> None:
        self._dataset = dataset or get_dataset()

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
        matches = [
            depot
            for depot in self._dataset.depots
            if self._matches(
                depot,
                search=search,
                district=district,
                division=division,
                coordinate_status=coordinate_status,
            )
        ]
        matches.sort(key=lambda depot: depot.depot_id)
        start = (page - 1) * page_size
        return Page(items=tuple(matches[start : start + page_size]), total=len(matches))

    def get_depot(self, depot_id: str) -> Depot | None:
        for depot in self._dataset.depots:
            if depot.depot_id == depot_id:
                return depot
        return None

    @staticmethod
    def _matches(
        depot: Depot,
        *,
        search: str | None,
        district: str | None,
        division: str | None,
        coordinate_status: CoordinateStatus | None,
    ) -> bool:
        if search is not None and not _matches_name(depot, search.casefold().strip()):
            return False
        if district is not None and not _same(depot.district, district):
            return False
        if division is not None and not _same(depot.division, division):
            return False
        return coordinate_status is None or depot.coordinate_status is coordinate_status


def _matches_name(depot: Depot, needle: str) -> bool:
    """Return True when ``needle`` (case-folded) occurs in a depot name/identifier."""
    if not needle:
        return False
    candidates = [depot.depot_id, depot.depot_name_en, depot.depot_name_mr]
    return any(value is not None and needle in value.casefold() for value in candidates)


def _same(value: str | None, wanted: str) -> bool:
    return value is not None and value.casefold() == wanted.casefold().strip()
