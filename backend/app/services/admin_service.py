"""Administrative user-management logic.

Every method that mutates an account writes an audit line through the ``app.audit``
logger. Audit lines record who acted, who was targeted, the action, the outcome
and a timestamp (the log formatter adds it). They never contain passwords,
password hashes, tokens or secrets.

Audit output is **not durable**: it goes to the application log, not to a
database, because persistence is not available yet. When the PostgreSQL work
lands, this logger is the integration point for a durable audit store.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.core.exceptions import BadRequestError, NotFoundError
from app.core.logging import get_logger
from app.domain.models import Page, User, UserRole, UserStatus
from app.interfaces.user_provider import UNSET, UserProvider

logger = get_logger("app.audit")

#: Reason returned when an operation would remove the last active administrator.
_LAST_ADMIN_MESSAGE = (
    "This change would remove the last active administrator. "
    "Promote or activate another administrator first."
)


@dataclass(frozen=True, slots=True)
class DashboardSummary:
    """Aggregate counts drawn from the configured user provider."""

    total: int
    by_role: dict[UserRole, int]
    by_status: dict[UserStatus, int]


class AdminService:
    """User administration, restricted to administrators."""

    def __init__(self, provider: UserProvider) -> None:
        self._provider = provider

    def list_users(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        role: UserRole | None = None,
        status: UserStatus | None = None,
    ) -> Page[User]:
        return self._provider.list_users(
            page=page,
            page_size=page_size,
            search=_clean(search),
            role=role,
            status=status,
        )

    def get_user(self, user_id: str) -> User:
        user = self._provider.get_user(user_id)
        if user is None:
            raise NotFoundError(f"User '{user_id}' was not found.", details={"user_id": user_id})
        return user

    def update_user(
        self,
        *,
        actor_id: str,
        user_id: str,
        full_name: object = UNSET,
        phone: object = UNSET,
    ) -> User:
        """Update permitted profile fields of ``user_id``."""
        updated = self._provider.update_profile(user_id, full_name=full_name, phone=phone)
        if updated is None:
            raise NotFoundError(f"User '{user_id}' was not found.", details={"user_id": user_id})
        self._audit(actor_id=actor_id, action="update_user", target_id=user_id, outcome="success")
        return updated

    def change_status(self, *, actor_id: str, user_id: str, status: UserStatus) -> User:
        """Change a user's account status, protecting the last active admin."""
        user = self.get_user(user_id)
        if (
            status is not UserStatus.ACTIVE
            and user.role is UserRole.ADMINISTRATOR
            and user.status is UserStatus.ACTIVE
            and self._active_admin_count() <= 1
        ):
            self._audit(
                actor_id=actor_id,
                action="change_status",
                target_id=user_id,
                outcome="rejected",
                detail="last_active_administrator",
            )
            raise BadRequestError(_LAST_ADMIN_MESSAGE, details={"user_id": user_id})

        updated = self._provider.update_status(user_id, status)
        if updated is None:  # deleted concurrently after get_user above
            raise NotFoundError(f"User '{user_id}' was not found.", details={"user_id": user_id})
        self._audit(
            actor_id=actor_id,
            action="change_status",
            target_id=user_id,
            outcome="success",
            detail=f"status={status.value}",
        )
        return updated

    def change_role(self, *, actor_id: str, user_id: str, role: UserRole) -> User:
        """Assign a new role to a user, protecting the last active admin."""
        user = self.get_user(user_id)
        if (
            role is not UserRole.ADMINISTRATOR
            and user.role is UserRole.ADMINISTRATOR
            and user.status is UserStatus.ACTIVE
            and self._active_admin_count() <= 1
        ):
            self._audit(
                actor_id=actor_id,
                action="change_role",
                target_id=user_id,
                outcome="rejected",
                detail="last_active_administrator",
            )
            raise BadRequestError(_LAST_ADMIN_MESSAGE, details={"user_id": user_id})

        updated = self._provider.update_role(user_id, role)
        if updated is None:  # deleted concurrently after get_user above
            raise NotFoundError(f"User '{user_id}' was not found.", details={"user_id": user_id})
        self._audit(
            actor_id=actor_id,
            action="change_role",
            target_id=user_id,
            outcome="success",
            detail=f"role={role.value}",
        )
        return updated

    def dashboard(self) -> DashboardSummary:
        """Return aggregate counts from the configured user provider."""
        by_role = self._provider.count_by_role()
        by_status = self._provider.count_by_status()
        return DashboardSummary(
            total=sum(by_role.values()),
            by_role=by_role,
            by_status=by_status,
        )

    def _active_admin_count(self) -> int:
        page = self._provider.list_users(
            page=1,
            page_size=1,
            role=UserRole.ADMINISTRATOR,
            status=UserStatus.ACTIVE,
        )
        return page.total

    def _audit(
        self,
        *,
        actor_id: str,
        action: str,
        target_id: str,
        outcome: str,
        detail: str | None = None,
    ) -> None:
        logger.info(
            "audit action=%s actor=%s target=%s outcome=%s detail=%s",
            action,
            actor_id,
            target_id,
            outcome,
            detail or "-",
        )


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
