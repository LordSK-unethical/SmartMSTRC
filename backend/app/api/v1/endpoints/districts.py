"""District endpoints (Phase 8).

A route may pass through several districts and a depot is associated with a
district only through its recorded ``district`` field. These endpoints therefore
never assume a route belongs to a single district and never guess a depot's
district from its name.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import (
    SettingsDep,
    data_meta,
    get_district_service,
    get_page_params,
    paginated_meta,
)
from app.schemas.common import PageParams, SuccessResponse
from app.schemas.depot import DepotSummary
from app.schemas.district import DistrictDetail, DistrictSummary
from app.schemas.route import RouteSummary
from app.services.district_service import DistrictService

router = APIRouter()


@router.get(
    "",
    response_model=SuccessResponse[list[DistrictSummary]],
    summary="List districts",
    description=(
        "Return a paginated list of districts in a deterministic order. "
        "``search`` matches the district name, identifier, division and "
        "historical names."
    ),
)
async def list_districts(
    request: Request,
    settings: SettingsDep,
    service: Annotated[DistrictService, Depends(get_district_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
    search: Annotated[
        str | None, Query(description="Search by district name, identifier or division.")
    ] = None,
) -> SuccessResponse[list[DistrictSummary]]:
    page = service.list_districts(page=params.page, page_size=params.limit, search=search)
    return SuccessResponse(
        message="Districts retrieved successfully",
        data=[DistrictSummary.from_domain(district) for district in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )


@router.get(
    "/{district_id}",
    response_model=SuccessResponse[DistrictDetail],
    summary="Get district details",
    description=(
        "Return a single district with the dataset's rollups and provenance. "
        "Counts that the dataset does not record are returned as null rather "
        "than estimated."
    ),
)
async def get_district(
    district_id: str,
    request: Request,
    settings: SettingsDep,
    service: Annotated[DistrictService, Depends(get_district_service)],
) -> SuccessResponse[DistrictDetail]:
    district = service.get_district(district_id)
    return SuccessResponse(
        message="District retrieved successfully",
        data=DistrictDetail.from_domain(district),
        meta=data_meta(request, settings),
    )


@router.get(
    "/{district_id}/routes",
    response_model=SuccessResponse[list[RouteSummary]],
    summary="List routes for a district",
    description=(
        "Return routes that touch the district (originating in, terminating in "
        "or passing through it). A route can belong to more than one district; "
        "cross-district relationships are preserved."
    ),
)
async def list_district_routes(
    district_id: str,
    request: Request,
    settings: SettingsDep,
    service: Annotated[DistrictService, Depends(get_district_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
) -> SuccessResponse[list[RouteSummary]]:
    page = service.list_district_routes(
        district_id,
        page=params.page,
        page_size=params.limit,
    )
    return SuccessResponse(
        message="District routes retrieved successfully",
        data=[RouteSummary.from_domain(route) for route in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )


@router.get(
    "/{district_id}/depots",
    response_model=SuccessResponse[list[DepotSummary]],
    summary="List depots for a district",
    description=(
        "Return depots whose recorded district matches the given district. A "
        "depot is associated with a district only through its recorded "
        "``district`` field; the association is never guessed from a name."
    ),
)
async def list_district_depots(
    district_id: str,
    request: Request,
    settings: SettingsDep,
    service: Annotated[DistrictService, Depends(get_district_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
) -> SuccessResponse[list[DepotSummary]]:
    page = service.list_district_depots(
        district_id,
        page=params.page,
        page_size=params.limit,
    )
    return SuccessResponse(
        message="District depots retrieved successfully",
        data=[DepotSummary.from_domain(depot) for depot in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )
