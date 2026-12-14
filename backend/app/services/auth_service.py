"""Authentication business logic.

Registration and login live here. The service depends only on the
:class:`~app.interfaces.user_provider.UserProvider` interface and on
:mod:`app.core.security` for hashing and token creation, so it is independent of
PostgreSQL.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.core.config import Settings
from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    PasswordPolicyError,
    create_access_token,
    hash_password,
    validate_password,
    verify_password,
)
from app.domain.models import PUBLIC_REGISTRABLE_ROLES, User, UserStatus
from app.interfaces.user_provider import DuplicateUserError, UserProvider

#: Generic message returned for every failed login so the response never
#: reveals whether an account with the supplied email exists.
_INVALID_CREDENTIALS_MESSAGE = "Invalid email or password."

#: Honest description of what logout can and cannot do with stateless tokens.
LOGOUT_NOTE = (
    "Access tokens are stateless and are not stored server-side, so this "
    "endpoint cannot invalidate an already-issued token. Logout is completed by "
    "the client discarding the token. Server-side revocation requires a "
    "token/session store, which will be introduced with the PostgreSQL "
    "integration."
)


@dataclass(frozen=True, slots=True)
class IssuedToken:
    """An access token together with its lifetime details."""

    access_token: str
    expires_at: datetime
    expires_in: int


class AuthService:
    """Passenger registration and credential login."""

    def __init__(self, provider: UserProvider, settings: Settings) -> None:
        self._provider = provider
        self._settings = settings

    def register(
        self,
        *,
        email: str,
        password: str,
        full_name: str | None,
        phone: str | None,
    ) -> User:
        """Register a new **passenger**.

        The role is fixed here and is never taken from client input, so public
        registration can never create a conductor or administrator account.
        """
        self._validate_password(password)
        role = next(iter(PUBLIC_REGISTRABLE_ROLES))
        try:
            return self._provider.create_user(
                email=email,
                full_name=full_name,
                phone=phone,
                password_hash=hash_password(password),
                role=role,
                status=UserStatus.ACTIVE,
            )
        except DuplicateUserError as exc:
            raise ConflictError(
                "An account with this email already exists.",
                details={"email": email},
            ) from exc

    def login(self, *, email: str, password: str) -> tuple[User, IssuedToken]:
        """Validate credentials and issue an access token.

        An unknown email, a wrong password and a malformed stored hash all
        produce the identical generic error, so the endpoint cannot be used to
        enumerate accounts. A correct password on a non-active account is
        rejected with 403 (the caller authenticated but is not permitted).

        Timing is equalised deliberately: when no account matches the email we
        still run one Argon2id verification against a fixed dummy hash, so an
        unknown account takes roughly as long as a known account with a wrong
        password and cannot be distinguished by response time. A valid account
        performs exactly one verification (its own hash) — no extra work is
        added to the successful path. The submitted password and hashes are
        never logged.
        """
        user = self._provider.get_user_by_email(email)
        if user is None:
            # Burn an equivalent Argon2id verification before failing so the
            # unknown-account path is not measurably faster than a wrong
            # password. The result is intentionally discarded.
            verify_password(password, DUMMY_PASSWORD_HASH)
            raise UnauthorizedError(_INVALID_CREDENTIALS_MESSAGE)

        stored_hash = self._provider.get_password_hash(user.user_id) or ""
        if not verify_password(password, stored_hash):
            raise UnauthorizedError(_INVALID_CREDENTIALS_MESSAGE)

        if user.status is not UserStatus.ACTIVE:
            raise ForbiddenError("This account is not active. Please contact an administrator.")

        return user, self.issue_token(user)

    def issue_token(self, user: User) -> IssuedToken:
        """Create an access token for ``user``."""
        token, expires_at = create_access_token(
            subject=user.user_id,
            role=user.role,
            settings=self._settings,
        )
        return IssuedToken(
            access_token=token,
            expires_at=expires_at,
            expires_in=self._settings.access_token_expire_minutes * 60,
        )

    def logout(self) -> str:
        """Return the honest outcome note for a stateless-token logout."""
        return LOGOUT_NOTE

    def _validate_password(self, password: str) -> None:
        try:
            validate_password(password, settings=self._settings)
        except PasswordPolicyError as exc:
            raise BadRequestError(str(exc), details={"field": "password"}) from exc
