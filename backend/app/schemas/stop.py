"""API schemas for stops."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.domain.models import (
    CoordinateStatus,
    LocationConfidence,
    Stop,
    StopType,
    VerificationStatus,
)


class StopSummary(BaseModel):
    """Compact stop representation used in listings and search."""

    stop_id: str = Field(description="Stable stop identifier.")
    name: str | None = Field(default=None, description="Preferred stop name.")
    stop_type: StopType | None = Field(default=None, description="Stop classification.")
    district: str | None = Field(default=None, description="District, when known.")
    taluka: str | None = Field(default=None, description="Taluka, when known.")
    city_or_town: str | None = Field(default=None, description="City or town, when known.")
    state: str | None = Field(default=None, description="State, when known.")
    has_coordinates: bool = Field(
        description="True only when a usable coordinate is present for this stop."
    )
    latitude: float | None = Field(default=None, description="Latitude, when available.")
    longitude: float | None = Field(default=None, description="Longitude, when available.")
    coordinate_status: CoordinateStatus = Field(
        description=(
            "verified / provisional / quarantined / unavailable. A quarantined "
            "coordinate is never returned as a location."
        )
    )
    verification_status: VerificationStatus | None = Field(
        default=None, description="How strongly the record is sourced."
    )
    is_passenger_stop: bool | None = Field(
        default=None, description="Whether passengers can use the stop."
    )
    is_depot: bool | None = Field(default=None, description="Whether it is a depot.")

    @classmethod
    def from_domain(cls, stop: Stop) -> StopSummary:
        return cls(
            stop_id=stop.stop_id,
            name=stop.name_en or stop.official_name,
            stop_type=stop.stop_type,
            district=stop.district,
            taluka=stop.taluka,
            city_or_town=stop.city_or_town,
            state=stop.state,
            has_coordinates=stop.latitude is not None and stop.longitude is not None,
            latitude=stop.latitude,
            longitude=stop.longitude,
            coordinate_status=stop.coordinate_status,
            verification_status=stop.verification_status,
            is_passenger_stop=stop.is_passenger_stop,
            is_depot=stop.is_depot,
        )


class StopDetail(StopSummary):
    """Full stop representation, including coordinate provenance."""

    official_name: str | None = Field(default=None, description="Official name, when known.")
    name_en: str | None = Field(default=None, description="English name, when known.")
    name_mr: str | None = Field(default=None, description="Marathi (Devanagari) name, when known.")
    stop_code: str | None = Field(default=None, description="Short stop code, when known.")
    coordinate_source: str | None = Field(
        default=None, description="Source of the coordinate, when available."
    )
    coordinate_accuracy: str | None = Field(
        default=None, description="Accuracy class of the coordinate, when available."
    )
    coordinate_verification_status: str | None = Field(
        default=None, description="How the coordinate was obtained (dataset vocabulary)."
    )
    location_confidence: LocationConfidence | None = Field(
        default=None, description="Confidence label from the dataset's geographic layers."
    )
    aliases: list[str] = Field(default_factory=list, description="Known alternative names.")
    source_ids: list[str] = Field(
        default_factory=list, description="Provenance identifiers for the record."
    )
    notes: str | None = Field(default=None, description="Free-form provenance note.")

    @classmethod
    def from_domain(cls, stop: Stop) -> StopDetail:
        return cls(
            stop_id=stop.stop_id,
            name=stop.name_en or stop.official_name,
            stop_type=stop.stop_type,
            district=stop.district,
            taluka=stop.taluka,
            city_or_town=stop.city_or_town,
            state=stop.state,
            has_coordinates=stop.latitude is not None and stop.longitude is not None,
            latitude=stop.latitude,
            longitude=stop.longitude,
            coordinate_status=stop.coordinate_status,
            verification_status=stop.verification_status,
            is_passenger_stop=stop.is_passenger_stop,
            is_depot=stop.is_depot,
            official_name=stop.official_name,
            name_en=stop.name_en,
            name_mr=stop.name_mr,
            stop_code=stop.stop_code,
            coordinate_source=stop.coordinate_source,
            coordinate_accuracy=stop.coordinate_accuracy,
            coordinate_verification_status=stop.coordinate_verification_status,
            location_confidence=stop.location_confidence,
            aliases=list(stop.aliases),
            source_ids=list(stop.source_ids),
            notes=stop.notes,
        )
