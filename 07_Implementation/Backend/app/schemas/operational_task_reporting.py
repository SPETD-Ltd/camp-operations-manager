import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OperationalTaskProgressUpdateCreate(BaseModel):
    reported_by_employee_id: uuid.UUID | None = None
    work_completed: str = Field(min_length=1, max_length=10000)
    remaining_work: str | None = Field(default=None, max_length=10000)
    workforce_changes: str | None = Field(default=None, max_length=10000)
    machinery_used: str | None = Field(default=None, max_length=10000)
    materials_consumed: str | None = Field(default=None, max_length=10000)
    difficulties: str | None = Field(default=None, max_length=10000)
    revised_completion_estimate: date | None = None
    comments: str | None = Field(default=None, max_length=10000)

    @field_validator(
        "work_completed", "remaining_work", "workforce_changes",
        "machinery_used", "materials_consumed", "difficulties", "comments",
    )
    @classmethod
    def clean_text(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        return value


class OperationalTaskProgressUpdateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    task_id: uuid.UUID
    update_number: int
    reported_at: datetime
    reported_by_user_id: uuid.UUID | None
    reported_by_employee_id: uuid.UUID | None
    reported_by_employee_visibility: Literal["visible", "restricted", "none"] = "none"
    work_completed: str | None
    remaining_work: str | None
    workforce_changes: str | None
    machinery_used: str | None
    materials_consumed: str | None
    difficulties: str | None
    revised_completion_estimate: date | None
    comments: str | None
    created_at: datetime
    updated_at: datetime


class OperationalTaskCompletionReportCreate(BaseModel):
    actual_completion_at: datetime | None = None
    reported_by_employee_id: uuid.UUID | None = None
    work_performed: str = Field(min_length=1, max_length=20000)
    outstanding_items: str | None = Field(default=None, max_length=10000)
    completion_comments: str | None = Field(default=None, max_length=10000)
    evidence_summary: str | None = Field(default=None, max_length=10000)

    @field_validator("actual_completion_at")
    @classmethod
    def actual_completion_timestamp_aware(cls, value):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Actual completion timestamp must include a timezone.")
        return value

    @field_validator("work_performed", "outstanding_items", "completion_comments", "evidence_summary")
    @classmethod
    def clean_text(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        return value


class OperationalTaskCompletionDecision(BaseModel):
    decision: Literal["verify", "return"]
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A verification decision reason is required.")
        return value


class OperationalTaskCompletionReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    task_id: uuid.UUID
    report_number: int
    actual_completion_at: datetime
    reported_at: datetime
    reported_by_user_id: uuid.UUID | None
    reported_by_employee_id: uuid.UUID | None
    reported_by_employee_visibility: Literal["visible", "restricted", "none"] = "none"
    work_performed: str | None
    outstanding_items: str | None
    completion_comments: str | None
    evidence_summary: str | None
    verification_required: bool
    status: str
    decision_by_user_id: uuid.UUID | None
    decision_at: datetime | None
    decision_reason: str | None
    created_at: datetime
    updated_at: datetime
