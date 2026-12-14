"""API schemas for headcount snapshots."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.domain.models import CrowdingLevel, HeadcountSnapshot

DEMO_NOTE = (
    "Simulated demonstration data from the dummy provider. "
    "This is not a real bus, trip or live count, and the estimated "
    "passengers aboard is not confirmed seat availability."
)


class HeadcountPublic(BaseModel):
    """Estimated passengers aboard one trip.

    For this milestone every record is simulated demo data
    (``is_demo=True``, ``source="dummy_provider"``). A future real provider
    will return the same shape for real trips with ``is_demo=False``.
    """

    trip_id: str = Field(description="Trip identifier (DEMO_TRIP_* for demo records).")
    route_id: str | None = Field(
        default=None,
        description=(
            "Route this snapshot is associated with. Null for the standalone "
            "demo trips; set only on the explicit demo-preview response."
        ),
    )
    passengers_onboard: int = Field(
        ge=0, description="Estimated passengers currently aboard (not seat availability)."
    )
    vehicle_capacity: int = Field(
        gt=0, description="Vehicle capacity the estimate is measured against."
    )
    occupancy_percentage: float = Field(
        ge=0, le=100, description="passengers_onboard as a percentage of vehicle_capacity."
    )
    crowding_level: CrowdingLevel = Field(
        description="low (< 40%), moderate (40% to < 75%) or high (>= 75%)."
    )
    updated_at: datetime = Field(description="When this estimate was produced.")
    source: str = Field(description="Provider that produced this estimate.")
    is_demo: bool = Field(description="True when this is simulated demonstration data.")
    demo_note: str = Field(description="Plain-language demo/simulation disclaimer.")

    @model_validator(mode="after")
    def _passengers_within_capacity(self) -> HeadcountPublic:
        if self.passengers_onboard > self.vehicle_capacity:
            raise ValueError("passengers_onboard must not exceed vehicle_capacity.")
        return self

    @classmethod
    def from_domain(cls, snapshot: HeadcountSnapshot) -> HeadcountPublic:
        return cls(
            trip_id=snapshot.trip_id,
            route_id=snapshot.route_id,
            passengers_onboard=snapshot.passengers_onboard,
            vehicle_capacity=snapshot.vehicle_capacity,
            occupancy_percentage=snapshot.occupancy_percentage,
            crowding_level=snapshot.crowding_level,
            updated_at=snapshot.updated_at,
            source=snapshot.source,
            is_demo=snapshot.is_demo,
            demo_note=DEMO_NOTE if snapshot.is_demo else "",
        )
