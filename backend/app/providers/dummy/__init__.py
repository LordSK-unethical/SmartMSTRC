"""Simulated dummy providers.

These providers return fixed, clearly fictional demonstration records so the
passenger app can be integrated before real operational data exists. Every
record they serve is marked ``is_demo=True`` with ``source="dummy_provider"``
and must never be presented as live or operational information.
"""

from __future__ import annotations

from app.providers.dummy.headcount_provider import DummyHeadcountProvider

__all__ = ["DummyHeadcountProvider"]
