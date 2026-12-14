"""PostgreSQL provider implementations behind the app.interfaces contracts."""

from app.providers.postgres.depot_provider import PostgresDepotProvider
from app.providers.postgres.district_provider import PostgresDistrictProvider
from app.providers.postgres.division_provider import PostgresDivisionProvider
from app.providers.postgres.fare_provider import PostgresFareProvider
from app.providers.postgres.operations_provider import (
    PostgresOccupancyProvider,
    PostgresTicketProvider,
    PostgresTripProvider,
)
from app.providers.postgres.route_provider import PostgresRouteProvider
from app.providers.postgres.service_provider import PostgresServiceProvider
from app.providers.postgres.stop_provider import PostgresStopProvider
from app.providers.postgres.user_provider import PostgresUserProvider

__all__ = [
    "PostgresDepotProvider",
    "PostgresDistrictProvider",
    "PostgresDivisionProvider",
    "PostgresFareProvider",
    "PostgresOccupancyProvider",
    "PostgresTicketProvider",
    "PostgresTripProvider",
    "PostgresRouteProvider",
    "PostgresServiceProvider",
    "PostgresStopProvider",
    "PostgresUserProvider",
]
