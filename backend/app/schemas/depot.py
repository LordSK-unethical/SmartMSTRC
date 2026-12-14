"""API schemas for depots.

Depot coordinates are usually absent in the dataset and the provisional points
that do exist are not identity-confirmed. These schemas therefore always expose
the depot's coordinate *status* and an explicit zone, never presenting an
unconfirmed point as a verified depot location.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.domain.models import CoordinateStatus, Depot, VerificationStatus
from app.schemas.route import RouteSummary


class DepotSummary(BaseModel):
    """Compact depot representation used in listings."""

    depot_id: str = Field(description="Stable depot identifier.")
    name: str | None = Field(default=None, description="Preferred depot name.")
    division: str | None = Field(
        default=None, description="MSRTC division, when recorded (never guessed)."
    )
    district: str | None = Field(
        default=None, description="District, when recorded (never guessed from the name)."
    )
    state: str | None = Field(default=None, description="State, when recorded.")
    has_coordinates: bool = Field(
        description="True only when a usable coordinate is present for this depot."
    )
    latitude: float | None = Field(default=None, description="Latitude, when available.")
    longitude: float | None = Field(default=None, description="Longitude, when available.")
    coordinate_status: CoordinateStatus = Field(
        description=(
            "verified / provisional / quarantined / unavailable. Quarantined and "
            "unavailable coordinates are never returned as a location."
        )
    )
    coordinate_identity_confirmed: bool | None = Field(
        default=None,
        description="Whether the depot's location identity is confirmed; often null.",
    )
    verification_status: VerificationStatus | None = Field(
        default=None, description="How strongly the depot record is sourced."
    )

    @classmethod
    def from_domain(cls, depot: Depot) -> DepotSummary:
        return cls(
            depot_id=depot.depot_id,
            name=depot.depot_name_en,
            division=depot.division,
            district=depot.district,
            state=depot.state,
            has_coordinates=depot.latitude is not None and depot.longitude is not None,
            latitude=depot.latitude,
            longitude=depot.longitude,
            coordinate_status=depot.coordinate_status,
            coordinate_identity_confirmed=depot.coordinate_identity_confirmed,
            verification_status=depot.verification_status,
        )


class DepotDetail(DepotSummary):
    """Full depot representation, including coordinate provenance."""

    depot_name_en: str | None = Field(default=None, description="English name, when known.")
    depot_name_mr: str | None = Field(
        default=None, description="Marathi (Devanagari) name, when known."
    )
    std_code: str | None = Field(default=None, description="Telephone STD code, when known.")
    phone: str | None = Field(default=None, description="Landline, when known.")
    mobile: str | None = Field(default=None, description="Mobile number, when known.")
    coordinate_source: str | None = Field(
        default=None, description="Source of the coordinate, when available."
    )
    coordinate_accuracy: str | None = Field(
        default=None, description="Accuracy class of the coordinate, when available."
    )
    osm_id: str | None = Field(default=None, description="OSM reference, when known.")
    linked_stop_id: str | None = Field(
        default=None, description="Stop the depot is linked to, when known."
    )
    historical_stop_ids: list[str] = Field(
        default_factory=list, description="Historical stop links, when known."
    )
    manual_review: bool | None = Field(
        default=None, description="Whether the record is flagged for manual review."
    )
    source_ids: list[str] = Field(
        default_factory=list, description="Provenance identifiers for the record."
    )
    notes: str | None = Field(default=None, description="Free-form provenance note.")

    @classmethod
    def from_domain(cls, depot: Depot) -> DepotDetail:
        return cls(
            depot_id=depot.depot_id,
            name=depot.depot_name_en,
            division=depot.division,
            district=depot.district,
            state=depot.state,
            has_coordinates=depot.latitude is not None and depot.longitude is not None,
            latitude=depot.latitude,
            longitude=depot.longitude,
            coordinate_status=depot.coordinate_status,
            coordinate_identity_confirmed=depot.coordinate_identity_confirmed,
            verification_status=depot.verification_status,
            depot_name_en=depot.depot_name_en,
            depot_name_mr=depot.depot_name_mr,
            std_code=depot.std_code,
            phone=depot.phone,
            mobile=depot.mobile,
            coordinate_source=depot.coordinate_source,
            coordinate_accuracy=depot.coordinate_accuracy,
            osm_id=depot.osm_id,
            linked_stop_id=depot.linked_stop_id,
            historical_stop_ids=list(depot.historical_stop_ids),
            manual_review=depot.manual_review,
            source_ids=list(depot.source_ids),
            notes=depot.notes,
        )


class DepotRoutesData(BaseModel):
    """Result of a depot-route query.

    The dataset carries no depot-to-route relationship, so ``supported`` is
    ``false`` and ``routes`` is empty rather than a manufactured association.
    """

    depot_id: str = Field(description="Depot identifier the query was made for.")
    supported: bool = Field(description="Whether the dataset supports a depot-route relationship.")
    route_count: int = Field(description="Number of routes returned (0 when unsupported).")
    routes: list[RouteSummary] = Field(
        default_factory=list, description="Associated routes; empty when unsupported."
    )
    reason: str | None = Field(
        default=None, description="Why no relationship is available, when unsupported."
    )
