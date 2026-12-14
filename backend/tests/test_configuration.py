"""Tests for configuration loading, overrides and validation."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.core.config import Environment, LogLevel, Settings, get_settings
from pydantic import ValidationError

#: A clearly-fake but sufficiently long secret for non-local configuration.
STRONG_SECRET = "a-strong-test-secret-value-of-32+chars"


def test_default_configuration_loads() -> None:
    settings = Settings(_env_file=None)

    assert settings.app_name == "Smart MSRTC"
    assert settings.app_version == "1.0.0"
    assert settings.environment is Environment.LOCAL
    assert settings.debug is False
    assert settings.api_v1_prefix == "/api/v1"
    assert settings.log_level is LogLevel.INFO
    assert settings.cors_origins_list == [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    assert settings.docs_enabled is True


def test_missing_optional_variables_do_not_crash() -> None:
    """An empty environment must fall back to safe defaults."""
    settings = Settings(_env_file=None)
    assert settings.app_name


def test_environment_variables_override_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_NAME", "Override Name")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("API_V1_PREFIX", "/api/v2")
    monkeypatch.setenv("CORS_ORIGINS", "https://a.example, https://b.example")
    monkeypatch.setenv("DEBUG", "true")

    settings = Settings(_env_file=None)

    assert settings.app_name == "Override Name"
    assert settings.log_level is LogLevel.DEBUG
    assert settings.api_v1_prefix == "/api/v2"
    assert settings.cors_origins_list == ["https://a.example", "https://b.example"]
    assert settings.debug is True


def test_invalid_log_level_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "VERBOSE")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_invalid_environment_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "galaxy")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_invalid_api_prefix_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("API_V1_PREFIX", "api/v1")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_get_settings_is_cached() -> None:
    get_settings.cache_clear()
    assert get_settings() is get_settings()
    get_settings.cache_clear()


# --------------------------------------------------------------------------- #
# Unknown settings fail validation (config typos are not silently ignored)
# --------------------------------------------------------------------------- #


def test_unknown_setting_in_env_file_fails_validation(tmp_path: Path) -> None:
    """A mistyped key in the environment file must not be silently ignored."""
    env_file = tmp_path / ".env"
    env_file.write_text("APP_NAME=Fine\nDOCS_ENABLEDD=true\n", encoding="utf-8")
    with pytest.raises(ValidationError):
        Settings(_env_file=str(env_file))


def test_known_settings_in_env_file_still_load(tmp_path: Path) -> None:
    """Valid documented settings must keep working under strict validation."""
    env_file = tmp_path / ".env"
    env_file.write_text("APP_NAME=From File\nDEBUG=true\n", encoding="utf-8")
    settings = Settings(_env_file=str(env_file))
    assert settings.app_name == "From File"
    assert settings.debug is True


def test_unknown_explicit_setting_keyword_fails_validation() -> None:
    """An unexpected explicit keyword is rejected rather than discarded."""
    unknown: dict[str, object] = {"not_a_real_setting": True}
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **unknown)  # type: ignore[arg-type]


# --------------------------------------------------------------------------- #
# Interactive documentation availability
# --------------------------------------------------------------------------- #


def test_docs_enabled_by_default_in_local_development() -> None:
    assert Settings(_env_file=None).docs_enabled is True
    assert Settings(_env_file=None, environment=Environment.DEVELOPMENT).docs_enabled is True


def test_docs_disabled_by_default_in_staging_and_production() -> None:
    staging = Settings(
        _env_file=None, environment=Environment.STAGING, jwt_secret_key=STRONG_SECRET
    )
    production = Settings(
        _env_file=None, environment=Environment.PRODUCTION, jwt_secret_key=STRONG_SECRET
    )
    assert staging.docs_enabled is False
    assert production.docs_enabled is False


def test_docs_can_be_enabled_explicitly_in_non_local_environment() -> None:
    staging = Settings(
        _env_file=None,
        environment=Environment.STAGING,
        jwt_secret_key=STRONG_SECRET,
        docs_enabled=True,
    )
    assert staging.docs_enabled is True


def test_docs_can_be_disabled_explicitly_locally() -> None:
    assert Settings(_env_file=None, docs_enabled=False).docs_enabled is False
