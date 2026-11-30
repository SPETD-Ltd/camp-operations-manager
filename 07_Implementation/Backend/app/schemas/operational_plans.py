import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


PlanPriority = Literal["high", "normal", "low"]


class OperationalPlanRevisionFields(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    objective: str | None = Field(default=None, max_length=10000)
    project_location_id: uuid.UUID | None = None
    responsible_team_leader_appointment_id: uuid.UUID | None = None
    planned_start_date: date | None = None
    planned_completion_date: date | None = None
    estimated_duration_hours: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    priority: PlanPriority = "normal"

    @field_validator("title", "description", "objective")
    @classmethod
    def clean_text(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        return value

    @model_validator(mode="after")
    def valid_dates(self):
        if (
            self.planned_start_date is not None
            and self.planned_completion_date is not None
            and self.planned_completion_date < self.planned_start_date
        ):
            raise ValueError("Planned completion cannot precede planned start.")
        return self


class OperationalPlanCreate(OperationalPlanRevisionFields):
    code: str = Field(min_length=1, max_length=30)
    revision_reason: str = Field(min_length=1, max_length=5000)

    @field_validator("code")
    @classmethod
    def clean_code(cls, value):
        value = value.strip().upper()
        if not value:
            raise ValueError("Plan code cannot be blank.")
        return value

    @field_validator("revision_reason")
    @classmethod
    def clean_revision_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A revision reason is required.")
        return value


class OperationalPlanRevisionCreate(OperationalPlanRevisionFields):
    revision_reason: str = Field(min_length=1, max_length=5000)

    @field_validator("revision_reason")
    @classmethod
    def clean_revision_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A revision reason is required.")
        return value


class OperationalPlanRevisionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    objective: str | None = Field(default=None, max_length=10000)
    project_location_id: uuid.UUID | None = None
    responsible_team_leader_appointment_id: uuid.UUID | None = None
    planned_start_date: date | None = None
    planned_completion_date: date | None = None
    estimated_duration_hours: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    priority: PlanPriority | None = None

    @field_validator("title", "description", "objective")
    @classmethod
    def clean_text(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        return value


class OperationalPlanRevisionDecision(BaseModel):
    decision: Literal["approve", "reject"]
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A decision reason is required.")
        return value


class OperationalPlanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    code: str
    created_by_user_id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime


class OperationalPlanRevisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    plan_id: uuid.UUID
    revision_number: int
    title: str
    description: str | None
    objective: str | None
    project_location_id: uuid.UUID | None
    responsible_team_leader_appointment_id: uuid.UUID | None
    planned_start_date: date | None
    planned_completion_date: date | None
    estimated_duration_hours: Decimal | None
    priority: str
    status: str
    revision_reason: str
    created_by_user_id: uuid.UUID
    submitted_by_user_id: uuid.UUID | None
    submitted_at: datetime | None
    decision_by_user_id: uuid.UUID | None
    decision_at: datetime | None
    decision_reason: str | None
    created_at: datetime
    updated_at: datetime
