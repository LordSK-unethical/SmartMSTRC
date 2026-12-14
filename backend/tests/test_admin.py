"""Phase 9 tests: administration endpoints and authorization.

All tests use ``auth_client`` (isolated mock user provider) and log in as the
seeded test administrator unless the test is specifically about denied access.
"""

from __future__ import annotations

import json
import logging

import pytest
from app.domain.models import UserRole, UserStatus
from app.providers.mock import MockUserProvider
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
)

USERS_URL = "/api/v1/admin/users"
DASHBOARD_URL = "/api/v1/admin/dashboard"
LOGIN_URL = "/api/v1/auth/login"

ADMIN_ID = "USR_MOCK_0001"
CONDUCTOR_ID = "USR_MOCK_0002"
PASSENGER_ID = "USR_MOCK_0003"
SUSPENDED_ID = "USR_MOCK_0004"
DISABLED_ID = "USR_MOCK_0005"


def _admin_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        LOGIN_URL, json={"email": TEST_ADMIN_EMAIL, "password": TEST_ADMIN_PASSWORD}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}


def _passenger_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        LOGIN_URL, json={"email": TEST_PASSENGER_EMAIL, "password": TEST_PASSENGER_PASSWORD}
    )
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}


def _conductor_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        LOGIN_URL, json={"email": TEST_CONDUCTOR_EMAIL, "password": TEST_CONDUCTOR_PASSWORD}
    )
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}


# --------------------------------------------------------------------------- #
# Authorization
# --------------------------------------------------------------------------- #


def test_admin_endpoints_require_authentication(auth_client: TestClient) -> None:
    assert auth_client.get(USERS_URL).status_code == 401
    assert auth_client.get(DASHBOARD_URL).status_code == 401


def test_passenger_cannot_access_admin_endpoints(auth_client: TestClient) -> None:
    headers = _passenger_headers(auth_client)
    assert auth_client.get(USERS_URL, headers=headers).status_code == 403
    assert auth_client.get(DASHBOARD_URL, headers=headers).status_code == 403


def test_conductor_cannot_access_admin_endpoints(auth_client: TestClient) -> None:
    headers = _conductor_headers(auth_client)
    response = auth_client.get(USERS_URL, headers=headers)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_administrator_can_access_admin_endpoints(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    assert auth_client.get(USERS_URL, headers=headers).status_code == 200
    assert auth_client.get(DASHBOARD_URL, headers=headers).status_code == 200


# --------------------------------------------------------------------------- #
# Listing and detail
# --------------------------------------------------------------------------- #


def test_list_users_returns_all_seeded_accounts(auth_client: TestClient) -> None:
    response = auth_client.get(USERS_URL, headers=_admin_headers(auth_client))
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["pagination"]["total"] == 5
    assert len(body["data"]) == 5
    assert "password" not in json.dumps(body)


def test_list_users_pagination(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.get(USERS_URL, headers=headers, params={"page": 1, "limit": 2})
    body = response.json()
    assert len(body["data"]) == 2
    pagination = body["meta"]["pagination"]
    assert pagination["page"] == 1
    assert pagination["page_size"] == 2
    assert pagination["total"] == 5
    assert pagination["total_pages"] == 3


def test_list_users_search_by_name(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.get(USERS_URL, headers=headers, params={"search": "Conductor"})
    body = response.json()
    assert body["meta"]["pagination"]["total"] == 1
    assert body["data"][0]["email"] == TEST_CONDUCTOR_EMAIL


def test_list_users_filter_by_role(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.get(USERS_URL, headers=headers, params={"role": "passenger"})
    assert response.json()["meta"]["pagination"]["total"] == 3


def test_list_users_filter_by_status(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.get(USERS_URL, headers=headers, params={"status": "active"})
    assert response.json()["meta"]["pagination"]["total"] == 3


def test_get_user_detail(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.get(f"{USERS_URL}/{PASSENGER_ID}", headers=headers)
    assert response.status_code == 200
    assert response.json()["data"]["email"] == TEST_PASSENGER_EMAIL


def test_get_unknown_user_returns_404(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.get(f"{USERS_URL}/USR_DOES_NOT_EXIST", headers=headers)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESOURCE_NOT_FOUND"


# --------------------------------------------------------------------------- #
# Updates
# --------------------------------------------------------------------------- #


def test_update_user_profile(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.patch(
        f"{USERS_URL}/{CONDUCTOR_ID}", headers=headers, json={"full_name": "Renamed Conductor"}
    )
    assert response.status_code == 200
    assert response.json()["data"]["full_name"] == "Renamed Conductor"


def test_update_user_rejects_mass_assignment(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.patch(
        f"{USERS_URL}/{CONDUCTOR_ID}", headers=headers, json={"role": "administrator"}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_update_unknown_user_returns_404(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.patch(
        f"{USERS_URL}/USR_DOES_NOT_EXIST", headers=headers, json={"full_name": "Nobody"}
    )
    assert response.status_code == 404


# --------------------------------------------------------------------------- #
# Account status
# --------------------------------------------------------------------------- #


def test_suspend_account_then_login_is_refused(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.patch(
        f"{USERS_URL}/{PASSENGER_ID}/status", headers=headers, json={"status": "suspended"}
    )
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "suspended"

    login = auth_client.post(
        LOGIN_URL, json={"email": TEST_PASSENGER_EMAIL, "password": TEST_PASSENGER_PASSWORD}
    )
    assert login.status_code == 403


def test_disabled_account_cannot_log_in(auth_client: TestClient) -> None:
    login = auth_client.post(
        LOGIN_URL, json={"email": TEST_DISABLED_EMAIL, "password": TEST_DISABLED_PASSWORD}
    )
    assert login.status_code == 403


def test_reactivating_an_account_restores_login(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    auth_client.patch(
        f"{USERS_URL}/{SUSPENDED_ID}/status", headers=headers, json={"status": "active"}
    )
    login = auth_client.post(
        LOGIN_URL, json={"email": TEST_SUSPENDED_EMAIL, "password": "Suspended-Test-Passw0rd!"}
    )
    assert login.status_code == 200


def test_change_status_rejects_invalid_value(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.patch(
        f"{USERS_URL}/{PASSENGER_ID}/status", headers=headers, json={"status": "banished"}
    )
    assert response.status_code == 422


# --------------------------------------------------------------------------- #
# Roles
# --------------------------------------------------------------------------- #


def test_assign_conductor_role(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.patch(
        f"{USERS_URL}/{PASSENGER_ID}/role", headers=headers, json={"role": "conductor"}
    )
    assert response.status_code == 200
    assert response.json()["data"]["role"] == "conductor"


def test_role_assignment_rejects_invalid_role(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.patch(
        f"{USERS_URL}/{PASSENGER_ID}/role", headers=headers, json={"role": "superuser"}
    )
    assert response.status_code == 422


def test_demoting_the_last_administrator_is_refused(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.patch(
        f"{USERS_URL}/{ADMIN_ID}/role", headers=headers, json={"role": "passenger"}
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BAD_REQUEST"


def test_disabling_the_last_administrator_is_refused(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    response = auth_client.patch(
        f"{USERS_URL}/{ADMIN_ID}/status", headers=headers, json={"status": "disabled"}
    )
    assert response.status_code == 400


def test_last_administrator_is_protected_only_while_it_is_the_last(
    auth_client: TestClient,
) -> None:
    admin_headers = _admin_headers(auth_client)
    # Promote a second administrator...
    promoted = auth_client.patch(
        f"{USERS_URL}/{PASSENGER_ID}/role", headers=admin_headers, json={"role": "administrator"}
    )
    assert promoted.status_code == 200

    # ...so the original can now be demoted by the newly promoted administrator.
    new_admin_headers = _passenger_headers(auth_client)
    demoted = auth_client.patch(
        f"{USERS_URL}/{ADMIN_ID}/role", headers=new_admin_headers, json={"role": "passenger"}
    )
    assert demoted.status_code == 200

    # Only one active administrator remains, so demoting it is refused.
    refused = auth_client.patch(
        f"{USERS_URL}/{PASSENGER_ID}/role", headers=new_admin_headers, json={"role": "conductor"}
    )
    assert refused.status_code == 400


# --------------------------------------------------------------------------- #
# Dashboard
# --------------------------------------------------------------------------- #


def test_dashboard_reports_mock_provider_counts(auth_client: TestClient) -> None:
    response = auth_client.get(DASHBOARD_URL, headers=_admin_headers(auth_client))
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["total_users"] == 5
    assert data["by_role"] == {"passenger": 3, "conductor": 1, "administrator": 1}
    assert data["by_status"] == {"active": 3, "suspended": 1, "disabled": 1}
    assert data["data_source"] == "mock_provider"
    assert "mock" in data["note"]


# --------------------------------------------------------------------------- #
# Audit logging and hash exposure
# --------------------------------------------------------------------------- #


def test_admin_action_is_audited_without_secrets(
    auth_client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO):
        headers = _admin_headers(auth_client)
        auth_client.patch(
            f"{USERS_URL}/{CONDUCTOR_ID}",
            headers=headers,
            json={"full_name": "Audited Conductor"},
        )
    audit_lines = [r.getMessage() for r in caplog.records if r.name == "app.audit"]
    assert any("action=update_user" in line and CONDUCTOR_ID in line for line in audit_lines)
    joined = "\n".join(audit_lines)
    assert "password" not in joined.lower()
    assert "bearer " not in joined.lower()


def test_admin_responses_never_contain_a_password_hash(
    auth_client: TestClient, user_provider: MockUserProvider
) -> None:
    headers = _admin_headers(auth_client)
    body = auth_client.get(USERS_URL, headers=headers).json()
    serialized = json.dumps(body)
    assert "password_hash" not in serialized
    assert "$argon2" not in serialized

    user = user_provider.get_user(CONDUCTOR_ID)
    assert user is not None
    assert user.role is UserRole.CONDUCTOR
    stored = user_provider.get_password_hash(CONDUCTOR_ID)
    assert stored is not None
    assert stored.startswith("$argon2id$")


def test_admin_status_values_are_well_defined() -> None:
    assert {status.value for status in UserStatus} == {"active", "suspended", "disabled"}
