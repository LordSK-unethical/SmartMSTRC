"""Health, liveness and readiness endpoints.

These endpoints are intentionally free of business logic and must stay fast.
None of them touch a database: the PostgreSQL integration does not exist yet in
Stage 1, and the readiness endpoint reports that honestly instead of pretending
the database is connected.
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.api.deps import get_request_settings
from app.schemas.common import (
    HealthData,
    LivenessData,
    ReadinessCheck,
    ReadinessData,
    SuccessResponse,
)

router = APIRouter()

#: Status reported for the PostgreSQL integration until a later stage wires it.
DATABASE_NOT_CONFIGURED = "not_configured"


@router.get(
    "",
    response_model=SuccessResponse[HealthData],
    summary="General health",
    description="Return basic application health information.",
)
def health(request: Request) -> SuccessResponse[HealthData]:
    """Report basic, non-dependency application health."""
    settings = get_request_settings(request)
    return SuccessResponse(
        message=f"{settings.app_name} API is running",
        data=HealthData(
            status="healthy",
            application=settings.app_name,
            version=settings.app_version,
            environment=settings.environment.value,
        ),
    )


@router.get(
    "/live",
    response_model=SuccessResponse[LivenessData],
    summary="Liveness probe",
    description=(
        "Return success while the application process is running and able to "
        "respond. Does not depend on the database."
    ),
)
def liveness() -> SuccessResponse[LivenessData]:
    """Report that the application process is alive."""
    return SuccessResponse(
        message="Application process is alive",
        data=LivenessData(status="alive"),
    )


@router.get(
    "/ready",
    response_model=SuccessResponse[ReadinessData],
    summary="Readiness probe",
    description=(
        "Report whether the application is ready to serve the operations it "
        "currently supports, and the state of components that are not part of "
        "this stage (for example the database)."
    ),
)
def readiness(request: Request) -> SuccessResponse[ReadinessData]:
    """Report readiness, including a live PostgreSQL ping when selected."""
    settings = get_request_settings(request)
    checks = [
        ReadinessCheck(
            name="application",
            status="ready",
            detail="Application process is running and serving requests.",
        )
    ]
    overall = "ready"
    if settings.data_provider == "postgres" and settings.database_url:
        from app.database.session import ping_database

        if ping_database(settings.database_url):
            checks.append(
                ReadinessCheck(
                    name="database",
                    status="ready",
                    detail="PostgreSQL connection succeeded (SELECT 1).",
                )
            )
        else:
            overall = "not_ready"
            checks.append(
                ReadinessCheck(
                    name="database",
                    status="failed",
                    detail="PostgreSQL connection failed; see server logs.",
                )
            )
    else:
        checks.append(
            ReadinessCheck(
                name="database",
                status=DATABASE_NOT_CONFIGURED,
                detail=(
                    "Running on the in-process mock provider; PostgreSQL is "
                    "only contacted when DATA_PROVIDER=postgres."
                ),
            )
        )
    return SuccessResponse(
        message="Application is ready for the operations supported in this stage",
        data=ReadinessData(status=overall, checks=checks),
    )
