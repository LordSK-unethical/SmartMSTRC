"""Mock user provider backed by per-instance in-memory state.

This provider exists because PostgreSQL is not yet available. It is deliberately
**not** a module-level singleton: every instance owns its own storage, so tests
can create an isolated, freshly seeded provider and never share mutable state.

Behaviour and limits (documented, not hidden):

* Accounts live only in the process memory of the object that created them.
  Registrations do **not** survive a restart, and nothing is written to disk.
* Seed accounts (see :class:`SeedUser`) are development fixtures. Every record
  is labelled ``source="mock_provider"`` so it can never be mistaken for a real
  MSRTC credential.
* Passwords are hashed with Argon2id on the way in; the plaintext is discarded
  immediately and is never stored, logged or returned.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import cast

from app.core.security import hash_password
from app.domain.models import Page, User, UserRole, UserStatus
from app.interfaces.user_provider import UNSET, DuplicateUserError, UserProvider

#: Provenance label written onto every mock account.
MOCK_USER_SOURCE = "mock_provider"

#: Prefix for generated identifiers, making mock accounts visually obvious.
_ID_PREFIX = "USR_MOCK_"


@dataclass(frozen=True, slots=True)
class SeedUser:
    """A development-only account to create when the provider is built.

    The password is plaintext here **only** because it is hashed immediately on
    construction and then discarded. Never place real credentials in a seed.
    """

    email: str
    password: str
    role: UserRole
    full_name: str | None = None
    phone: str | None = None
    status: UserStatus = UserStatus.ACTIVE


@dataclass(slots=True)
class _StoredUser:
    """Internal record: the safe user plus its password hash."""

    user: User
    password_hash: str


@dataclass(slots=True)
class MockUserProvider(UserProvider):
    """An isolated, in-memory user provider."""

    seed: Iterable[SeedUser] = ()
    _records: dict[str, _StoredUser] = field(default_factory=dict, init=False)
    _ids_by_email: dict[str, str] = field(default_factory=dict, init=False)
    _counter: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        for account in self.seed:
            self.create_user(
                email=account.email,
                full_name=account.full_name,
                phone=account.phone,
                password_hash=hash_password(account.password),
                role=account.role,
                status=account.status,
            )

    # -- reads -------------------------------------------------------------

    def list_users(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        role: UserRole | None = None,
        status: UserStatus | None = None,
    ) -> Page[User]:
        matches = [
            record.user
            for record in self._records.values()
            if self._matches(record.user, search=search, role=role, status=status)
        ]
        matches.sort(key=lambda user: user.user_id)
        start = (page - 1) * page_size
        return Page(items=tuple(matches[start : start + page_size]), total=len(matches))

    def get_user(self, user_id: str) -> User | None:
        record = self._records.get(user_id)
        return record.user if record is not None else None

    def get_user_by_email(self, email: str) -> User | None:
        user_id = self._ids_by_email.get(email.strip().casefold())
        return self.get_user(user_id) if user_id is not None else None

    def get_password_hash(self, user_id: str) -> str | None:
        record = self._records.get(user_id)
        return record.password_hash if record is not None else None

    # -- writes ------------------------------------------------------------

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
        normalized = email.strip()
        key = normalized.casefold()
        if key in self._ids_by_email:
            raise DuplicateUserError(f"A user with email '{normalized}' already exists.")

        self._counter += 1
        user_id = f"{_ID_PREFIX}{self._counter:04d}"
        now = _now()
        user = User(
            user_id=user_id,
            email=normalized,
            full_name=full_name,
            phone=phone,
            role=role,
            status=status,
            created_at=now,
            updated_at=now,
            source=MOCK_USER_SOURCE,
        )
        self._records[user_id] = _StoredUser(user=user, password_hash=password_hash)
        self._ids_by_email[key] = user_id
        return user

    def update_profile(
        self,
        user_id: str,
        *,
        full_name: object = UNSET,
        phone: object = UNSET,
    ) -> User | None:
        record = self._records.get(user_id)
        if record is None:
            return None
        # Only ``full_name`` and ``phone`` are considered. Every other field
        # (role, status, password) has its own dedicated method, so a profile
        # update can never escalate privileges or change account status.
        record.user = replace(
            record.user,
            full_name=record.user.full_name if full_name is UNSET else cast(str | None, full_name),
            phone=record.user.phone if phone is UNSET else cast(str | None, phone),
            updated_at=_now(),
        )
        return record.user

    def update_password_hash(self, user_id: str, password_hash: str) -> User | None:
        record = self._records.get(user_id)
        if record is None:
            return None
        record.password_hash = password_hash
        record.user = replace(record.user, updated_at=_now())
        return record.user

    def update_role(self, user_id: str, role: UserRole) -> User | None:
        record = self._records.get(user_id)
        if record is None:
            return None
        record.user = replace(record.user, role=role, updated_at=_now())
        return record.user

    def update_status(self, user_id: str, status: UserStatus) -> User | None:
        record = self._records.get(user_id)
        if record is None:
            return None
        record.user = replace(record.user, status=status, updated_at=_now())
        return record.user

    # -- aggregates --------------------------------------------------------

    def count_by_role(self) -> dict[UserRole, int]:
        counts = dict.fromkeys(UserRole, 0)
        for record in self._records.values():
            counts[record.user.role] += 1
        return counts

    def count_by_status(self) -> dict[UserStatus, int]:
        counts = dict.fromkeys(UserStatus, 0)
        for record in self._records.values():
            counts[record.user.status] += 1
        return counts

    # -- helpers -----------------------------------------------------------

    @staticmethod
    def _matches(
        user: User,
        *,
        search: str | None,
        role: UserRole | None,
        status: UserStatus | None,
    ) -> bool:
        if search is not None:
            needle = search.casefold().strip()
            if needle:
                haystack = " ".join(
                    value
                    for value in (user.user_id, user.email, user.full_name)
                    if value is not None
                )
                if needle not in haystack.casefold():
                    return False
        if role is not None and user.role is not role:
            return False
        return status is None or user.status is status


def _now() -> datetime:
    return datetime.now(UTC)


def build_seed_users(
    *,
    admin_email: str | None,
    admin_password: str | None,
) -> tuple[SeedUser, ...]:
    """Build the development seed accounts from configured credentials.

    Returns an empty tuple unless **both** an email and a password are provided,
    so no account is created implicitly. Callers must never invoke this in
    production (the application refuses to start with seed settings there).
    """
    if not admin_email or not admin_password:
        return ()
    return (
        SeedUser(
            email=admin_email,
            password=admin_password,
            role=UserRole.ADMINISTRATOR,
            full_name="Development Administrator",
        ),
    )
