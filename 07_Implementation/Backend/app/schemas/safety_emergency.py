from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class SafetyEmergencyContactCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    contact_type: Literal["camp_management", "medical", "emergency_service", "evacuation_operator", "transport", "other"]
    contact_name: str = Field(min_length=1, max_length=200)
    organisation_name: str | None = Field(default=None, max_length=200)
    role_or_service: str | None = Field(default=None, max_length=200)
    phone_primary: str | None = Field(default=None, max_length=80)
    phone_alternative: str | None = Field(default=None, max_length=80)
    email: str | None = Field(default=None, max_length=254)
    activation_instructions: str | None = Field(default=None, max_length=8000)
    coverage_or_limitations: str | None = Field(default=None, max_length=8000)
    review_due_date: date | None = None
    notes: str | None = Field(default=None, max_length=8000)

    @field_validator("contact_name", "organisation_name", "role_or_service", "phone_primary", "phone_alternative", "email", "activation_instructions", "coverage_or_limitations", "notes")
    @classmethod
    def trim_optional_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class SafetyEmergencyContactVerification(BaseModel):
    model_config = ConfigDict(extra="forbid")
    verified_at: datetime
    verification_evidence: str = Field(min_length=1, max_length=8000)
    review_due_date: date | None = None

    @field_validator("verified_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Verification timestamp must include a timezone")
        return value

    @field_validator("verification_evidence")
    @classmethod
    def require_evidence(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Verification evidence cannot be blank")
        return value


class SafetyEmergencyContactRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    contact_type: str
    contact_name: str
    organisation_name: str | None
    role_or_service: str | None
    phone_primary: str | None
    phone_alternative: str | None
    email: str | None
    activation_instructions: str | None
    coverage_or_limitations: str | None
    verification_status: str
    verified_at: datetime | None
    verified_by_user_id: UUID | None
    verification_evidence: str | None
    review_due_date: date | None
    notes: str | None


class SafetyEmergencyLandingZoneCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    location_name: str = Field(min_length=1, max_length=200)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    access_information: str | None = Field(default=None, max_length=8000)
    physical_description: str | None = Field(default=None, max_length=8000)
    hazards_or_obstructions: str | None = Field(default=None, max_length=8000)
    review_due_date: date | None = None
    notes: str | None = Field(default=None, max_length=8000)

    @model_validator(mode="after")
    def coordinates_must_be_paired(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Latitude and longitude must be supplied together")
        return self

    @field_validator("location_name", "access_information", "physical_description", "hazards_or_obstructions", "notes")
    @classmethod
    def trim_landing_zone_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class SafetyEmergencyLandingZoneVerification(BaseModel):
    model_config = ConfigDict(extra="forbid")
    verified_at: datetime
    verification_evidence: str = Field(min_length=1, max_length=8000)
    operator_confirmed_by: str = Field(min_length=1, max_length=200)
    operator_confirmation_reference: str = Field(min_length=1, max_length=500)
    review_due_date: date | None = None

    @field_validator("verified_at")
    @classmethod
    def require_landing_zone_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Verification timestamp must include a timezone")
        return value

    @field_validator("verification_evidence", "operator_confirmed_by", "operator_confirmation_reference")
    @classmethod
    def require_landing_zone_evidence(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Verification and operator confirmation evidence cannot be blank")
        return value


class SafetyEmergencyLandingZoneRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    location_name: str
    latitude: float | None
    longitude: float | None
    access_information: str | None
    physical_description: str | None
    hazards_or_obstructions: str | None
    verification_status: str
    verified_at: datetime | None
    verified_by_user_id: UUID | None
    verification_evidence: str | None
    operator_confirmed_by: str | None
    operator_confirmation_reference: str | None
    review_due_date: date | None
    notes: str | None
