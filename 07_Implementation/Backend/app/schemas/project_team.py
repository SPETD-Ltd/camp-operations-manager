import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ProjectTeamAppointmentCreate(BaseModel):
    employee_id: uuid.UUID
    responsibility: Literal["team_leader", "team_clerk"]
    start_date: date
    end_date: date | None = None
    scope_of_responsibility: str | None = Field(default=None, max_length=5000)
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("scope_of_responsibility", "notes")
    @classmethod
    def clean_text(cls, value):
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def valid_dates(self):
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("End date cannot be before the appointment start date")
        return self


class ProjectTeamAppointmentEnd(BaseModel):
    end_date: date


class ProjectTeamAppointmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    employee_id: uuid.UUID
    responsibility: str
    start_date: date
    end_date: date | None
    assigned_by_user_id: uuid.UUID
    scope_of_responsibility: str | None
    notes: str | None
