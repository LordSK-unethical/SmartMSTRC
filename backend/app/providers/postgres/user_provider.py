"""PostgreSQL user provider (persistent accounts).

Email uniqueness is case-insensitive via a functional unique index on
``lower(email)`` (see models.UserRow); integrity violations surface as
:class:`DuplicateUserError`, matching the mock contract.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.database.models import UserRow
from app.domain.models import Page, User, UserRole, UserStatus
from app.interfaces.user_provider import UNSET, DuplicateUserError, UserProvider
from app.providers.postgres.common import any_contains
from app.providers.postgres.mapping import paginate, user_to_domain

#: Provenance label written onto every PostgreSQL-backed account.
POSTGRES_USER_SOURCE = "postgres"


def _new_user_id() -> str:
    return f"USR_{uuid.uuid4().hex[:16].upper()}"


def _now() -> datetime:
    return datetime.now(UTC)


class PostgresUserProvider(UserProvider):
    """Persistent user accounts backed by PostgreSQL."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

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
        stmt = select(UserRow)
        if search is not None and search.strip():
            clause = any_contains(
                [UserRow.user_id, UserRow.email, UserRow.full_name],
                search.casefold().strip(),
            )
            if clause is not None:
                stmt = stmt.where(clause)
        if role is not None:
            stmt = stmt.where(UserRow.role == role.value)
        if status is not None:
            stmt = stmt.where(UserRow.status == status.value)
        stmt = stmt.order_by(UserRow.user_id.asc())
        with self._sessions() as session:
            return paginate(session, stmt, page=page, page_size=page_size, mapper=user_to_domain)

    def get_user(self, user_id: str) -> User | None:
        with self._sessions() as session:
            row = session.get(UserRow, user_id)
            return user_to_domain(row) if row is not None else None

    def get_user_by_email(self, email: str) -> User | None:
        key = email.strip().casefold()
        with self._sessions() as session:
            row = session.scalars(select(UserRow).where(func.lower(UserRow.email) == key)).first()
            return user_to_domain(row) if row is not None else None

    def get_password_hash(self, user_id: str) -> str | None:
        with self._sessions() as session:
            row = session.get(UserRow, user_id)
            return row.password_hash if row is not None else None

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
        row = UserRow(
            user_id=_new_user_id(),
            email=normalized,
            full_name=full_name,
            phone=phone,
            password_hash=password_hash,
            role=role.value,
            status=status.value,
            source=POSTGRES_USER_SOURCE,
        )
        try:
            with self._sessions() as session:
                with session.begin():
                    session.add(row)
                    session.flush()
                    session.refresh(row)
                return user_to_domain(row)
        except IntegrityError as exc:
            raise DuplicateUserError(f"A user with email '{normalized}' already exists.") from exc

    def update_profile(
        self,
        user_id: str,
        *,
        full_name: object = UNSET,
        phone: object = UNSET,
    ) -> User | None:
        with self._sessions() as session, session.begin():
            row = session.get(UserRow, user_id)
            if row is None:
                return None
            if full_name is not UNSET:
                row.full_name = full_name  # type: ignore[assignment]
            if phone is not UNSET:
                row.phone = phone  # type: ignore[assignment]
            row.updated_at = _now()
            session.flush()
            session.refresh(row)
            return user_to_domain(row)

    def update_password_hash(self, user_id: str, password_hash: str) -> User | None:
        with self._sessions() as session, session.begin():
            row = session.get(UserRow, user_id)
            if row is None:
                return None
            row.password_hash = password_hash
            row.updated_at = _now()
            session.flush()
            session.refresh(row)
            return user_to_domain(row)

    def update_role(self, user_id: str, role: UserRole) -> User | None:
        return self._update_field(user_id, "role", role.value)

    def update_status(self, user_id: str, status: UserStatus) -> User | None:
        return self._update_field(user_id, "status", status.value)

    def _update_field(self, user_id: str, field: str, value: str) -> User | None:
        with self._sessions() as session, session.begin():
            row = session.get(UserRow, user_id)
            if row is None:
                return None
            setattr(row, field, value)
            row.updated_at = _now()
            session.flush()
            session.refresh(row)
            return user_to_domain(row)

    # -- aggregates --------------------------------------------------------

    def count_by_role(self) -> dict[UserRole, int]:
        counts = dict.fromkeys(UserRole, 0)
        with self._sessions() as session:
            for role_value, count in session.execute(
                select(UserRow.role, func.count()).group_by(UserRow.role)
            ).all():
                counts[UserRole(role_value)] += int(count)
        return counts

    def count_by_status(self) -> dict[UserStatus, int]:
        counts = dict.fromkeys(UserStatus, 0)
        with self._sessions() as session:
            for status_value, count in session.execute(
                select(UserRow.status, func.count()).group_by(UserRow.status)
            ).all():
                counts[UserStatus(status_value)] += int(count)
        return counts
