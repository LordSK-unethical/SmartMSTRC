"""Provider implementations.

Providers are the only place that knows *where* data comes from. Today the
``mock`` package serves a small in-memory dataset; a PostgreSQL provider will be
added here later and injected through the same interfaces.
"""

from __future__ import annotations

__all__: list[str] = []
