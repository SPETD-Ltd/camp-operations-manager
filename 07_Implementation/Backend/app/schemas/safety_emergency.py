from datetime import date, datetime
from typing import Any, Literal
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


class SafetyEmergencyLandingZoneRetirement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    retired_at: datetime
    reason: str = Field(min_length=1, max_length=2000)
    evidence: str = Field(min_length=1, max_length=8000)
    reference: str = Field(min_length=1, max_length=500)

    @field_validator("retired_at")
    @classmethod
    def require_landing_zone_retirement_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Landing-zone retirement timestamp must include a timezone")
        return value

    @field_validator("reason", "evidence", "reference")
    @classmethod
    def require_landing_zone_retirement_details(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Retirement reason, evidence and reference cannot be blank")
        return value


class SafetyEmergencyLandingZoneReviewRequired(BaseModel):
    model_config = ConfigDict(extra="forbid")
    review_required_at: datetime
    reason: str = Field(min_length=1, max_length=2000)
    evidence: str = Field(min_length=1, max_length=8000)
    reference: str = Field(min_length=1, max_length=500)

    @field_validator("review_required_at")
    @classmethod
    def require_landing_zone_review_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Review-required timestamp must include a timezone")
        return value

    @field_validator("reason", "evidence", "reference")
    @classmethod
    def require_landing_zone_review_details(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Review reason, evidence and reference cannot be blank")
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



class SafetyEmergencyLandingZoneVerificationEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    landing_zone_id: UUID
    verified_at: datetime
    verification_evidence: str
    operator_confirmed_by: str
    operator_confirmation_reference: str
    review_due_date: date | None
    recorded_by_user_id: UUID
    created_at: datetime


class SafetyEmergencyLandingZoneLifecycleEventRead(BaseModel):
    """A recorded landing-zone lifecycle event, not a live operational status."""
    id: UUID
    event_type: Literal["created", "verified", "review_required", "retired", "superseded"]
    occurred_at: datetime
    actor_user_id: UUID | None
    details: dict[str, Any]


class SafetyEmergencyLandingZoneStatusRead(BaseModel):
    """Recorded verification currency, not a live operational availability assessment."""
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    location_name: str
    verification_status: str
    verification_currency: Literal[
        "unverified", "retired", "review_required", "review_due",
        "review_date_unspecified", "verified_within_review_date",
    ]
    as_of_date: date
    review_due_date: date | None
    coordinates_recorded: bool
    operator_suitability_confirmation_recorded: bool
    availability_confirmed: Literal[False] = False


class SafetyEmergencyEvacuationArrangementCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    arrangement_type: Literal["medical", "helicopter", "ground_transport", "marine_transport", "other"]
    arrangement_name: str = Field(min_length=1, max_length=200)
    provider_name: str | None = Field(default=None, max_length=200)
    service_or_contract_reference: str | None = Field(default=None, max_length=500)
    primary_emergency_number: str | None = Field(default=None, max_length=80)
    alternative_emergency_number: str | None = Field(default=None, max_length=80)
    operational_contact: str | None = Field(default=None, max_length=200)
    activation_instructions: str | None = Field(default=None, max_length=8000)
    coverage_or_limitations: str | None = Field(default=None, max_length=8000)
    company_coverage_details: str | None = Field(default=None, max_length=8000)
    valid_until: date | None = None
    review_due_date: date | None = None
    notes: str | None = Field(default=None, max_length=8000)

    @field_validator("arrangement_name", "provider_name", "service_or_contract_reference", "primary_emergency_number", "alternative_emergency_number", "operational_contact", "activation_instructions", "coverage_or_limitations", "company_coverage_details", "notes")
    @classmethod
    def trim_arrangement_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class SafetyEmergencyEvacuationArrangementReviewRequired(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_at: datetime
    reason: str = Field(min_length=1, max_length=4000)
    evidence: str = Field(min_length=1, max_length=8000)
    reference: str = Field(min_length=1, max_length=500)

    @field_validator("event_at")
    @classmethod
    def require_arrangement_review_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Review-required timestamp must include a timezone")
        return value

    @field_validator("reason", "evidence", "reference")
    @classmethod
    def require_arrangement_review_evidence(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Review reason, evidence and reference are required")
        return value


class SafetyEmergencyEvacuationArrangementRetirement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    retired_at: datetime
    reason: str = Field(min_length=1, max_length=4000)
    evidence: str = Field(min_length=1, max_length=8000)
    reference: str = Field(min_length=1, max_length=500)

    @field_validator("retired_at")
    @classmethod
    def require_arrangement_retirement_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Retirement timestamp must include a timezone")
        return value

    @field_validator("reason", "evidence", "reference")
    @classmethod
    def require_arrangement_retirement_evidence(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Retirement reason, evidence and reference are required")
        return value


class SafetyEmergencyEvacuationArrangementSupersessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    replacement_arrangement_id: UUID
    superseded_at: datetime
    reason: str = Field(min_length=1, max_length=4000)
    evidence: str = Field(min_length=1, max_length=8000)
    reference: str = Field(min_length=1, max_length=500)

    @field_validator("superseded_at")
    @classmethod
    def require_arrangement_supersession_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Supersession timestamp must include a timezone")
        return value

    @field_validator("reason", "evidence", "reference")
    @classmethod
    def require_arrangement_supersession_evidence(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Supersession reason, evidence and reference are required")
        return value


class SafetyEmergencyEvacuationArrangementSupersessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    superseded_arrangement_id: UUID
    replacement_arrangement_id: UUID
    reason: str
    evidence: str
    reference: str
    superseded_at: datetime
    superseded_by_user_id: UUID
    created_at: datetime
    updated_at: datetime


class SafetyEmergencyEvacuationArrangementSupersessionStatusRead(BaseModel):
    """Current terminal record in a supersession chain; not live provider availability."""
    arrangement_id: UUID
    is_terminal_arrangement: bool
    terminal_arrangement_id: UUID
    terminal_arrangement_name: str
    terminal_verification_status: str
    terminal_currency_status: Literal["unverified", "review_required", "retired", "expired", "review_due", "current", "undated"]
    evaluated_on: date
    terminal_verified_at: datetime | None
    terminal_valid_until: date | None
    terminal_review_due_date: date | None
    lineage: list[SafetyEmergencyEvacuationArrangementSupersessionRead]


class SafetyEmergencyEvacuationArrangementSupersessionChainRead(BaseModel):
    """One complete supersession chain and its current administrative terminal currency."""
    root_arrangement_id: UUID
    root_arrangement_name: str
    arrangement_type: str
    terminal_arrangement_id: UUID
    terminal_arrangement_name: str
    terminal_verification_status: str
    terminal_currency_status: Literal["unverified", "review_required", "retired", "expired", "review_due", "current", "undated"]
    evaluated_on: date
    terminal_verified_at: datetime | None
    terminal_valid_until: date | None
    terminal_review_due_date: date | None
    arrangement_count: int
    supersession_count: int
    lineage: list[SafetyEmergencyEvacuationArrangementSupersessionRead]


class SafetyEmergencyEvacuationArrangementSupersessionReconciliationRead(BaseModel):
    """Read-only integrity findings for one connected supersession component."""
    component_arrangement_ids: list[UUID]
    supersession_ids: list[UUID]
    arrangement_count: int
    supersession_count: int
    root_count: int
    terminal_count: int
    integrity_status: Literal["consistent", "issues_found"]
    findings: list[str]


class SafetyEmergencyEvacuationArrangementSupersessionRecordReconciliationRead(BaseModel):
    """Focused integrity context for one arrangement within its connected supersession component."""
    arrangement_id: UUID
    arrangement_name: str
    arrangement_type: str
    verification_status: str
    component_arrangement_ids: list[UUID]
    supersession_ids: list[UUID]
    root_count: int
    terminal_count: int
    integrity_status: Literal["not_linked", "consistent", "issues_found"]
    findings: list[str]
    incoming_links: list[SafetyEmergencyEvacuationArrangementSupersessionRead]
    outgoing_links: list[SafetyEmergencyEvacuationArrangementSupersessionRead]


class SafetyEmergencyEvacuationArrangementSupersessionRegisterRead(BaseModel):
    """One arrangement's administrative position in the company supersession register."""
    arrangement_id: UUID
    arrangement_name: str
    arrangement_type: str
    verification_status: str
    arrangement_currency_status: Literal["unverified", "review_required", "retired", "expired", "review_due", "current", "undated"]
    verified_at: datetime | None
    valid_until: date | None
    review_due_date: date | None
    evaluated_on: date
    component_arrangement_ids: list[UUID]
    supersession_ids: list[UUID]
    root_arrangement_ids: list[UUID]
    root_arrangement_name: str | None
    root_arrangement_type: str | None
    root_verification_status: str | None
    root_currency_status: Literal["unverified", "review_required", "retired", "expired", "review_due", "current", "undated"] | None
    terminal_arrangement_ids: list[UUID]
    root_count: int
    terminal_count: int
    integrity_status: Literal["not_linked", "consistent", "issues_found"]
    findings: list[str]
    terminal_arrangement_id: UUID | None
    terminal_arrangement_name: str | None
    terminal_arrangement_type: str | None
    terminal_verification_status: str | None
    terminal_currency_status: Literal["unverified", "review_required", "retired", "expired", "review_due", "current", "undated"] | None


class SafetyEmergencyEvacuationArrangementVerification(BaseModel):
    model_config = ConfigDict(extra="forbid")
    verified_at: datetime
    verification_evidence: str = Field(min_length=1, max_length=8000)
    provider_name: str = Field(min_length=1, max_length=200)
    service_or_contract_reference: str = Field(min_length=1, max_length=500)
    provider_confirmed_by: str = Field(min_length=1, max_length=200)
    provider_confirmation_reference: str = Field(min_length=1, max_length=500)
    activation_instructions: str = Field(min_length=1, max_length=8000)
    valid_until: date | None = None
    review_due_date: date | None = None

    @field_validator("verified_at")
    @classmethod
    def require_arrangement_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Verification timestamp must include a timezone")
        return value

    @field_validator("verification_evidence", "provider_name", "service_or_contract_reference", "provider_confirmed_by", "provider_confirmation_reference", "activation_instructions")
    @classmethod
    def require_arrangement_evidence(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Provider and verification evidence cannot be blank")
        return value


class SafetyEmergencyEvacuationArrangementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    arrangement_type: str
    arrangement_name: str
    provider_name: str | None
    service_or_contract_reference: str | None
    primary_emergency_number: str | None
    alternative_emergency_number: str | None
    operational_contact: str | None
    activation_instructions: str | None
    coverage_or_limitations: str | None
    company_coverage_details: str | None
    verification_status: str
    verified_at: datetime | None
    verified_by_user_id: UUID | None
    verification_evidence: str | None
    provider_confirmed_by: str | None
    provider_confirmation_reference: str | None
    valid_until: date | None
    review_due_date: date | None
    notes: str | None


class SafetyEmergencyEvacuationArrangementLifecycleEventRead(BaseModel):
    """A recorded evacuation-arrangement lifecycle event, not live provider availability."""
    id: UUID
    event_type: Literal["created", "verified", "review_required", "retired", "superseded"]
    occurred_at: datetime
    actor_user_id: UUID | None
    details: dict[str, Any]


class SafetyEmergencyEvacuationArrangementVerificationEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    arrangement_id: UUID
    verified_at: datetime
    verification_evidence: str
    provider_name: str
    service_or_contract_reference: str
    provider_confirmed_by: str
    provider_confirmation_reference: str
    activation_instructions: str
    valid_until: date | None
    review_due_date: date | None
    recorded_by_user_id: UUID
    created_at: datetime


class SafetyEmergencyResponseProcedureCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    procedure_type: Literal["fire", "tsunami", "medical_emergency", "evacuation", "communications_failure", "severe_weather", "security", "other"]
    procedure_name: str = Field(min_length=1, max_length=200)
    version_number: int = Field(default=1, ge=1)
    scope_or_location: str | None = Field(default=None, max_length=300)
    procedure_content: str = Field(min_length=1, max_length=30000)
    effective_from: date | None = None
    review_due_date: date | None = None

    @field_validator("procedure_name", "scope_or_location", "procedure_content")
    @classmethod
    def trim_procedure_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def require_content_and_valid_review_date(self):
        if not self.procedure_content:
            raise ValueError("Procedure content cannot be blank")
        if self.effective_from and self.review_due_date and self.review_due_date < self.effective_from:
            raise ValueError("Review date cannot precede the effective date")
        return self


class SafetyEmergencyResponseProcedureApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    approved_at: datetime
    approval_evidence: str = Field(min_length=1, max_length=8000)
    approval_reference: str = Field(min_length=1, max_length=500)
    effective_from: date | None = None
    review_due_date: date | None = None

    @field_validator("approved_at")
    @classmethod
    def require_procedure_approval_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Approval timestamp must include a timezone")
        return value

    @field_validator("approval_evidence", "approval_reference")
    @classmethod
    def require_procedure_approval_evidence(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Approval evidence and reference cannot be blank")
        return value


class SafetyEmergencyResponseProcedureReviewRequired(BaseModel):
    model_config = ConfigDict(extra="forbid")
    review_required_at: datetime
    reason: str = Field(min_length=1, max_length=2000)
    evidence: str = Field(min_length=1, max_length=8000)
    reference: str = Field(min_length=1, max_length=500)

    @field_validator("review_required_at")
    @classmethod
    def require_review_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Review-required timestamp must include a timezone")
        return value

    @field_validator("reason", "evidence", "reference")
    @classmethod
    def require_review_details(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Review reason, evidence and reference cannot be blank")
        return value



class SafetyEmergencyResponseProcedureRetirement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    retired_at: datetime
    reason: str = Field(min_length=1, max_length=2000)
    evidence: str = Field(min_length=1, max_length=8000)
    reference: str = Field(min_length=1, max_length=500)

    @field_validator("retired_at")
    @classmethod
    def require_retirement_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Retirement timestamp must include a timezone")
        return value

    @field_validator("reason", "evidence", "reference")
    @classmethod
    def require_retirement_details(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Retirement reason, evidence and reference cannot be blank")
        return value


class SafetyEmergencyResponseProcedureRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    procedure_type: str
    procedure_name: str
    version_number: int
    scope_or_location: str | None
    procedure_content: str
    approval_status: str
    effective_from: date | None
    review_due_date: date | None
    approved_at: datetime | None
    approved_by_user_id: UUID | None
    approval_evidence: str | None
    approval_reference: str | None
    created_by_user_id: UUID


class SafetyEmergencyEvacuationArrangementStatusRead(BaseModel):
    """Date-aware record currency; never a statement of live provider availability."""
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    arrangement_type: str
    arrangement_name: str
    verification_status: str
    verification_currency: Literal[
        "unverified", "retired", "review_required", "expired", "review_due",
        "verified_not_past_recorded_dates",
    ]
    as_of_date: date
    valid_until: date | None
    review_due_date: date | None
    availability_confirmed: Literal[False] = False



class SafetyEmergencyResponseProcedureStatusRead(BaseModel):
    """Approval and recorded-date currency; not a claim that a procedure is operationally suitable."""
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    procedure_type: str
    procedure_name: str
    version_number: int
    approval_status: str
    procedure_currency: Literal[
        "draft", "unverified", "retired", "review_required", "not_yet_effective",
        "review_date_unspecified", "review_overdue", "review_due",
        "effective_date_unspecified", "approved_within_recorded_dates",
    ]
    as_of_date: date
    effective_from: date | None
    review_due_date: date | None


class SafetyEmergencyInstructionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    emergency_type: Literal["fire", "tsunami", "medical_emergency", "evacuation", "communications_failure", "severe_weather", "security", "other"]
    issuing_authority: str = Field(min_length=1, max_length=200)
    affected_scope_type: Literal["company", "camp", "project", "location"]
    affected_scope_description: str = Field(min_length=1, max_length=500)
    immediate_instructions: str = Field(min_length=1, max_length=12000)
    intended_recipients: str = Field(min_length=1, max_length=4000)
    issued_at: datetime

    @field_validator("issued_at")
    @classmethod
    def require_instruction_issue_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Emergency instruction issue timestamp must include a timezone")
        return value

    @field_validator("issuing_authority", "affected_scope_description", "immediate_instructions", "intended_recipients")
    @classmethod
    def trim_instruction_issue_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Emergency instruction fields cannot be blank")
        return value


class SafetyEmergencyInstructionEventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_type: Literal["instruction_updated", "delivery_recorded", "acknowledgement_recorded", "action_recorded", "cancelled"]
    event_at: datetime
    recipient_reference: str | None = Field(default=None, max_length=300)
    delivery_status: Literal["delivered", "not_delivered", "unable_to_confirm"] | None = None
    acknowledgement_status: Literal["acknowledged", "declined", "unable_to_acknowledge"] | None = None
    revised_instructions: str | None = Field(default=None, max_length=12000)
    event_details: str = Field(min_length=1, max_length=8000)
    evidence_reference: str | None = Field(default=None, max_length=500)

    @field_validator("event_at")
    @classmethod
    def require_instruction_event_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Emergency instruction event timestamp must include a timezone")
        return value

    @field_validator("recipient_reference", "revised_instructions", "evidence_reference")
    @classmethod
    def trim_optional_instruction_event_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @field_validator("event_details")
    @classmethod
    def require_instruction_event_details(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Factual event details are required")
        return value

    @model_validator(mode="after")
    def validate_instruction_event_evidence(self):
        if not self.event_details:
            raise ValueError("Factual event details are required")
        if self.event_type == "delivery_recorded":
            if not self.recipient_reference or not self.delivery_status:
                raise ValueError("Delivery records require a recipient and an explicit delivery result")
        elif self.delivery_status is not None:
            raise ValueError("Delivery status is only valid for delivery events")
        if self.event_type == "acknowledgement_recorded":
            if not self.recipient_reference or not self.acknowledgement_status:
                raise ValueError("Acknowledgement records require a recipient and an explicit acknowledgement result")
        elif self.acknowledgement_status is not None:
            raise ValueError("Acknowledgement status is only valid for acknowledgement events")
        if self.event_type == "instruction_updated":
            if not self.revised_instructions:
                raise ValueError("Instruction updates require the complete revised instruction text")
        elif self.revised_instructions is not None:
            raise ValueError("Revised instruction text is only valid for update events")
        return self


class SafetyEmergencyInstructionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    emergency_type: str
    issuing_authority: str
    affected_scope_type: str
    affected_scope_description: str
    immediate_instructions: str
    intended_recipients: str
    issued_at: datetime
    issued_by_user_id: UUID
    status: str
    cancelled_at: datetime | None


class SafetyEmergencyInstructionEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    instruction_id: UUID
    event_type: str
    event_at: datetime
    recorded_by_user_id: UUID
    recipient_reference: str | None
    delivery_status: str | None
    acknowledgement_status: str | None
    revised_instructions: str | None
    event_details: str
    evidence_reference: str | None


class SafetyEmergencyResponseProcedureSupersessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    replacement_procedure_id: UUID
    superseded_at: datetime
    reason: str = Field(min_length=1, max_length=6000)
    evidence: str = Field(min_length=1, max_length=8000)
    reference: str = Field(min_length=1, max_length=500)

    @field_validator("reason", "evidence", "reference")
    @classmethod
    def clean_procedure_supersession_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Supersession reason, evidence and reference are required")
        return value

    @field_validator("superseded_at")
    @classmethod
    def require_procedure_supersession_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Procedure supersession timestamp must include a timezone")
        return value


class SafetyEmergencyResponseProcedureSupersessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    superseded_procedure_id: UUID
    replacement_procedure_id: UUID
    reason: str
    evidence: str
    reference: str
    superseded_at: datetime
    superseded_by_user_id: UUID
    created_at: datetime
    updated_at: datetime
