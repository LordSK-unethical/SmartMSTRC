"""Observed-service provider contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from app.domain.models import Page, Service


class ServiceProvider(ABC):
    """Read-only access to date-specific observed services."""

    @abstractmethod
    def list_services(
        self,
        *,
        page: int,
        page_size: int,
        route_id: str | None = None,
        observation_date: date | None = None,
    ) -> Page[Service]:
        """Return a filtered, paginated page of observed services."""

    @abstractmethod
    def get_service(self, service_id: str) -> Service | None:
        """Return a single service, or ``None`` when it does not exist."""
