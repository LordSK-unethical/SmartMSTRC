"""Shared SQL filter helpers mirroring the mock providers' semantics."""

from __future__ import annotations

from sqlalchemy import ColumnElement, String, cast, func


def contains(column, needle: str | None) -> ColumnElement[bool] | None:
    """Case-insensitive substring filter (mock `_contains` semantics)."""
    if needle is None:
        return None
    escaped = needle.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return column.ilike(f"%{escaped}%", escape="\\")


def lower_eq(column, value: str | None) -> ColumnElement[bool] | None:
    """Case-insensitive exact-equality filter (mock `_same` semantics)."""
    if value is None:
        return None
    return func.lower(column) == value.strip().casefold()


def json_text_contains(column, needle: str | None) -> ColumnElement[bool] | None:
    """Substring search inside a JSON-array column's text form.

    Used for list fields the domain model searches by value (stop aliases,
    district historical names, route districts_traversed). PostgreSQL renders
    JSON text with quoting; the needle is matched case-insensitively inside
    it, which is equivalent for stored string elements.
    """
    if needle is None:
        return None
    escaped = needle.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return cast(column, String).ilike(f"%{escaped}%", escape="\\")


def any_contains(columns, needle: str | None) -> ColumnElement[bool] | None:
    """OR of ``contains`` across columns; None needle means no filter."""
    if needle is None:
        return None
    from sqlalchemy import or_

    clauses = [clause for column in columns if (clause := contains(column, needle)) is not None]
    return or_(*clauses) if clauses else None
