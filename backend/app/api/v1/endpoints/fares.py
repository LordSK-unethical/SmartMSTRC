"""Observed fare endpoints (Phase 7).

Fares are reported exactly as observed, for the single date they were
observed. They are never estimated, extrapolated, converted or presented as a
permanent guarantee.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import (
    SettingsDep,
    data_meta,
    get_fare_service,
    get_page_params,
    paginated_meta,
)
from app.schemas.common import PageParams, SuccessResponse
from app.schemas.fare import FareDetail, FareSummary
from app.services.fare_service import FareService

router = APIRouter()


@router.get(
    "",
    response_model=SuccessResponse[list[FareSummary]],
    summary="List fares",
    description=(
        "Return a paginated list of observed fares. Every fare carries the "
        "single date it was observed for; amounts are reported as recorded and "
        "never extrapolated."
    ),
)
async def list_fares(
    request: Request,
    settings: SettingsDep,
    service: Annotated[FareService, Depends(get_fare_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
    route_id: Annotated[str | None, Query(description="Filter by route identifier.")] = None,
    origin: Annotated[str | None, Query(description="Filter by origin place name.")] = None,
    destination: Annotated[
        str | None, Query(description="Filter by destination place name.")
    ] = None,
    observation_date: Annotated[
        date | None, Query(description="Filter by the exact observation date (YYYY-MM-DD).")
    ] = None,
) -> SuccessResponse[list[FareSummary]]:
    page = service.list_fares(
        page=params.page,
        page_size=params.limit,
        route_id=route_id,
        origin=origin,
        destination=destination,
        observation_date=observation_date,
    )
    return SuccessResponse(
        message="Fares retrieved successfully",
        data=[FareSummary.from_domain(fare) for fare in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )


@router.get(
    "/{fare_id}",
    response_model=SuccessResponse[FareDetail],
    summary="Get fare details",
    description=(
        "Return a single observed fare with its provenance, currency and "
        "observation date. A missing fare returns a structured 404; fares are "
        "never invented."
    ),
)
async def get_fare(
    fare_id: str,
    request: Request,
    settings: SettingsDep,
    service: Annotated[FareService, Depends(get_fare_service)],
) -> SuccessResponse[FareDetail]:
    fare = service.get_fare(fare_id)
    return SuccessResponse(
        message="Fare retrieved successfully",
        data=FareDetail.from_domain(fare),
        meta=data_meta(request, settings),
    )
