"""Authentication endpoints (Phase 9).

Registration is passenger-only, login returns a short-lived JWT access token,
and the remaining endpoints operate on the authenticated caller's own account.
Logout is honest about the limits of stateless tokens.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.api.deps import (
    CurrentUser,
    SettingsDep,
    data_meta,
    get_auth_service,
    get_user_service,
)
from app.schemas.auth import (
    AuthTokenData,
    ChangePasswordRequest,
    LoginRequest,
    LogoutData,
    RegisterRequest,
    UpdateProfileRequest,
)
from app.schemas.common import SuccessResponse
from app.schemas.user import UserPublic
from app.services.auth_service import AuthService
from app.services.user_service import UserService

router = APIRouter()


@router.post(
    "/register",
    response_model=SuccessResponse[UserPublic],
    status_code=status.HTTP_201_CREATED,
    summary="Register a passenger account",
    description=(
        "Create a passenger account. The role is always 'passenger': no role can "
        "be supplied and any unexpected field (including 'role') is rejected, so "
        "public registration can never create a conductor or administrator. The "
        "password is validated against the password policy and stored only as an "
        "Argon2id hash."
    ),
)
async def register(
    payload: RegisterRequest,
    request: Request,
    settings: SettingsDep,
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> SuccessResponse[UserPublic]:
    user = service.register(
        email=str(payload.email),
        password=payload.password,
        full_name=payload.full_name,
        phone=payload.phone,
    )
    return SuccessResponse(
        message="Registration successful",
        data=UserPublic.from_domain(user),
        meta=data_meta(request, settings),
    )


@router.post(
    "/login",
    response_model=SuccessResponse[AuthTokenData],
    summary="Log in",
    description=(
        "Exchange credentials for a JWT access token. An unknown email and an "
        "incorrect password both return the same generic 401 so accounts cannot "
        "be enumerated. A correct password on a non-active account returns 403."
    ),
)
async def login(
    payload: LoginRequest,
    request: Request,
    settings: SettingsDep,
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> SuccessResponse[AuthTokenData]:
    user, token = service.login(email=str(payload.email), password=payload.password)
    return SuccessResponse(
        message="Login successful",
        data=AuthTokenData(
            access_token=token.access_token,
            token_type="bearer",
            expires_in=token.expires_in,
            expires_at=token.expires_at,
            user=UserPublic.from_domain(user),
        ),
        meta=data_meta(request, settings),
    )


@router.get(
    "/me",
    response_model=SuccessResponse[UserPublic],
    summary="Get the current user",
    description="Return the authenticated caller's safe profile. Requires a valid access token.",
)
async def read_current_user(
    current: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[UserService, Depends(get_user_service)],
) -> SuccessResponse[UserPublic]:
    user = service.get_profile(current.user_id)
    return SuccessResponse(
        message="Profile retrieved successfully",
        data=UserPublic.from_domain(user),
        meta=data_meta(request, settings),
    )


@router.patch(
    "/me",
    response_model=SuccessResponse[UserPublic],
    summary="Update the current user's profile",
    description=(
        "Update permitted profile fields (full name, phone). Role and status are "
        "not accepted and any unexpected field is rejected, so a profile update "
        "can never escalate privileges."
    ),
)
async def update_current_user(
    payload: UpdateProfileRequest,
    current: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[UserService, Depends(get_user_service)],
) -> SuccessResponse[UserPublic]:
    supplied = payload.model_fields_set
    user = service.update_profile(
        current.user_id,
        full_name=payload.full_name,
        phone=payload.phone,
        update_full_name="full_name" in supplied,
        update_phone="phone" in supplied,
    )
    return SuccessResponse(
        message="Profile updated successfully",
        data=UserPublic.from_domain(user),
        meta=data_meta(request, settings),
    )


@router.post(
    "/change-password",
    response_model=SuccessResponse[None],
    summary="Change the current user's password",
    description=(
        "Verify the current password and replace it with a new one that satisfies "
        "the password policy. The new password is stored only as an Argon2id hash."
    ),
)
async def change_password(
    payload: ChangePasswordRequest,
    current: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[UserService, Depends(get_user_service)],
) -> SuccessResponse[None]:
    service.change_password(
        current.user_id,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )
    return SuccessResponse(
        message="Password changed successfully",
        data=None,
        meta=data_meta(request, settings),
    )


@router.post(
    "/logout",
    response_model=SuccessResponse[LogoutData],
    summary="Log out",
    description=(
        "End the client-side session. Access tokens are stateless and are not "
        "stored server-side, so this endpoint does **not** invalidate an already "
        "issued token; the client must discard it. The response states this "
        "explicitly rather than claiming a revocation that did not happen."
    ),
)
async def logout(
    current: CurrentUser,
    request: Request,
    settings: SettingsDep,
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> SuccessResponse[LogoutData]:
    note = service.logout()
    return SuccessResponse(
        message="Logout successful",
        data=LogoutData(logged_out=True, note=note),
        meta=data_meta(request, settings),
    )
