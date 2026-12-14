"""Journey planner endpoints (direct + one-transfer plans).

Plans are route-based suggestions over observed services. No departure
times, walking times or fares are invented: each leg carries only what the
dataset records, with observed-service counts per leg.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import SettingsDep, data_meta, get_search_service
from app.schemas.common import SuccessResponse
from app.schemas.search import JourneyPlanResult, JourneysData
from app.services.search_service import SearchService

router = APIRouter()

_EMPTY_NOTE = (
    "No direct or one-transfer journey was found in the available dataset "
    "for this origin/destination pair. The dataset is incomplete for some "
    "routes; absence of a plan does not prove no bus exists."
)


@router.get(
    "",
    response_model=SuccessResponse[JourneysData],
    summary="Plan journeys (direct and one-transfer)",
    description=(
        "Find journeys from `from` to `to`. Direct routes are returned first; "
        "with `legs=2` (default) one-transfer plans via a shared stop are "
        "included. Stop order is respected on every leg and reverse journeys "
        "are never inferred. Plans carry no invented timings."
    ),
)
def plan_journeys(
    request: Request,
    settings: SettingsDep,
    service: Annotated[SearchService, Depends(get_search_service)],
    from_place: Annotated[str, Query(alias="from", min_length=1, description="Origin place name.")],
    to_place: Annotated[
        str, Query(alias="to", min_length=1, description="Destination place name.")
    ],
    limit: Annotated[int | None, Query(ge=1, description="Maximum plans to return.")] = None,
    legs: Annotated[int, Query(ge=1, le=2, description="Maximum legs to consider (1 or 2).")] = 2,
) -> SuccessResponse[JourneysData]:
    requested = limit if limit is not None else settings.search_max_results
    effective_limit = min(requested, settings.search_max_results)
    plans = service.plan_journeys(
        origin=from_place,
        destination=to_place,
        limit=effective_limit,
        max_legs=legs,
    )
    return SuccessResponse(
        message="Journey planning completed successfully",
        data=JourneysData(
            from_place=from_place,
            to_place=to_place,
            limit=effective_limit,
            max_legs=legs,
            result_count=len(plans),
            results=[JourneyPlanResult.from_domain(plan) for plan in plans],
            note=None if plans else _EMPTY_NOTE,
        ),
        meta=data_meta(request, settings),
    )
