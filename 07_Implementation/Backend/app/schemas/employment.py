import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.employee import EmployeeRead


class EmploymentStatusClose(BaseModel):
    status: Literal["resigned", "dismissed", "deceased"]
    effective_date: date
    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("A reason is required.")
        return value


class EmploymentPeriodRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    employee_id: uuid.UUID
    start_date: date
    end_date: date | None
    status: str
    status_changed_at: datetime | None
    status_changed_by_user_id: uuid.UUID | None
    status_reason: str | None


class EmploymentStatusEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    employee_id: uuid.UUID
    employment_period_id: uuid.UUID
    event_type: str
    from_status: str | None
    to_status: str
    effective_date: date
    actor_user_id: uuid.UUID
    reason: str | None


class EmploymentStatusChangeRead(BaseModel):
    employee: EmployeeRead
    employment_period: EmploymentPeriodRead
    event: EmploymentStatusEventRead


class EmploymentRehireCreate(BaseModel):
    site_id: uuid.UUID
    position_id: uuid.UUID
    start_date: date
    department_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None



class EmploymentPeriodHistoryRead(BaseModel):
    """Non-narrative period summary; HR reasons remain separately protected."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    start_date: date
    end_date: date | None
    status: str
    status_changed_at: datetime | None


class EmploymentStatusEventHistoryRead(BaseModel):
    """Non-narrative event summary without actor identity or free-text reason."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    employment_period_id: uuid.UUID
    event_type: str
    from_status: str | None
    to_status: str
    effective_date: date
    created_at: datetime


class EmploymentHistoryRead(BaseModel):
    employee_id: uuid.UUID
    periods: list[EmploymentPeriodHistoryRead]
    events: list[EmploymentStatusEventHistoryRead]
