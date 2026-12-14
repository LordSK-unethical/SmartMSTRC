"""Self-service user profile logic.

Handles the authenticated user's own profile: reading it, updating the permitted
fields and changing the password. Role and status can never be changed here.
"""

from __future__ import annotations

from app.core.config import Settings
from app.core.exceptions import BadRequestError, NotFoundError
from app.core.security import (
    PasswordPolicyError,
    hash_password,
    validate_password,
    verify_password,
)
from app.domain.models import User
from app.interfaces.user_provider import UNSET, UserProvider


class UserService:
    """Read and update the authenticated user's own account."""

    def __init__(self, provider: UserProvider, settings: Settings) -> None:
        self._provider = provider
        self._settings = settings

    def get_profile(self, user_id: str) -> User:
        user = self._provider.get_user(user_id)
        if user is None:
            raise NotFoundError(f"User '{user_id}' was not found.", details={"user_id": user_id})
        return user

    def update_profile(
        self,
        user_id: str,
        *,
        full_name: str | None = None,
        phone: str | None = None,
        update_full_name: bool = False,
        update_phone: bool = False,
    ) -> User:
        """Update only the fields the caller actually supplied.

        ``role`` and ``status`` are not parameters of this method at all, so a
        profile update cannot escalate privileges or change account status.
        """
        updated = self._provider.update_profile(
            user_id,
            full_name=full_name if update_full_name else UNSET,
            phone=phone if update_phone else UNSET,
        )
        if updated is None:
            raise NotFoundError(f"User '{user_id}' was not found.", details={"user_id": user_id})
        return updated

    def change_password(self, user_id: str, *, current_password: str, new_password: str) -> None:
        """Verify the current password, then replace it with a new hash."""
        user = self.get_profile(user_id)

        stored_hash = self._provider.get_password_hash(user.user_id) or ""
        if not verify_password(current_password, stored_hash):
            raise BadRequestError(
                "The current password is incorrect.",
                details={"field": "current_password"},
            )

        try:
            validate_password(new_password, settings=self._settings)
        except PasswordPolicyError as exc:
            raise BadRequestError(str(exc), details={"field": "new_password"}) from exc

        if verify_password(new_password, stored_hash):
            raise BadRequestError(
                "The new password must differ from the current password.",
                details={"field": "new_password"},
            )

        self._provider.update_password_hash(user.user_id, hash_password(new_password))
