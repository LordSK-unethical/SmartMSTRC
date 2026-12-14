"""Domain layer.

Provider implementations (mock today, PostgreSQL later) return the immutable
records defined here. Services and API schemas depend on this module, never on
a concrete provider, so the storage backend can be swapped without touching the
business logic.
"""

from __future__ import annotations

from app.domain.models import (
    CompletenessStatus,
    CoordinateStatus,
    Currency,
    Depot,
    District,
    Division,
    Fare,
    GeometryClass,
    GeoPoint,
    JourneyMatch,
    LocationConfidence,
    Page,
    PrototypeGroup,
    PrototypeStatus,
    Route,
    RouteGeometry,
    RouteStop,
    RouteType,
    ScheduleType,
    Service,
    Stop,
    StopType,
    User,
    UserRole,
    UserStatus,
    ValidityPeriod,
    VerificationStatus,
)

__all__ = [
    "CompletenessStatus",
    "CoordinateStatus",
    "Depot",
    "District",
    "Division",
    "Currency",
    "Fare",
    "GeoPoint",
    "GeometryClass",
    "JourneyMatch",
    "LocationConfidence",
    "Page",
    "PrototypeGroup",
    "PrototypeStatus",
    "Route",
    "RouteGeometry",
    "RouteStop",
    "RouteType",
    "ScheduleType",
    "Service",
    "Stop",
    "StopType",
    "User",
    "UserRole",
    "UserStatus",
    "ValidityPeriod",
    "VerificationStatus",
]
