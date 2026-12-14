"""Route endpoints (Phase 4)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import (
    SettingsDep,
    data_meta,
    get_page_params,
    get_route_service,
    paginated_meta,
)
from app.domain.models import (
    CompletenessStatus,
    PrototypeStatus,
    RouteType,
    VerificationStatus,
)
from app.schemas.common import PageParams, SuccessResponse
from app.schemas.route import (
    RouteDetail,
    RouteGeometryData,
    RouteStopItem,
    RouteStopsData,
    RouteSummary,
)
from app.services.route_service import RouteService

router = APIRouter()


@router.get(
    "",
    response_model=SuccessResponse[list[RouteSummary]],
    summary="List routes",
    description=(
        "Return a paginated list of routes with optional search and filters. "
        "Filter values are restricted to the vocabularies present in the dataset."
    ),
)
async def list_routes(
    request: Request,
    settings: SettingsDep,
    service: Annotated[RouteService, Depends(get_route_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
    search: Annotated[
        str | None,
        Query(description="Search by route name, identifier, origin or destination."),
    ] = None,
    district: Annotated[
        str | None, Query(description="Filter by origin, destination or traversed district.")
    ] = None,
    source: Annotated[str | None, Query(description="Filter by origin place name.")] = None,
    destination: Annotated[
        str | None, Query(description="Filter by destination place name.")
    ] = None,
    route_type: Annotated[RouteType | None, Query(description="Filter by route category.")] = None,
    verification_status: Annotated[
        VerificationStatus | None, Query(description="Filter by verification status.")
    ] = None,
    completeness_status: Annotated[
        CompletenessStatus | None, Query(description="Filter by sequence completeness.")
    ] = None,
    prototype_status: Annotated[
        PrototypeStatus | None, Query(description="Filter by prototype readiness status.")
    ] = None,
) -> SuccessResponse[list[RouteSummary]]:
    page = service.list_routes(
        page=params.page,
        page_size=params.limit,
        search=search,
        district=district,
        source=source,
        destination=destination,
        route_type=route_type,
        verification_status=verification_status,
        completeness_status=completeness_status,
        prototype_status=prototype_status,
    )
    return SuccessResponse(
        message="Routes retrieved successfully",
        data=[RouteSummary.from_domain(route) for route in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )


@router.get(
    "/{route_id}",
    response_model=SuccessResponse[RouteDetail],
    summary="Get route details",
    description="Return a single route with its metadata and provenance.",
)
async def get_route(
    route_id: str,
    request: Request,
    settings: SettingsDep,
    service: Annotated[RouteService, Depends(get_route_service)],
) -> SuccessResponse[RouteDetail]:
    route = service.get_route(route_id)
    return SuccessResponse(
        message="Route retrieved successfully",
        data=RouteDetail.from_domain(route),
        meta=data_meta(request, settings),
    )


@router.get(
    "/{route_id}/stops",
    response_model=SuccessResponse[RouteStopsData],
    summary="Get route stop sequence",
    description=(
        "Return the route's ordered stop sequence. The original sequence numbers "
        "are preserved, repeated stops are kept (a stop may legitimately appear "
        "more than once) and the sequence is never re-sorted."
    ),
)
async def get_route_stops(
    route_id: str,
    request: Request,
    settings: SettingsDep,
    service: Annotated[RouteService, Depends(get_route_service)],
) -> SuccessResponse[RouteStopsData]:
    stops = service.get_route_stops(route_id)
    return SuccessResponse(
        message="Route stop sequence retrieved successfully",
        data=RouteStopsData(
            route_id=route_id,
            stop_count=len(stops),
            stops=[RouteStopItem.from_domain(stop) for stop in stops],
        ),
        meta=data_meta(request, settings),
    )


@router.get(
    "/{route_id}/geometry",
    response_model=SuccessResponse[RouteGeometryData],
    summary="Get route geometry",
    description=(
        "Return available route geometry. The dataset contains **derived** "
        "geometry only (OSRM road network or straight-line approximation); no "
        "official MSRTC geometry exists, so `official_geometry` is always false. "
        "When no geometry is available an empty result with `available=false` is "
        "returned; geometry is never fabricated."
    ),
)
async def get_route_geometry(
    route_id: str,
    request: Request,
    settings: SettingsDep,
    service: Annotated[RouteService, Depends(get_route_service)],
) -> SuccessResponse[RouteGeometryData]:
    geometry = service.get_route_geometry(route_id)
    return SuccessResponse(
        message="Route geometry retrieved successfully",
        data=RouteGeometryData.from_domain(geometry),
        meta=data_meta(request, settings),
    )
