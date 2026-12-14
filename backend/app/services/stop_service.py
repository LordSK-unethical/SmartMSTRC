"""Stop business logic."""

from __future__ import annotations

from app.core.exceptions import BadRequestError, NotFoundError
from app.domain.models import CoordinateStatus, Page, Stop, StopType
from app.interfaces.stop_provider import StopProvider


class StopService:
    """Expose stop listing, detail and name search."""

    def __init__(self, provider: StopProvider) -> None:
        self._provider = provider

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
        return self._provider.list_stops(
            page=page,
            page_size=page_size,
            search=_clean(search),
            district=_clean(district),
            stop_type=stop_type,
            coordinate_status=coordinate_status,
        )

    def search_stops(
        self,
        query: str,
        *,
        page: int,
        page_size: int,
        district: str | None = None,
        stop_type: StopType | None = None,
    ) -> Page[Stop]:
        cleaned = (query or "").strip()
        if not cleaned:
            raise BadRequestError(
                "Search query must not be empty.",
                details={"query": query},
            )
        return self._provider.list_stops(
            page=page,
            page_size=page_size,
            search=cleaned,
            district=_clean(district),
            stop_type=stop_type,
        )

    def get_stop(self, stop_id: str) -> Stop:
        stop = self._provider.get_stop(stop_id)
        if stop is None:
            raise NotFoundError(
                f"Stop '{stop_id}' was not found.",
                details={"stop_id": stop_id},
            )
        return stop


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
