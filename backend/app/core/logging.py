"""Centralized application logging.

All application loggers are created through :func:`get_logger` so that every
record carries the current request id. The log format is intentionally simple
and stable so it can be parsed by log shippers later.
"""

from __future__ import annotations

import logging
import sys
from contextvars import ContextVar

#: Holds the request id for the currently handled request. ``"-"`` means the
#: log line was emitted outside of a request (e.g. during startup).
request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | request_id=%(request_id)s | %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%dT%H:%M:%S%z"


class RequestIdFilter(logging.Filter):
    """Attach the current request id to every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_ctx.get()
        return True


def get_logger(name: str) -> logging.Logger:
    """Return a logger that always knows the current request id.

    A :class:`RequestIdFilter` is attached to the logger itself (once) so the
    ``request_id`` attribute exists on every record produced by application
    code, even when a different log handler is capturing the output.
    """
    logger = logging.getLogger(name)
    if not any(isinstance(existing, RequestIdFilter) for existing in logger.filters):
        logger.addFilter(RequestIdFilter())
    return logger


def setup_logging(level: str = "INFO") -> None:
    """Configure root logging for the whole process.

    This should be called exactly once, when the application is created. It
    replaces any existing root handlers so behaviour is predictable.
    """
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT))
    handler.addFilter(RequestIdFilter())

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(level.upper())

    # We emit our own structured request logs, so silence the default access log
    # to avoid duplicated (and less useful) lines.
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
