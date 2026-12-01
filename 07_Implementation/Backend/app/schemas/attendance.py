from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AttendanceWorkEntryCreate(BaseModel):
    assignment_id: UUID
    site_id: UUID
    position_id: UUID
    project_id: UUID | None = None
    ordinary_hours: Decimal = Field(ge=0, le=24, max_digits=6, decimal_places=2)
    rain_hours: Decimal = Field(
        default=Decimal("0"), ge=0, le=24,
        max_digits=6, decimal_places=2,
    )
    notes: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def validate_hours(self):
        if self.ordinary_hours + self.rain_hours <= 0:
            raise ValueError("An entry must contain ordinary hours or rain hours.")
        if self.ordinary_hours + self.rain_hours > 24:
            raise ValueError("Combined ordinary and rain hours cannot exceed 24.")
        return self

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
        total_hours = sum(
            (entry.ordinary_hours + entry.rain_hours for entry in self.work_entries),
            Decimal("0"),
        )
        if total_hours > 24:
            raise ValueError("Combined ordinary and rain hours cannot exceed 24 per attendance record.")
        return self


class AttendanceCorrection(AttendanceCreate):
    reason: str = Field(min_length=1, max_length=5000)

    @model_validator(mode="after")
    def clean_reason(self):
        self.reason = self.reason.strip()
        if not self.reason:
            raise ValueError("A correction reason is required.")
        return self


class AttendanceDraftUpdate(AttendanceCreate):
    reason: str = Field(min_length=1, max_length=5000)

    @model_validator(mode="after")
    def clean_reason(self):
        self.reason = self.reason.strip()
        if not self.reason:
            raise ValueError("A draft update reason is required.")
        return self


class AttendanceWorkEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    assignment_id: UUID
    site_id: UUID
    position_id: UUID
    project_id: UUID | None
    ordinary_hours: Decimal
    rain_hours: Decimal
    rain_rate_snapshot: Decimal | None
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
    workflow_status: str
    submitted_by: UUID | None
    submitted_at: datetime | None
    approved_by: UUID | None
    approved_at: datetime | None
    work_entries: list[AttendanceWorkEntryRead]



class AttendanceReviewAction(BaseModel):
    notes: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def clean_notes(self):
        if self.notes is not None:
            self.notes = self.notes.strip() or None
        return self


class AttendanceReturnForCorrection(BaseModel):
    reason: str = Field(min_length=1, max_length=5000)

    @model_validator(mode="after")
    def clean_reason(self):
        self.reason = self.reason.strip()
        if not self.reason:
            raise ValueError("A reason is required when returning attendance for correction.")
        return self


class AttendanceReviewEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    attendance_id: UUID
    actor_user_id: UUID
    action: str
    revision: int
    notes: str | None
    details: dict | None
    created_at: datetime
