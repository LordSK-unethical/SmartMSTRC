"""Business services.

Services hold the business logic and depend only on provider *interfaces*.
They never construct a provider themselves (dependency injection supplies it)
and they raise the shared :class:`~app.core.exceptions.AppException` types so
endpoints can stay thin.
"""

from __future__ import annotations

from app.services.admin_service import AdminService
from app.services.auth_service import AuthService
from app.services.depot_service import DepotService
from app.services.district_service import DistrictService
from app.services.division_service import DivisionService
from app.services.fare_service import FareService
from app.services.route_service import RouteService
from app.services.search_service import SearchService
from app.services.stop_service import StopService
from app.services.timetable_service import TimetableService
from app.services.user_service import UserService

__all__ = [
    "AdminService",
    "AuthService",
    "DepotService",
    "DistrictService",
    "DivisionService",
    "FareService",
    "RouteService",
    "SearchService",
    "StopService",
    "TimetableService",
    "UserService",
]
