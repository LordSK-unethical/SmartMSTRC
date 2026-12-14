"""Stop and location endpoints (Phase 5).

Coordinates in the dataset are incomplete and unevenly reliable. These
endpoints therefore always report a stop's coordinate *status* alongside any
coordinate value, never invent a missing coordinate and never return a
quarantined coordinate as a usable location.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import (
    SettingsDep,
    data_meta,
    get_page_params,
    get_stop_service,
    paginated_meta,
)
from app.domain.models import CoordinateStatus, StopType
from app.schemas.common import PageParams, SuccessResponse
from app.schemas.stop import StopDetail, StopSummary
from app.services.stop_service import StopService

router = APIRouter()


@router.get(
    "",
    response_model=SuccessResponse[list[StopSummary]],
    summary="List stops",
    description=(
        "Return a paginated list of stops. Filters are restricted to the "
        "vocabularies present in the dataset. Coordinates are only included "
        "when usable; the ``coordinate_status`` field tells reliable points "
        "apart from provisional or unavailable ones."
    ),
)
async def list_stops(
    request: Request,
    settings: SettingsDep,
    service: Annotated[StopService, Depends(get_stop_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
    search: Annotated[
        str | None, Query(description="Search by stop name, code or identifier.")
    ] = None,
    district: Annotated[str | None, Query(description="Filter by district.")] = None,
    stop_type: Annotated[
        StopType | None, Query(description="Filter by stop classification.")
    ] = None,
    coordinate_status: Annotated[
        CoordinateStatus | None,
        Query(description="Filter by how the coordinate is classified."),
    ] = None,
) -> SuccessResponse[list[StopSummary]]:
    page = service.list_stops(
        page=params.page,
        page_size=params.limit,
        search=search,
        district=district,
        stop_type=stop_type,
        coordinate_status=coordinate_status,
    )
    return SuccessResponse(
        message="Stops retrieved successfully",
        data=[StopSummary.from_domain(stop) for stop in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )


@router.get(
    "/search",
    response_model=SuccessResponse[list[StopSummary]],
    summary="Search stops",
    description=(
        "Case-insensitive, partial-name stop search. The result order is "
        "deterministic. Stops without coordinates still appear: a missing "
        "coordinate never removes a stop from the results."
    ),
)
async def search_stops(
    request: Request,
    settings: SettingsDep,
    service: Annotated[StopService, Depends(get_stop_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
    q: Annotated[str, Query(min_length=1, description="Free-text stop name to search for.")],
    district: Annotated[str | None, Query(description="Filter by district.")] = None,
    stop_type: Annotated[
        StopType | None, Query(description="Filter by stop classification.")
    ] = None,
) -> SuccessResponse[list[StopSummary]]:
    page = service.search_stops(
        q,
        page=params.page,
        page_size=params.limit,
        district=district,
        stop_type=stop_type,
    )
    return SuccessResponse(
        message="Stop search completed successfully",
        data=[StopSummary.from_domain(stop) for stop in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )


@router.get(
    "/{stop_id}",
    response_model=SuccessResponse[StopDetail],
    summary="Get stop details",
    description=(
        "Return a single stop with its location and coordinate provenance. "
        "``has_coordinates`` is false and ``latitude``/``longitude`` are null "
        "whenever the dataset holds no usable coordinate."
    ),
)
async def get_stop(
    stop_id: str,
    request: Request,
    settings: SettingsDep,
    service: Annotated[StopService, Depends(get_stop_service)],
) -> SuccessResponse[StopDetail]:
    stop = service.get_stop(stop_id)
    return SuccessResponse(
        message="Stop retrieved successfully",
        data=StopDetail.from_domain(stop),
        meta=data_meta(request, settings),
    )
