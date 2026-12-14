"""Top-level API router.

Aggregates every versioned API router so that ``app.main`` only needs to mount
one router. Future versions (``v2``) can be added here without touching the
application factory.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.router import api_v1_router

api_router = APIRouter()
api_router.include_router(api_v1_router)
