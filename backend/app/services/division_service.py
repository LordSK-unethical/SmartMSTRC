"""Division business logic.

A division is a distinct administrative entity from a district; it is looked up
on its own identifier and its depots come from a depot's recorded ``division``
field, never from a guessed relationship.
"""

from __future__ import annotations

from app.core.exceptions import NotFoundError
from app.domain.models import Depot, Division, Page
from app.interfaces.depot_provider import DepotProvider
from app.interfaces.division_provider import DivisionProvider


class DivisionService:
    """Expose division listing, detail and their depots."""

    def __init__(
        self,
        provider: DivisionProvider,
        *,
        depot_provider: DepotProvider | None = None,
    ) -> None:
        self._provider = provider
        self._depot_provider = depot_provider

    def list_divisions(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
    ) -> Page[Division]:
        return self._provider.list_divisions(
            page=page,
            page_size=page_size,
            search=_clean(search),
        )

    def get_division(self, division_id: str) -> Division:
        division = self._provider.get_division(division_id)
        if division is None:
            raise NotFoundError(
                f"Division '{division_id}' was not found.",
                details={"division_id": division_id},
            )
        return division

    def list_division_depots(
        self,
        division_id: str,
        *,
        page: int,
        page_size: int,
    ) -> Page[Depot]:
        division = self.get_division(division_id)
        if self._depot_provider is None:  # pragma: no cover - wired by DI
            raise NotFoundError(
                f"Depots for division '{division_id}' are unavailable.",
                details={"division_id": division_id},
            )
        return self._depot_provider.list_depots(
            page=page,
            page_size=page_size,
            division=division.name,
        )


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
