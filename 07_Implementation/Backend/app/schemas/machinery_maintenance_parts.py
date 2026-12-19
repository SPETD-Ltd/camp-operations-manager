from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MaintenancePartIssueCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stock_transaction_line_id: UUID
    notes: str | None = Field(default=None, max_length=3000)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class MaintenancePartIssueRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    maintenance_event_id: UUID
    machinery_asset_id: UUID
    stock_issue_id: UUID
    stock_transaction_line_id: UUID
    item_id: UUID
    source_location_id: UUID
    project_id: UUID | None
    issued_to_employee_id: UUID
    issued_by_user_id: UUID
    issued_at: datetime
    quantity: Decimal
    unit: str
    notes: str | None
    created_by_user_id: UUID
    created_at: datetime



class MaintenanceExecutionLabourSummaryItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    employee_id: UUID
    employee_number: str
    first_name: str
    last_name: str
    entry_count: int
    total_minutes: int


class MaintenanceExecutionPartSummaryItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: UUID
    item_code: str
    item_name: str
    unit: str
    issue_count: int
    quantity_issued: Decimal


class MaintenanceExecutionSummaryRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: UUID
    machinery_asset_id: UUID
    status: str
    started_at: datetime | None
    performed_at: datetime | None
    labour_entry_count: int
    total_labour_minutes: int
    labour_by_employee: list[MaintenanceExecutionLabourSummaryItem]
    parts_issue_count: int
    parts_issued: list[MaintenanceExecutionPartSummaryItem]
    measure: str
