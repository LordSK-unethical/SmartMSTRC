"""Security helpers: log redaction, password hashing and JWT access tokens.

Stage 1 only needed redaction helpers. Stage 3 adds the security primitives the
authentication layer relies on:

* **Password hashing** uses **Argon2id** through the maintained ``argon2-cffi``
  library. No custom cryptography is implemented here. Plaintext passwords are
  never stored, logged or returned.
* **Access tokens** are signed JWTs created and verified with the maintained
  ``PyJWT`` library. The signing algorithm is always taken from configuration
  and never from an untrusted token header.

Only *access* tokens are issued. There is deliberately no refresh-token support
because the mock user provider cannot persist revocation state; see
:mod:`app.services.auth_service` for the honest logout behaviour.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from argon2.low_level import Type

from app.core.config import Settings
from app.domain.models import UserRole

# --------------------------------------------------------------------------- #
# Log redaction
# --------------------------------------------------------------------------- #

#: Any key containing one of these fragments is treated as sensitive.
SENSITIVE_KEY_PARTIALS: tuple[str, ...] = (
    "password",
    "passwd",
    "secret",
    "token",
    "authorization",
    "api_key",
    "apikey",
    "credential",
)

#: Value written in place of a sensitive value.
REDACTED_VALUE = "***REDACTED***"


def is_sensitive_key(key: str) -> bool:
    """Return True when a key name looks like it holds a secret."""
    lowered = key.lower()
    return any(partial in lowered for partial in SENSITIVE_KEY_PARTIALS)


def redact_mapping(data: Mapping[str, Any]) -> dict[str, Any]:
    """Return a copy of ``data`` with sensitive values masked.

    Nested mappings and sequences are handled recursively so redaction is safe
    for structured input such as JSON bodies or query parameter dictionaries.
    """
    redacted: dict[str, Any] = {}
    for key, value in data.items():
        if is_sensitive_key(str(key)):
            redacted[str(key)] = REDACTED_VALUE
        else:
            redacted[str(key)] = _redact_value(value)
    return redacted


def _redact_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return redact_mapping(value)
    if isinstance(value, (list, tuple)):
        return [_redact_value(item) for item in value]
    return value


# --------------------------------------------------------------------------- #
# Password hashing (Argon2id)
# --------------------------------------------------------------------------- #

#: Argon2id parameters. These match the library's recommended defaults but are
#: stated explicitly so the policy is visible and can be tuned in one place.
_ARGON2_TIME_COST = 3
_ARGON2_MEMORY_COST = 65536  # 64 MiB
_ARGON2_PARALLELISM = 4
_ARGON2_HASH_LENGTH = 32
_ARGON2_SALT_LENGTH = 16

_hasher = PasswordHasher(
    time_cost=_ARGON2_TIME_COST,
    memory_cost=_ARGON2_MEMORY_COST,
    parallelism=_ARGON2_PARALLELISM,
    hash_len=_ARGON2_HASH_LENGTH,
    salt_len=_ARGON2_SALT_LENGTH,
    type=Type.ID,
)


class PasswordPolicyError(ValueError):
    """Raised when a password fails the configured policy.

    The message is safe to surface to the caller: it never contains the password
    itself, only the rule that was violated.
    """


def validate_password(password: str, *, settings: Settings) -> None:
    """Raise :class:`PasswordPolicyError` when ``password`` breaks the policy.

    The policy is intentionally simple and configurable through ``Settings`` so
    it can be tightened later without touching call sites:

    * the password must not be empty or whitespace only;
    * it must be at least ``password_min_length`` characters long;
    * it must be at most ``password_max_length`` characters long (this upper
      bound exists to prevent resource-exhaustion through huge inputs).

    Passwords are validated *before* hashing and are never silently truncated.
    """
    if not password:
        raise PasswordPolicyError("Password must not be empty.")
    if password.strip() == "":
        raise PasswordPolicyError("Password must not be whitespace only.")
    if len(password) < settings.password_min_length:
        raise PasswordPolicyError(
            f"Password must be at least {settings.password_min_length} characters long."
        )
    if len(password) > settings.password_max_length:
        raise PasswordPolicyError(
            f"Password must be at most {settings.password_max_length} characters long."
        )


def hash_password(password: str) -> str:
    """Return an Argon2id hash for ``password``.

    The returned string embeds the salt and parameters, so verification needs no
    extra state. The plaintext is never retained.
    """
    return _hasher.hash(password)


#: A fixed, valid Argon2id hash produced with the same parameters as
#: :func:`hash_password`. It is used *only* to equalise login timing when an
#: account does not exist: verifying the submitted password against this hash
#: performs the same Argon2id work as a real check without ever authenticating
#: anyone. It is never stored on a real user and its plaintext is irrelevant.
DUMMY_PASSWORD_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$txHPOxNpAjCNEzcVyZco6g$"
    "UXWs7w7q3jkmnPCEt0osulE3cpkf9Fxymn/nLOXh1Fk"
)


def verify_password(password: str, password_hash: str) -> bool:
    """Return True only when ``password`` matches ``password_hash``.

    Malformed or foreign hashes are treated as a non-match rather than raising,
    so a corrupted stored hash can never crash authentication or leak details.
    """
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


# --------------------------------------------------------------------------- #
# JWT access tokens
# --------------------------------------------------------------------------- #

#: Claim value identifying an access token. Guards against using one token kind
#: where another is expected (relevant when other token types are added later).
ACCESS_TOKEN_TYPE = "access"

#: Claims that must be present for a token to be considered structurally valid.
_REQUIRED_CLAIMS: tuple[str, ...] = ("sub", "exp", "iat", "type", "iss")


class TokenType(StrEnum):
    """Kinds of token this module can issue."""

    ACCESS = "access"


class TokenError(Exception):
    """Raised when a token is missing, malformed, expired or otherwise invalid.

    The message is deliberately generic and safe to surface to an API client; it
    never distinguishes between "unknown user" and "bad signature".
    """


@dataclass(frozen=True, slots=True)
class AccessTokenClaims:
    """Validated claims extracted from an access token."""

    subject: str
    role: UserRole
    token_type: str
    issued_at: datetime
    expires_at: datetime
    token_id: str | None


def create_access_token(
    *,
    subject: str,
    role: UserRole,
    settings: Settings,
    expires_delta: timedelta | None = None,
    now: datetime | None = None,
) -> tuple[str, datetime]:
    """Create a signed access token for ``subject``.

    Returns the encoded token together with its expiry instant so the caller can
    report ``expires_in`` without decoding the token again.

    The payload contains only the minimum non-sensitive claims: ``sub`` (user
    id), ``role``, ``type``, ``iat``, ``exp``, ``iss`` and a random ``jti``.
    Passwords, hashes and personal data are never included.
    """
    issued_at = now or datetime.now(UTC)
    lifetime = expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    expires_at = issued_at + lifetime

    payload: dict[str, Any] = {
        "sub": subject,
        "role": role.value,
        "type": ACCESS_TOKEN_TYPE,
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
        "iss": settings.jwt_issuer,
        "jti": uuid.uuid4().hex,
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, expires_at


def decode_access_token(token: str, *, settings: Settings) -> AccessTokenClaims:
    """Validate ``token`` and return its claims.

    The token signature, expiry, issuer, required claims and token type are all
    verified. The signing algorithm is pinned to ``settings.jwt_algorithm``; a
    token that advertises any other algorithm (including ``none``) is rejected.
    Any failure raises :class:`TokenError` with a safe message.
    """
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            issuer=settings.jwt_issuer,
            options={"require": list(_REQUIRED_CLAIMS)},
        )
    except jwt.ExpiredSignatureError as exc:
        raise TokenError("Authentication token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise TokenError("Authentication token is invalid.") from exc

    if payload.get("type") != ACCESS_TOKEN_TYPE:
        raise TokenError("Authentication token is not an access token.")

    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        raise TokenError("Authentication token is invalid.")

    role_value = payload.get("role")
    if not isinstance(role_value, str):
        raise TokenError("Authentication token carries an unknown role.")
    try:
        role = UserRole(role_value)
    except ValueError as exc:
        raise TokenError("Authentication token carries an unknown role.") from exc

    return AccessTokenClaims(
        subject=subject,
        role=role,
        token_type=ACCESS_TOKEN_TYPE,
        issued_at=_as_datetime(payload.get("iat")),
        expires_at=_as_datetime(payload.get("exp")),
        token_id=payload.get("jti") if isinstance(payload.get("jti"), str) else None,
    )


def _as_datetime(value: Any) -> datetime:
    """Convert a numeric JWT timestamp to an aware ``datetime``.

    A value that is not a numeric timestamp (a string, ``null``, a boolean or an
    out-of-range number) is rejected rather than silently replaced with the
    current time: a malformed claim must never be accepted, and a token must
    never be given a fabricated issue/expiry instant. The raised
    :class:`TokenError` is handled by the caller and surfaces as the standard
    structured 401 response.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TokenError("Authentication token is invalid.")
    try:
        return datetime.fromtimestamp(value, tz=UTC)
    except (OverflowError, OSError, ValueError) as exc:
        raise TokenError("Authentication token is invalid.") from exc
