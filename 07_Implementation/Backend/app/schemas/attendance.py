from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AttendanceWorkEntryCreate(BaseModel):
    assignment_id: UUID
    site_id: UUID
    position_id: UUID
    project_id: UUID | None = None
    ordinary_hours: Decimal = Field(gt=0, le=24, max_digits=6, decimal_places=2)
    notes: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def clean_notes(self):
        if self.notes is not None:
            self.notes = self.notes.strip() or None
        return self


class AttendanceCreate(BaseModel):
    work_date: date
    shift_type: Literal["standard", "security_day", "security_night"] = "standard"
    status: Literal["present", "absent", "sick", "leave"]
    notes: str | None = Field(default=None, max_length=5000)
    work_entries: list[AttendanceWorkEntryCreate] = Field(default_factory=list, max_length=30)

    @model_validator(mode="after")
    def validate_record(self):
        if self.notes is not None:
            self.notes = self.notes.strip() or None
        if self.status == "present" and not self.work_entries:
            raise ValueError("Present attendance requires at least one work entry.")
        if self.status != "present" and self.work_entries:
            raise ValueError("Work entries are only allowed for present attendance.")
        if sum((entry.ordinary_hours for entry in self.work_entries), Decimal("0")) > 24:
            raise ValueError("Total ordinary hours cannot exceed 24 per attendance record.")
        return self


class AttendanceWorkEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    assignment_id: UUID
    site_id: UUID
    position_id: UUID
    project_id: UUID | None
    ordinary_hours: Decimal
    notes: str | None


class AttendanceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    employee_id: UUID
    work_date: date
    shift_type: str
    status: str
    notes: str | None
    revision: int
    work_entries: list[AttendanceWorkEntryRead]
