"""Trip, ticket and occupancy endpoints (PostgreSQL-backed).

Honesty contract: ticket issuance claims no payment
(``payment_status="not_integrated"``) and occupancy is labelled
observed/estimated — never confirmed seat availability. In mock mode these
endpoints return 503 (see OperationsService).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import (
    CurrentUser,
    SettingsDep,
    data_meta,
    get_operations_service,
    get_page_params,
    paginated_meta,
)
from app.domain.models import TripStatus, UserRole
from app.schemas.common import PageParams, SuccessResponse
from app.schemas.operations import (
    CreateTicketRequest,
    CreateTripRequest,
    OccupancyPublic,
    RecordOccupancyRequest,
    TicketPublic,
    TripPublic,
    UpdateTripStatusRequest,
)
from app.services.operations_service import OperationsService

trips_router = APIRouter()
tickets_router = APIRouter()

# --- trips ------------------------------------------------------------------ #


@trips_router.post(
    "",
    response_model=SuccessResponse[TripPublic],
    status_code=201,
    summary="Create a trip",
    description="Create a trip in the 'scheduled' state. Conductor or administrator only.",
)
def create_trip(
    payload: CreateTripRequest,
    actor: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[OperationsService, Depends(get_operations_service)],
) -> SuccessResponse[TripPublic]:
    if actor.role not in (UserRole.CONDUCTOR, UserRole.ADMINISTRATOR):
        from app.core.exceptions import ForbiddenError

        raise ForbiddenError("Only conductors or administrators can create trips.")
    trip = service.create_trip(
        actor=actor,
        route_id=payload.route_id,
        service_id=payload.service_id,
        vehicle_registration=payload.vehicle_registration,
        conductor_user_id=payload.conductor_user_id,
        planned_departure_at=payload.planned_departure_at,
    )
    return SuccessResponse(
        message="Trip created successfully",
        data=TripPublic.from_domain(trip),
        meta=data_meta(request, settings),
    )


@trips_router.get(
    "",
    response_model=SuccessResponse[list[TripPublic]],
    summary="List trips",
    description="List trips, optionally filtered by route or status. Authentication required.",
)
def list_trips(
    actor: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[OperationsService, Depends(get_operations_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
    route_id: Annotated[str | None, Query(description="Filter by route id.")] = None,
    status: Annotated[TripStatus | None, Query(description="Filter by trip status.")] = None,
) -> SuccessResponse[list[TripPublic]]:
    page = service.list_trips(
        page=params.page, page_size=params.limit, route_id=route_id, status=status
    )
    return SuccessResponse(
        message="Trips retrieved successfully",
        data=[TripPublic.from_domain(trip) for trip in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )


@trips_router.get(
    "/{trip_id}",
    response_model=SuccessResponse[TripPublic],
    summary="Get trip details",
    description="Return a single trip. Authentication required.",
)
def get_trip(
    trip_id: str,
    actor: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[OperationsService, Depends(get_operations_service)],
) -> SuccessResponse[TripPublic]:
    return SuccessResponse(
        message="Trip retrieved successfully",
        data=TripPublic.from_domain(service.get_trip(trip_id)),
        meta=data_meta(request, settings),
    )


@trips_router.patch(
    "/{trip_id}/status",
    response_model=SuccessResponse[TripPublic],
    summary="Transition trip status",
    description=(
        "Move a trip along its lifecycle (scheduled → boarding → departed → "
        "completed; breakdown/cancelled per the state machine). Invalid "
        "transitions are rejected with 400. Conductor or administrator only."
    ),
)
def update_trip_status(
    trip_id: str,
    payload: UpdateTripStatusRequest,
    actor: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[OperationsService, Depends(get_operations_service)],
) -> SuccessResponse[TripPublic]:
    if actor.role not in (UserRole.CONDUCTOR, UserRole.ADMINISTRATOR):
        from app.core.exceptions import ForbiddenError

        raise ForbiddenError("Only conductors or administrators can change trip status.")
    trip = service.transition_trip(trip_id, payload.status)
    return SuccessResponse(
        message="Trip status updated successfully",
        data=TripPublic.from_domain(trip),
        meta=data_meta(request, settings),
    )


# --- occupancy (nested under trips) ------------------------------------------ #


@trips_router.post(
    "/{trip_id}/occupancy",
    response_model=SuccessResponse[OccupancyPublic],
    status_code=201,
    summary="Record an occupancy observation",
    description=(
        "Record a passenger headcount for a trip, labelled observed or "
        "estimated. This is not confirmed seat availability. "
        "Conductor or administrator only."
    ),
)
def record_occupancy(
    trip_id: str,
    payload: RecordOccupancyRequest,
    actor: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[OperationsService, Depends(get_operations_service)],
) -> SuccessResponse[OccupancyPublic]:
    if actor.role not in (UserRole.CONDUCTOR, UserRole.ADMINISTRATOR):
        from app.core.exceptions import ForbiddenError

        raise ForbiddenError("Only conductors or administrators can record occupancy.")
    observation = service.record_occupancy(
        actor=actor,
        trip_id=trip_id,
        occupancy_count=payload.occupancy_count,
        kind=payload.kind,
        boarded_count=payload.boarded_count,
        alighted_count=payload.alighted_count,
        source=payload.source or "conductor_manual",
    )
    return SuccessResponse(
        message="Occupancy observation recorded successfully",
        data=OccupancyPublic.from_domain(observation),
        meta=data_meta(request, settings),
    )


@trips_router.get(
    "/{trip_id}/occupancy",
    response_model=SuccessResponse[list[OccupancyPublic]],
    summary="List occupancy observations",
    description="List headcount observations for a trip, oldest first. Authentication required.",
)
def list_occupancy(
    trip_id: str,
    actor: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[OperationsService, Depends(get_operations_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
) -> SuccessResponse[list[OccupancyPublic]]:
    page = service.list_occupancy(trip_id, page=params.page, page_size=params.limit)
    return SuccessResponse(
        message="Occupancy observations retrieved successfully",
        data=[OccupancyPublic.from_domain(obs) for obs in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )


@trips_router.get(
    "/{trip_id}/occupancy/latest",
    response_model=SuccessResponse[OccupancyPublic],
    summary="Latest occupancy observation",
    description="Return the most recent headcount observation for a trip, if any.",
)
def latest_occupancy(
    trip_id: str,
    actor: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[OperationsService, Depends(get_operations_service)],
) -> SuccessResponse[OccupancyPublic | None]:
    observation = service.latest_occupancy(trip_id)
    return SuccessResponse(
        message="Latest occupancy retrieved successfully",
        data=OccupancyPublic.from_domain(observation) if observation else None,
        meta=data_meta(request, settings),
    )


# --- tickets ------------------------------------------------------------------- #


@tickets_router.post(
    "",
    response_model=SuccessResponse[TicketPublic],
    status_code=201,
    summary="Issue a ticket record",
    description=(
        "Issue a ticket priced from an observed fare (by fare_id, or by "
        "route+origin+destination). Payment is NOT taken: payment_status is "
        "'not_integrated'. Authentication required."
    ),
)
def create_ticket(
    payload: CreateTicketRequest,
    actor: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[OperationsService, Depends(get_operations_service)],
) -> SuccessResponse[TicketPublic]:
    ticket = service.issue_ticket(
        passenger=actor,
        fare_id=payload.fare_id,
        route_id=payload.route_id,
        origin_stop_id=payload.origin_stop_id,
        destination_stop_id=payload.destination_stop_id,
        trip_id=payload.trip_id,
        adult_count=payload.adult_count,
    )
    return SuccessResponse(
        message="Ticket issued successfully",
        data=TicketPublic.from_domain(ticket),
        meta=data_meta(request, settings),
    )


@tickets_router.get(
    "/mine",
    response_model=SuccessResponse[list[TicketPublic]],
    summary="List my tickets",
    description="Return the authenticated passenger's tickets, newest first.",
)
def list_my_tickets(
    actor: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[OperationsService, Depends(get_operations_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
) -> SuccessResponse[list[TicketPublic]]:
    page = service.list_my_tickets(passenger=actor, page=params.page, page_size=params.limit)
    return SuccessResponse(
        message="Tickets retrieved successfully",
        data=[TicketPublic.from_domain(ticket) for ticket in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )


@tickets_router.get(
    "/{ticket_id}",
    response_model=SuccessResponse[TicketPublic],
    summary="Get ticket details",
    description="Return a ticket. Passengers may only read their own tickets.",
)
def get_ticket(
    ticket_id: str,
    actor: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[OperationsService, Depends(get_operations_service)],
) -> SuccessResponse[TicketPublic]:
    return SuccessResponse(
        message="Ticket retrieved successfully",
        data=TicketPublic.from_domain(service.get_ticket(actor=actor, ticket_id=ticket_id)),
        meta=data_meta(request, settings),
    )


@tickets_router.patch(
    "/{ticket_id}/cancel",
    response_model=SuccessResponse[TicketPublic],
    summary="Cancel a ticket",
    description=(
        "Cancel an issued ticket owned by the caller. "
        "No refund is implied (no payment integration)."
    ),
)
def cancel_ticket(
    ticket_id: str,
    actor: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[OperationsService, Depends(get_operations_service)],
) -> SuccessResponse[TicketPublic]:
    ticket = service.cancel_ticket(actor=actor, ticket_id=ticket_id)
    return SuccessResponse(
        message="Ticket cancelled successfully",
        data=TicketPublic.from_domain(ticket),
        meta=data_meta(request, settings),
    )
