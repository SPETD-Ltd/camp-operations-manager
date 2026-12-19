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
