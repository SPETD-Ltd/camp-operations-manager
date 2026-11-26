import uuid
from datetime import date

from pydantic import BaseModel, Field, field_validator

from app.schemas.assignment import AssignmentRead
from app.schemas.employee import EmployeeCreate, EmployeeRead


class EmployeeOnboardCreate(EmployeeCreate):
    site_id: uuid.UUID
    position_id: uuid.UUID
    start_date: date
    department_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value):
        return value.strip() or None if value is not None else None


class EmployeeOnboardRead(BaseModel):
    employee: EmployeeRead
    assignment: AssignmentRead
