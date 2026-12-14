"""Mock district provider backed by the in-memory mock dataset."""

from __future__ import annotations

from app.domain.models import District, Page
from app.interfaces.district_provider import DistrictProvider
from app.providers.mock.dataset import MockDataset, get_dataset


class MockDistrictProvider(DistrictProvider):
    """Serve districts from the mock dataset with search and pagination."""

    def __init__(self, dataset: MockDataset | None = None) -> None:
        self._dataset = dataset or get_dataset()

    def list_districts(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
    ) -> Page[District]:
        matches = [district for district in self._dataset.districts if _matches(district, search)]
        matches.sort(key=lambda district: district.district_id)
        start = (page - 1) * page_size
        return Page(items=tuple(matches[start : start + page_size]), total=len(matches))

    def get_district(self, district_id: str) -> District | None:
        for district in self._dataset.districts:
            if district.district_id == district_id:
                return district
        return None


def _matches(district: District, search: str | None) -> bool:
    if search is None:
        return True
    needle = search.casefold().strip()
    if not needle:
        return True
    candidates = (
        district.district_id,
        district.district_name,
        district.msrtc_division,
        *district.historical_names,
    )
    return any(value is not None and needle in value.casefold() for value in candidates)
