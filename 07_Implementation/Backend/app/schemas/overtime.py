from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


Hours = Field(ge=0, le=24, max_digits=6, decimal_places=2)


class OvertimeCreate(BaseModel):
    assignment_id: UUID
    site_id: UUID
    position_id: UUID
    project_id: UUID | None = None
    category: Literal[
        "weekday", "saturday_afternoon", "sunday",
        "public_holiday", "security_exception",
    ]
    requested_hours: Decimal = Field(default=Decimal("0"), ge=0, le=24, max_digits=6, decimal_places=2)
    actual_hours: Decimal = Field(default=Decimal("0"), ge=0, le=24, max_digits=6, decimal_places=2)
    notes: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def validate_entry(self):
        if self.requested_hours <= 0 and self.actual_hours <= 0:
            raise ValueError("Enter requested hours, actual hours, or both.")
        if self.notes is not None:
            self.notes = self.notes.strip() or None
        return self


class OvertimeActualUpdate(BaseModel):
    actual_hours: Decimal = Field(ge=0, le=24, max_digits=6, decimal_places=2)
    notes: str | None = Field(default=None, max_length=5000)


class OvertimeDecision(BaseModel):
    approved_hours: Decimal = Field(ge=0, le=24, max_digits=6, decimal_places=2)
    notes: str | None = Field(default=None, max_length=5000)


class OvertimeReconciliation(BaseModel):
    reason: str = Field(min_length=1, max_length=5000)

    @model_validator(mode="after")
    def clean_reason(self):
        self.reason = self.reason.strip()
        if not self.reason:
            raise ValueError("A reconciliation reason is required.")
        return self


class OvertimeReject(BaseModel):
    reason: str = Field(min_length=1, max_length=5000)

    @model_validator(mode="after")
    def clean_reason(self):
        self.reason = self.reason.strip()
        if not self.reason:
            raise ValueError("A rejection reason is required.")
        return self


class OvertimeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    attendance_id: UUID
    employee_id: UUID
    assignment_id: UUID
    site_id: UUID
    department_id: UUID | None
    position_id: UUID
    project_id: UUID | None
    work_date: date
    category: str
    requested_hours: Decimal
    approved_hours: Decimal
    actual_hours: Decimal
    approval_status: str
    requested_by: UUID | None
    requested_at: datetime | None
    approved_by: UUID | None
    approved_at: datetime | None
    actual_recorded_by: UUID | None
    actual_recorded_at: datetime | None
    review_required: bool
    attendance_reconciliation_required: bool
    review_reason: str | None
    attendance_revision: int
    notes: str | None


class OvertimeReviewEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    overtime_id: UUID
    actor_user_id: UUID
    action: str
    notes: str | None
    details: dict | None
    created_at: datetime
