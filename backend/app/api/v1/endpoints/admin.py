"""Administration endpoints (Phase 9).

Every endpoint here requires an administrator. They manage the mock user
provider only; the data is in-process and non-durable, which is stated plainly
in the dashboard response.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import (
    AdminUser,
    SettingsDep,
    data_meta,
    get_admin_service,
    get_page_params,
    paginated_meta,
)
from app.domain.models import UserRole, UserStatus
from app.interfaces.user_provider import UNSET
from app.schemas.auth import (
    AdminDashboardData,
    AdminUpdateUserRequest,
    RoleCounts,
    StatusCounts,
    UpdateUserRoleRequest,
    UpdateUserStatusRequest,
)
from app.schemas.common import PageParams, SuccessResponse
from app.schemas.user import UserPublic
from app.services.admin_service import AdminService

router = APIRouter()


@router.get(
    "/users",
    response_model=SuccessResponse[list[UserPublic]],
    summary="List users",
    description=(
        "Return a paginated list of user accounts in a deterministic order. "
        "Requires administrator authorization. Password hashes are never included."
    ),
)
def list_users(
    admin: AdminUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[AdminService, Depends(get_admin_service)],
    params: Annotated[PageParams, Depends(get_page_params)],
    search: Annotated[str | None, Query(description="Search by user id, email or name.")] = None,
    role: Annotated[UserRole | None, Query(description="Filter by role.")] = None,
    status: Annotated[UserStatus | None, Query(description="Filter by account status.")] = None,
) -> SuccessResponse[list[UserPublic]]:
    page = service.list_users(
        page=params.page,
        page_size=params.limit,
        search=search,
        role=role,
        status=status,
    )
    return SuccessResponse(
        message="Users retrieved successfully",
        data=[UserPublic.from_domain(user) for user in page.items],
        meta=paginated_meta(request, settings, params, page.total),
    )


@router.get(
    "/users/{user_id}",
    response_model=SuccessResponse[UserPublic],
    summary="Get user details",
    description="Return a single user account. Requires administrator authorization.",
)
def get_user(
    user_id: str,
    admin: AdminUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> SuccessResponse[UserPublic]:
    user = service.get_user(user_id)
    return SuccessResponse(
        message="User retrieved successfully",
        data=UserPublic.from_domain(user),
        meta=data_meta(request, settings),
    )


@router.patch(
    "/users/{user_id}",
    response_model=SuccessResponse[UserPublic],
    summary="Update a user",
    description=(
        "Update permitted profile fields (full name, phone) of a user. Role and "
        "status are changed through their dedicated endpoints. Requires "
        "administrator authorization."
    ),
)
def update_user(
    user_id: str,
    payload: AdminUpdateUserRequest,
    admin: AdminUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> SuccessResponse[UserPublic]:
    supplied = payload.model_fields_set
    user = service.update_user(
        actor_id=admin.user_id,
        user_id=user_id,
        full_name=payload.full_name if "full_name" in supplied else UNSET,
        phone=payload.phone if "phone" in supplied else UNSET,
    )
    return SuccessResponse(
        message="User updated successfully",
        data=UserPublic.from_domain(user),
        meta=data_meta(request, settings),
    )


@router.patch(
    "/users/{user_id}/status",
    response_model=SuccessResponse[UserPublic],
    summary="Change a user's account status",
    description=(
        "Set a user's account status to active, suspended or disabled. Suspended "
        "and disabled users cannot authenticate. The last active administrator "
        "cannot be deactivated. Requires administrator authorization."
    ),
)
def change_user_status(
    user_id: str,
    payload: UpdateUserStatusRequest,
    admin: AdminUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> SuccessResponse[UserPublic]:
    user = service.change_status(actor_id=admin.user_id, user_id=user_id, status=payload.status)
    return SuccessResponse(
        message="User status updated successfully",
        data=UserPublic.from_domain(user),
        meta=data_meta(request, settings),
    )


@router.patch(
    "/users/{user_id}/role",
    response_model=SuccessResponse[UserPublic],
    summary="Change a user's role",
    description=(
        "Assign a role (passenger, conductor, administrator) to a user. Only an "
        "administrator can do this, so there is no public path to privilege "
        "escalation. The last active administrator cannot be demoted."
    ),
)
def change_user_role(
    user_id: str,
    payload: UpdateUserRoleRequest,
    admin: AdminUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> SuccessResponse[UserPublic]:
    user = service.change_role(actor_id=admin.user_id, user_id=user_id, role=payload.role)
    return SuccessResponse(
        message="User role updated successfully",
        data=UserPublic.from_domain(user),
        meta=data_meta(request, settings),
    )


@router.get(
    "/dashboard",
    response_model=SuccessResponse[AdminDashboardData],
    summary="Administrative overview",
    description=(
        "Return aggregate counts drawn from the mock user provider. These figures "
        "describe the in-process mock provider only and are not real MSRTC "
        "operational statistics."
    ),
)
def dashboard(
    admin: AdminUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> SuccessResponse[AdminDashboardData]:
    summary = service.dashboard()
    is_postgres = settings.data_provider == "postgres"
    data = AdminDashboardData(
        total_users=summary.total,
        by_role=RoleCounts(
            passenger=summary.by_role.get(UserRole.PASSENGER, 0),
            conductor=summary.by_role.get(UserRole.CONDUCTOR, 0),
            administrator=summary.by_role.get(UserRole.ADMINISTRATOR, 0),
        ),
        by_status=StatusCounts(
            active=summary.by_status.get(UserStatus.ACTIVE, 0),
            suspended=summary.by_status.get(UserStatus.SUSPENDED, 0),
            disabled=summary.by_status.get(UserStatus.DISABLED, 0),
        ),
        data_source="postgres" if is_postgres else "mock_provider",
        note=(
            "Counts are from the persistent PostgreSQL user provider."
            if is_postgres
            else (
                "Counts are from the in-process mock user provider and are not "
                "persistent or representative of real MSRTC operations."
            )
        ),
    )
    return SuccessResponse(
        message="Dashboard retrieved successfully",
        data=data,
        meta=data_meta(request, settings),
    )
