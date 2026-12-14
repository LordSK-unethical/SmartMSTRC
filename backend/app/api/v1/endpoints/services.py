"""Observed service endpoints (Phase 7).

Services in the prototype dataset are **date-specific observations**, not
recurring timetables. Operating days are unknown and reported as null; they are
never assumed to be "daily".
"""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import (
    SettingsDep,
    data_meta,
    get_page_params,
    get_timetable_service,
    paginated_meta,
)
from app.schemas.common import PageParams, SuccessResponse
from app.schemas.service import ServiceDetail, ServiceSummary
from app.services.timetable_service import TimetableService

#: Mounted under ``/services`` — individual service detail.
router = APIRouter()
#: Mounted under ``/routes`` — services observed for a specific route.
route_router = APIRouter()


@route_router.get(
    "/{route_id}/services",
    response_model=SuccessResponse[list[ServiceSummary]],
    summary="List services for a route",
    description=(
        "Return the observed services associated with a route. Each service "
        "carries the single date it was observed for. An unknown route returns "
        "a structured 404; a known route with no observations returns an empty "
        "list rather than a fabricated timetable."
    ),
)
def list_route_services(
    route_id: str,
    request: Request,
    settings: SettingsDep,
    service: Annotated[TimetableService, Depends(get_timetable_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
    observation_date: Annotated[
        date | None, Query(description="Filter by the exact observation date (YYYY-MM-DD).")
    ] = None,
) -> SuccessResponse[list[ServiceSummary]]:
    page = service.list_route_services(
        route_id,
        page=params.page,
        page_size=params.limit,
        observation_date=observation_date,
    )
    return SuccessResponse(
        message="Route services retrieved successfully",
        data=[ServiceSummary.from_domain(item) for item in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )


@router.get(
    "",
    response_model=SuccessResponse[list[ServiceSummary]],
    summary="List observed services",
    description=(
        "Return observed services across routes, optionally filtered by route "
        "and observation date. Services are date-specific observations, not a "
        "recurring timetable."
    ),
)
def list_services(
    request: Request,
    settings: SettingsDep,
    service: Annotated[TimetableService, Depends(get_timetable_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
    route_id: Annotated[str | None, Query(description="Filter by route id.")] = None,
    observation_date: Annotated[
        date | None, Query(description="Filter by the exact observation date (YYYY-MM-DD).")
    ] = None,
) -> SuccessResponse[list[ServiceSummary]]:
    page = service.list_services(
        page=params.page,
        page_size=params.limit,
        route_id=route_id,
        observation_date=observation_date,
    )
    return SuccessResponse(
        message="Services retrieved successfully",
        data=[ServiceSummary.from_domain(item) for item in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )


@router.get(
    "/{service_id}",
    response_model=SuccessResponse[ServiceDetail],
    summary="Get service details",
    description=(
        "Return a single observed service with its provenance. Departure and "
        "arrival information reflect the observation only; operating days are "
        "reported as null when unknown and are never inferred."
    ),
)
def get_service(
    service_id: str,
    request: Request,
    settings: SettingsDep,
    service: Annotated[TimetableService, Depends(get_timetable_service)],
) -> SuccessResponse[ServiceDetail]:
    observed = service.get_service(service_id)
    return SuccessResponse(
        message="Service retrieved successfully",
        data=ServiceDetail.from_domain(observed),
        meta=data_meta(request, settings),
    )
