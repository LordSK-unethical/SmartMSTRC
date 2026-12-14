"""Journey search endpoints (Phase 6).

A journey match requires the boarding stop to occur *before* the destination
stop in a route's ordered sequence. Reverse journeys are never inferred from a
single directional route record.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import SettingsDep, data_meta, get_search_service
from app.schemas.common import SuccessResponse
from app.schemas.search import JourneyResult, SearchData
from app.services.search_service import SearchService

router = APIRouter()


@router.get(
    "",
    response_model=SuccessResponse[SearchData],
    summary="Search journeys",
    description=(
        "Find routes that can carry a passenger from `from` to `to`. A route "
        "matches only when the boarding stop appears **before** the "
        "destination stop in the route's ordered sequence; the reverse is not "
        "assumed. Results are ordered deterministically and capped by `limit`."
    ),
)
def search_journeys(
    request: Request,
    settings: SettingsDep,
    service: Annotated[SearchService, Depends(get_search_service)],
    from_place: Annotated[
        str,
        Query(alias="from", min_length=1, description="Origin place name."),
    ],
    to_place: Annotated[
        str,
        Query(alias="to", min_length=1, description="Destination place name."),
    ],
    limit: Annotated[
        int | None,
        Query(ge=1, description="Maximum number of journeys to return."),
    ] = None,
) -> SuccessResponse[SearchData]:
    requested = limit if limit is not None else settings.search_max_results
    effective_limit = min(requested, settings.search_max_results)
    matches = service.search_journeys(
        origin=from_place,
        destination=to_place,
        limit=effective_limit,
    )
    return SuccessResponse(
        message="Journey search completed successfully",
        data=SearchData(
            from_place=from_place,
            to_place=to_place,
            limit=effective_limit,
            result_count=len(matches),
            results=[JourneyResult.from_domain(match) for match in matches],
        ),
        meta=data_meta(request, settings),
    )
