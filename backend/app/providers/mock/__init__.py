"""In-memory mock providers.

These read from :mod:`app.providers.mock.dataset`. They exist only because the
PostgreSQL integration is not available yet; they implement the same provider
interfaces a database-backed provider will implement later.
"""

from __future__ import annotations

from app.providers.mock.depot_provider import MockDepotProvider
from app.providers.mock.district_provider import MockDistrictProvider
from app.providers.mock.division_provider import MockDivisionProvider
from app.providers.mock.fare_provider import MockFareProvider
from app.providers.mock.route_provider import MockRouteProvider
from app.providers.mock.service_provider import MockServiceProvider
from app.providers.mock.stop_provider import MockStopProvider
from app.providers.mock.user_provider import MockUserProvider, SeedUser, build_seed_users

__all__ = [
    "MockDepotProvider",
    "MockDistrictProvider",
    "MockDivisionProvider",
    "MockFareProvider",
    "MockRouteProvider",
    "MockServiceProvider",
    "MockStopProvider",
    "MockUserProvider",
    "SeedUser",
    "build_seed_users",
]
