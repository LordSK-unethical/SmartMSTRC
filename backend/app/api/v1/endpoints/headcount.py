"""Headcount endpoints (demo milestone).

All responses currently come from the dummy provider: fixed, simulated,
clearly-labelled demo records. They estimate passengers aboard a fictional
demo trip — never a real bus — and never claim seat availability. See
``docs/HEADCOUNT_SYSTEM_IMPLEMENTATION.md`` for the contract and the plan to
replace the dummy provider with real PostgreSQL-backed headcounts.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request

from app.api.deps import SettingsDep, data_meta, get_headcount_service
from app.schemas.common import SuccessResponse
from app.schemas.headcount import HeadcountPublic
from app.services.headcount_service import HeadcountService

router = APIRouter()


@router.get(
    "",
    response_model=SuccessResponse[list[HeadcountPublic]],
    summary="List demo headcounts",
    description=(
        "Return every simulated demo headcount snapshot (low, moderate and "
        "high occupancy). All records are marked is_demo with "
        "source=dummy_provider and describe no real bus."
    ),
)
def list_demo_headcounts(
    request: Request,
    settings: SettingsDep,
    service: Annotated[HeadcountService, Depends(get_headcount_service)],
) -> SuccessResponse[list[HeadcountPublic]]:
    return SuccessResponse(
        message="Demo headcounts retrieved successfully",
        data=[HeadcountPublic.from_domain(s) for s in service.list_demo_headcounts()],
        meta=data_meta(request, settings),
    )


@router.get(
    "/demo-preview",
    response_model=SuccessResponse[HeadcountPublic],
    summary="Demo headcount preview for a route",
    description=(
        "Return the deterministic demo preview associated with a real route "
        "id. The route must exist; the same route always previews the same "
        "demo snapshot. The record stays labelled is_demo — it is a "
        "demonstration preview for this route's context, not a real trip on "
        "that route."
    ),
)
def get_demo_preview(
    request: Request,
    settings: SettingsDep,
    service: Annotated[HeadcountService, Depends(get_headcount_service)],
    route_id: Annotated[
        str, Query(min_length=1, description="Real route identifier to preview.")
    ],
) -> SuccessResponse[HeadcountPublic]:
    snapshot = service.get_demo_preview_for_route(route_id)
    return SuccessResponse(
        message="Demo headcount preview retrieved successfully",
        data=HeadcountPublic.from_domain(snapshot),
        meta=data_meta(request, settings),
    )


@router.get(
    "/{trip_id}",
    response_model=SuccessResponse[HeadcountPublic],
    summary="Get a demo headcount",
    description=(
        "Return one simulated demo snapshot by its DEMO_TRIP_* identifier. "
        "Unknown identifiers return a structured 404."
    ),
)
def get_demo_headcount(
    trip_id: Annotated[str, Path(min_length=1, description="Demo trip identifier.")],
    request: Request,
    settings: SettingsDep,
    service: Annotated[HeadcountService, Depends(get_headcount_service)],
) -> SuccessResponse[HeadcountPublic]:
    snapshot = service.get_demo_headcount(trip_id)
    return SuccessResponse(
        message="Demo headcount retrieved successfully",
        data=HeadcountPublic.from_domain(snapshot),
        meta=data_meta(request, settings),
    )
