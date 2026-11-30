import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


VerificationOutcome = Literal["verified", "not_verified", "requires_follow_up"]
VerificationMethod = Literal[
    "original_document",
    "issuing_organisation",
    "official_registry",
    "external_database",
    "other",
]


class EmployeeQualificationCreate(BaseModel):
    qualification_name: str = Field(min_length=1, max_length=200)
    category_code: str = Field(min_length=1, max_length=60)
    issuing_organisation: str = Field(min_length=1, max_length=200)
    certificate_number: str | None = Field(default=None, max_length=120)
    issue_date: date | None = None
    expiry_date: date | None = None
    jurisdiction: str | None = Field(default=None, max_length=160)
    applicable_activities: str | None = Field(default=None, max_length=5000)
    evidence_summary: str | None = Field(default=None, max_length=10000)

    @field_validator("qualification_name", "issuing_organisation")
    @classmethod
    def clean_required_text(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank.")
        return value

    @field_validator("category_code")
    @classmethod
    def clean_category(cls, value):
        value = value.strip().upper()
        if not value:
            raise ValueError("Category code cannot be blank.")
        return value

    @field_validator(
        "certificate_number", "jurisdiction", "applicable_activities", "evidence_summary"
    )
    @classmethod
    def clean_optional_text(cls, value):
        if value is None:
            return None
        return value.strip() or None

    @model_validator(mode="after")
    def validate_dates(self):
        if (
            self.issue_date is not None
            and self.expiry_date is not None
            and self.expiry_date < self.issue_date
        ):
            raise ValueError("Expiry date cannot precede issue date.")
        return self


class EmployeeQualificationVerificationCreate(BaseModel):
    verification_outcome: VerificationOutcome
    verification_method: VerificationMethod
    verified_at: datetime
    original_document_inspected: bool = False
    issuing_organisation_checked: bool = False
    verification_source: str | None = Field(default=None, max_length=2000)
    concerns: str | None = Field(default=None, max_length=10000)

    @field_validator("verified_at")
    @classmethod
    def require_timezone(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("verified_at must include a timezone.")
        return value

    @field_validator("verification_source", "concerns")
    @classmethod
    def clean_optional_text(cls, value):
        if value is None:
            return None
        return value.strip() or None

    @model_validator(mode="after")
    def validate_verification_evidence(self):
        if self.verification_method == "original_document" and not self.original_document_inspected:
            raise ValueError("This method requires the original document to be marked as inspected.")
        if (
            self.verification_method == "issuing_organisation"
            and not self.issuing_organisation_checked
        ):
            raise ValueError("This method requires the issuing organisation to be marked as checked.")
        if (
            self.verification_method in ("official_registry", "external_database", "other")
            and not self.verification_source
        ):
            raise ValueError("A verification source is required for this method.")
        if self.verification_outcome == "verified" and not (
            self.original_document_inspected
            or self.issuing_organisation_checked
            or self.verification_source
        ):
            raise ValueError("A verified outcome requires recorded verification evidence.")
        return self


class EmployeeQualificationTransition(BaseModel):
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A reason is required.")
        return value


class EmployeeQualificationSupersede(EmployeeQualificationTransition):
    replacement_qualification_id: uuid.UUID


class EmployeeQualificationEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    qualification_id: uuid.UUID
    employee_id: uuid.UUID
    event_type: str
    event_at: datetime
    actor_user_id: uuid.UUID
    verification_outcome: str | None
    verification_method: str | None
    original_document_inspected: bool | None
    issuing_organisation_checked: bool | None
    verification_source: str | None
    concerns: str | None
    replacement_qualification_id: uuid.UUID | None
    reason: str | None
    created_at: datetime
    updated_at: datetime


class EmployeeQualificationRead(BaseModel):
    id: uuid.UUID
    company_id: uuid.UUID
    employee_id: uuid.UUID
    qualification_name: str
    category_code: str
    issuing_organisation: str
    certificate_number: str | None
    issue_date: date | None
    expiry_date: date | None
    jurisdiction: str | None
    applicable_activities: str | None
    evidence_summary: str | None
    recorded_at: datetime
    recorded_by_user_id: uuid.UUID
    record_status: str
    superseded_by_qualification_id: uuid.UUID | None
    status_changed_at: datetime | None
    status_changed_by_user_id: uuid.UUID | None
    status_reason: str | None
    validity_status: str
    verification_status: str
    latest_verification_event_id: uuid.UUID | None
    latest_verification_at: datetime | None
    latest_verification_method: str | None
    latest_verification_source: str | None
    latest_verification_concerns: str | None
    created_at: datetime
    updated_at: datetime
