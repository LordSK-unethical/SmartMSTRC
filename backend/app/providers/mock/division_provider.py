"""Mock division provider backed by the in-memory mock dataset."""

from __future__ import annotations

from app.domain.models import Division, Page
from app.interfaces.division_provider import DivisionProvider
from app.providers.mock.dataset import MockDataset, get_dataset


class MockDivisionProvider(DivisionProvider):
    """Serve divisions from the mock dataset with search and pagination."""

    def __init__(self, dataset: MockDataset | None = None) -> None:
        self._dataset = dataset or get_dataset()

    def list_divisions(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
    ) -> Page[Division]:
        matches = [division for division in self._dataset.divisions if _matches(division, search)]
        matches.sort(key=lambda division: division.division_id)
        start = (page - 1) * page_size
        return Page(items=tuple(matches[start : start + page_size]), total=len(matches))

    def get_division(self, division_id: str) -> Division | None:
        for division in self._dataset.divisions:
            if division.division_id == division_id:
                return division
        return None


def _matches(division: Division, search: str | None) -> bool:
    if search is None:
        return True
    needle = search.casefold().strip()
    if not needle:
        return True
    candidates = (division.division_id, division.name, division.region)
    return any(value is not None and needle in value.casefold() for value in candidates)
