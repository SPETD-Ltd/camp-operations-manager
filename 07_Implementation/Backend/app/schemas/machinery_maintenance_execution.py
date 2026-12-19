from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class MaintenanceStart(BaseModel):
    model_config = ConfigDict(extra="forbid")
    started_at: datetime

    @field_validator("started_at")
    @classmethod
    def timezone_required(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Timestamp must include a timezone")
        return value


class MaintenanceDefer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    deferred_until: datetime
    defer_reason: str = Field(min_length=1, max_length=2000)

    @field_validator("deferred_until")
    @classmethod
    def timezone_required(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Timestamp must include a timezone")
        return value

    @field_validator("defer_reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Deferral reason cannot be blank")
        return value


class MaintenanceComplete(BaseModel):
    model_config = ConfigDict(extra="forbid")
    performed_at: datetime
    performed_by_employee_id: UUID
    performed_meter_value: Decimal | None = Field(default=None, ge=0, max_digits=16, decimal_places=2)
    next_due_at: datetime | None = None
    next_due_meter_value: Decimal | None = Field(default=None, ge=0, max_digits=16, decimal_places=2)
    maintenance_reference: str | None = Field(default=None, max_length=120)
    notes: str | None = None

    @field_validator("performed_at", "next_due_at")
    @classmethod
    def timezone_required(cls, value):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Timestamp must include a timezone")
        return value

    @field_validator("maintenance_reference", "notes")
    @classmethod
    def clean_optional_text(cls, value):
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def meter_pair(self):
        if self.next_due_meter_value is not None and self.performed_meter_value is None:
            raise ValueError("A next meter threshold requires a performed meter reading")
        if self.next_due_at is None and self.next_due_meter_value is None:
            raise ValueError("Completion must record a next calendar or meter due point")
        if self.next_due_meter_value is not None and self.performed_meter_value is not None:
            if self.next_due_meter_value <= self.performed_meter_value:
                raise ValueError("Next meter threshold must exceed the performed reading")
        return self



class MaintenanceLabourEntryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    employee_id: UUID
    worked_at: datetime
    minutes_spent: int = Field(ge=1, le=1440)
    work_description: str = Field(min_length=1, max_length=2000)

    @field_validator("worked_at")
    @classmethod
    def timezone_required(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Work timestamp must include a timezone")
        return value

    @field_validator("work_description")
    @classmethod
    def clean_description(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Work description cannot be blank")
        return value


class MaintenanceLabourEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    maintenance_event_id: UUID
    employee_id: UUID
    recorded_by_user_id: UUID
    worked_at: datetime
    minutes_spent: int
    work_description: str
    created_at: datetime
