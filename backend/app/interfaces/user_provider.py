"""User provider contract.

The authentication and administration layers depend only on this interface, so
the mock provider used today can be replaced by a PostgreSQL provider later
without changing any endpoint, service or schema.

Password material is handled **through this interface only**: the safe
:class:`~app.domain.models.User` record never carries a hash, and a hash is
retrievable solely through :meth:`UserProvider.get_password_hash` for use by the
authentication service.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.models import Page, User, UserRole, UserStatus

#: Sentinel used by update methods to distinguish "leave unchanged" from an
#: explicit ``None`` assignment.
UNSET: object = object()


class DuplicateUserError(Exception):
    """Raised when creating a user whose email is already registered."""


class UserProvider(ABC):
    """Read/write access to user accounts."""

    @abstractmethod
    def list_users(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        role: UserRole | None = None,
        status: UserStatus | None = None,
    ) -> Page[User]:
        """Return a filtered, paginated page of users in a stable order."""

    @abstractmethod
    def get_user(self, user_id: str) -> User | None:
        """Return a single user, or ``None`` when it does not exist."""

    @abstractmethod
    def get_user_by_email(self, email: str) -> User | None:
        """Return the user with ``email`` (case-insensitive), or ``None``."""

    @abstractmethod
    def get_password_hash(self, user_id: str) -> str | None:
        """Return the stored password hash for ``user_id``, or ``None``.

        Used only by the authentication service for verification and re-hashing.
        The value is never returned to a client.
        """

    @abstractmethod
    def create_user(
        self,
        *,
        email: str,
        full_name: str | None,
        phone: str | None,
        password_hash: str,
        role: UserRole,
        status: UserStatus = UserStatus.ACTIVE,
    ) -> User:
        """Create and return a new user.

        Raises :class:`DuplicateUserError` when ``email`` is already registered.
        """

    @abstractmethod
    def update_profile(
        self,
        user_id: str,
        *,
        full_name: object = UNSET,
        phone: object = UNSET,
    ) -> User | None:
        """Update the permitted self-service profile fields.

        Only ``full_name`` and ``phone`` are accepted; any other field (role,
        status, password) must go through its dedicated method. Returns the
        updated user, or ``None`` when the user does not exist.
        """

    @abstractmethod
    def update_password_hash(self, user_id: str, password_hash: str) -> User | None:
        """Replace the stored password hash. Returns the user, or ``None``."""

    @abstractmethod
    def update_role(self, user_id: str, role: UserRole) -> User | None:
        """Change a user's role. Returns the user, or ``None``."""

    @abstractmethod
    def update_status(self, user_id: str, status: UserStatus) -> User | None:
        """Change a user's account status. Returns the user, or ``None``."""

    @abstractmethod
    def count_by_role(self) -> dict[UserRole, int]:
        """Return the number of accounts per role (all statuses included)."""

    @abstractmethod
    def count_by_status(self) -> dict[UserStatus, int]:
        """Return the number of accounts per status."""
