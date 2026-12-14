"""Reusable API response schemas.

Every endpoint returns the same envelope so clients can handle success and
error cases uniformly:

Success::

    {"success": true, "message": "...", "data": {...}, "meta": null}

Error::

    {"success": false, "message": "...", "error": {"code": "...", "details": null}}
"""

from __future__ import annotations

from math import ceil
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")

SUCCESS_MESSAGE = "Request completed successfully"


class ErrorDetail(BaseModel):
    """Machine readable error information."""

    code: str = Field(description="Stable, machine readable error code.")
    details: Any | None = Field(
        default=None,
        description="Optional, safe extra context (e.g. validation errors).",
    )


class PaginationMeta(BaseModel):
    """Pagination metadata for list endpoints."""

    page: int = Field(ge=1, description="Current page number (1-based).")
    page_size: int = Field(ge=1, description="Number of items per page.")
    total: int = Field(ge=0, description="Total number of items available.")
    total_pages: int = Field(ge=0, description="Total number of pages.")


class PageParams(BaseModel):
    """Validated ``page``/``limit`` query parameters for collection endpoints."""

    page: int = Field(ge=1, description="Page number (1-based).")
    limit: int = Field(ge=1, description="Maximum number of items to return.")


def pagination_meta(page: int, page_size: int, total: int) -> PaginationMeta:
    """Build pagination metadata, deriving the page count from the totals."""
    total_pages = ceil(total / page_size) if page_size > 0 else 0
    return PaginationMeta(page=page, page_size=page_size, total=total, total_pages=total_pages)


class ResponseMeta(BaseModel):
    """Optional metadata attached to a successful response."""

    request_id: str | None = Field(default=None, description="Request correlation id.")
    pagination: PaginationMeta | None = Field(default=None, description="Pagination details.")
    data_source: str | None = Field(
        default=None,
        description=(
            "Where the served data came from (for example 'mock' while the "
            "database integration is pending). Data is never represented as "
            "verified real MSRTC data."
        ),
    )


class SuccessResponse(BaseModel, Generic[T]):
    """Standard successful response envelope."""

    success: Literal[True] = True
    message: str = SUCCESS_MESSAGE
    data: T | None = None
    meta: ResponseMeta | None = None


class ErrorResponse(BaseModel):
    """Standard error response envelope."""

    success: Literal[False] = False
    message: str = Field(description="Safe, human readable error message.")
    error: ErrorDetail


class RootInfo(BaseModel):
    """Identity information returned by the root endpoint."""

    name: str
    version: str
    environment: str
    api_prefix: str
    docs_url: str | None = None


class HealthData(BaseModel):
    """Data returned by the general health endpoint."""

    status: str
    application: str
    version: str
    environment: str


class LivenessData(BaseModel):
    """Data returned by the liveness endpoint."""

    status: str


class ReadinessCheck(BaseModel):
    """A single readiness check reported by the readiness endpoint."""

    name: str = Field(description="Name of the checked component.")
    status: str = Field(description=("One of: ready, pending, not_configured, failed."))
    detail: str | None = Field(default=None, description="Safe explanation of the status.")


class ReadinessData(BaseModel):
    """Data returned by the readiness endpoint."""

    status: str = Field(description="Overall readiness: ready or not_ready.")
    checks: list[ReadinessCheck] = Field(description="Per-component readiness details.")
