"""Request logging middleware.

Records the method, path, status code and processing time of every request and
makes sure a request id is available for correlation:

* reuses a safe incoming request id header when present, otherwise generates a
  new UUID;
* stores it in a context variable so application log lines carry it;
* returns it in the configured response header.

Query parameters are logged, but sensitive values are redacted first.
"""

from __future__ import annotations

import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from app.core.config import Settings, get_settings
from app.core.logging import get_logger, request_id_ctx
from app.core.security import redact_mapping

logger = get_logger("app.request")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log every request and attach a request id to the response."""

    def __init__(self, app: ASGIApp, settings: Settings | None = None) -> None:
        super().__init__(app)
        self._settings = settings

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        settings = self._settings or get_settings()
        header_name = settings.request_id_header

        incoming_id = (request.headers.get(header_name) or "").strip()
        request_id = incoming_id or str(uuid.uuid4())
        token = request_id_ctx.set(request_id)
        request.state.request_id = request_id

        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            # Unexpected errors are handled by the global 500 handler; log the
            # failure here so it is always traceable, then let it propagate.
            duration_ms = (time.perf_counter() - start) * 1000
            logger.exception(
                "request failed method=%s path=%s duration_ms=%.2f",
                request.method,
                request.url.path,
                duration_ms,
            )
            raise
        else:
            duration_ms = (time.perf_counter() - start) * 1000
            response.headers[header_name] = request_id
            logger.info(
                "request completed method=%s path=%s status=%s duration_ms=%.2f%s",
                request.method,
                request.url.path,
                response.status_code,
                duration_ms,
                _format_query(request),
            )
            return response
        finally:
            request_id_ctx.reset(token)


def _format_query(request: Request) -> str:
    """Return a redacted, loggable representation of the query string."""
    if not request.query_params:
        return ""
    safe_params = redact_mapping(dict(request.query_params))
    rendered = "&".join(f"{key}={value}" for key, value in safe_params.items())
    return f" query={rendered}"
