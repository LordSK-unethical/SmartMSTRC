"""Centralized exception handling.

Turns every error - application exceptions, HTTP errors, request validation
errors and unexpected failures - into the standard error envelope, with an
appropriate HTTP status code and without ever leaking a traceback to the
client. Unexpected errors are logged server-side with full context.
"""

from __future__ import annotations

from collections.abc import Mapping
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException
from app.core.logging import get_logger

logger = get_logger("app.error")

#: Maps HTTP status codes to a stable error code for HTTPExceptions that do not
#: originate from our own AppException classes.
_HTTP_STATUS_CODES: dict[int, str] = {
    HTTPStatus.BAD_REQUEST: "BAD_REQUEST",
    HTTPStatus.UNAUTHORIZED: "UNAUTHORIZED",
    HTTPStatus.FORBIDDEN: "FORBIDDEN",
    HTTPStatus.NOT_FOUND: "RESOURCE_NOT_FOUND",
    HTTPStatus.METHOD_NOT_ALLOWED: "METHOD_NOT_ALLOWED",
    HTTPStatus.CONFLICT: "CONFLICT",
    HTTPStatus.UNPROCESSABLE_ENTITY: "VALIDATION_ERROR",
    HTTPStatus.TOO_MANY_REQUESTS: "RATE_LIMITED",
    HTTPStatus.INTERNAL_SERVER_ERROR: "INTERNAL_ERROR",
    HTTPStatus.SERVICE_UNAVAILABLE: "SERVICE_UNAVAILABLE",
}

INTERNAL_ERROR_MESSAGE = "An unexpected error occurred"
VALIDATION_ERROR_MESSAGE = "Request validation failed"


def _error_body(code: str, message: str, details: object | None = None) -> dict[str, object]:
    """Build the standard error response body."""
    return {
        "success": False,
        "message": message,
        "error": {"code": code, "details": details},
    }


def _request_id(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)


def _json_response(
    request: Request,
    status_code: int,
    body: dict[str, object],
    headers: Mapping[str, str] | None = None,
    settings: Settings | None = None,
) -> JSONResponse:
    """Build an error response, echo the request id and any extra headers.

    ``headers`` carries headers attached to the raised exception (for example the
    ``WWW-Authenticate`` challenge on an authentication failure). Only headers
    explicitly set on the exception are added, so unrelated responses are
    unaffected.
    """
    resolved: Settings = settings or get_settings()
    merged: dict[str, str] = dict(headers) if headers else {}
    request_id = _request_id(request)
    if request_id:
        merged[resolved.request_id_header] = request_id
    return JSONResponse(status_code=status_code, content=body, headers=merged)


def _summarize_validation_errors(exc: RequestValidationError) -> list[dict[str, object]]:
    """Return a compact, JSON-serializable summary of validation errors."""
    summary: list[dict[str, object]] = []
    for error in exc.errors():
        summary.append(
            {
                "location": list(error.get("loc", ())),
                "message": error.get("msg", "Invalid value"),
                "type": error.get("type", "value_error"),
            }
        )
    return summary


def register_exception_handlers(app: FastAPI, settings: Settings | None = None) -> None:
    """Register all global exception handlers on ``app``.

    ``settings`` (captured by the app factory) is used for the request-id
    header name instead of the process-wide cached settings.
    """

    @app.exception_handler(AppException)
    async def _handle_app_exception(request: Request, exc: AppException) -> JSONResponse:
        logger.warning(
            "application error code=%s status=%s path=%s message=%s",
            exc.code,
            exc.status_code,
            request.url.path,
            exc.message,
        )
        return _json_response(
            request,
            exc.status_code,
            _error_body(exc.code, exc.message, exc.details),
            headers=exc.headers,
            settings=settings,
        )

    @app.exception_handler(StarletteHTTPException)
    async def _handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = _HTTP_STATUS_CODES.get(exc.status_code, f"HTTP_ERROR_{exc.status_code}")
        message = exc.detail if isinstance(exc.detail, str) else "Request failed"
        logger.info(
            "http error code=%s status=%s path=%s",
            code,
            exc.status_code,
            request.url.path,
        )
        return _json_response(
            request,
            exc.status_code,
            _error_body(code, message),
            headers=exc.headers,
            settings=settings,
        )

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = _summarize_validation_errors(exc)
        logger.info("validation error path=%s errors=%s", request.url.path, details)
        return _json_response(
            request,
            HTTPStatus.UNPROCESSABLE_ENTITY,
            _error_body("VALIDATION_ERROR", VALIDATION_ERROR_MESSAGE, details),
            settings=settings,
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        # Log the full exception (including traceback) server-side, but never
        # expose it to the client.
        logger.exception("unhandled error path=%s", request.url.path)
        return _json_response(
            request,
            HTTPStatus.INTERNAL_SERVER_ERROR,
            _error_body("INTERNAL_ERROR", INTERNAL_ERROR_MESSAGE),
            settings=settings,
        )
