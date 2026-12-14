"""Application entry point.

The ASGI application is importable as ``app.main:app`` and can be started with::

    uvicorn app.main:app --reload

:func:`create_app` builds the application so tests can construct isolated
instances with custom settings.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import Settings, get_settings
from app.core.logging import get_logger, setup_logging
from app.middleware.error_handling import register_exception_handlers
from app.middleware.request_logging import RequestLoggingMiddleware
from app.schemas.common import RootInfo, SuccessResponse

logger = get_logger(__name__)

DESCRIPTION = """
Smart MSRTC backend API.

Stage 1 provides the infrastructure foundation: configuration, logging,
standard responses, error handling, request logging, CORS, API versioning and
health/monitoring endpoints.

Stage 2 adds the core business APIs: routes (with ordered stop sequences and
derived geometry), stops and location search, journey search and observed
services and fares.

The business APIs are served from an in-process **mock provider** while the
PostgreSQL integration is developed separately, so data returned through these
endpoints is mock data and must not be treated as verified real MSRTC
information. Metadata on each response identifies the data source.
""".strip()


def _configure_cors(app: FastAPI, settings: Settings) -> None:
    """Attach the CORS middleware using configured origins.

    Wildcard origins are never combined with credentials; if ``*`` is
    configured, credentials are disabled to stay safe.
    """
    origins = settings.cors_origins_list
    allow_credentials = "*" not in origins
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure a FastAPI application instance."""
    settings = settings or get_settings()
    setup_logging(settings.log_level.value)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=DESCRIPTION,
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url="/redoc" if settings.docs_enabled else None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
    )

    # Keep the resolved settings accessible to handlers and future dependencies.
    app.state.settings = settings

    register_exception_handlers(app, settings)
    _configure_cors(app, settings)
    app.add_middleware(RequestLoggingMiddleware, settings=settings)

    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.get(
        "/",
        response_model=SuccessResponse[RootInfo],
        tags=["root"],
        summary="Project identity",
        description="Return basic identity information about the Smart MSRTC backend.",
    )
    def root() -> SuccessResponse[RootInfo]:
        return SuccessResponse(
            message=f"{settings.app_name} backend is running",
            data=RootInfo(
                name=settings.app_name,
                version=settings.app_version,
                environment=settings.environment.value,
                api_prefix=settings.api_v1_prefix,
                docs_url="/docs" if settings.docs_enabled else None,
            ),
        )

    logger.info(
        "application configured name=%s version=%s environment=%s",
        settings.app_name,
        settings.app_version,
        settings.environment.value,
    )
    return app


app = create_app()
