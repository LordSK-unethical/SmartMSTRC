"""Centralized application configuration.

Every configurable value lives in :class:`Settings`. It is read once from
environment variables (and an optional local ``.env`` file) and cached, so the
rest of the codebase never needs to touch ``os.environ`` directly.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

#: Signing algorithms accepted for JWT access tokens. ``none`` is never allowed
#: so an unsigned token can never be accepted.
ALLOWED_JWT_ALGORITHMS: frozenset[str] = frozenset({"HS256", "HS384", "HS512"})

#: Development-only placeholder for ``jwt_secret_key``. Startup refuses to use it
#: in any non-local environment (``staging``/``production``); it is accepted only
#: for local development convenience.
DEV_JWT_SECRET_DEFAULT = "dev-only-insecure-secret-change-me-not-for-production"

#: Minimum length required for a JWT signing secret outside local development.
MIN_JWT_SECRET_LENGTH = 32


class Environment(StrEnum):
    """Supported deployment environments."""

    LOCAL = "local"
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


#: Environments treated as local development, where convenient (insecure)
#: defaults are tolerated. Every other environment is "non-local" and must be
#: configured securely.
LOCAL_ENVIRONMENTS: frozenset[Environment] = frozenset({Environment.LOCAL, Environment.DEVELOPMENT})


class LogLevel(StrEnum):
    """Supported logging levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class Settings(BaseSettings):
    """Strongly typed application settings.

    Values are loaded from environment variables (case-insensitive) and can be
    overridden by a local ``.env`` file. Unknown settings are **rejected**: an
    unrecognised key in the ``.env`` file (or an unexpected explicit keyword)
    fails validation instead of being silently ignored, so a mistyped setting
    name cannot go unnoticed. Arbitrary, unrelated process environment
    variables are still tolerated (they are simply not settings).

    Validation error messages never include field values, so a rejected secret
    can never be echoed back in an error or log line.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="forbid",
        hide_input_in_errors=True,
    )

    app_name: str = "Smart MSRTC"
    app_version: str = "1.0.0"
    environment: Environment = Environment.LOCAL
    debug: bool = False

    # Prefix used by every versioned business endpoint, e.g. ``/api/v1``.
    api_v1_prefix: str = "/api/v1"

    # Comma separated list of allowed frontend origins.
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    log_level: LogLevel = LogLevel.INFO

    # Response header used to correlate a request with its log entries.
    request_id_header: str = "X-Request-ID"

    # When unset, interactive docs (/docs, /redoc, /openapi.json) are enabled for
    # local development and disabled for staging/production. Set an explicit
    # value to override (e.g. DOCS_ENABLED=false locally, or true behind an
    # internal network in staging).
    docs_enabled: bool = True

    # --- Stage 2: business API limits -------------------------------------
    # Default and maximum page size accepted by collection endpoints.
    default_page_size: int = Field(default=20, gt=0)
    max_page_size: int = Field(default=100, gt=0)
    # Upper bound on the number of journey matches returned by the search API.
    search_max_results: int = Field(default=50, gt=0)
    # Label reported in ``meta.data_source`` so clients can tell that the
    # currently served data comes from a mock provider and not the database.
    data_source: str = "mock"

    # --- Phase 4: provider selection ---------------------------------------
    # Which provider implementation backs the interfaces: ``mock`` (in-process,
    # development/tests, default) or ``postgres`` (SQLAlchemy/PostgreSQL).
    data_provider: str = "mock"
    # PostgreSQL connection URL (e.g. postgresql+psycopg://user:pass@host/db).
    # Required when data_provider="postgres"; never logged, never committed.
    database_url: str | None = None

    # --- Stage 3: authentication ------------------------------------------
    # HMAC signing secret for JWT access tokens. The development default is a
    # clearly-labelled placeholder accepted only for local development; any
    # non-local environment (staging/production) rejects it unless a strong,
    # unique value is supplied through the environment.
    jwt_secret_key: str = DEV_JWT_SECRET_DEFAULT
    # Explicit signing algorithm. The application never trusts an algorithm
    # claimed by an untrusted token; it always verifies against this value.
    jwt_algorithm: str = "HS256"
    # Access tokens are intentionally short lived. Configurable per environment.
    access_token_expire_minutes: int = Field(default=30, gt=0)
    # Token issuer claim. Included in issued tokens and validated on decode.
    jwt_issuer: str = "smart-msrtc"
    # Password policy. Applied before hashing and documented so it can change.
    password_min_length: int = Field(default=8, ge=1)
    password_max_length: int = Field(default=128, ge=8)
    # Development-only seed administrator, read from the environment. When both
    # values are unset no seed account is created. Refused outside local
    # development: the application refuses to start if either is set while the
    # environment is staging or production.
    seed_admin_email: str | None = None
    seed_admin_password: str | None = None

    @field_validator("api_v1_prefix")
    @classmethod
    def _validate_api_prefix(cls, value: str) -> str:
        """Ensure the API prefix is an absolute, normalized path."""
        if not value.startswith("/"):
            raise ValueError("api_v1_prefix must start with '/'")
        return value.rstrip("/") or "/"

    @field_validator("request_id_header")
    @classmethod
    def _validate_request_id_header(cls, value: str) -> str:
        """Ensure the request id header name is not blank."""
        if not value.strip():
            raise ValueError("request_id_header must not be empty")
        return value.strip()

    @field_validator("jwt_secret_key")
    @classmethod
    def _validate_jwt_secret_key(cls, value: str) -> str:
        """Reject an empty signing secret."""
        if not value.strip():
            raise ValueError("jwt_secret_key must not be empty")
        return value

    @field_validator("jwt_algorithm")
    @classmethod
    def _validate_jwt_algorithm(cls, value: str) -> str:
        """Restrict the signing algorithm to a vetted allow-list."""
        normalized = value.strip().upper()
        if normalized not in ALLOWED_JWT_ALGORITHMS:
            allowed = ", ".join(sorted(ALLOWED_JWT_ALGORITHMS))
            raise ValueError(f"jwt_algorithm must be one of: {allowed}")
        return normalized

    @model_validator(mode="after")
    def _apply_docs_default(self) -> Settings:
        """Default interactive docs to the environment's safe value.

        Interactive API documentation is convenient locally but should not be
        exposed by default in staging or production. An explicit ``DOCS_ENABLED``
        value always wins, so it remains possible to enable or disable docs
        deliberately in any environment.
        """
        if "docs_enabled" not in self.model_fields_set:
            self.docs_enabled = self.is_local_environment
        return self

    @field_validator("data_provider")
    @classmethod
    def _validate_data_provider(cls, value: str) -> str:
        normalized = value.strip().casefold()
        if normalized not in ("mock", "postgres"):
            raise ValueError("data_provider must be one of: mock, postgres")
        return normalized

    @model_validator(mode="after")
    def _validate_provider_configuration(self) -> Settings:
        """The postgres provider is unusable without a database URL."""
        if self.data_provider == "postgres" and not (self.database_url or "").strip():
            raise ValueError("database_url must be set when data_provider is 'postgres'")
        return self

    @model_validator(mode="after")
    def _validate_security_configuration(self) -> Settings:
        """Enforce a coherent password policy and reject insecure non-local setups.

        Local development (``local``/``development``) keeps convenient defaults.
        Every other environment (``staging`` and ``production``) must be
        configured securely: the development secret is refused, the signing
        secret must be sufficiently strong, and development seed credentials are
        not allowed. Error messages never contain the offending value.
        """
        if self.password_max_length < self.password_min_length:
            raise ValueError(
                "password_max_length must be greater than or equal to password_min_length"
            )
        if self.is_local_environment:
            return self
        if self.jwt_secret_key == DEV_JWT_SECRET_DEFAULT:
            raise ValueError(
                "jwt_secret_key must not be the development default outside local "
                "development (set a unique secret for staging/production)"
            )
        if len(self.jwt_secret_key) < MIN_JWT_SECRET_LENGTH:
            raise ValueError(
                f"jwt_secret_key must be at least {MIN_JWT_SECRET_LENGTH} characters "
                "outside local development"
            )
        if self.seed_admin_email or self.seed_admin_password:
            raise ValueError(
                "seed_admin_email / seed_admin_password must not be set outside local development"
            )
        return self

    @property
    def effective_data_source(self) -> str:
        """``meta.data_source`` label for the currently selected provider.

        An explicitly configured ``data_source`` always wins; otherwise the
        label follows ``data_provider`` so responses never mislabel the
        postgres-backed dataset as mock (or vice versa).
        """
        if "data_source" in self.model_fields_set:
            return self.data_source
        return "database" if self.data_provider == "postgres" else "mock"

    @property
    def cors_origins_list(self) -> list[str]:
        """Return CORS origins as a clean list of strings."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_local_environment(self) -> bool:
        """True for local development environments (``local``/``development``)."""
        return self.environment in LOCAL_ENVIRONMENTS

    @property
    def is_non_local(self) -> bool:
        """True for any environment that must be configured securely."""
        return not self.is_local_environment

    @property
    def is_production(self) -> bool:
        """True when the application runs in the production environment."""
        return self.environment is Environment.PRODUCTION


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings instance.

    The cache keeps configuration loading cheap while still allowing tests to
    override values through environment variables before the first call.
    """
    return Settings()
