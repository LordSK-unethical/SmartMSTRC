"""Division endpoints (Phase 8).

A division is a distinct administrative entity from a district. These endpoints
expose divisions on their own terms and are built only from the division values
the dataset records; no division assignment is invented, and division is never
treated as interchangeable with district.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import (
    SettingsDep,
    data_meta,
    get_division_service,
    get_page_params,
    paginated_meta,
)
from app.schemas.common import PageParams, SuccessResponse
from app.schemas.depot import DepotSummary
from app.schemas.division import DivisionDetail, DivisionSummary
from app.services.division_service import DivisionService

router = APIRouter()


@router.get(
    "",
    response_model=SuccessResponse[list[DivisionSummary]],
    summary="List divisions",
    description=(
        "Return a paginated list of MSRTC divisions in a deterministic order. "
        "Divisions are derived from the division values recorded on depots and "
        "districts."
    ),
)
async def list_divisions(
    request: Request,
    settings: SettingsDep,
    service: Annotated[DivisionService, Depends(get_division_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
    search: Annotated[
        str | None, Query(description="Search by division name or identifier.")
    ] = None,
) -> SuccessResponse[list[DivisionSummary]]:
    page = service.list_divisions(page=params.page, page_size=params.limit, search=search)
    return SuccessResponse(
        message="Divisions retrieved successfully",
        data=[DivisionSummary.from_domain(division) for division in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )


@router.get(
    "/{division_id}",
    response_model=SuccessResponse[DivisionDetail],
    summary="Get division details",
    description="Return a single division with its region, state and provenance.",
)
async def get_division(
    division_id: str,
    request: Request,
    settings: SettingsDep,
    service: Annotated[DivisionService, Depends(get_division_service)],
) -> SuccessResponse[DivisionDetail]:
    division = service.get_division(division_id)
    return SuccessResponse(
        message="Division retrieved successfully",
        data=DivisionDetail.from_domain(division),
        meta=data_meta(request, settings),
    )


@router.get(
    "/{division_id}/depots",
    response_model=SuccessResponse[list[DepotSummary]],
    summary="List depots for a division",
    description=(
        "Return depots whose recorded division matches the given division. The "
        "association comes only from a depot's recorded ``division`` field."
    ),
)
async def list_division_depots(
    division_id: str,
    request: Request,
    settings: SettingsDep,
    service: Annotated[DivisionService, Depends(get_division_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
) -> SuccessResponse[list[DepotSummary]]:
    page = service.list_division_depots(
        division_id,
        page=params.page,
        page_size=params.limit,
    )
    return SuccessResponse(
        message="Division depots retrieved successfully",
        data=[DepotSummary.from_domain(depot) for depot in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )
