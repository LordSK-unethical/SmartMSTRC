"""API schemas for authentication and administration.

Request models set ``extra="forbid"`` so an unexpected field (for example a
client trying to inject ``role`` or ``status``) is rejected with a validation
error instead of being silently ignored. This closes the mass-assignment door
at the schema boundary.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.domain.models import UserRole, UserStatus
from app.schemas.user import UserPublic

#: Hard upper bound on submitted password length, applied before the value
#: reaches the policy check or the hasher. Prevents pathological payloads.
_PASSWORD_FIELD_MAX = 1024


class RegisterRequest(BaseModel):
    """Public passenger registration payload.

    Registration can only ever create a passenger: this schema exposes no role
    field, and any extra field (including ``role``) is rejected.
    """

    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(description="Account email address.")
    password: str = Field(
        max_length=_PASSWORD_FIELD_MAX,
        description="Account password. Checked against the password policy.",
    )
    full_name: str | None = Field(default=None, max_length=200, description="Display name.")
    phone: str | None = Field(default=None, max_length=32, description="Contact phone.")


class LoginRequest(BaseModel):
    """Credential login payload."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(description="Account email address.")
    password: str = Field(max_length=_PASSWORD_FIELD_MAX, description="Account password.")


class UpdateProfileRequest(BaseModel):
    """Permitted self-service profile fields.

    Only ``full_name`` and ``phone`` are accepted. ``role`` and ``status`` are
    not part of this model, so they cannot be changed through it.
    """

    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, max_length=200, description="New display name.")
    phone: str | None = Field(default=None, max_length=32, description="New contact phone.")


class ChangePasswordRequest(BaseModel):
    """Change-password payload."""

    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(
        max_length=_PASSWORD_FIELD_MAX, description="The account's current password."
    )
    new_password: str = Field(
        max_length=_PASSWORD_FIELD_MAX,
        description="The new password. Checked against the password policy.",
    )


class AuthTokenData(BaseModel):
    """Result of a successful login."""

    access_token: str = Field(description="Signed JWT access token.")
    token_type: str = Field(
        default="bearer", description="Token type for the Authorization header."
    )
    expires_in: int = Field(description="Access-token lifetime in seconds.")
    expires_at: datetime = Field(description="Absolute access-token expiry instant (UTC).")
    user: UserPublic = Field(description="Safe profile of the authenticated user.")


class LogoutData(BaseModel):
    """Honest description of what logout does with stateless access tokens."""

    logged_out: bool = Field(description="Always true: the client-side session ended.")
    note: str = Field(description="Explains that server-side token invalidation is not provided.")


# --------------------------------------------------------------------------- #
# Administration
# --------------------------------------------------------------------------- #


class AdminUpdateUserRequest(BaseModel):
    """Permitted administrative profile fields."""

    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, max_length=200, description="New display name.")
    phone: str | None = Field(default=None, max_length=32, description="New contact phone.")


class UpdateUserStatusRequest(BaseModel):
    """Change a user's account status."""

    model_config = ConfigDict(extra="forbid")

    status: UserStatus = Field(description="New account status.")


class UpdateUserRoleRequest(BaseModel):
    """Change a user's role."""

    model_config = ConfigDict(extra="forbid")

    role: UserRole = Field(description="New role to assign.")


class RoleCounts(BaseModel):
    """Account counts per role."""

    passenger: int = Field(description="Number of passenger accounts.")
    conductor: int = Field(description="Number of conductor accounts.")
    administrator: int = Field(description="Number of administrator accounts.")


class StatusCounts(BaseModel):
    """Account counts per status."""

    active: int = Field(description="Number of active accounts.")
    suspended: int = Field(description="Number of suspended accounts.")
    disabled: int = Field(description="Number of disabled accounts.")


class AdminDashboardData(BaseModel):
    """Summary of the mock user provider's contents.

    These counts describe the in-process mock provider only. They are **not**
    real MSRTC operational statistics.
    """

    total_users: int = Field(description="Total accounts held by the provider.")
    by_role: RoleCounts = Field(description="Account counts by role.")
    by_status: StatusCounts = Field(description="Account counts by status.")
    data_source: str = Field(description="Always 'mock_provider' for this dashboard.")
    note: str = Field(description="Reminder that these figures come from mock data.")
