"""Depot endpoints (Phase 8).

Depot coordinates are usually absent in the dataset and the few provisional
points are not identity-confirmed. These endpoints therefore always report a
depot's coordinate status and never expose a quarantined or unavailable
coordinate as a location.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import (
    SettingsDep,
    data_meta,
    get_depot_service,
    get_page_params,
    paginated_meta,
)
from app.domain.models import CoordinateStatus
from app.schemas.common import PageParams, SuccessResponse
from app.schemas.depot import DepotDetail, DepotRoutesData, DepotSummary
from app.services.depot_service import DepotService

router = APIRouter()


@router.get(
    "",
    response_model=SuccessResponse[list[DepotSummary]],
    summary="List depots",
    description=(
        "Return a paginated list of depots in a deterministic order. "
        "``district`` and ``division`` filter on the values recorded for a depot; "
        "``coordinate_status`` filters by how the depot's coordinate is classified."
    ),
)
async def list_depots(
    request: Request,
    settings: SettingsDep,
    service: Annotated[DepotService, Depends(get_depot_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
    search: Annotated[str | None, Query(description="Search by depot name or identifier.")] = None,
    district: Annotated[str | None, Query(description="Filter by recorded district.")] = None,
    division: Annotated[str | None, Query(description="Filter by recorded division.")] = None,
    coordinate_status: Annotated[
        CoordinateStatus | None,
        Query(description="Filter by how the depot's coordinate is classified."),
    ] = None,
) -> SuccessResponse[list[DepotSummary]]:
    page = service.list_depots(
        page=params.page,
        page_size=params.limit,
        search=search,
        district=district,
        division=division,
        coordinate_status=coordinate_status,
    )
    return SuccessResponse(
        message="Depots retrieved successfully",
        data=[DepotSummary.from_domain(depot) for depot in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )


@router.get(
    "/{depot_id}",
    response_model=SuccessResponse[DepotDetail],
    summary="Get depot details",
    description=(
        "Return a single depot with its division, district and coordinate "
        "provenance. ``has_coordinates`` is false and ``latitude``/``longitude`` "
        "are null whenever the dataset holds no usable coordinate, and "
        "``coordinate_status`` distinguishes a provisional candidate from a "
        "verified point."
    ),
)
async def get_depot(
    depot_id: str,
    request: Request,
    settings: SettingsDep,
    service: Annotated[DepotService, Depends(get_depot_service)],
) -> SuccessResponse[DepotDetail]:
    depot = service.get_depot(depot_id)
    return SuccessResponse(
        message="Depot retrieved successfully",
        data=DepotDetail.from_domain(depot),
        meta=data_meta(request, settings),
    )


@router.get(
    "/{depot_id}/routes",
    response_model=SuccessResponse[DepotRoutesData],
    summary="List routes for a depot",
    description=(
        "Return routes associated with a depot. The Smart MSRTC dataset does "
        "**not** define a depot-to-route relationship (depots link to stops, not "
        "routes), so a known depot returns ``supported=false`` with an empty "
        "route list and an explanation instead of a manufactured association. An "
        "unknown depot returns a structured 404."
    ),
)
async def list_depot_routes(
    depot_id: str,
    request: Request,
    settings: SettingsDep,
    service: Annotated[DepotService, Depends(get_depot_service)],
) -> SuccessResponse[DepotRoutesData]:
    supported, reason = service.list_depot_routes(depot_id)
    return SuccessResponse(
        message="Depot routes retrieved successfully",
        data=DepotRoutesData(
            depot_id=depot_id,
            supported=supported,
            route_count=0,
            routes=[],
            reason=reason,
        ),
        meta=data_meta(request, settings),
    )
