import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class AssignmentCreate(BaseModel):
    site_id: uuid.UUID
    position_id: uuid.UUID
    start_date: date
    department_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None
    end_date: date | None = None
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value):
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def valid_dates(self):
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("End date cannot be before start date")
        return self


class AssignmentUpdate(BaseModel):
    site_id: uuid.UUID | None = None
    position_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None
    start_date: date | None = None
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value):
        return value.strip() or None if value is not None else None


class AssignmentEnd(BaseModel):
    end_date: date


class AssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    employee_id: uuid.UUID
    site_id: uuid.UUID
    department_id: uuid.UUID | None
    project_id: uuid.UUID | None
    position_id: uuid.UUID
    start_date: date
    end_date: date | None
    notes: str | None
