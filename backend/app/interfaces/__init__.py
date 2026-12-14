"""Provider contracts.

Provider implementations (mock today, PostgreSQL later) implement these
abstract base classes. The service layer and API endpoints depend only on these
abstractions, so replacing the storage backend never requires rewriting the API.
"""

from __future__ import annotations

from app.interfaces.depot_provider import DepotProvider
from app.interfaces.district_provider import DistrictProvider
from app.interfaces.division_provider import DivisionProvider
from app.interfaces.fare_provider import FareProvider
from app.interfaces.operations_provider import OccupancyProvider, TicketProvider, TripProvider
from app.interfaces.route_provider import RouteProvider
from app.interfaces.service_provider import ServiceProvider
from app.interfaces.stop_provider import StopProvider
from app.interfaces.user_provider import UserProvider

__all__ = [
    "DepotProvider",
    "DistrictProvider",
    "DivisionProvider",
    "FareProvider",
    "RouteProvider",
    "ServiceProvider",
    "StopProvider",
    "OccupancyProvider",
    "TicketProvider",
    "TripProvider",
    "UserProvider",
]
