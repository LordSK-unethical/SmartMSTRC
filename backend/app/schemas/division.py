"""API schemas for MSRTC divisions."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.domain.models import Division


class DivisionSummary(BaseModel):
    """Compact division representation used in listings."""

    division_id: str = Field(description="Stable division identifier.")
    name: str = Field(description="Division name.")
    region: str | None = Field(default=None, description="MSRTC region, when recorded.")
    state: str | None = Field(default=None, description="State, when recorded.")
    district_count: int = Field(description="Number of districts recorded in the division.")
    depot_count: int = Field(description="Number of depots recorded in the division.")

    @classmethod
    def from_domain(cls, division: Division) -> DivisionSummary:
        return cls(
            division_id=division.division_id,
            name=division.name,
            region=division.region,
            state=division.state,
            district_count=division.district_count,
            depot_count=division.depot_count,
        )


class DivisionDetail(DivisionSummary):
    """Full division representation, including provenance."""

    source_ids: list[str] = Field(
        default_factory=list, description="Provenance identifiers for the record."
    )
    notes: str | None = Field(default=None, description="Free-form provenance note.")

    @classmethod
    def from_domain(cls, division: Division) -> DivisionDetail:
        return cls(
            division_id=division.division_id,
            name=division.name,
            region=division.region,
            state=division.state,
            district_count=division.district_count,
            depot_count=division.depot_count,
            source_ids=list(division.source_ids),
            notes=division.notes,
        )
