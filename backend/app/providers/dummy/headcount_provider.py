"""Dummy headcount provider: fixed, deterministic simulated snapshots.

The records below are invented demonstration data. They describe no real bus,
trip or service, are identical on every request, and carry a fixed simulated
``updated_at`` so responses never change between calls. Vehicle capacities
are demo-defined constants (a 52-seat ordinary bus), not vehicle records.

This provider sits behind :class:`~app.interfaces.headcount_provider.HeadcountProvider`
so a future PostgreSQL implementation (real trips + conductor events) can
replace it without touching endpoints, schemas or the Flutter app.
"""

from __future__ import annotations

from datetime import datetime, timezone

from app.domain.models import HeadcountSnapshot
from app.interfaces.headcount_provider import HeadcountProvider

#: Fixed simulated "as of" instant for every demo record. Deliberately constant:
#: demo responses must be byte-stable across requests.
DEMO_UPDATED_AT = datetime(2026, 12, 15, 0, 0, 0, tzinfo=timezone.utc)

_DEMO_SNAPSHOTS: tuple[HeadcountSnapshot, ...] = (
    # Low occupancy: 12 of 52 seats estimated aboard (23.1%).
    HeadcountSnapshot(
        trip_id="DEMO_TRIP_001",
        passengers_onboard=12,
        vehicle_capacity=52,
        updated_at=DEMO_UPDATED_AT,
        source="dummy_provider",
        is_demo=True,
    ),
    # Moderate occupancy: 27 of 52 (51.9%).
    HeadcountSnapshot(
        trip_id="DEMO_TRIP_002",
        passengers_onboard=27,
        vehicle_capacity=52,
        updated_at=DEMO_UPDATED_AT,
        source="dummy_provider",
        is_demo=True,
    ),
    # High occupancy: 47 of 52 (90.4%).
    HeadcountSnapshot(
        trip_id="DEMO_TRIP_003",
        passengers_onboard=47,
        vehicle_capacity=52,
        updated_at=DEMO_UPDATED_AT,
        source="dummy_provider",
        is_demo=True,
    ),
)


class DummyHeadcountProvider(HeadcountProvider):
    """Serve the fixed simulated demo snapshots above."""

    def list_headcounts(self) -> tuple[HeadcountSnapshot, ...]:
        return _DEMO_SNAPSHOTS

    def get_headcount(self, trip_id: str) -> HeadcountSnapshot | None:
        for snapshot in _DEMO_SNAPSHOTS:
            if snapshot.trip_id == trip_id:
                return snapshot
        return None
