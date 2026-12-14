"""Database engine/session factory management.

A single engine per database URL is cached (connection pooling lives in
SQLAlchemy's QueuePool). Providers receive the ``sessionmaker`` and open one
short-lived session per method call, so the sync provider contract needs no
request-scoped session plumbing.
"""

from __future__ import annotations

from functools import cache

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker


@cache
def get_engine(database_url: str) -> Engine:
    """Return the cached engine for ``database_url``."""
    return create_engine(database_url, pool_pre_ping=True, future=True)


@cache
def get_session_factory(database_url: str) -> sessionmaker:
    """Return the cached session factory for ``database_url``."""
    return sessionmaker(bind=get_engine(database_url), expire_on_commit=False, future=True)


def ping_database(database_url: str) -> bool:
    """Return True when PostgreSQL answers ``SELECT 1`` on this URL."""
    try:
        with get_engine(database_url).connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:  # connection failures must degrade readiness, not 500 it
        return False


def clear_engine_cache() -> None:
    """Drop cached engines (used by tests switching temporary databases)."""
    get_engine.cache_clear()
    get_session_factory.cache_clear()
