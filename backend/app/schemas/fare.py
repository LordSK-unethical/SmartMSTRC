"""API schemas for observed fares."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from app.domain.models import Currency, Fare, ValidityPeriod, VerificationStatus


class FareSummary(BaseModel):
    """An observed fare for a single travel date."""

    fare_id: str = Field(description="Stable fare identifier.")
    route_id: str | None = Field(default=None, description="Route the fare belongs to.")
    origin_stop_id: str | None = Field(default=None, description="Origin stop id.")
    origin_name: str | None = Field(default=None, description="Origin place name.")
    destination_stop_id: str | None = Field(default=None, description="Destination stop id.")
    destination_name: str | None = Field(default=None, description="Destination place name.")
    service_category: str | None = Field(default=None, description="Service category, when known.")
    bus_type: str | None = Field(default=None, description="Bus type, when known.")
    adult_fare: float | None = Field(default=None, description="Observed adult fare, when known.")
    child_fare: float | None = Field(default=None, description="Observed child fare, when known.")
    currency: Currency | None = Field(default=None, description="Currency (INR when supported).")
    observation_date: date | None = Field(
        default=None, description="The single date the fare was observed for."
    )
    validity_period: ValidityPeriod | None = Field(
        default=None, description="Validity basis (date-specific observation)."
    )
    verification_status: VerificationStatus | None = Field(
        default=None, description="How strongly the observation is sourced."
    )

    @classmethod
    def from_domain(cls, fare: Fare) -> FareSummary:
        return cls(
            fare_id=fare.fare_id,
            route_id=fare.route_id,
            origin_stop_id=fare.origin_stop_id,
            origin_name=fare.origin_name,
            destination_stop_id=fare.destination_stop_id,
            destination_name=fare.destination_name,
            service_category=fare.service_category,
            bus_type=fare.bus_type,
            adult_fare=fare.adult_fare,
            child_fare=fare.child_fare,
            currency=fare.currency,
            observation_date=fare.observation_date,
            validity_period=fare.validity_period,
            verification_status=fare.verification_status,
        )


class FareDetail(FareSummary):
    """Full fare representation, including provenance."""

    concession_category: str | None = Field(
        default=None, description="Concession category of the observation."
    )
    source_id: str | None = Field(default=None, description="Provenance identifier.")
    notes: str | None = Field(default=None, description="Free-form provenance note.")

    @classmethod
    def from_domain(cls, fare: Fare) -> FareDetail:
        summary = FareSummary.from_domain(fare)
        return cls(
            **summary.model_dump(),
            concession_category=fare.concession_category,
            source_id=fare.source_id,
            notes=fare.notes,
        )
