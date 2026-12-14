"""Unit tests for the security primitives (no HTTP layer).

Cover password hashing, the password policy, JWT creation/validation and the
configuration guards that keep an insecure production setup from starting.
"""

from __future__ import annotations

import base64
import json
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from app.core.config import (
    DEV_JWT_SECRET_DEFAULT,
    Environment,
    Settings,
    get_settings,
)
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    PasswordPolicyError,
    TokenError,
    _as_datetime,
    create_access_token,
    decode_access_token,
    hash_password,
    redact_mapping,
    validate_password,
    verify_password,
)
from app.domain.models import UserRole
from pydantic import ValidationError

STRONG_SECRET = "a-strong-test-secret-value-of-32+chars"


def _settings(**overrides: object) -> Settings:
    """Build isolated settings that never read a real ``.env`` file."""
    return Settings(_env_file=None, **overrides)  # type: ignore[arg-type]


# --------------------------------------------------------------------------- #
# Password policy
# --------------------------------------------------------------------------- #


def test_password_policy_rejects_empty_password() -> None:
    with pytest.raises(PasswordPolicyError):
        validate_password("", settings=_settings())


def test_password_policy_rejects_whitespace_only_password() -> None:
    with pytest.raises(PasswordPolicyError):
        validate_password("        ", settings=_settings())


def test_password_policy_rejects_too_short_password() -> None:
    with pytest.raises(PasswordPolicyError):
        validate_password("short", settings=_settings(password_min_length=8))


def test_password_policy_rejects_too_long_password() -> None:
    with pytest.raises(PasswordPolicyError):
        validate_password("x" * 20, settings=_settings(password_max_length=10))


def test_password_policy_accepts_a_compliant_password() -> None:
    validate_password("a-good-password", settings=_settings())


# --------------------------------------------------------------------------- #
# Password hashing (Argon2id)
# --------------------------------------------------------------------------- #


def test_hash_is_argon2id_and_not_plaintext() -> None:
    hashed = hash_password("s3cret-password")
    assert hashed != "s3cret-password"
    assert hashed.startswith("$argon2id$")


def test_hash_uses_a_fresh_salt_each_time() -> None:
    assert hash_password("same-password") != hash_password("same-password")


def test_verify_password_roundtrip() -> None:
    hashed = hash_password("correct-horse")
    assert verify_password("correct-horse", hashed) is True
    assert verify_password("wrong-horse", hashed) is False


def test_verify_password_handles_malformed_hash_safely() -> None:
    assert verify_password("whatever", "not-a-valid-hash") is False


# --------------------------------------------------------------------------- #
# Log redaction
# --------------------------------------------------------------------------- #


def test_sensitive_values_are_redacted() -> None:
    redacted = redact_mapping(
        {
            "email": "a@example.com",
            "password": "secret",
            "access_token": "jwt",
            "nested": {"secret": "x"},
        }
    )
    assert redacted["email"] == "a@example.com"
    assert redacted["password"] == "***REDACTED***"
    assert redacted["access_token"] == "***REDACTED***"
    assert redacted["nested"]["secret"] == "***REDACTED***"


# --------------------------------------------------------------------------- #
# JWT access tokens
# --------------------------------------------------------------------------- #


def test_access_token_roundtrip() -> None:
    settings = _settings()
    token, expires_at = create_access_token(
        subject="USR_MOCK_0001", role=UserRole.PASSENGER, settings=settings
    )
    claims = decode_access_token(token, settings=settings)
    assert claims.subject == "USR_MOCK_0001"
    assert claims.role is UserRole.PASSENGER
    # JWT ``exp`` is stored as integer seconds, so compare at second precision.
    assert int(claims.expires_at.timestamp()) == int(expires_at.timestamp())


def test_access_token_payload_has_no_password_material() -> None:
    settings = _settings()
    token, _ = create_access_token(subject="u1", role=UserRole.PASSENGER, settings=settings)
    payload = jwt.decode(token, options={"verify_signature": False})
    assert "password" not in payload
    assert "password_hash" not in payload
    assert set(payload) <= {"sub", "role", "type", "iat", "exp", "iss", "jti"}


def test_expired_token_is_rejected() -> None:
    settings = _settings()
    token, _ = create_access_token(
        subject="u1",
        role=UserRole.PASSENGER,
        settings=settings,
        expires_delta=timedelta(seconds=-5),
    )
    with pytest.raises(TokenError):
        decode_access_token(token, settings=settings)


def test_token_signed_with_a_different_secret_is_rejected() -> None:
    token, _ = create_access_token(
        subject="u1", role=UserRole.PASSENGER, settings=_settings(jwt_secret_key=STRONG_SECRET)
    )
    with pytest.raises(TokenError):
        decode_access_token(token, settings=_settings(jwt_secret_key="another-secret-" + "y" * 32))


def test_malformed_token_is_rejected() -> None:
    with pytest.raises(TokenError):
        decode_access_token("not-a-jwt", settings=_settings())


def test_unsigned_none_algorithm_token_is_rejected() -> None:
    settings = _settings()
    unsigned = _unsigned_token(
        {
            "sub": "u1",
            "role": "administrator",
            "type": "access",
            "iat": 0,
            "exp": 9999999999,
            "iss": settings.jwt_issuer,
        }
    )
    with pytest.raises(TokenError):
        decode_access_token(unsigned, settings=settings)


def test_token_with_wrong_type_is_rejected() -> None:
    settings = _settings()
    refresh = jwt.encode(
        {
            "sub": "u1",
            "role": "passenger",
            "type": "refresh",
            "iat": 0,
            "exp": 9999999999,
            "iss": settings.jwt_issuer,
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    with pytest.raises(TokenError):
        decode_access_token(refresh, settings=settings)


def test_token_missing_required_claim_is_rejected() -> None:
    settings = _settings()
    token = jwt.encode(
        {"sub": "u1", "role": "passenger", "type": "access", "iss": settings.jwt_issuer},
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    with pytest.raises(TokenError):
        decode_access_token(token, settings=settings)


# --------------------------------------------------------------------------- #
# Configuration guards
# --------------------------------------------------------------------------- #


def test_default_development_secret_is_allowed_locally() -> None:
    assert get_settings().jwt_secret_key == DEV_JWT_SECRET_DEFAULT


def test_production_rejects_the_development_secret() -> None:
    with pytest.raises(ValidationError):
        _settings(environment=Environment.PRODUCTION)


def test_production_rejects_a_short_secret() -> None:
    with pytest.raises(ValidationError):
        _settings(environment=Environment.PRODUCTION, jwt_secret_key="too-short")


def test_production_accepts_a_strong_secret() -> None:
    settings = _settings(environment=Environment.PRODUCTION, jwt_secret_key=STRONG_SECRET)
    assert settings.is_production is True


def test_production_rejects_seed_accounts() -> None:
    with pytest.raises(ValidationError):
        _settings(
            environment=Environment.PRODUCTION,
            jwt_secret_key=STRONG_SECRET,
            seed_admin_email="admin@example.com",
            seed_admin_password="whatever",
        )


def test_unknown_algorithm_is_rejected() -> None:
    with pytest.raises(ValidationError):
        _settings(jwt_algorithm="none")


def test_incoherent_password_policy_is_rejected() -> None:
    with pytest.raises(ValidationError):
        _settings(password_min_length=20, password_max_length=10)


# --------------------------------------------------------------------------- #
# Non-local environment configuration (S1): staging is guarded like production
# --------------------------------------------------------------------------- #


def test_local_development_accepts_the_documented_defaults() -> None:
    """Local development keeps convenient, safe defaults."""
    settings = _settings(environment=Environment.DEVELOPMENT)
    assert settings.jwt_secret_key == DEV_JWT_SECRET_DEFAULT
    assert settings.is_local_environment is True


def test_local_development_allows_seed_credentials() -> None:
    settings = _settings(
        environment=Environment.LOCAL,
        seed_admin_email="dev.admin@example.com",
        seed_admin_password="dev-seed-passw0rd",
    )
    assert settings.seed_admin_email == "dev.admin@example.com"


def test_staging_rejects_the_development_secret() -> None:
    with pytest.raises(ValidationError):
        _settings(environment=Environment.STAGING)


def test_staging_rejects_a_weak_secret() -> None:
    with pytest.raises(ValidationError):
        _settings(environment=Environment.STAGING, jwt_secret_key="too-short")


def test_staging_accepts_a_strong_secret() -> None:
    settings = _settings(environment=Environment.STAGING, jwt_secret_key=STRONG_SECRET)
    assert settings.is_local_environment is False
    assert settings.is_non_local is True


def test_staging_rejects_seed_credentials() -> None:
    with pytest.raises(ValidationError):
        _settings(
            environment=Environment.STAGING,
            jwt_secret_key=STRONG_SECRET,
            seed_admin_email="admin@example.com",
            seed_admin_password="whatever",
        )


def test_production_remains_guarded() -> None:
    with pytest.raises(ValidationError):
        _settings(environment=Environment.PRODUCTION)
    with pytest.raises(ValidationError):
        _settings(environment=Environment.PRODUCTION, jwt_secret_key="too-short")
    strong = _settings(environment=Environment.PRODUCTION, jwt_secret_key=STRONG_SECRET)
    assert strong.is_production is True


def test_configuration_error_never_discloses_secret_values() -> None:
    """A rejected secret must not be echoed back in the validation error."""
    with pytest.raises(ValidationError) as excinfo:
        _settings(environment=Environment.STAGING)
    assert DEV_JWT_SECRET_DEFAULT not in str(excinfo.value)


def _unsigned_token(payload: dict[str, object]) -> str:
    """Build an ``alg: none`` (unsigned) token to prove it is rejected."""

    def _segment(data: dict[str, object]) -> str:
        raw = json.dumps(data, separators=(",", ":")).encode()
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

    return f"{_segment({'alg': 'none', 'typ': 'JWT'})}.{_segment(payload)}."


# --------------------------------------------------------------------------- #
# Login timing equalisation: the fixed dummy password hash (S2)
# --------------------------------------------------------------------------- #


def test_dummy_password_hash_is_a_valid_argon2id_hash() -> None:
    assert DUMMY_PASSWORD_HASH.startswith("$argon2id$")


def test_dummy_password_hash_never_matches_a_submitted_password() -> None:
    for candidate in ["", "password", "password123", "not-the-dummy-password"]:
        assert verify_password(candidate, DUMMY_PASSWORD_HASH) is False


def test_dummy_password_hash_is_not_stored_on_any_user() -> None:
    # It is a module constant, never a stored credential: hashing a password
    # always produces a fresh, different hash.
    assert hash_password("anything") != DUMMY_PASSWORD_HASH


# --------------------------------------------------------------------------- #
# Fail-loud datetime conversion (S7)
# --------------------------------------------------------------------------- #


def test_as_datetime_converts_a_numeric_timestamp() -> None:
    moment = _as_datetime(1_700_000_000)
    assert moment == datetime.fromtimestamp(1_700_000_000, tz=UTC)
    assert moment.tzinfo is UTC


def test_as_datetime_accepts_a_float_timestamp() -> None:
    assert _as_datetime(1_700_000_000.5).tzinfo is UTC


@pytest.mark.parametrize(
    "invalid",
    ["not-a-timestamp", "", None, True, False, [], {}, object()],
)
def test_as_datetime_rejects_non_numeric_values(invalid: object) -> None:
    """A malformed claim must fail rather than be silently fabricated."""
    with pytest.raises(TokenError):
        _as_datetime(invalid)


def test_as_datetime_rejects_out_of_range_timestamps() -> None:
    with pytest.raises(TokenError):
        _as_datetime(10**20)


def test_as_datetime_never_falls_back_to_the_current_time() -> None:
    """The old behaviour returned ``now()`` for bad input; it must not anymore."""
    try:
        result = _as_datetime("nonsense")
    except TokenError:
        return
    # If no error was raised, it must at least not have invented a timestamp.
    raise AssertionError(f"invalid input was converted to {result!r}")
