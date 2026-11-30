import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


EvidenceBasis = Literal[
    "self_reported",
    "reference_supported",
    "company_observed",
    "external_documented",
]
ExperienceReviewOutcome = Literal[
    "corroborated",
    "not_corroborated",
    "disputed",
    "requires_follow_up",
]
ExperienceReviewMethod = Literal[
    "reference_checked",
    "company_work_records_reviewed",
    "practical_demonstration",
    "external_document_checked",
    "management_review",
    "other",
]


class EmployeeExperienceCreate(BaseModel):
    skill_or_activity: str = Field(min_length=1, max_length=200)
    equipment_type_or_professional_area: str | None = Field(default=None, max_length=200)
    employer_or_organisation: str | None = Field(default=None, max_length=200)
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool = False
    experience_duration_months: int | None = Field(default=None, ge=0, le=1200)
    operating_conditions: str | None = Field(default=None, max_length=5000)
    work_performed: str = Field(min_length=1, max_length=10000)
    evidence_basis: EvidenceBasis
    evidence_summary: str | None = Field(default=None, max_length=10000)

    @field_validator("skill_or_activity", "work_performed")
    @classmethod
    def clean_required_text(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank.")
        return value

    @field_validator(
        "equipment_type_or_professional_area",
        "employer_or_organisation",
        "operating_conditions",
        "evidence_summary",
    )
    @classmethod
    def clean_optional_text(cls, value):
        if value is None:
            return None
        return value.strip() or None

    @model_validator(mode="after")
    def validate_experience_dates(self):
        today = date.today()
        if self.start_date is not None and self.start_date > today:
            raise ValueError("Experience start date cannot be in the future.")
        if self.end_date is not None and self.end_date > today:
            raise ValueError("Experience end date cannot be in the future.")
        if self.start_date is not None and self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("Experience end date cannot precede start date.")
        if self.is_current and self.end_date is not None:
            raise ValueError("A current experience record cannot have an end date.")
        return self


class EmployeeExperienceReviewCreate(BaseModel):
    review_outcome: ExperienceReviewOutcome
    review_method: ExperienceReviewMethod
    reviewed_at: datetime
    review_source: str | None = Field(default=None, max_length=2000)
    findings: str = Field(min_length=1, max_length=10000)

    @field_validator("reviewed_at")
    @classmethod
    def require_timezone(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("reviewed_at must include a timezone.")
        return value

    @field_validator("review_source", "findings")
    @classmethod
    def clean_text(cls, value):
        if value is None:
            return None
        return value.strip() or None

    @model_validator(mode="after")
    def validate_review_source(self):
        if self.review_method in (
            "reference_checked",
            "external_document_checked",
            "other",
        ) and not self.review_source:
            raise ValueError("A review source is required for this review method.")
        if not self.findings:
            raise ValueError("Review findings are required.")
        return self


class EmployeeExperienceWithdraw(BaseModel):
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A reason is required.")
        return value


class EmployeeExperienceEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    experience_id: uuid.UUID
    employee_id: uuid.UUID
    event_type: str
    event_at: datetime
    actor_user_id: uuid.UUID
    review_outcome: str | None
    review_method: str | None
    review_source: str | None
    findings: str | None
    reason: str | None
    created_at: datetime
    updated_at: datetime


class EmployeeExperienceRead(BaseModel):
    id: uuid.UUID
    company_id: uuid.UUID
    employee_id: uuid.UUID
    skill_or_activity: str
    equipment_type_or_professional_area: str | None
    employer_or_organisation: str | None
    start_date: date | None
    end_date: date | None
    is_current: bool
    experience_duration_months: int | None
    operating_conditions: str | None
    work_performed: str
    evidence_basis: str
    evidence_summary: str | None
    recorded_at: datetime
    recorded_by_user_id: uuid.UUID
    record_status: str
    status_changed_at: datetime | None
    status_changed_by_user_id: uuid.UUID | None
    status_reason: str | None
    review_status: str
    latest_review_event_id: uuid.UUID | None
    latest_reviewed_at: datetime | None
    latest_review_method: str | None
    latest_review_source: str | None
    latest_review_findings: str | None
    created_at: datetime
    updated_at: datetime
