import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


TaskPriority = Literal["high", "normal", "low"]
TaskStatusChangeValue = Literal["in_progress", "blocked", "suspended", "cancelled"]


class OperationalTaskCreate(BaseModel):
    task_code: str = Field(min_length=1, max_length=40)
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    expected_outcome: str | None = Field(default=None, max_length=10000)
    category_code: str = Field(min_length=1, max_length=60)
    priority: TaskPriority = "normal"
    plan_revision_id: uuid.UUID | None = None
    stage_id: uuid.UUID | None = None
    activity_id: uuid.UUID | None = None
    project_location_id: uuid.UUID | None = None
    planned_start_date: date | None = None
    target_completion_date: date | None = None
    expected_duration_hours: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    completion_criteria: str | None = Field(default=None, max_length=10000)
    approval_required: bool = True
    acknowledgement_required: bool = False
    verification_required: bool = True

    @field_validator("task_code", "category_code")
    @classmethod
    def clean_code(cls, value):
        value = value.strip().upper()
        if not value:
            raise ValueError("Code cannot be blank.")
        return value

    @field_validator("title")
    @classmethod
    def clean_title(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Task title cannot be blank.")
        return value

    @field_validator("description", "expected_outcome", "completion_criteria")
    @classmethod
    def clean_text(cls, value):
        return value.strip() or None if value is not None else None

    @field_validator("target_completion_date")
    @classmethod
    def no_invalid_target_date(cls, value, info):
        start = info.data.get("planned_start_date")
        if value is not None and start is not None and value < start:
            raise ValueError("Target completion cannot precede planned start.")
        return value


class OperationalTaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    expected_outcome: str | None = Field(default=None, max_length=10000)
    category_code: str | None = Field(default=None, min_length=1, max_length=60)
    priority: TaskPriority | None = None
    plan_revision_id: uuid.UUID | None = None
    stage_id: uuid.UUID | None = None
    activity_id: uuid.UUID | None = None
    project_location_id: uuid.UUID | None = None
    planned_start_date: date | None = None
    target_completion_date: date | None = None
    expected_duration_hours: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    completion_criteria: str | None = Field(default=None, max_length=10000)
    acknowledgement_required: bool | None = None
    verification_required: bool | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Task title cannot be blank.")
        return value

    @field_validator("category_code")
    @classmethod
    def clean_category(cls, value):
        if value is None:
            return None
        value = value.strip().upper()
        if not value:
            raise ValueError("Task category cannot be blank.")
        return value

    @field_validator("description", "expected_outcome", "completion_criteria")
    @classmethod
    def clean_text(cls, value):
        return value.strip() or None if value is not None else None


class OperationalTaskApprovalDecision(BaseModel):
    decision: Literal["approve", "reject"]
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A decision reason is required.")
        return value


class OperationalTaskAssignmentCreate(BaseModel):
    employee_id: uuid.UUID
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("An assignment reason is required.")
        return value


class OperationalTaskAcknowledge(BaseModel):
    note: str | None = Field(default=None, max_length=5000)

    @field_validator("note")
    @classmethod
    def clean_note(cls, value):
        return value.strip() or None if value is not None else None


class OperationalTaskStatusChange(BaseModel):
    new_status: TaskStatusChangeValue
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A status-change reason is required.")
        return value


class OperationalTaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    plan_revision_id: uuid.UUID | None
    plan_revision_visibility: Literal["visible", "restricted", "none"] = "none"
    stage_id: uuid.UUID | None
    stage_visibility: Literal["visible", "restricted", "none"] = "none"
    activity_id: uuid.UUID | None
    activity_visibility: Literal["visible", "restricted", "none"] = "none"
    task_code: str
    title: str
    description: str | None
    expected_outcome: str | None
    category_code: str
    priority: str
    project_location_id: uuid.UUID | None
    project_location_visibility: Literal["visible", "restricted", "none"] = "none"
    responsible_employee_id: uuid.UUID | None
    responsible_employee_visibility: Literal["visible", "restricted", "none"] = "none"
    issuing_authority_user_id: uuid.UUID | None
    planned_start_date: date | None
    target_completion_date: date | None
    expected_duration_hours: Decimal | None
    completion_criteria: str | None
    approval_required: bool
    acknowledgement_required: bool
    verification_required: bool
    status: str
    created_by_user_id: uuid.UUID | None
    acknowledged_at: datetime | None
    acknowledged_by_user_id: uuid.UUID | None
    acknowledgement_note: str | None
    actual_start_at: datetime | None
    blocked_at: datetime | None
    blocked_by_user_id: uuid.UUID | None
    blocked_reason: str | None
    suspended_at: datetime | None
    suspended_by_user_id: uuid.UUID | None
    suspension_reason: str | None
    cancelled_at: datetime | None
    cancelled_by_user_id: uuid.UUID | None
    cancellation_reason: str | None
    completed_at: datetime | None
    verified_at: datetime | None
    verified_by_user_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class OperationalTaskStatusHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    task_id: uuid.UUID
    previous_status: str | None
    new_status: str
    changed_at: datetime
    changed_by_user_id: uuid.UUID | None
    reason: str | None


class OperationalTaskAssignmentHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    task_id: uuid.UUID
    previous_employee_id: uuid.UUID | None
    previous_employee_visibility: Literal["visible", "restricted", "none"] = "none"
    new_employee_id: uuid.UUID | None
    new_employee_visibility: Literal["visible", "restricted", "none"] = "none"
    assigned_by_user_id: uuid.UUID | None
    assigned_at: datetime
    reason: str | None
