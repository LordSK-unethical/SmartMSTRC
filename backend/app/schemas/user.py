"""API schemas for user accounts.

:class:`UserPublic` is the only user representation returned by the API. It is
built only from the safe domain record, which never carries password material,
so a password hash cannot be serialized into a response.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.domain.models import User, UserRole, UserStatus


class UserPublic(BaseModel):
    """Safe user representation (no password material, ever)."""

    user_id: str = Field(description="Stable user identifier.")
    email: str = Field(description="Account email address.")
    full_name: str | None = Field(default=None, description="Display name, when set.")
    phone: str | None = Field(default=None, description="Contact phone, when set.")
    role: UserRole = Field(description="Account role.")
    status: UserStatus = Field(description="Account status.")
    created_at: datetime = Field(description="When the account was created (UTC).")
    updated_at: datetime = Field(description="When the account was last modified (UTC).")
    data_source: str = Field(
        description=(
            "Where this record came from. 'mock_provider' means it is "
            "development data held in process memory, not a real MSRTC account."
        )
    )

    @classmethod
    def from_domain(cls, user: User) -> UserPublic:
        return cls(
            user_id=user.user_id,
            email=user.email,
            full_name=user.full_name,
            phone=user.phone,
            role=user.role,
            status=user.status,
            created_at=user.created_at,
            updated_at=user.updated_at,
            data_source=user.source,
        )
