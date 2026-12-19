from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class MachineryMaintenancePlanCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plan_code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=160)
    machinery_type_id: UUID | None = None
    machinery_asset_id: UUID | None = None
    maintenance_type: Literal["preventive", "lubrication", "inspection", "overhaul", "service", "other"]
    interval_type: Literal["calendar_days", "operating_hours", "distance_km"]
    interval_value: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    warning_threshold: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    effective_start_date: date
    effective_end_date: date | None = None
    notes: str | None = None

    @field_validator("plan_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Plan code cannot be blank")
        return value

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Plan name cannot be blank")
        return value

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def validate_scope_and_dates(self):
        if (self.machinery_type_id is None) == (self.machinery_asset_id is None):
            raise ValueError("A plan must target exactly one machinery type or one asset")
        if self.effective_end_date is not None and self.effective_end_date < self.effective_start_date:
            raise ValueError("Maintenance plan end date cannot precede its start date")
        if self.interval_type == "calendar_days" and self.interval_value != self.interval_value.to_integral_value():
            raise ValueError("Calendar-day intervals must be whole numbers")
        return self


class MachineryMaintenancePlanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    plan_code: str
    name: str
    machinery_type_id: UUID | None
    machinery_asset_id: UUID | None
    maintenance_type: str
    interval_type: str
    interval_value: Decimal
    warning_threshold: Decimal | None
    effective_start_date: date
    effective_end_date: date | None
    is_active: bool
    notes: str | None


class MachineryMaintenanceEventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    maintenance_plan_id: UUID | None = None
    due_at: datetime | None = None
    due_meter_type: Literal["hour_meter", "odometer"] | None = None
    due_meter_value: Decimal | None = Field(default=None, ge=0, max_digits=16, decimal_places=2)
    notes: str | None = None

    @field_validator("due_at")
    @classmethod
    def require_due_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Maintenance due timestamps must include a timezone")
        return value

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def validate_due_trigger(self):
        if self.due_at is None and self.due_meter_value is None:
            raise ValueError("A maintenance event needs a calendar due date or meter due value")
        if self.due_meter_value is not None and self.due_meter_type is None:
            raise ValueError("A meter due value requires its meter type")
        if self.due_meter_value is None and self.due_meter_type is not None:
            raise ValueError("A meter type requires a meter due value")
        return self


class MachineryMaintenanceEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    maintenance_plan_id: UUID | None
    status: str
    due_at: datetime | None
    due_meter_type: str | None
    due_meter_value: Decimal | None
    started_at: datetime | None
    performed_at: datetime | None
    performed_meter_value: Decimal | None
    performed_by_employee_id: UUID | None
    next_due_at: datetime | None
    next_due_meter_value: Decimal | None
    deferred_until: datetime | None
    defer_reason: str | None
    maintenance_reference: str | None
    notes: str | None
    created_by_user_id: UUID



class MachineryMeterReadingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    meter_type: Literal["hour_meter", "odometer"]
    reading_value: Decimal = Field(ge=0, max_digits=16, decimal_places=2)
    reading_at: datetime
    source: Literal["manual", "telematics", "service_report", "import"] = "manual"
    notes: str | None = None

    @field_validator("reading_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Meter reading timestamps must include a timezone")
        return value

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class MachineryMeterReadingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    meter_type: str
    reading_value: Decimal
    unit: str
    reading_at: datetime
    source: str
    recorded_by_user_id: UUID
    notes: str | None


class MachineryMaintenanceDefer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    deferred_until: datetime
    defer_reason: str = Field(min_length=1, max_length=2000)

    @field_validator("deferred_until")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Deferral timestamps must include a timezone")
        return value

    @field_validator("defer_reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("A deferral reason is required")
        return value


class MachineryMaintenanceComplete(BaseModel):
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
    def require_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Maintenance timestamps must include a timezone")
        return value

    @model_validator(mode="after")
    def validate_next_due(self):
        if self.next_due_meter_value is not None and self.performed_meter_value is None:
            raise ValueError("A next meter threshold requires a completion meter reading")
        if self.next_due_at is not None and self.next_due_at < self.performed_at:
            raise ValueError("Next due date cannot precede completion")
        if self.next_due_meter_value is not None and self.next_due_meter_value <= self.performed_meter_value:
            raise ValueError("Next meter threshold must be greater than the completion reading")
        return self


class MachineryMaintenanceCancel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("A cancellation reason is required")
        return value



class MachineryMaintenanceStart(BaseModel):
    model_config = ConfigDict(extra="forbid")

    started_at: datetime | None = None

    @field_validator("started_at")
    @classmethod
    def require_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Start timestamps must include a timezone")
        return value


class MachineryMaintenancePlanActivate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("An activation reason is required")
        return value


class MachineryMaintenancePlanRetire(BaseModel):
    model_config = ConfigDict(extra="forbid")

    effective_end_date: date
    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("A retirement reason is required")
        return value


class MachineryMaintenancePlanGenerationItem(BaseModel):
    plan_id: UUID
    machinery_asset_id: UUID
    outcome: Literal["created", "skipped"]
    event_id: UUID | None = None
    due_at: datetime | None = None
    due_meter_type: Literal["hour_meter", "odometer"] | None = None
    due_meter_value: Decimal | None = None
    reason: str | None = None


class MachineryMaintenancePlanGenerationRead(BaseModel):
    as_of_date: date
    generated_count: int
    skipped_count: int
    results: list[MachineryMaintenancePlanGenerationItem]


class MachineryMaintenanceVerificationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verification_result: Literal["accepted", "rework_required"]
    note: str | None = Field(default=None, min_length=1, max_length=4000)

    @field_validator("note")
    @classmethod
    def clean_note(cls, value: str | None) -> str | None:
        value = value.strip() if value is not None else None
        return value or None

    @model_validator(mode="after")
    def require_rework_reason(self):
        if self.verification_result == "rework_required" and self.note is None:
            raise ValueError("A note is required when rework is required")
        return self


class MachineryMaintenanceVerificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    maintenance_event_id: UUID
    verification_result: str
    note: str | None
    verified_by_user_id: UUID
    verified_at: datetime


class MachineryMaintenanceFindingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    finding_type: Literal["observation", "recommendation", "follow_up"]
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=4000)

    @field_validator("title", "description")
    @classmethod
    def clean_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Finding title and description cannot be blank")
        return value


class MachineryMaintenanceFindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    maintenance_event_id: UUID
    finding_type: str
    title: str
    description: str
    recorded_by_user_id: UUID
    created_at: datetime
