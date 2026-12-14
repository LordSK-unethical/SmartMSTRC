"""Mock observed-service provider backed by the in-memory mock dataset."""

from __future__ import annotations

from datetime import date

from app.domain.models import Page, Service
from app.interfaces.service_provider import ServiceProvider
from app.providers.mock.dataset import MockDataset, get_dataset


class MockServiceProvider(ServiceProvider):
    """Serve date-specific observed services from the mock dataset."""

    def __init__(self, dataset: MockDataset | None = None) -> None:
        self._dataset = dataset or get_dataset()

    def list_services(
        self,
        *,
        page: int,
        page_size: int,
        route_id: str | None = None,
        observation_date: date | None = None,
    ) -> Page[Service]:
        matches = [
            service
            for service in self._dataset.services
            if (route_id is None or service.route_id == route_id)
            and (observation_date is None or service.observation_date == observation_date)
        ]
        matches.sort(key=lambda service: service.service_id)
        start = (page - 1) * page_size
        return Page(items=tuple(matches[start : start + page_size]), total=len(matches))

    def get_service(self, service_id: str) -> Service | None:
        for service in self._dataset.services:
            if service.service_id == service_id:
                return service
        return None
