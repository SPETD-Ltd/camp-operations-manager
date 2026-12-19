from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class MachineryCategoryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
    requires_operator: bool = True
    requires_prestart_inspection: bool = True

    @field_validator("code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Category code cannot be blank")
        return value

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Category name cannot be blank")
        return value

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class MachineryCategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    code: str
    name: str
    description: str | None
    requires_operator: bool
    requires_prestart_inspection: bool
    is_active: bool


class MachineryTypeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category_id: UUID
    code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=140)
    description: str | None = None
    meter_type: Literal["hour_meter", "odometer", "none", "other"] = "hour_meter"
    requires_operator_authorisation: bool = True
    requires_prestart_inspection: bool = True

    @field_validator("code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Machinery type code cannot be blank")
        return value

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Machinery type name cannot be blank")
        return value

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class MachineryTypeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    category_id: UUID
    code: str
    name: str
    description: str | None
    meter_type: str
    requires_operator_authorisation: bool
    requires_prestart_inspection: bool
    is_active: bool


class MachineryAssetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    asset_code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=160)
    machinery_type_id: UUID
    manufacturer: str | None = Field(default=None, max_length=100)
    model: str | None = Field(default=None, max_length=100)
    serial_number: str | None = Field(default=None, max_length=120)
    registration_number: str | None = Field(default=None, max_length=60)
    manufacture_year: int | None = Field(default=None, ge=1900, le=2200)
    acquisition_date: date | None = None
    commissioning_date: date | None = None
    notes: str | None = None

    @field_validator("asset_code")
    @classmethod
    def clean_asset_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Asset code cannot be blank")
        return value

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Asset name cannot be blank")
        return value

    @field_validator("manufacturer", "model", "serial_number", "registration_number", "notes")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def validate_dates(self):
        if (
            self.acquisition_date is not None
            and self.commissioning_date is not None
            and self.commissioning_date < self.acquisition_date
        ):
            raise ValueError("Commissioning date cannot be before acquisition date")
        return self


class MachineryAssetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    asset_code: str
    name: str
    machinery_type_id: UUID
    manufacturer: str | None
    model: str | None
    serial_number: str | None
    registration_number: str | None
    manufacture_year: int | None
    acquisition_date: date | None
    commissioning_date: date | None
    lifecycle_status: str
    notes: str | None


class MachineryLifecycleChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["active", "retired", "disposed", "sold", "lost"]
    effective_at: datetime
    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("effective_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Lifecycle event timestamps must include a timezone")
        return value

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("A lifecycle reason is required")
        return value


class MachineryLifecycleEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    status: str
    effective_at: datetime
    reason: str
    recorded_by_user_id: UUID
    created_at: datetime


class MachineryProjectAssignmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: UUID
    start_at: datetime
    purpose: str | None = Field(default=None, max_length=160)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("start_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Project assignment timestamps must include a timezone")
        return value

    @field_validator("purpose", "notes")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class MachineryProjectAssignmentEnd(BaseModel):
    model_config = ConfigDict(extra="forbid")

    end_at: datetime

    @field_validator("end_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Project assignment timestamps must include a timezone")
        return value


class MachineryProjectAssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    project_id: UUID
    start_at: datetime
    end_at: datetime | None
    assigned_by_user_id: UUID
    purpose: str | None
    notes: str | None
    created_at: datetime


class MachineryLocationEventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_type: Literal["arrival", "transfer", "departure", "external_service", "other"]
    to_location_id: UUID | None = None
    external_location_name: str | None = Field(default=None, max_length=200)
    effective_at: datetime
    reason: str = Field(min_length=1, max_length=2000)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("effective_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Location event timestamps must include a timezone")
        return value

    @field_validator("external_location_name", "reason", "notes")
    @classmethod
    def clean_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def validate_destination(self):
        if self.to_location_id is None and not self.external_location_name:
            raise ValueError("A registered or external destination is required")
        if self.to_location_id is not None and self.external_location_name:
            raise ValueError("Choose either a registered destination or an external location")
        if self.event_type in {"arrival", "transfer"} and self.to_location_id is None:
            raise ValueError("Arrival and transfer events require a registered destination")
        if self.event_type in {"departure", "external_service"} and not self.external_location_name:
            raise ValueError("Departure and external service events require an external location")
        if not self.reason:
            raise ValueError("A reason is required")
        return self


class MachineryLocationEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    event_type: str
    from_location_id: UUID | None
    to_location_id: UUID | None
    external_location_name: str | None
    effective_at: datetime
    reason: str
    notes: str | None
    recorded_by_user_id: UUID
    created_at: datetime


class MachineryMeterReadingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    meter_type: Literal["hour_meter", "odometer", "other"]
    reading_value: Decimal = Field(ge=0, max_digits=16, decimal_places=2)
    unit: str = Field(min_length=1, max_length=20)
    reading_at: datetime
    source: Literal["manual", "telematics", "service_report", "import"] = "manual"
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("reading_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Meter reading timestamps must include a timezone")
        return value

    @field_validator("unit")
    @classmethod
    def clean_unit(cls, value: str) -> str:
        value = value.strip().lower()
        if not value:
            raise ValueError("A meter unit is required")
        return value

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def validate_unit_for_meter(self):
        expected = {"hour_meter": "hours", "odometer": "km"}
        if self.meter_type in expected and self.unit != expected[self.meter_type]:
            raise ValueError(f"{self.meter_type} readings must use '{expected[self.meter_type]}'.")
        return self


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
    created_at: datetime


class MachineryOperatorAssignmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    employee_id: UUID
    assignment_type: Literal["independent", "supervised", "trainee", "relief"]
    authorisation_id: UUID | None = None
    supervisor_employee_id: UUID | None = None
    supervisor_authorisation_id: UUID | None = None
    start_at: datetime
    end_at: datetime | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("start_at", "end_at")
    @classmethod
    def require_timezone(cls, value):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Operator assignment timestamps must include a timezone")
        return value

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value):
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def validate_dates_and_supervision(self):
        if self.end_at is not None and self.end_at <= self.start_at:
            raise ValueError("Assignment end must be later than its start")
        supervised = self.assignment_type in {"supervised", "trainee"}
        if supervised and (self.supervisor_employee_id is None or self.supervisor_authorisation_id is None):
            raise ValueError("Supervised and trainee assignments require a separately authorised supervisor")
        if not supervised and (self.supervisor_employee_id is not None or self.supervisor_authorisation_id is not None):
            raise ValueError("Independent and relief assignments cannot specify a supervisor")
        if self.supervisor_employee_id == self.employee_id:
            raise ValueError("An operator cannot supervise their own assignment")
        return self


class MachineryOperatorAssignmentEnd(BaseModel):
    model_config = ConfigDict(extra="forbid")
    end_at: datetime

    @field_validator("end_at")
    @classmethod
    def require_timezone(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Operator assignment timestamps must include a timezone")
        return value


class MachineryOperatorAssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    employee_id: UUID
    assignment_type: str
    supervisor_employee_id: UUID | None
    authorisation_id: UUID | None
    supervisor_authorisation_id: UUID | None
    start_at: datetime
    end_at: datetime | None
    assigned_by_user_id: UUID
    notes: str | None
    created_at: datetime



class MachineryMeterReadingCorrectionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["corrected", "voided"]
    corrected_value: Decimal | None = Field(default=None, ge=0, max_digits=16, decimal_places=2)
    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("A correction reason is required")
        return value

    @model_validator(mode="after")
    def validate_action_value(self):
        if self.action == "corrected" and self.corrected_value is None:
            raise ValueError("A corrected meter reading value is required")
        if self.action == "voided" and self.corrected_value is not None:
            raise ValueError("A voided meter reading cannot have a corrected value")
        return self


class MachineryMeterReadingCorrectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    original_reading_id: UUID
    action: str
    corrected_value: Decimal | None
    reason: str
    recorded_by_user_id: UUID
    created_at: datetime


class MachineryMeterReadingEffectiveRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    meter_type: str
    original_value: Decimal
    effective_value: Decimal | None
    unit: str
    reading_at: datetime
    source: str
    recorded_by_user_id: UUID
    notes: str | None
    created_at: datetime
    correction_id: UUID | None
    correction_action: Literal["original", "corrected", "voided"]
    correction_reason: str | None
    corrected_by_user_id: UUID | None


class MachineryMeterUsageIntervalRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    meter_type: Literal["hour_meter", "odometer", "other"]
    previous_reading_id: UUID
    reading_id: UUID
    interval_start_at: datetime
    interval_end_at: datetime
    start_value: Decimal
    end_value: Decimal
    usage: Decimal
    unit: str
    duration_seconds: int
