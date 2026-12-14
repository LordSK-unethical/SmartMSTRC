"""Application specific exceptions.

These exceptions carry a stable machine readable ``code`` and an HTTP status
code so the global exception handlers can turn them into the standard error
response without leaking internal details.
"""

from __future__ import annotations

from collections.abc import Mapping
from http import HTTPStatus
from typing import Any


class AppException(Exception):
    """Base class for every expected, application-level error.

    Subclasses normally only override the class attributes. An individual raise
    may still override the message, code, status or details. A raise may also
    attach extra response headers (for example the ``WWW-Authenticate`` challenge
    on an authentication failure).
    """

    status_code: int = HTTPStatus.INTERNAL_SERVER_ERROR
    code: str = "INTERNAL_ERROR"
    default_message: str = "An unexpected error occurred"

    def __init__(
        self,
        message: str | None = None,
        *,
        code: str | None = None,
        status_code: int | None = None,
        details: Any | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        self.message = message or self.default_message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code
        self.details = details
        self.headers: dict[str, str] = dict(headers) if headers else {}
        super().__init__(self.message)


class BadRequestError(AppException):
    """The request was understood but is invalid."""

    status_code = HTTPStatus.BAD_REQUEST
    code = "BAD_REQUEST"
    default_message = "Bad request"


class UnauthorizedError(AppException):
    """Authentication is missing or the supplied credentials are invalid."""

    status_code = HTTPStatus.UNAUTHORIZED
    code = "UNAUTHORIZED"
    default_message = "Authentication required"


class ForbiddenError(AppException):
    """The caller is authenticated but lacks permission for this action."""

    status_code = HTTPStatus.FORBIDDEN
    code = "FORBIDDEN"
    default_message = "You do not have permission to perform this action"


class NotFoundError(AppException):
    """A requested resource does not exist."""

    status_code = HTTPStatus.NOT_FOUND
    code = "RESOURCE_NOT_FOUND"
    default_message = "Resource not found"


class ConflictError(AppException):
    """The request conflicts with the current state of a resource."""

    status_code = HTTPStatus.CONFLICT
    code = "CONFLICT"
    default_message = "Resource conflict"


class ServiceUnavailableError(AppException):
    """A dependency required to serve the request is not available."""

    status_code = HTTPStatus.SERVICE_UNAVAILABLE
    code = "SERVICE_UNAVAILABLE"
    default_message = "Service unavailable"
