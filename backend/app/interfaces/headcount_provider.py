"""Headcount provider contract.

A provider returns the current estimated passengers aboard each trip it knows
about. The first implementation is the explicitly simulated dummy provider;
a PostgreSQL-backed provider will later compute the same snapshots from real
trip, vehicle and conductor boarding/alighting records without any endpoint
or schema changes (see docs/HEADCOUNT_SYSTEM_IMPLEMENTATION.md).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.models import HeadcountSnapshot


class HeadcountProvider(ABC):
    """Read-only access to current headcount snapshots, keyed by trip."""

    @abstractmethod
    def list_headcounts(self) -> tuple[HeadcountSnapshot, ...]:
        """Return every snapshot the provider knows, in a stable order."""

    @abstractmethod
    def get_headcount(self, trip_id: str) -> HeadcountSnapshot | None:
        """Return the snapshot for one trip, or ``None`` when unknown."""
