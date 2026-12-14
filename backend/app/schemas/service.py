"""API schemas for observed services."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from app.domain.models import Currency, ScheduleType, Service, VerificationStatus


class ServiceSummary(BaseModel):
    """An observed service for a single travel date."""

    service_id: str = Field(description="Stable service identifier.")
    route_id: str | None = Field(default=None, description="Route the service belongs to.")
    service_no: str | None = Field(default=None, description="Raw service number, when known.")
    service_name: str | None = Field(default=None, description="Service name, when known.")
    service_category: str | None = Field(default=None, description="Service category, when known.")
    bus_type: str | None = Field(default=None, description="Bus type, when known.")
    departure_stop_id: str | None = Field(default=None, description="Departure stop id.")
    departure_time: str | None = Field(default=None, description="Departure time (HH:MM).")
    arrival_stop_id: str | None = Field(default=None, description="Arrival stop id.")
    arrival_time: str | None = Field(default=None, description="Arrival time (HH:MM).")
    duration: str | None = Field(default=None, description="Observed duration (HH:MM).")
    operating_days: str | None = Field(
        default=None,
        description=(
            "Operating days as recorded. Unknown for the prototype dataset and "
            "therefore reported as null; never assumed to be 'daily'."
        ),
    )
    operating_days_known: bool = Field(
        description="True only when operating days are actually known."
    )
    schedule_type: ScheduleType | None = Field(
        default=None, description="Scheduling basis (date-specific observation)."
    )
    service_status: str | None = Field(default=None, description="Observed service status.")
    currency: Currency | None = Field(default=None, description="Currency of the observed fare.")
    fare: float | None = Field(default=None, description="Observed fare, when recorded.")
    observation_date: date | None = Field(
        default=None, description="The single date the service was observed for."
    )
    verification_status: VerificationStatus | None = Field(
        default=None, description="How strongly the observation is sourced."
    )

    @classmethod
    def from_domain(cls, service: Service) -> ServiceSummary:
        return cls(
            service_id=service.service_id,
            route_id=service.route_id,
            service_no=service.service_no,
            service_name=service.service_name,
            service_category=service.service_category,
            bus_type=service.bus_type,
            departure_stop_id=service.departure_stop_id,
            departure_time=service.departure_time,
            arrival_stop_id=service.arrival_stop_id,
            arrival_time=service.arrival_time,
            duration=service.duration,
            operating_days=service.operating_days,
            operating_days_known=service.operating_days is not None,
            schedule_type=service.schedule_type,
            service_status=service.service_status,
            currency=service.currency,
            fare=service.fare,
            observation_date=service.observation_date,
            verification_status=service.verification_status,
        )


class ServiceDetail(ServiceSummary):
    """Full service representation, including provenance."""

    source_id: str | None = Field(default=None, description="Provenance identifier.")
    notes: str | None = Field(default=None, description="Free-form provenance note.")

    @classmethod
    def from_domain(cls, service: Service) -> ServiceDetail:
        summary = ServiceSummary.from_domain(service)
        return cls(
            **summary.model_dump(),
            source_id=service.source_id,
            notes=service.notes,
        )
