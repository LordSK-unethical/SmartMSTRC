"""Headcount business logic (demo milestone).

Rules enforced here:

* Unknown demo trips and unknown routes are structured 404s — the service
  never invents a record for an identifier it does not know.
* The route *preview* is an explicit demonstration association: the same
  route always previews the same demo snapshot, the route must exist in the
  route dataset, and the result stays labelled ``is_demo`` with
  ``source="dummy_provider"``. It describes no real bus on that route.
* A future PostgreSQL provider keeps these methods; only the preview's
  snapshot source changes (from simulated records to the route's current
  real trip, when one exists).
"""

from __future__ import annotations

import hashlib
from dataclasses import replace

from app.core.exceptions import NotFoundError
from app.domain.models import HeadcountSnapshot
from app.interfaces.headcount_provider import HeadcountProvider
from app.interfaces.route_provider import RouteProvider


class HeadcountService:
    """Expose demo snapshots and the deterministic route preview."""

    def __init__(
        self,
        provider: HeadcountProvider,
        routes: RouteProvider | None = None,
    ) -> None:
        self._provider = provider
        self._routes = routes

    def list_demo_headcounts(self) -> tuple[HeadcountSnapshot, ...]:
        """Return every simulated demo snapshot, stably ordered by trip id."""
        return tuple(sorted(self._provider.list_headcounts(), key=lambda s: s.trip_id))

    def get_demo_headcount(self, trip_id: str) -> HeadcountSnapshot:
        """Return one demo snapshot, or raise a structured 404."""
        cleaned = trip_id.strip()
        snapshot = self._provider.get_headcount(cleaned) if cleaned else None
        if snapshot is None:
            raise NotFoundError(
                f"Demo trip '{cleaned}' was not found.",
                details={"trip_id": cleaned},
            )
        return snapshot

    def get_demo_preview_for_route(self, route_id: str) -> HeadcountSnapshot:
        """Return the deterministic demo preview for a real route's context.

        The route must exist in the route dataset. The preview snapshot keeps
        its demo trip id and demo labelling; only ``route_id`` is set to the
        requested route, making the association explicit rather than silent.
        """
        cleaned = route_id.strip()
        if self._routes is not None and (not cleaned or self._routes.get_route(cleaned) is None):
            raise NotFoundError(
                f"Route '{cleaned}' was not found.",
                details={"route_id": cleaned},
            )
        snapshots = self.list_demo_headcounts()
        if not snapshots:
            raise NotFoundError(
                "No demo headcount preview is available.",
                details={"route_id": cleaned},
            )
        index = int.from_bytes(hashlib.sha256(cleaned.encode("utf-8")).digest()[:8], "big")
        chosen = snapshots[index % len(snapshots)]
        return replace(chosen, route_id=cleaned)
