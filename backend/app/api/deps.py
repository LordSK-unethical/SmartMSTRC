"""FastAPI dependency wiring.

Endpoints declare what they need (a service) and FastAPI assembles it here.
Endpoints never instantiate a provider themselves, and the providers are
resolved through their interfaces so a test (or a later PostgreSQL provider)
can replace them via ``app.dependency_overrides``.
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings, get_settings
from app.core.exceptions import BadRequestError, ForbiddenError, UnauthorizedError
from app.core.security import TokenError, decode_access_token
from app.domain.models import User, UserRole, UserStatus
from app.interfaces.depot_provider import DepotProvider
from app.interfaces.district_provider import DistrictProvider
from app.interfaces.division_provider import DivisionProvider
from app.interfaces.fare_provider import FareProvider
from app.interfaces.headcount_provider import HeadcountProvider
from app.interfaces.route_provider import RouteProvider
from app.interfaces.service_provider import ServiceProvider
from app.interfaces.stop_provider import StopProvider
from app.interfaces.user_provider import UserProvider
from app.providers.mock import (
    MockDepotProvider,
    MockDistrictProvider,
    MockDivisionProvider,
    MockFareProvider,
    MockRouteProvider,
    MockServiceProvider,
    MockStopProvider,
    MockUserProvider,
    build_seed_users,
)
from app.schemas.common import PageParams, ResponseMeta, pagination_meta
from app.services.admin_service import AdminService
from app.services.auth_service import AuthService
from app.services.depot_service import DepotService
from app.services.district_service import DistrictService
from app.services.division_service import DivisionService
from app.services.fare_service import FareService
from app.services.headcount_service import HeadcountService
from app.services.operations_service import OperationsService
from app.services.route_service import RouteService
from app.services.search_service import SearchService
from app.services.stop_service import StopService
from app.services.timetable_service import TimetableService
from app.services.user_service import UserService

# Provider instances are cheap, read-only wrappers around an immutable dataset,
# so a single shared instance per provider is safe and avoids per-request cost.
_ROUTE_PROVIDER: RouteProvider = MockRouteProvider()
_STOP_PROVIDER: StopProvider = MockStopProvider()
_SERVICE_PROVIDER: ServiceProvider = MockServiceProvider()
_FARE_PROVIDER: FareProvider = MockFareProvider()
_DEPOT_PROVIDER: DepotProvider = MockDepotProvider()
_DISTRICT_PROVIDER: DistrictProvider = MockDistrictProvider()
_DIVISION_PROVIDER: DivisionProvider = MockDivisionProvider()


def get_request_settings(request: Request) -> Settings:
    """Return the settings captured by ``create_app`` for this application.

    Reading ``app.state.settings`` (set in ``create_app``) makes a custom
    ``Settings(...)`` passed to the factory authoritative for every
    dependency and endpoint alike.
    """
    settings = getattr(request.app.state, "settings", None)
    return settings if isinstance(settings, Settings) else get_settings()


SettingsDep = Annotated[Settings, Depends(get_request_settings)]

_ReadProviders = tuple[
    RouteProvider,
    StopProvider,
    ServiceProvider,
    FareProvider,
    DepotProvider,
    DistrictProvider,
    DivisionProvider,
]

_POSTGRES_PROVIDER_CACHE: dict[str, _ReadProviders] = {}


def _postgres_providers(settings: Settings) -> _ReadProviders:
    """Build (and cache per database URL) the PostgreSQL provider set."""
    from app.database.session import get_session_factory
    from app.providers.postgres import (
        PostgresDepotProvider,
        PostgresDistrictProvider,
        PostgresDivisionProvider,
        PostgresFareProvider,
        PostgresRouteProvider,
        PostgresServiceProvider,
        PostgresStopProvider,
    )

    assert settings.database_url is not None  # validated in Settings
    cached = _POSTGRES_PROVIDER_CACHE.get(settings.database_url)
    if cached is None:
        factory = get_session_factory(settings.database_url)
        cached = (
            PostgresRouteProvider(factory),
            PostgresStopProvider(factory),
            PostgresServiceProvider(factory),
            PostgresFareProvider(factory),
            PostgresDepotProvider(factory),
            PostgresDistrictProvider(factory),
            PostgresDivisionProvider(factory),
        )
        _POSTGRES_PROVIDER_CACHE[settings.database_url] = cached
    return cached


def _read_providers(settings: Settings) -> _ReadProviders:
    if settings.data_provider == "postgres":
        return _postgres_providers(settings)
    return (
        _ROUTE_PROVIDER,
        _STOP_PROVIDER,
        _SERVICE_PROVIDER,
        _FARE_PROVIDER,
        _DEPOT_PROVIDER,
        _DISTRICT_PROVIDER,
        _DIVISION_PROVIDER,
    )


def get_route_provider(settings: SettingsDep) -> RouteProvider:
    return _read_providers(settings)[0]


def get_stop_provider(settings: SettingsDep) -> StopProvider:
    return _read_providers(settings)[1]


def get_service_provider(settings: SettingsDep) -> ServiceProvider:
    return _read_providers(settings)[2]


def get_fare_provider(settings: SettingsDep) -> FareProvider:
    return _read_providers(settings)[3]


def get_depot_provider(settings: SettingsDep) -> DepotProvider:
    return _read_providers(settings)[4]


def get_district_provider(settings: SettingsDep) -> DistrictProvider:
    return _read_providers(settings)[5]


def get_division_provider(settings: SettingsDep) -> DivisionProvider:
    return _read_providers(settings)[6]


def get_route_service(
    provider: Annotated[RouteProvider, Depends(get_route_provider)],
) -> RouteService:
    return RouteService(provider)


def get_stop_service(
    provider: Annotated[StopProvider, Depends(get_stop_provider)],
) -> StopService:
    return StopService(provider)


def get_search_service(
    route_provider: Annotated[RouteProvider, Depends(get_route_provider)],
    stop_provider: Annotated[StopProvider, Depends(get_stop_provider)],
    service_provider: Annotated[ServiceProvider, Depends(get_service_provider)],
) -> SearchService:
    return SearchService(route_provider, stop_provider, service_provider)


def get_timetable_service(
    service_provider: Annotated[ServiceProvider, Depends(get_service_provider)],
    route_provider: Annotated[RouteProvider, Depends(get_route_provider)],
) -> TimetableService:
    return TimetableService(service_provider, route_provider)


def get_fare_service(
    provider: Annotated[FareProvider, Depends(get_fare_provider)],
) -> FareService:
    return FareService(provider)


def get_headcount_provider() -> HeadcountProvider:
    """Return the headcount provider for this milestone: the dummy provider.

    The dummy provider is used in both mock and PostgreSQL modes until a real
    provider exists. When it does, this function is the single place that
    selects it (e.g. by ``settings.data_provider``), mirroring
    :func:`_read_providers`; endpoints and services stay unchanged.
    """
    from app.providers.dummy import DummyHeadcountProvider

    return DummyHeadcountProvider()


def get_headcount_service(
    provider: Annotated[HeadcountProvider, Depends(get_headcount_provider)],
    route_provider: Annotated[RouteProvider, Depends(get_route_provider)],
) -> HeadcountService:
    return HeadcountService(provider, routes=route_provider)


def get_depot_service(
    provider: Annotated[DepotProvider, Depends(get_depot_provider)],
) -> DepotService:
    return DepotService(provider)


def get_district_service(
    provider: Annotated[DistrictProvider, Depends(get_district_provider)],
    route_provider: Annotated[RouteProvider, Depends(get_route_provider)],
    depot_provider: Annotated[DepotProvider, Depends(get_depot_provider)],
) -> DistrictService:
    return DistrictService(
        provider,
        route_provider=route_provider,
        depot_provider=depot_provider,
    )


def get_division_service(
    provider: Annotated[DivisionProvider, Depends(get_division_provider)],
    depot_provider: Annotated[DepotProvider, Depends(get_depot_provider)],
) -> DivisionService:
    return DivisionService(provider, depot_provider=depot_provider)


# --- Stage 3: users, authentication and administration -------------------- #
#
# Unlike the read-only dataset providers, the user provider holds mutable state
# (registrations, password changes). A single process-wide instance is required
# so that a registration in one request is visible in the next. Tests never rely
# on this singleton: they override ``get_user_provider`` with a fresh, isolated
# ``MockUserProvider`` so no state leaks between tests.
_USER_PROVIDER: UserProvider | None = None
_USER_PROVIDER_KEY: tuple[str, str | None] | None = None


def _validate_seed_password(settings: Settings) -> None:
    """Refuse a seed administrator whose password violates the policy.

    Development-only path (the settings model already rejects seed settings
    outside local environments). The offending value is never included.
    """
    from app.core.security import PasswordPolicyError, validate_password

    if settings.seed_admin_password:
        try:
            validate_password(settings.seed_admin_password, settings=settings)
        except PasswordPolicyError as exc:
            raise RuntimeError(f"Seed administrator password rejected: {exc}") from exc


def get_user_provider(settings: SettingsDep) -> UserProvider:
    """Return the process-wide user provider for the selected backend.

    ``mock`` builds the in-memory provider (seeded only when both seed
    settings are configured); ``postgres`` builds the SQLAlchemy provider
    bound to ``database_url`` and seeds the development administrator if
    configured and absent. The cached instance is keyed by
    ``(data_provider, database_url)`` so a different settings object never
    silently reuses a provider built from other settings.
    """
    global _USER_PROVIDER, _USER_PROVIDER_KEY
    key = (settings.data_provider, settings.database_url)
    if _USER_PROVIDER is None or key != _USER_PROVIDER_KEY:
        _validate_seed_password(settings)
        if settings.data_provider == "postgres":
            from app.database.session import get_session_factory
            from app.providers.postgres import PostgresUserProvider

            assert settings.database_url is not None  # validated in Settings
            provider = PostgresUserProvider(get_session_factory(settings.database_url))
            _ensure_postgres_seed_admin(provider, settings)
            _USER_PROVIDER = provider
        else:
            _USER_PROVIDER = MockUserProvider(
                seed=build_seed_users(
                    admin_email=settings.seed_admin_email,
                    admin_password=settings.seed_admin_password,
                )
            )
        _USER_PROVIDER_KEY = key
    return _USER_PROVIDER


def _ensure_postgres_seed_admin(provider: UserProvider, settings: Settings) -> None:
    """Create the configured development administrator in PostgreSQL if absent."""
    from app.core.security import hash_password
    from app.domain.models import UserRole, UserStatus
    from app.interfaces.user_provider import DuplicateUserError

    if not (settings.seed_admin_email and settings.seed_admin_password):
        return
    if provider.get_user_by_email(settings.seed_admin_email) is not None:
        return
    with contextlib.suppress(DuplicateUserError):  # race with another worker
        provider.create_user(
            email=settings.seed_admin_email,
            full_name="Development Administrator",
            phone=None,
            password_hash=hash_password(settings.seed_admin_password),
            role=UserRole.ADMINISTRATOR,
            status=UserStatus.ACTIVE,
        )


def get_auth_service(
    provider: Annotated[UserProvider, Depends(get_user_provider)],
    settings: SettingsDep,
) -> AuthService:
    return AuthService(provider, settings)


def get_user_service(
    provider: Annotated[UserProvider, Depends(get_user_provider)],
    settings: SettingsDep,
) -> UserService:
    return UserService(provider, settings)


def get_admin_service(
    provider: Annotated[UserProvider, Depends(get_user_provider)],
) -> AdminService:
    return AdminService(provider)


def get_operations_service(
    settings: SettingsDep,
    route_provider: Annotated[RouteProvider, Depends(get_route_provider)],
    fare_provider: Annotated[FareProvider, Depends(get_fare_provider)],
) -> OperationsService:
    """Build the operations service, or a 503-raising one in mock mode."""
    if settings.data_provider != "postgres":
        return OperationsService()
    from app.database.session import get_session_factory
    from app.providers.postgres.operations_provider import (
        PostgresOccupancyProvider,
        PostgresTicketProvider,
        PostgresTripProvider,
    )

    assert settings.database_url is not None  # validated in Settings
    factory = get_session_factory(settings.database_url)
    return OperationsService(
        trips=PostgresTripProvider(factory),
        tickets=PostgresTicketProvider(factory),
        occupancy=PostgresOccupancyProvider(factory),
        routes=route_provider,
        fares=fare_provider,
    )


def get_page_params(
    settings: SettingsDep,
    page: Annotated[int, Query(ge=1, description="Page number (1-based).")] = 1,
    limit: Annotated[
        int | None,
        Query(ge=1, description="Items per page. Defaults to the server default."),
    ] = None,
) -> PageParams:
    """Validate and normalize ``page``/``limit`` query parameters."""
    page_size = limit if limit is not None else settings.default_page_size
    if page_size > settings.max_page_size:
        raise BadRequestError(
            f"'limit' must be less than or equal to {settings.max_page_size}.",
            details={"limit": page_size, "max_limit": settings.max_page_size},
        )
    return PageParams(page=page, limit=page_size)


def data_meta(request: Request, settings: Settings) -> ResponseMeta:
    """Build response metadata for a single-object response."""
    return ResponseMeta(
        request_id=getattr(request.state, "request_id", None),
        data_source=settings.effective_data_source,
    )


def paginated_meta(
    request: Request, settings: Settings, params: PageParams, total: int
) -> ResponseMeta:
    """Build response metadata for a paginated collection response."""
    return ResponseMeta(
        request_id=getattr(request.state, "request_id", None),
        pagination=pagination_meta(params.page, params.limit, total),
        data_source=settings.effective_data_source,
    )


# --- Authentication and authorization dependencies ------------------------ #
#
# All token validation and role checking is centralized here so endpoints never
# repeat (or diverge on) security logic. Missing/invalid credentials raise 401;
# an authenticated caller without the required role raises 403.

_bearer_scheme = HTTPBearer(
    auto_error=False,
    description="JWT access token issued by POST /api/v1/auth/login.",
)

#: RFC 6750 challenge sent on 401 responses from endpoints that require a bearer
#: token. It is attached only to authentication failures raised here, so login
#: failures and 403 (insufficient role) responses stay unchanged.
_BEARER_CHALLENGE: dict[str, str] = {"WWW-Authenticate": "Bearer"}


def get_access_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
) -> str:
    """Return the raw bearer token, or raise a structured 401."""
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError(
            "Authentication credentials were not provided.", headers=_BEARER_CHALLENGE
        )
    if credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Unsupported authentication scheme.", headers=_BEARER_CHALLENGE)
    return credentials.credentials


def get_current_user(
    token: Annotated[str, Depends(get_access_token)],
    provider: Annotated[UserProvider, Depends(get_user_provider)],
    settings: SettingsDep,
) -> User:
    """Validate the bearer token and return the authenticated, active user."""
    try:
        claims = decode_access_token(token, settings=settings)
    except TokenError as exc:
        raise UnauthorizedError(str(exc), headers=_BEARER_CHALLENGE) from exc

    user = provider.get_user(claims.subject)
    if user is None:
        raise UnauthorizedError("Authentication token is invalid.", headers=_BEARER_CHALLENGE)
    if user.status is not UserStatus.ACTIVE:
        raise ForbiddenError("This account is not active.")
    return user


#: Type alias for endpoints that need the authenticated user.
CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: UserRole) -> Callable[[User], User]:
    """Return a dependency that admits only the given roles.

    Authentication is resolved first (401 when missing/invalid); a caller who is
    authenticated but does not hold one of ``roles`` gets 403.
    """
    allowed = frozenset(roles)

    def _dependency(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role not in allowed:
            raise ForbiddenError("You do not have permission to access this resource.")
        return user

    return _dependency


#: Named guards requested by the specification.
require_authenticated_user = get_current_user
require_passenger = require_roles(UserRole.PASSENGER)
require_conductor = require_roles(UserRole.CONDUCTOR)
require_administrator = require_roles(UserRole.ADMINISTRATOR)

#: Alias for administrator-only endpoints.
AdminUser = Annotated[User, Depends(require_administrator)]
