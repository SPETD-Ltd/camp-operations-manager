import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class WorkStageCreate(BaseModel):
    stage_code: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    sequence_no: int = Field(ge=1)
    responsible_employee_id: uuid.UUID | None = None
    project_location_id: uuid.UUID | None = None
    planned_start_date: date | None = None
    planned_completion_date: date | None = None
    estimated_duration_hours: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    completion_conditions: str | None = Field(default=None, max_length=10000)

    @field_validator("stage_code")
    @classmethod
    def clean_code(cls, value):
        value = value.strip().upper()
        if not value:
            raise ValueError("Stage code cannot be blank.")
        return value

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Stage name cannot be blank.")
        return value

    @field_validator("description", "completion_conditions")
    @classmethod
    def clean_text(cls, value):
        return value.strip() or None if value is not None else None


class WorkStageUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    sequence_no: int | None = Field(default=None, ge=1)
    responsible_employee_id: uuid.UUID | None = None
    project_location_id: uuid.UUID | None = None
    planned_start_date: date | None = None
    planned_completion_date: date | None = None
    estimated_duration_hours: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    completion_conditions: str | None = Field(default=None, max_length=10000)

    @field_validator("name", "description", "completion_conditions")
    @classmethod
    def clean_text(cls, value):
        return value.strip() or None if value is not None else None


class WorkStageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    plan_revision_id: uuid.UUID
    stage_code: str
    name: str
    description: str | None
    sequence_no: int
    responsible_employee_id: uuid.UUID | None
    project_location_id: uuid.UUID | None
    planned_start_date: date | None
    planned_completion_date: date | None
    estimated_duration_hours: Decimal | None
    completion_conditions: str | None
    created_at: datetime
    updated_at: datetime


class ActivityCreate(BaseModel):
    activity_code: str = Field(min_length=1, max_length=30)
    stage_id: uuid.UUID | None = None
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    expected_outcome: str | None = Field(default=None, max_length=10000)
    sequence_no: int = Field(ge=1)
    responsible_employee_id: uuid.UUID | None = None
    project_location_id: uuid.UUID | None = None
    planned_start_date: date | None = None
    planned_completion_date: date | None = None
    estimated_duration_hours: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    completion_criteria: str | None = Field(default=None, max_length=10000)

    @field_validator("activity_code")
    @classmethod
    def clean_code(cls, value):
        value = value.strip().upper()
        if not value:
            raise ValueError("Activity code cannot be blank.")
        return value

    @field_validator("title")
    @classmethod
    def clean_title(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Activity title cannot be blank.")
        return value

    @field_validator("description", "expected_outcome", "completion_criteria")
    @classmethod
    def clean_text(cls, value):
        return value.strip() or None if value is not None else None


class ActivityUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stage_id: uuid.UUID | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    expected_outcome: str | None = Field(default=None, max_length=10000)
    sequence_no: int | None = Field(default=None, ge=1)
    responsible_employee_id: uuid.UUID | None = None
    project_location_id: uuid.UUID | None = None
    planned_start_date: date | None = None
    planned_completion_date: date | None = None
    estimated_duration_hours: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    completion_criteria: str | None = Field(default=None, max_length=10000)

    @field_validator("title", "description", "expected_outcome", "completion_criteria")
    @classmethod
    def clean_text(cls, value):
        return value.strip() or None if value is not None else None


class ActivityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    plan_revision_id: uuid.UUID
    stage_id: uuid.UUID | None
    activity_code: str
    title: str
    description: str | None
    expected_outcome: str | None
    sequence_no: int
    responsible_employee_id: uuid.UUID | None
    project_location_id: uuid.UUID | None
    planned_start_date: date | None
    planned_completion_date: date | None
    estimated_duration_hours: Decimal | None
    completion_criteria: str | None
    created_at: datetime
    updated_at: datetime


class MilestoneCreate(BaseModel):
    milestone_code: str = Field(min_length=1, max_length=30)
    stage_id: uuid.UUID | None = None
    activity_id: uuid.UUID | None = None
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    sequence_no: int = Field(ge=1)
    responsible_employee_id: uuid.UUID | None = None
    planned_date: date | None = None
    completion_evidence_requirements: str | None = Field(default=None, max_length=10000)

    @field_validator("milestone_code")
    @classmethod
    def clean_code(cls, value):
        value = value.strip().upper()
        if not value:
            raise ValueError("Milestone code cannot be blank.")
        return value

    @field_validator("title")
    @classmethod
    def clean_title(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Milestone title cannot be blank.")
        return value

    @field_validator("description", "completion_evidence_requirements")
    @classmethod
    def clean_text(cls, value):
        return value.strip() or None if value is not None else None


class MilestoneUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stage_id: uuid.UUID | None = None
    activity_id: uuid.UUID | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    sequence_no: int | None = Field(default=None, ge=1)
    responsible_employee_id: uuid.UUID | None = None
    planned_date: date | None = None
    completion_evidence_requirements: str | None = Field(default=None, max_length=10000)

    @field_validator("title", "description", "completion_evidence_requirements")
    @classmethod
    def clean_text(cls, value):
        return value.strip() or None if value is not None else None


class MilestoneRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    plan_revision_id: uuid.UUID
    stage_id: uuid.UUID | None
    activity_id: uuid.UUID | None
    milestone_code: str
    title: str
    description: str | None
    sequence_no: int
    responsible_employee_id: uuid.UUID | None
    planned_date: date | None
    completion_evidence_requirements: str | None
    created_at: datetime
    updated_at: datetime
