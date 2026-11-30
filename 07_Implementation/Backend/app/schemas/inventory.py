from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class InventoryItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=180)
    description: str | None = None
    category: str = Field(min_length=1, max_length=60)
    manufacturer: str | None = Field(default=None, max_length=160)
    manufacturer_part_number: str | None = Field(default=None, max_length=120)
    barcode: str | None = Field(default=None, max_length=120)
    stock_method: Literal["quantity", "volume", "full_empty_containers", "individual_asset", "periodic_count"]
    base_unit: str = Field(min_length=1, max_length=30)
    package_description: str | None = Field(default=None, max_length=180)
    container_capacity_litres: Decimal | None = Field(default=None, gt=0)
    minimum_stock_threshold: Decimal | None = Field(default=None, ge=0)

    @field_validator("item_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Item code cannot be blank")
        return value

    @field_validator("name", "category", "base_unit")
    @classmethod
    def clean_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank")
        return value

    @field_validator("base_unit")
    @classmethod
    def canonicalise_base_unit(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("description", "manufacturer", "manufacturer_part_number", "barcode", "package_description")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def validate_container_setup(self):
        if self.stock_method == "full_empty_containers":
            if self.base_unit != "drum" or self.container_capacity_litres is None:
                raise ValueError("Full/empty container items require base unit 'drum' and a container capacity")
        return self


class InventoryItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    item_code: str
    name: str
    description: str | None
    category: str
    manufacturer: str | None
    manufacturer_part_number: str | None
    barcode: str | None
    stock_method: str
    base_unit: str
    package_description: str | None
    container_capacity_litres: Decimal | None
    minimum_stock_threshold: Decimal | None
    is_active: bool


class InventoryToolAssetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: UUID
    asset_tag: str = Field(min_length=1, max_length=60)
    serial_number: str | None = Field(default=None, max_length=120)
    location_id: UUID
    stock_condition: Literal["available", "quarantined", "damaged"] = "available"
    registered_at: datetime | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("asset_tag")
    @classmethod
    def clean_asset_tag(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Asset tag cannot be blank")
        return value

    @field_validator("serial_number")
    @classmethod
    def clean_serial_number(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class InventoryToolAssetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    item_id: UUID
    asset_tag: str
    serial_number: str | None
    current_location_id: UUID | None
    stock_condition: str
    status: str
    current_custodian_employee_id: UUID | None
    current_project_id: UUID | None
    registered_at: datetime
    registered_by_user_id: UUID
    notes: str | None


class InventoryToolEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    tool_asset_id: UUID
    event_type: str
    occurred_at: datetime
    from_location_id: UUID | None
    to_location_id: UUID | None
    from_employee_id: UUID | None
    to_employee_id: UUID | None
    project_id: UUID | None
    stock_transaction_line_id: UUID | None
    custody_handover_line_id: UUID | None
    actor_user_id: UUID
    notes: str | None
    created_at: datetime


class InventoryLocationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    location_code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=180)
    location_type: Literal["warehouse", "storage_area", "shelf", "workshop", "project_site", "vehicle", "other"]
    parent_location_id: UUID | None = None
    site_id: UUID | None = None
    project_id: UUID | None = None
    description: str | None = None

    @field_validator("location_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Location code cannot be blank")
        return value

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Location name cannot be blank")
        return value

    @model_validator(mode="after")
    def validate_project_site(self):
        if self.location_type == "project_site" and self.project_id is None:
            raise ValueError("A project-site location must be linked to a project")
        return self


class InventoryLocationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    location_code: str
    name: str
    location_type: str
    parent_location_id: UUID | None
    site_id: UUID | None
    project_id: UUID | None
    description: str | None
    is_active: bool


class InventoryReorderThresholdCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: UUID
    location_id: UUID
    minimum_quantity: Decimal = Field(ge=0)
    unit: str = Field(min_length=1, max_length=30)
    stock_condition: Literal["available", "quarantined", "damaged"] = "available"
    container_state: Literal["full", "empty"] | None = None

    @field_validator("unit")
    @classmethod
    def clean_unit(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Unit cannot be blank")
        return value


class InventoryReorderThresholdRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    item_id: UUID
    location_id: UUID
    minimum_quantity: Decimal
    unit: str
    stock_condition: str
    container_state: str | None
    is_active: bool


class InventoryAvailabilityRead(BaseModel):
    item_id: UUID
    item_code: str
    item_name: str
    location_id: UUID
    location_code: str
    location_name: str
    stock_condition: str
    container_state: str | None
    unit: str
    quantity_on_hand: Decimal
    quantity_reserved: Decimal
    quantity_available: Decimal
    minimum_quantity: Decimal | None
    is_below_minimum: bool
    full_container_litres: Decimal


class InventoryReorderAlertRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    threshold_id: UUID
    item_id: UUID
    location_id: UUID
    stock_condition: str
    container_state: str | None
    unit: str
    minimum_quantity: Decimal
    quantity_available_at_last_detection: Decimal
    status: str
    first_detected_at: datetime
    last_detected_at: datetime
    acknowledged_at: datetime | None
    acknowledged_by_user_id: UUID | None
    resolved_at: datetime | None
    resolution_reason: str | None


class InventoryReorderAlertEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    alert_id: UUID
    event_type: str
    occurred_at: datetime
    quantity_available: Decimal
    minimum_quantity: Decimal
    actor_user_id: UUID | None
    notes: str | None


class InventoryGoodsReceiptLineCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: UUID
    quantity_expected: Decimal | None = Field(default=None, ge=0)
    quantity_received: Decimal = Field(gt=0)
    quantity_accepted: Decimal = Field(ge=0)
    quantity_rejected: Decimal = Field(ge=0)
    unit: str = Field(min_length=1, max_length=30)
    stock_condition: Literal["available", "quarantined"] = "available"
    container_state: Literal["full", "empty"] | None = None
    discrepancy_notes: str | None = None

    @field_validator("unit")
    @classmethod
    def clean_unit(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Unit cannot be blank")
        return value

    @model_validator(mode="after")
    def validate_disposition(self):
        if self.quantity_accepted + self.quantity_rejected != self.quantity_received:
            raise ValueError("Accepted and rejected quantities must add up to the received quantity")
        return self


class InventoryGoodsReceiptCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    receipt_code: str = Field(min_length=1, max_length=60)
    location_id: UUID
    received_at: datetime
    received_by_employee_id: UUID
    supplier_name: str | None = Field(default=None, max_length=180)
    supplier_delivery_reference: str | None = Field(default=None, max_length=160)
    purchase_order_reference: str | None = Field(default=None, max_length=160)
    notes: str | None = None
    lines: list[InventoryGoodsReceiptLineCreate] = Field(min_length=1)

    @field_validator("receipt_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Receipt code cannot be blank")
        return value


class InventoryGoodsReceiptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    receipt_code: str
    location_id: UUID
    received_at: datetime
    received_by_employee_id: UUID
    supplier_name: str | None
    supplier_delivery_reference: str | None
    purchase_order_reference: str | None
    status: str
    stock_transaction_id: UUID | None
    notes: str | None
    rejection_reason: str | None
    created_by_user_id: UUID
    posted_at: datetime | None
    posted_by_user_id: UUID | None


class InventoryStockRequestLineCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: UUID
    quantity_requested: Decimal = Field(gt=0)
    unit: str = Field(min_length=1, max_length=30)
    container_state: Literal["full", "empty"] | None = None
    technical_specification: str | None = None

    @field_validator("unit")
    @classmethod
    def clean_unit(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Unit cannot be blank")
        return value


class InventoryStockRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_code: str = Field(min_length=1, max_length=60)
    requested_by_employee_id: UUID
    project_id: UUID | None = None
    project_location_id: UUID | None = None
    requested_at: datetime
    needed_by: datetime | None = None
    purpose: str = Field(min_length=1)
    lines: list[InventoryStockRequestLineCreate] = Field(min_length=1)

    @field_validator("request_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Request code cannot be blank")
        return value

    @field_validator("purpose")
    @classmethod
    def clean_purpose(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Request purpose cannot be blank")
        return value

    @model_validator(mode="after")
    def validate_dates(self):
        if self.needed_by is not None and self.needed_by < self.requested_at:
            raise ValueError("Needed-by time cannot be before request time")
        return self


class InventoryStockRequestLineDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_line_id: UUID
    quantity_approved: Decimal = Field(ge=0)


class InventoryStockRequestDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["approved", "partially_approved", "rejected"]
    approval_notes: str | None = None
    line_approvals: list[InventoryStockRequestLineDecision] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_decision(self):
        if self.decision == "rejected":
            if not self.approval_notes or not self.approval_notes.strip():
                raise ValueError("A rejection reason is required")
            if self.line_approvals:
                raise ValueError("Rejected requests must not include approval quantities")
        elif not self.line_approvals:
            raise ValueError("Approval quantities are required for every request line")
        return self


class InventoryStockRequestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    request_code: str
    requested_by_employee_id: UUID
    project_id: UUID | None
    project_location_id: UUID | None
    requested_at: datetime
    needed_by: datetime | None
    purpose: str
    status: str
    created_by_user_id: UUID
    approved_by_user_id: UUID | None
    approved_at: datetime | None
    approval_notes: str | None


class InventoryStockIssueLineCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_line_id: UUID
    reservation_id: UUID | None = None
    quantity: Decimal = Field(gt=0)
    unit: str = Field(min_length=1, max_length=30)
    stock_condition: Literal["available"] = "available"
    container_state: Literal["full", "empty"] | None = None
    tool_asset_ids: list[UUID] = Field(default_factory=list)

    @field_validator("unit")
    @classmethod
    def clean_unit(cls, value: str) -> str:
        value = value.strip().lower()
        if not value:
            raise ValueError("Unit cannot be blank")
        return value


class InventoryStockIssueCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    issue_code: str = Field(min_length=1, max_length=60)
    request_id: UUID
    location_id: UUID
    issued_at: datetime
    issued_to_employee_id: UUID
    notes: str | None = None
    lines: list[InventoryStockIssueLineCreate] = Field(min_length=1)

    @field_validator("issue_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Issue code cannot be blank")
        return value

    @model_validator(mode="after")
    def validate_unique_lines(self):
        ids = [line.request_line_id for line in self.lines]
        if len(ids) != len(set(ids)):
            raise ValueError("A request line may appear only once on an issue")
        tool_asset_ids = [asset_id for line in self.lines for asset_id in line.tool_asset_ids]
        if len(tool_asset_ids) != len(set(tool_asset_ids)):
            raise ValueError("A tool asset may appear only once on an issue")
        return self


class InventoryStockIssueRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    issue_code: str
    request_id: UUID
    location_id: UUID
    issued_at: datetime
    issued_to_employee_id: UUID
    stock_transaction_id: UUID
    status: str
    notes: str | None
    created_by_user_id: UUID
    issued_by_user_id: UUID
    acknowledged_at: datetime | None
    acknowledged_by_user_id: UUID | None
    acknowledgement_notes: str | None


class InventoryStockIssueAcknowledge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    acknowledgement_notes: str | None = Field(default=None, max_length=2000)


class InventoryStockReservationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reservation_code: str = Field(min_length=1, max_length=60)
    request_line_id: UUID
    location_id: UUID
    quantity_reserved: Decimal = Field(gt=0)
    reserved_at: datetime
    unit: str = Field(min_length=1, max_length=30)
    container_state: Literal["full", "empty"] | None = None

    @field_validator("reservation_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Reservation code cannot be blank")
        return value

    @field_validator("unit")
    @classmethod
    def clean_unit(cls, value: str) -> str:
        value = value.strip().lower()
        if not value:
            raise ValueError("Unit cannot be blank")
        return value


class InventoryStockReservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    reservation_code: str
    request_line_id: UUID
    item_id: UUID
    location_id: UUID
    project_id: UUID | None
    quantity_reserved: Decimal
    unit: str
    stock_condition: str
    container_state: str | None
    status: str
    reserved_at: datetime
    created_by_user_id: UUID
    released_at: datetime | None
    released_by_user_id: UUID | None
    release_reason: str | None


class InventoryStockReservationRelease(BaseModel):
    model_config = ConfigDict(extra="forbid")

    release_reason: str = Field(min_length=3, max_length=2000)

    @field_validator("release_reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 3:
            raise ValueError("A meaningful release reason is required")
        return value


class InventoryStockReturnLineCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    original_issue_transaction_line_id: UUID
    quantity_returned: Decimal = Field(gt=0)
    unit: str = Field(min_length=1, max_length=30)
    return_condition: Literal["usable", "damaged", "incomplete", "requires_inspection", "unusable"]
    container_state: Literal["full", "empty"] | None = None
    notes: str | None = None

    @field_validator("unit")
    @classmethod
    def clean_unit(cls, value: str) -> str:
        value = value.strip().lower()
        if not value:
            raise ValueError("Unit cannot be blank")
        return value


class InventoryStockReturnCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    return_code: str = Field(min_length=1, max_length=60)
    original_issue_id: UUID
    location_id: UUID
    returned_at: datetime
    returned_by_employee_id: UUID
    received_by_employee_id: UUID
    notes: str | None = None
    lines: list[InventoryStockReturnLineCreate] = Field(min_length=1)

    @field_validator("return_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Return code cannot be blank")
        return value

    @model_validator(mode="after")
    def validate_unique_original_lines(self):
        ids = [line.original_issue_transaction_line_id for line in self.lines]
        if len(ids) != len(set(ids)):
            raise ValueError("An original issue line may appear only once on a return")
        return self


class InventoryStockReturnRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    return_code: str
    original_issue_id: UUID
    location_id: UUID
    returned_by_employee_id: UUID
    received_by_employee_id: UUID
    returned_at: datetime
    stock_transaction_id: UUID
    status: str
    notes: str | None
    created_by_user_id: UUID
    received_by_user_id: UUID
    posted_at: datetime | None
    posted_by_user_id: UUID | None
    acknowledged_at: datetime | None
    acknowledged_by_user_id: UUID | None
    acknowledgement_notes: str | None


class InventoryStockReturnAcknowledge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    acknowledgement_notes: str | None = Field(default=None, max_length=2000)


class InventoryStockTransferLineCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: UUID
    quantity_dispatched: Decimal = Field(gt=0)
    unit: str = Field(min_length=1, max_length=30)
    stock_condition: Literal["available", "quarantined", "damaged"] = "available"
    container_state: Literal["full", "empty"] | None = None
    notes: str | None = None

    @field_validator("unit")
    @classmethod
    def clean_unit(cls, value: str) -> str:
        value = value.strip().lower()
        if not value:
            raise ValueError("Unit cannot be blank")
        return value


class InventoryStockTransferCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    transfer_code: str = Field(min_length=1, max_length=60)
    source_location_id: UUID
    destination_location_id: UUID
    requested_at: datetime
    notes: str | None = None
    lines: list[InventoryStockTransferLineCreate] = Field(min_length=1)

    @field_validator("transfer_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Transfer code cannot be blank")
        return value

    @model_validator(mode="after")
    def validate_lines(self):
        keys = [(line.item_id, line.stock_condition, line.container_state, line.unit) for line in self.lines]
        if len(keys) != len(set(keys)):
            raise ValueError("Each item/condition/container/unit bucket may appear only once per transfer")
        if self.source_location_id == self.destination_location_id:
            raise ValueError("Source and destination locations must differ")
        return self


class InventoryStockTransferLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    transfer_id: UUID
    line_number: int
    item_id: UUID
    quantity_dispatched: Decimal
    unit: str
    stock_condition: str
    container_state: str | None
    notes: str | None


class InventoryStockTransferRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    transfer_code: str
    source_location_id: UUID
    destination_location_id: UUID
    status: str
    requested_at: datetime
    dispatched_at: datetime | None
    dispatched_by_employee_id: UUID | None
    dispatched_by_user_id: UUID | None
    dispatch_transaction_id: UUID | None
    created_by_user_id: UUID
    notes: str | None


class InventoryStockTransferDispatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dispatched_at: datetime
    dispatched_by_employee_id: UUID


class InventoryStockTransferReceiptLineCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    transfer_line_id: UUID
    quantity_received: Decimal = Field(gt=0)
    stock_condition: Literal["available", "quarantined", "damaged"]
    container_state: Literal["full", "empty"] | None = None
    notes: str | None = None


class InventoryStockTransferReceiptCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    receipt_code: str = Field(min_length=1, max_length=60)
    received_at: datetime
    received_by_employee_id: UUID
    notes: str | None = None
    lines: list[InventoryStockTransferReceiptLineCreate] = Field(min_length=1)

    @field_validator("receipt_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Receipt code cannot be blank")
        return value

    @model_validator(mode="after")
    def validate_unique_lines(self):
        ids = [line.transfer_line_id for line in self.lines]
        if len(ids) != len(set(ids)):
            raise ValueError("A transfer line may appear only once in one receipt event")
        return self


class InventoryStockTransferReceiptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    transfer_id: UUID
    receipt_code: str
    received_at: datetime
    received_by_employee_id: UUID
    stock_transaction_id: UUID
    status: str
    created_by_user_id: UUID
    received_by_user_id: UUID
    posted_at: datetime | None
    posted_by_user_id: UUID | None
    notes: str | None


class InventoryStockTransferReceiptLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    receipt_id: UUID
    transfer_line_id: UUID
    item_id: UUID
    quantity_received: Decimal
    stock_condition: str
    container_state: str | None
    notes: str | None


class InventoryStockCountLineCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: UUID
    counted_quantity: Decimal = Field(ge=0)
    unit: str = Field(min_length=1, max_length=30)
    stock_condition: Literal["available", "quarantined", "damaged"] = "available"
    container_state: Literal["full", "empty"] | None = None

    @field_validator("unit")
    @classmethod
    def clean_unit(cls, value: str) -> str:
        value = value.strip().lower()
        if not value:
            raise ValueError("Unit cannot be blank")
        return value


class InventoryStockCountCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    count_code: str = Field(min_length=1, max_length=60)
    location_id: UUID
    counted_at: datetime
    counted_by_employee_id: UUID
    notes: str | None = None
    lines: list[InventoryStockCountLineCreate] = Field(min_length=1)

    @field_validator("count_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Count code cannot be blank")
        return value

    @model_validator(mode="after")
    def validate_unique_buckets(self):
        keys = [(line.item_id, line.stock_condition, line.container_state, line.unit) for line in self.lines]
        if len(keys) != len(set(keys)):
            raise ValueError("Each item/condition/container/unit bucket may appear only once in a count")
        return self


class InventoryStockCountRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    count_code: str
    location_id: UUID
    counted_at: datetime
    counted_by_employee_id: UUID
    status: str
    notes: str | None
    created_by_user_id: UUID
    reviewed_at: datetime | None
    reviewed_by_user_id: UUID | None
    posted_transaction_id: UUID | None
    posted_at: datetime | None
    posted_by_user_id: UUID | None


class InventoryStockCountLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    count_id: UUID
    line_number: int
    item_id: UUID
    system_quantity: Decimal
    counted_quantity: Decimal
    variance: Decimal
    unit: str
    stock_condition: str
    container_state: str | None


class InventoryStockCountLineUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    counted_quantity: Decimal = Field(ge=0)


class InventoryStockCountCancel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=5, max_length=1000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 5:
            raise ValueError("Cancellation reason must contain at least five characters")
        return value


class InventoryStockAdjustmentLineCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: UUID
    direction: Literal["increase", "decrease"]
    quantity: Decimal = Field(gt=0)
    unit: str = Field(min_length=1, max_length=30)
    stock_condition: Literal["available", "quarantined", "damaged"] = "available"
    container_state: Literal["full", "empty"] | None = None
    notes: str | None = None

    @field_validator("unit")
    @classmethod
    def clean_unit(cls, value: str) -> str:
        value = value.strip().lower()
        if not value:
            raise ValueError("Unit cannot be blank")
        return value


class InventoryStockAdjustmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    adjustment_code: str = Field(min_length=1, max_length=60)
    location_id: UUID
    adjusted_at: datetime
    requested_by_employee_id: UUID
    reason_code: Literal["found_stock", "loss", "write_off", "correction", "opening_balance", "other"]
    reason_details: str = Field(min_length=10, max_length=2000)
    notes: str | None = None
    lines: list[InventoryStockAdjustmentLineCreate] = Field(min_length=1)

    @field_validator("adjustment_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Adjustment code cannot be blank")
        return value

    @field_validator("reason_details")
    @classmethod
    def clean_reason_details(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 10:
            raise ValueError("Adjustment reason must contain at least ten characters")
        return value

    @model_validator(mode="after")
    def validate_lines(self):
        keys = [(line.item_id, line.direction, line.stock_condition, line.container_state, line.unit) for line in self.lines]
        if len(keys) != len(set(keys)):
            raise ValueError("Each item/direction/condition/container/unit bucket may appear only once")
        if self.reason_code in ("found_stock", "opening_balance") and any(line.direction != "increase" for line in self.lines):
            raise ValueError("This reason only permits stock increases")
        if self.reason_code in ("loss", "write_off") and any(line.direction != "decrease" for line in self.lines):
            raise ValueError("This reason only permits stock decreases")
        return self


class InventoryStockAdjustmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    adjustment_code: str
    location_id: UUID
    adjusted_at: datetime
    requested_by_employee_id: UUID
    reason_code: str
    reason_details: str
    status: str
    notes: str | None
    created_by_user_id: UUID
    reviewed_at: datetime | None
    reviewed_by_user_id: UUID | None
    posted_transaction_id: UUID | None
    posted_at: datetime | None
    posted_by_user_id: UUID | None


class InventoryStockAdjustmentLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    adjustment_id: UUID
    line_number: int
    item_id: UUID
    direction: str
    quantity: Decimal
    unit: str
    stock_condition: str
    container_state: str | None
    notes: str | None


class InventoryStockAdjustmentCancel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=5, max_length=1000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 5:
            raise ValueError("Cancellation reason must contain at least five characters")
        return value


class InventoryContainerReclassificationLineCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: UUID
    quantity: Decimal = Field(gt=0)
    unit: Literal["drum"] = "drum"
    notes: str | None = None


class InventoryContainerReclassificationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reclassification_code: str = Field(min_length=1, max_length=60)
    location_id: UUID
    reclassified_at: datetime
    reason_details: str = Field(min_length=10, max_length=2000)
    notes: str | None = None
    lines: list[InventoryContainerReclassificationLineCreate] = Field(min_length=1)

    @field_validator("reclassification_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Reclassification code cannot be blank")
        return value

    @field_validator("reason_details")
    @classmethod
    def clean_reason_details(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 10:
            raise ValueError("Reason details must contain at least ten characters")
        return value

    @model_validator(mode="after")
    def validate_lines(self):
        if any(line.quantity != line.quantity.to_integral_value() for line in self.lines):
            raise ValueError("Drum reclassification quantities must be whole containers")
        if len({line.item_id for line in self.lines}) != len(self.lines):
            raise ValueError("Each drum item may appear only once in a reclassification")
        return self


class InventoryContainerReclassificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    reclassification_code: str
    location_id: UUID
    reclassified_at: datetime
    reason_details: str
    status: str
    notes: str | None
    created_by_user_id: UUID
    reviewed_at: datetime | None
    reviewed_by_user_id: UUID | None
    posted_transaction_id: UUID | None
    posted_at: datetime | None
    posted_by_user_id: UUID | None
    cancelled_at: datetime | None
    cancelled_by_user_id: UUID | None
    cancellation_reason: str | None


class InventoryContainerReclassificationLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    reclassification_id: UUID
    line_number: int
    item_id: UUID
    quantity: Decimal
    unit: str
    from_container_state: str
    to_container_state: str
    notes: str | None


class InventoryContainerReclassificationCancel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=5, max_length=1000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 5:
            raise ValueError("Cancellation reason must contain at least five characters")
        return value


class InventoryStockTransferDiscrepancyLineCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    transfer_line_id: UUID
    quantity_lost: Decimal = Field(gt=0)
    notes: str | None = None


class InventoryStockTransferDiscrepancyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    discrepancy_code: str = Field(min_length=1, max_length=60)
    reported_at: datetime
    reported_by_employee_id: UUID
    reason_code: Literal["missing", "lost_in_transit", "stolen", "destroyed", "other"]
    reason_details: str = Field(min_length=10, max_length=2000)
    notes: str | None = None
    lines: list[InventoryStockTransferDiscrepancyLineCreate] = Field(min_length=1)

    @field_validator("discrepancy_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Discrepancy code cannot be blank")
        return value

    @field_validator("reason_details")
    @classmethod
    def clean_reason_details(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 10:
            raise ValueError("Discrepancy details must contain at least ten characters")
        return value

    @model_validator(mode="after")
    def validate_unique_lines(self):
        ids = [line.transfer_line_id for line in self.lines]
        if len(ids) != len(set(ids)):
            raise ValueError("A transfer line may appear only once in one discrepancy report")
        return self


class InventoryStockTransferDiscrepancyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    transfer_id: UUID
    discrepancy_code: str
    reported_at: datetime
    reported_by_employee_id: UUID
    reason_code: str
    reason_details: str
    status: str
    notes: str | None
    created_by_user_id: UUID
    reviewed_at: datetime | None
    reviewed_by_user_id: UUID | None
    posted_at: datetime | None
    posted_by_user_id: UUID | None
    cancelled_at: datetime | None
    cancelled_by_user_id: UUID | None
    cancellation_reason: str | None


class InventoryStockTransferDiscrepancyLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    discrepancy_id: UUID
    line_number: int
    transfer_line_id: UUID
    item_id: UUID
    quantity_lost: Decimal
    notes: str | None


class InventoryStockTransferDiscrepancyCancel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=5, max_length=1000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 5:
            raise ValueError("Cancellation reason must contain at least five characters")
        return value


class InventoryToolCustodyHandoverCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    handover_code: str = Field(min_length=1, max_length=60)
    project_id: UUID
    outgoing_employee_id: UUID
    incoming_employee_id: UUID
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("handover_code")
    @classmethod
    def clean_handover_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Handover code cannot be blank")
        return value

    @field_validator("notes")
    @classmethod
    def clean_handover_notes(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def validate_people(self):
        if self.outgoing_employee_id == self.incoming_employee_id:
            raise ValueError("Outgoing and incoming custodians must be different employees")
        return self


class InventoryToolCustodyHandoverAcknowledge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    acknowledgement_notes: str | None = Field(default=None, max_length=2000)

    @field_validator("acknowledgement_notes")
    @classmethod
    def clean_acknowledgement_notes(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class InventoryToolCustodyHandoverCancel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cancellation_reason: str = Field(min_length=3, max_length=2000)

    @field_validator("cancellation_reason")
    @classmethod
    def clean_cancellation_reason(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 3:
            raise ValueError("A meaningful cancellation reason is required")
        return value


class InventoryToolCustodyHandoverRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    handover_code: str
    project_id: UUID
    outgoing_employee_id: UUID
    incoming_employee_id: UUID
    status: str
    created_by_user_id: UUID
    created_at: datetime
    acknowledged_at: datetime | None
    acknowledged_by_user_id: UUID | None
    acknowledgement_notes: str | None
    cancelled_at: datetime | None
    cancelled_by_user_id: UUID | None
    cancellation_reason: str | None
    notes: str | None


class InventoryToolCustodyHandoverLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    handover_id: UUID
    tool_asset_id: UUID
    asset_tag: str
    from_employee_id: UUID
    to_employee_id: UUID


class InventoryToolMissingInvestigationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    investigation_code: str = Field(min_length=1, max_length=60)
    report_reason: str = Field(min_length=3, max_length=2000)
    report_notes: str | None = Field(default=None, max_length=4000)

    @field_validator("investigation_code")
    @classmethod
    def clean_investigation_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Investigation code cannot be blank")
        return value

    @field_validator("report_reason", "report_notes")
    @classmethod
    def clean_investigation_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class InventoryToolMissingInvestigationNoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note_text: str = Field(min_length=3, max_length=4000)

    @field_validator("note_text")
    @classmethod
    def clean_note_text(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Investigation note must contain meaningful text")
        return value


class InventoryToolMissingInvestigationResolve(BaseModel):
    model_config = ConfigDict(extra="forbid")

    outcome: Literal["recovered", "confirmed_lost"]
    resolution_notes: str = Field(min_length=3, max_length=4000)
    found_by_employee_id: UUID | None = None

    @field_validator("resolution_notes")
    @classmethod
    def clean_resolution_notes(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Resolution notes must contain meaningful text")
        return value

    @model_validator(mode="after")
    def validate_resolution_evidence(self):
        if self.outcome == "recovered" and self.found_by_employee_id is None:
            raise ValueError("A recovered tool must identify the employee who found it")
        if self.outcome == "confirmed_lost" and self.found_by_employee_id is not None:
            raise ValueError("A confirmed-lost tool cannot have a recovery employee")
        return self


class InventoryToolMissingInvestigationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    investigation_code: str
    tool_asset_id: UUID
    project_id: UUID
    last_issue_transaction_line_id: UUID
    last_known_custodian_employee_id: UUID
    reported_at: datetime
    reported_by_user_id: UUID
    report_reason: str
    report_notes: str | None
    status: str
    resolved_at: datetime | None
    resolved_by_user_id: UUID | None
    resolution_notes: str | None
    found_by_employee_id: UUID | None
    created_at: datetime


class InventoryToolMissingInvestigationNoteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    investigation_id: UUID
    note_text: str
    created_by_user_id: UUID
    created_at: datetime
