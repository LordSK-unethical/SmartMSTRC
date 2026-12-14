"""API schemas for districts."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from app.domain.models import District


class DistrictSummary(BaseModel):
    """Compact district representation used in listings."""

    district_id: str = Field(description="Stable district identifier.")
    district_name: str = Field(description="District name.")
    msrtc_division: str | None = Field(
        default=None, description="MSRTC division covering the district (not the district itself)."
    )
    msrtc_region: str | None = Field(default=None, description="MSRTC region, when recorded.")
    state: str | None = Field(default=None, description="State, when recorded.")
    depot_count: int | None = Field(default=None, description="Recorded depot count, when known.")
    stop_count: int | None = Field(default=None, description="Recorded stop count, when known.")
    routes_traversing_count: int | None = Field(
        default=None, description="Routes passing through the district, when known."
    )

    @classmethod
    def from_domain(cls, district: District) -> DistrictSummary:
        return cls(
            district_id=district.district_id,
            district_name=district.district_name,
            msrtc_division=district.msrtc_division,
            msrtc_region=district.msrtc_region,
            state=district.state,
            depot_count=district.depot_count,
            stop_count=district.stop_count,
            routes_traversing_count=district.routes_traversing_count,
        )


class DistrictDetail(DistrictSummary):
    """Full district representation, including the dataset's rollups and provenance."""

    stops_with_coords_count: int | None = Field(
        default=None, description="Stops with usable coordinates, when known."
    )
    routes_originating_count: int | None = Field(
        default=None, description="Routes originating in the district, when known."
    )
    routes_terminating_count: int | None = Field(
        default=None, description="Routes terminating in the district, when known."
    )
    complete_routes_count: int | None = Field(
        default=None, description="Routes with a complete ordered sequence, when known."
    )
    partial_or_endpoint_routes_count: int | None = Field(
        default=None, description="Routes with a partial or endpoint-only sequence, when known."
    )
    services_count: int | None = Field(
        default=None, description="Observed services associated with the district, when known."
    )
    coverage_status: str | None = Field(
        default=None, description="Coverage classification recorded in the dataset, when known."
    )
    last_research_date: date | None = Field(
        default=None, description="Date the district was last researched, when recorded."
    )
    historical_names: list[str] = Field(
        default_factory=list, description="Historical or alternate names."
    )
    source_ids: list[str] = Field(
        default_factory=list, description="Provenance identifiers for the record."
    )
    notes: str | None = Field(default=None, description="Free-form provenance note.")

    @classmethod
    def from_domain(cls, district: District) -> DistrictDetail:
        return cls(
            district_id=district.district_id,
            district_name=district.district_name,
            msrtc_division=district.msrtc_division,
            msrtc_region=district.msrtc_region,
            state=district.state,
            depot_count=district.depot_count,
            stop_count=district.stop_count,
            routes_traversing_count=district.routes_traversing_count,
            stops_with_coords_count=district.stops_with_coords_count,
            routes_originating_count=district.routes_originating_count,
            routes_terminating_count=district.routes_terminating_count,
            complete_routes_count=district.complete_routes_count,
            partial_or_endpoint_routes_count=district.partial_or_endpoint_routes_count,
            services_count=district.services_count,
            coverage_status=district.coverage_status,
            last_research_date=district.last_research_date,
            historical_names=list(district.historical_names),
            source_ids=list(district.source_ids),
            notes=district.notes,
        )
