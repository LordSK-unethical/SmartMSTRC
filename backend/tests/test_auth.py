"""Phase 9 tests: authentication endpoints and security rules.

Every test uses the ``auth_client`` fixture, which swaps the process-wide user
provider for a fresh, isolated one, so registrations and account changes never
leak between tests.
"""

from __future__ import annotations

import base64
import json
import logging
from datetime import timedelta
from typing import Any

import jwt
import pytest
from app.core.config import get_settings
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import DUMMY_PASSWORD_HASH, create_access_token, verify_password
from app.domain.models import UserRole
from app.providers.mock import MockUserProvider
from app.services.auth_service import AuthService
from fastapi.testclient import TestClient

from tests.conftest import (
    TEST_ADMIN_EMAIL,
    TEST_ADMIN_PASSWORD,
    TEST_CONDUCTOR_EMAIL,
    TEST_CONDUCTOR_PASSWORD,
    TEST_DISABLED_EMAIL,
    TEST_DISABLED_PASSWORD,
    TEST_PASSENGER_EMAIL,
    TEST_PASSENGER_PASSWORD,
    TEST_SUSPENDED_EMAIL,
    TEST_SUSPENDED_PASSWORD,
)

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
ME_URL = "/api/v1/auth/me"
CHANGE_PASSWORD_URL = "/api/v1/auth/change-password"
LOGOUT_URL = "/api/v1/auth/logout"
ADMIN_USERS_URL = "/api/v1/admin/users"

VALID_PASSWORD = "Fresh-Passw0rd-123"


def _login_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    response = client.post(LOGIN_URL, json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}


def _register(client: TestClient, email: str, password: str = VALID_PASSWORD) -> dict[str, Any]:
    response = client.post(
        REGISTER_URL,
        json={"email": email, "password": password, "full_name": "New Passenger"},
    )
    assert response.status_code == 201, response.text
    return response.json()


# --------------------------------------------------------------------------- #
# Registration
# --------------------------------------------------------------------------- #


def test_register_creates_a_passenger(auth_client: TestClient) -> None:
    body = _register(auth_client, "new.passenger@example.com")
    assert body["success"] is True
    data = body["data"]
    assert data["role"] == "passenger"
    assert data["status"] == "active"
    assert data["email"] == "new.passenger@example.com"
    assert data["data_source"] == "mock_provider"


def test_register_rejects_invalid_email(auth_client: TestClient) -> None:
    response = auth_client.post(
        REGISTER_URL, json={"email": "not-an-email", "password": VALID_PASSWORD}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_register_rejects_short_password(auth_client: TestClient) -> None:
    response = auth_client.post(
        REGISTER_URL, json={"email": "shorty@example.com", "password": "short"}
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BAD_REQUEST"


def test_register_rejects_duplicate_account(auth_client: TestClient) -> None:
    response = auth_client.post(
        REGISTER_URL, json={"email": TEST_PASSENGER_EMAIL, "password": VALID_PASSWORD}
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"


def test_register_rejects_a_client_supplied_role(auth_client: TestClient) -> None:
    """Public registration can never choose a role: an extra 'role' is rejected."""
    response = auth_client.post(
        REGISTER_URL,
        json={"email": "sneaky@example.com", "password": VALID_PASSWORD, "role": "administrator"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_register_never_returns_a_password_hash(auth_client: TestClient) -> None:
    body = _register(auth_client, "no.hash@example.com")
    serialized = json.dumps(body)
    assert "password" not in serialized
    assert "$argon2" not in serialized


def test_registered_password_is_stored_only_as_a_hash(
    auth_client: TestClient, user_provider: MockUserProvider
) -> None:
    _register(auth_client, "hashed@example.com", password=VALID_PASSWORD)
    user = user_provider.get_user_by_email("hashed@example.com")
    assert user is not None
    stored = user_provider.get_password_hash(user.user_id)
    assert stored is not None
    assert stored != VALID_PASSWORD
    assert stored.startswith("$argon2id$")


# --------------------------------------------------------------------------- #
# Login
# --------------------------------------------------------------------------- #


def test_login_succeeds_and_returns_a_token(auth_client: TestClient) -> None:
    response = auth_client.post(
        LOGIN_URL, json={"email": TEST_PASSENGER_EMAIL, "password": TEST_PASSENGER_PASSWORD}
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["expires_in"] > 0
    assert data["user"]["role"] == "passenger"
    assert "password" not in json.dumps(response.json())


def test_login_with_incorrect_password_is_generic_401(auth_client: TestClient) -> None:
    response = auth_client.post(
        LOGIN_URL, json={"email": TEST_PASSENGER_EMAIL, "password": "wrong-password"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_login_with_unknown_account_matches_incorrect_password(auth_client: TestClient) -> None:
    unknown = auth_client.post(
        LOGIN_URL, json={"email": "ghost@example.com", "password": VALID_PASSWORD}
    )
    wrong = auth_client.post(
        LOGIN_URL, json={"email": TEST_PASSENGER_EMAIL, "password": "wrong-password"}
    )
    assert unknown.status_code == wrong.status_code == 401
    # Identical body so the response cannot be used to enumerate accounts.
    assert unknown.json()["message"] == wrong.json()["message"]


def test_suspended_account_cannot_log_in(auth_client: TestClient) -> None:
    response = auth_client.post(
        LOGIN_URL, json={"email": TEST_SUSPENDED_EMAIL, "password": TEST_SUSPENDED_PASSWORD}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_disabled_account_cannot_log_in(auth_client: TestClient) -> None:
    response = auth_client.post(
        LOGIN_URL, json={"email": TEST_DISABLED_EMAIL, "password": TEST_DISABLED_PASSWORD}
    )
    assert response.status_code == 403


# --------------------------------------------------------------------------- #
# Login timing equalization (S2)
#
# These tests inspect the *verification path* through instrumentation rather
# than asserting wall-clock durations: timing assertions are inherently flaky.
# ``verify_password`` is patched inside the service module to record every call
# and delegate to the real implementation, so we can prove which hash each code
# path verifies against.
# --------------------------------------------------------------------------- #


def _instrument_verify(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
    """Record every ``verify_password`` call made by :class:`AuthService`.

    Returns the mutable list of ``(password, password_hash)`` pairs the service
    verifies. The real implementation is still used, so behaviour is unchanged.
    """
    from app.core import security as security_module
    from app.services import auth_service as auth_service_module

    calls: list[tuple[str, str]] = []

    def _recording_verify(password: str, password_hash: str) -> bool:
        calls.append((password, password_hash))
        return security_module.verify_password(password, password_hash)

    monkeypatch.setattr(auth_service_module, "verify_password", _recording_verify)
    return calls


def test_unknown_user_runs_one_dummy_verification(
    user_provider: MockUserProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _instrument_verify(monkeypatch)
    service = AuthService(user_provider, get_settings())
    with pytest.raises(UnauthorizedError):
        service.login(email="ghost@example.com", password="whatever-password")
    # Exactly one verification, and it is against the fixed dummy hash, never a
    # real account's stored hash.
    assert len(calls) == 1
    assert calls[0][1] == DUMMY_PASSWORD_HASH


def test_incorrect_password_runs_one_real_verification(
    user_provider: MockUserProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _instrument_verify(monkeypatch)
    service = AuthService(user_provider, get_settings())
    with pytest.raises(UnauthorizedError):
        service.login(email=TEST_PASSENGER_EMAIL, password="wrong-password")
    # Exactly one verification, against the account's real Argon2id hash.
    assert len(calls) == 1
    verified_hash = calls[0][1]
    assert verified_hash != DUMMY_PASSWORD_HASH
    assert verified_hash.startswith("$argon2id$")


def test_unknown_user_and_incorrect_password_are_indistinguishable(
    user_provider: MockUserProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    _instrument_verify(monkeypatch)
    service = AuthService(user_provider, get_settings())
    with pytest.raises(UnauthorizedError) as unknown_exc:
        service.login(email="ghost@example.com", password="whatever-password")
    with pytest.raises(UnauthorizedError) as wrong_exc:
        service.login(email=TEST_PASSENGER_EMAIL, password="wrong-password")
    assert unknown_exc.value.message == wrong_exc.value.message
    assert unknown_exc.value.code == wrong_exc.value.code == "UNAUTHORIZED"
    assert unknown_exc.value.status_code == wrong_exc.value.status_code == 401


def test_dummy_verification_does_not_authenticate_anyone(
    user_provider: MockUserProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _instrument_verify(monkeypatch)
    service = AuthService(user_provider, get_settings())
    # Even a password that is a real account's correct password cannot login
    # through the unknown-user path: it is only ever checked against the dummy
    # hash, which matches nothing.
    with pytest.raises(UnauthorizedError):
        service.login(email="ghost@example.com", password=TEST_PASSENGER_PASSWORD)
    assert len(calls) == 1
    assert calls[0][1] == DUMMY_PASSWORD_HASH
    assert verify_password(TEST_PASSENGER_PASSWORD, DUMMY_PASSWORD_HASH) is False


def test_successful_login_performs_one_real_verification_only(
    user_provider: MockUserProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _instrument_verify(monkeypatch)
    service = AuthService(user_provider, get_settings())
    user, issued = service.login(email=TEST_PASSENGER_EMAIL, password=TEST_PASSENGER_PASSWORD)
    assert user.email == TEST_PASSENGER_EMAIL
    assert issued.access_token
    # The successful path does its own single verification and no extra dummy
    # Argon2 work is added on top of it.
    assert len(calls) == 1
    assert calls[0][1] != DUMMY_PASSWORD_HASH


def test_suspended_account_with_correct_password_is_forbidden(
    user_provider: MockUserProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _instrument_verify(monkeypatch)
    service = AuthService(user_provider, get_settings())
    with pytest.raises(ForbiddenError):
        service.login(email=TEST_SUSPENDED_EMAIL, password=TEST_SUSPENDED_PASSWORD)
    # A correct password on a non-active account is verified once against the
    # real hash, then rejected with 403 - consistent with the documented policy.
    assert len(calls) == 1
    assert calls[0][1] != DUMMY_PASSWORD_HASH


# --------------------------------------------------------------------------- #
# Token validation via GET /auth/me
# --------------------------------------------------------------------------- #


def test_me_returns_the_authenticated_profile(auth_client: TestClient) -> None:
    headers = _login_headers(auth_client, TEST_PASSENGER_EMAIL, TEST_PASSENGER_PASSWORD)
    response = auth_client.get(ME_URL, headers=headers)
    assert response.status_code == 200
    assert response.json()["data"]["email"] == TEST_PASSENGER_EMAIL


def test_me_without_a_token_returns_401(auth_client: TestClient) -> None:
    response = auth_client.get(ME_URL)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_me_with_a_malformed_token_returns_401(auth_client: TestClient) -> None:
    response = auth_client.get(ME_URL, headers={"Authorization": "Bearer not-a-jwt"})
    assert response.status_code == 401


def test_me_with_an_expired_token_returns_401(auth_client: TestClient) -> None:
    settings = get_settings()
    token, _ = create_access_token(
        subject="USR_MOCK_0003",
        role=UserRole.PASSENGER,
        settings=settings,
        expires_delta=timedelta(seconds=-5),
    )
    response = auth_client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_me_with_a_wrong_signature_returns_401(auth_client: TestClient) -> None:
    other = get_settings().model_copy(update={"jwt_secret_key": "an-attacker-secret-" + "z" * 32})
    token, _ = create_access_token(subject="USR_MOCK_0003", role=UserRole.PASSENGER, settings=other)
    response = auth_client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_me_with_an_unsigned_none_algorithm_token_returns_401(auth_client: TestClient) -> None:
    response = auth_client.get(ME_URL, headers={"Authorization": f"Bearer {_none_token()}"})
    assert response.status_code == 401


def test_me_with_a_wrong_token_type_returns_401(auth_client: TestClient) -> None:
    settings = get_settings()
    refresh = jwt.encode(
        {
            "sub": "USR_MOCK_0003",
            "role": "passenger",
            "type": "refresh",
            "iat": 0,
            "exp": 9999999999,
            "iss": settings.jwt_issuer,
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    response = auth_client.get(ME_URL, headers={"Authorization": f"Bearer {refresh}"})
    assert response.status_code == 401


def test_me_with_a_non_bearer_scheme_returns_401(auth_client: TestClient) -> None:
    response = auth_client.get(ME_URL, headers={"Authorization": "Basic abc"})
    assert response.status_code == 401


def test_me_with_an_out_of_range_datetime_claim_returns_401(auth_client: TestClient) -> None:
    """A malformed datetime claim must fail loud, not be replaced with now()."""
    settings = get_settings()
    token = jwt.encode(
        {
            "sub": "USR_MOCK_0003",
            "role": "passenger",
            "type": "access",
            "iat": 10**20,  # integer, so PyJWT accepts it; out of range for datetime
            "exp": 9999999999,
            "iss": settings.jwt_issuer,
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    response = auth_client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


# --------------------------------------------------------------------------- #
# Profile update
# --------------------------------------------------------------------------- #


def test_update_profile_changes_permitted_fields(auth_client: TestClient) -> None:
    headers = _login_headers(auth_client, TEST_PASSENGER_EMAIL, TEST_PASSENGER_PASSWORD)
    response = auth_client.patch(ME_URL, headers=headers, json={"full_name": "Renamed Passenger"})
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["full_name"] == "Renamed Passenger"
    assert data["phone"] is None  # untouched field is preserved


def test_update_profile_rejects_role_modification(auth_client: TestClient) -> None:
    headers = _login_headers(auth_client, TEST_PASSENGER_EMAIL, TEST_PASSENGER_PASSWORD)
    response = auth_client.patch(ME_URL, headers=headers, json={"role": "administrator"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_update_profile_rejects_status_modification(auth_client: TestClient) -> None:
    headers = _login_headers(auth_client, TEST_PASSENGER_EMAIL, TEST_PASSENGER_PASSWORD)
    response = auth_client.patch(ME_URL, headers=headers, json={"status": "suspended"})
    assert response.status_code == 422


def test_update_profile_requires_authentication(auth_client: TestClient) -> None:
    response = auth_client.patch(ME_URL, json={"full_name": "No Token"})
    assert response.status_code == 401


# --------------------------------------------------------------------------- #
# Change password
# --------------------------------------------------------------------------- #


def test_change_password_then_login_with_the_new_one(auth_client: TestClient) -> None:
    headers = _login_headers(auth_client, TEST_PASSENGER_EMAIL, TEST_PASSENGER_PASSWORD)
    response = auth_client.post(
        CHANGE_PASSWORD_URL,
        headers=headers,
        json={"current_password": TEST_PASSENGER_PASSWORD, "new_password": "Brand-New-Passw0rd"},
    )
    assert response.status_code == 200
    assert response.json()["data"] is None

    old = auth_client.post(
        LOGIN_URL, json={"email": TEST_PASSENGER_EMAIL, "password": TEST_PASSENGER_PASSWORD}
    )
    assert old.status_code == 401
    new = auth_client.post(
        LOGIN_URL, json={"email": TEST_PASSENGER_EMAIL, "password": "Brand-New-Passw0rd"}
    )
    assert new.status_code == 200


def test_change_password_rejects_incorrect_current_password(auth_client: TestClient) -> None:
    headers = _login_headers(auth_client, TEST_PASSENGER_EMAIL, TEST_PASSENGER_PASSWORD)
    response = auth_client.post(
        CHANGE_PASSWORD_URL,
        headers=headers,
        json={"current_password": "wrong-current", "new_password": "Brand-New-Passw0rd"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BAD_REQUEST"


def test_change_password_rejects_a_weak_new_password(auth_client: TestClient) -> None:
    headers = _login_headers(auth_client, TEST_PASSENGER_EMAIL, TEST_PASSENGER_PASSWORD)
    response = auth_client.post(
        CHANGE_PASSWORD_URL,
        headers=headers,
        json={"current_password": TEST_PASSENGER_PASSWORD, "new_password": "short"},
    )
    assert response.status_code == 400


# --------------------------------------------------------------------------- #
# Logout
# --------------------------------------------------------------------------- #


def test_logout_is_honest_about_stateless_tokens(auth_client: TestClient) -> None:
    headers = _login_headers(auth_client, TEST_PASSENGER_EMAIL, TEST_PASSENGER_PASSWORD)
    response = auth_client.post(LOGOUT_URL, headers=headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["logged_out"] is True
    assert "not stored server-side" in data["note"]


def test_logout_requires_authentication(auth_client: TestClient) -> None:
    assert auth_client.post(LOGOUT_URL).status_code == 401


# --------------------------------------------------------------------------- #
# Security regression
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "email,password",
    [
        (TEST_PASSENGER_EMAIL, TEST_PASSENGER_PASSWORD),
        (TEST_CONDUCTOR_EMAIL, TEST_CONDUCTOR_PASSWORD),
        (TEST_ADMIN_EMAIL, TEST_ADMIN_PASSWORD),
    ],
)
def test_no_password_hash_in_any_auth_response(
    auth_client: TestClient, email: str, password: str
) -> None:
    login = auth_client.post(LOGIN_URL, json={"email": email, "password": password})
    headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}
    me = auth_client.get(ME_URL, headers=headers)
    for response in (login, me):
        serialized = json.dumps(response.json())
        assert "password_hash" not in serialized
        assert "$argon2" not in serialized


def test_no_secret_value_in_error_responses(auth_client: TestClient) -> None:
    secret = get_settings().jwt_secret_key
    response = auth_client.post(
        LOGIN_URL, json={"email": TEST_PASSENGER_EMAIL, "password": "wrong-password"}
    )
    assert secret not in json.dumps(response.json())


def test_credentials_and_tokens_are_never_logged(
    auth_client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.DEBUG):
        login = auth_client.post(
            LOGIN_URL, json={"email": TEST_PASSENGER_EMAIL, "password": TEST_PASSENGER_PASSWORD}
        )
        token = login.json()["data"]["access_token"]
        auth_client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert token not in logged
    assert TEST_PASSENGER_PASSWORD not in logged


def _none_token() -> str:
    """Build an ``alg: none`` (unsigned) token to prove it is rejected."""

    def _segment(data: dict[str, object]) -> str:
        raw = json.dumps(data, separators=(",", ":")).encode()
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

    body = {
        "sub": "USR_MOCK_0001",
        "role": "administrator",
        "type": "access",
        "iat": 0,
        "exp": 9999999999,
        "iss": get_settings().jwt_issuer,
    }
    return f"{_segment({'alg': 'none', 'typ': 'JWT'})}.{_segment(body)}."


# --------------------------------------------------------------------------- #
# WWW-Authenticate challenge (S6)
#
# Endpoints that require a bearer token must answer 401 with an RFC 6750
# ``WWW-Authenticate: Bearer`` challenge. The challenge is attached only to
# authentication failures - never to 403 responses, login failures or request
# validation errors.
# --------------------------------------------------------------------------- #


def test_missing_token_returns_401_with_bearer_challenge(auth_client: TestClient) -> None:
    response = auth_client.get(ME_URL)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert response.headers.get("WWW-Authenticate") == "Bearer"


def test_invalid_token_returns_401_with_bearer_challenge(auth_client: TestClient) -> None:
    response = auth_client.get(ME_URL, headers={"Authorization": "Bearer not-a-jwt"})
    assert response.status_code == 401
    assert response.headers.get("WWW-Authenticate") == "Bearer"


def test_unsupported_scheme_returns_401_with_bearer_challenge(auth_client: TestClient) -> None:
    response = auth_client.get(ME_URL, headers={"Authorization": "Basic abc"})
    assert response.status_code == 401
    assert response.headers.get("WWW-Authenticate") == "Bearer"


def test_insufficient_role_returns_403_without_a_bearer_challenge(
    auth_client: TestClient,
) -> None:
    headers = _login_headers(auth_client, TEST_PASSENGER_EMAIL, TEST_PASSENGER_PASSWORD)
    response = auth_client.get(ADMIN_USERS_URL, headers=headers)
    # An authenticated passenger is forbidden (403), not turned into a 401.
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert "WWW-Authenticate" not in response.headers


def test_login_failure_does_not_include_a_bearer_challenge(auth_client: TestClient) -> None:
    response = auth_client.post(
        LOGIN_URL, json={"email": TEST_PASSENGER_EMAIL, "password": "wrong-password"}
    )
    assert response.status_code == 401
    assert "WWW-Authenticate" not in response.headers


def test_validation_error_does_not_include_a_bearer_challenge(auth_client: TestClient) -> None:
    response = auth_client.post(
        REGISTER_URL, json={"email": "not-an-email", "password": VALID_PASSWORD}
    )
    assert response.status_code == 422
    assert "WWW-Authenticate" not in response.headers
