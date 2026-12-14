"""Version 1 API router.

Business endpoints are grouped into focused modules under ``endpoints`` and
mounted here. The ``/api/v1`` prefix itself is applied in ``app.main``.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    auth,
    depots,
    districts,
    divisions,
    fares,
    headcount,
    health,
    journeys,
    operations,
    routes,
    search,
    services,
    stops,
)

api_v1_router = APIRouter()

api_v1_router.include_router(health.router, prefix="/health", tags=["health"])
api_v1_router.include_router(routes.router, prefix="/routes", tags=["routes"])
api_v1_router.include_router(stops.router, prefix="/stops", tags=["stops"])
api_v1_router.include_router(search.router, prefix="/search", tags=["search"])
api_v1_router.include_router(journeys.router, prefix="/journeys", tags=["journeys"])
api_v1_router.include_router(operations.trips_router, prefix="/trips", tags=["trips"])
api_v1_router.include_router(operations.tickets_router, prefix="/tickets", tags=["tickets"])
api_v1_router.include_router(services.router, prefix="/services", tags=["services"])
api_v1_router.include_router(services.route_router, prefix="/routes", tags=["services"])
api_v1_router.include_router(fares.router, prefix="/fares", tags=["fares"])
api_v1_router.include_router(headcount.router, prefix="/headcount", tags=["headcount"])
api_v1_router.include_router(districts.router, prefix="/districts", tags=["districts"])
api_v1_router.include_router(depots.router, prefix="/depots", tags=["depots"])
api_v1_router.include_router(divisions.router, prefix="/divisions", tags=["divisions"])
api_v1_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_v1_router.include_router(admin.router, prefix="/admin", tags=["admin"])
