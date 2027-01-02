from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamp must include a timezone")
    return value


def _clean(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Value cannot be blank")
    return value


class MachineryInspectionChecklistTemplateItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_code: str = Field(min_length=1, max_length=60, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
    label: str = Field(min_length=1, max_length=200)

    @field_validator("label")
    @classmethod
    def clean_label(cls, value): return _clean(value)


class MachineryInspectionChecklistTemplateCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    template_code: str = Field(min_length=1, max_length=60, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
    name: str = Field(min_length=1, max_length=160)
    inspection_type: Literal["pre_start", "transfer", "post_breakdown", "post_repair", "periodic", "condition", "other"]
    machinery_category_id: UUID | None = None
    machinery_type_id: UUID | None = None
    items: list[MachineryInspectionChecklistTemplateItem] = Field(min_length=1, max_length=100)

    @field_validator("template_code")
    @classmethod
    def clean_template_code(cls, value): return _clean(value).upper()

    @field_validator("name")
    @classmethod
    def clean_template_name(cls, value): return _clean(value)

    @model_validator(mode="after")
    def validate_scope_and_items(self):
        if (self.machinery_category_id is None) == (self.machinery_type_id is None):
            raise ValueError("Specify exactly one machinery category or machinery type")
        codes = [item.item_code.casefold() for item in self.items]
        if len(codes) != len(set(codes)):
            raise ValueError("Checklist template item codes must be unique")
        return self


class MachineryInspectionChecklistTemplateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    template_code: str
    name: str
    inspection_type: str
    machinery_category_id: UUID | None
    machinery_type_id: UUID | None
    version: int
    items: list[MachineryInspectionChecklistTemplateItem]
    is_active: bool


class MachineryInspectionChecklistItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_code: str = Field(min_length=1, max_length=60, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
    label: str = Field(min_length=1, max_length=200)
    result: Literal["pass", "fail", "not_applicable", "not_checked"]
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("label")
    @classmethod
    def clean_label(cls, value): return _clean(value)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value):
        return value.strip() if value is not None else value

    @model_validator(mode="after")
    def failed_item_requires_notes(self):
        if self.result == "fail" and not (self.notes or "").strip():
            raise ValueError("A failed checklist item requires explanatory notes")
        return self


class MachineryInspectionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    inspector_employee_id: UUID
    inspection_type: Literal["pre_start", "transfer", "post_breakdown", "post_repair", "periodic", "condition", "other"]
    inspected_at: datetime
    machine_condition: Literal["good", "minor_defects", "major_defects", "unsafe", "unknown"]
    outcome: Literal["ready", "ready_with_restrictions", "defect_found", "further_attention", "not_ready"]
    project_id: UUID | None = None
    project_location_id: UUID | None = None
    summary: str | None = Field(default=None, max_length=5000)
    recommended_action: str | None = Field(default=None, max_length=5000)
    restrictions: str | None = Field(default=None, max_length=5000)
    checklist_template_id: UUID | None = None
    checklist_results: list[MachineryInspectionChecklistItem] = Field(default_factory=list, max_length=100)

    @field_validator("inspected_at")
    @classmethod
    def timestamp_aware(cls, value): return _aware(value)

    @model_validator(mode="after")
    def inspection_evidence_consistent(self):
        if self.outcome == "ready_with_restrictions" and not (self.restrictions or "").strip():
            raise ValueError("Restrictions are required for restricted readiness")
        codes = [item.item_code.casefold() for item in self.checklist_results]
        if len(codes) != len(set(codes)):
            raise ValueError("Checklist item codes must be unique within an inspection")
        if any(item.result == "fail" for item in self.checklist_results) and self.outcome in ("ready", "ready_with_restrictions"):
            raise ValueError("A failed checklist item requires an attention or not-ready inspection outcome")
        return self


class MachineryInspectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    inspector_employee_id: UUID
    inspection_type: str
    inspected_at: datetime
    machine_condition: str
    outcome: str
    project_id: UUID | None
    project_location_id: UUID | None
    summary: str | None
    recommended_action: str | None
    restrictions: str | None
    checklist_template_id: UUID | None
    checklist_template_version: int | None
    checklist_results: list[MachineryInspectionChecklistItem]


class MachineryBreakdownCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reported_by_employee_id: UUID
    reported_at: datetime
    project_id: UUID | None = None
    project_location_id: UUID | None = None
    location_description: str | None = Field(default=None, max_length=1000)
    description: str = Field(min_length=1, max_length=5000)
    symptoms: str | None = Field(default=None, max_length=5000)
    machine_stopped: bool = True
    safety_concern: bool = False
    operational_impact: str | None = Field(default=None, max_length=3000)
    initial_response: str | None = Field(default=None, max_length=3000)

    @field_validator("reported_at")
    @classmethod
    def timestamp_aware(cls, value): return _aware(value)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value): return _clean(value)


class MachineryBreakdownRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    reported_by_employee_id: UUID
    reported_at: datetime
    project_id: UUID | None
    project_location_id: UUID | None
    location_description: str | None
    description: str
    symptoms: str | None
    machine_stopped: bool
    safety_concern: bool
    operational_impact: str | None
    initial_response: str | None
    status: str
    resolved_at: datetime | None
    resolution_notes: str | None


class MachineryBreakdownLifecycleEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    breakdown_id: UUID
    previous_status: str | None
    new_status: str
    recorded_by_employee_id: UUID | None
    created_by_user_id: UUID
    recorded_at: datetime
    notes: str
    created_at: datetime


class MachineryDefectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reported_by_employee_id: UUID
    inspection_id: UUID | None = None
    checklist_item_code: str | None = Field(default=None, min_length=1, max_length=60, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
    breakdown_id: UUID | None = None
    assigned_to_employee_id: UUID | None = None
    reported_at: datetime
    category: Literal["mechanical", "electrical", "hydraulic", "structural", "tyre_track", "safety", "other"] = "other"
    severity: Literal["low", "medium", "high", "critical"] = "medium"
    safety_related: bool = False
    operation_restricted: bool = False
    description: str = Field(min_length=1, max_length=5000)
    immediate_action: str | None = Field(default=None, max_length=3000)

    @field_validator("reported_at")
    @classmethod
    def timestamp_aware(cls, value): return _aware(value)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value): return _clean(value)

    @model_validator(mode="after")
    def critical_safety_restriction(self):
        if self.safety_related and self.severity == "critical" and not self.operation_restricted:
            raise ValueError("Critical safety defects must restrict operation")
        return self


class MachineryDefectLifecycleEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    defect_id: UUID
    recorded_by_employee_id: UUID | None
    created_by_user_id: UUID
    previous_status: str
    new_status: str
    recorded_at: datetime
    notes: str
    created_at: datetime


class MachineryDefectAssignmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    new_assignee_employee_id: UUID | None
    recorded_by_employee_id: UUID
    recorded_at: datetime
    notes: str = Field(min_length=1, max_length=3000)

    @field_validator("recorded_at")
    @classmethod
    def timestamp_aware(cls, value): return _aware(value)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value): return _clean(value)


class MachineryDefectAssignmentEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    defect_id: UUID
    previous_assignee_employee_id: UUID | None
    new_assignee_employee_id: UUID | None
    recorded_by_employee_id: UUID
    created_by_user_id: UUID
    recorded_at: datetime
    notes: str
    created_at: datetime


class MachineryDefectTransition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["assessed", "repair_planned", "in_repair", "resolved", "accepted_risk", "closed"]
    recorded_by_employee_id: UUID
    recorded_at: datetime
    notes: str = Field(min_length=1, max_length=3000)

    @field_validator("recorded_at")
    @classmethod
    def timestamp_aware(cls, value): return _aware(value)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value): return _clean(value)


class MachineryDefectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    inspection_id: UUID | None
    checklist_item_code: str | None
    breakdown_id: UUID | None
    reported_by_employee_id: UUID
    assigned_to_employee_id: UUID | None
    reported_at: datetime
    category: str
    severity: str
    safety_related: bool
    operation_restricted: bool
    description: str
    immediate_action: str | None
    status: str
    resolved_at: datetime | None
    resolution_notes: str | None


class MachineryRepairCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    repair_code: str = Field(min_length=1, max_length=60)
    breakdown_id: UUID | None = None
    breakdown_ids: list[UUID] = Field(default_factory=list, max_length=100)
    defect_ids: list[UUID] = Field(default_factory=list, max_length=100)
    priority: Literal["low", "normal", "high", "critical"] = "normal"
    diagnosis: str | None = Field(default=None, max_length=5000)
    external_assistance: bool = False
    external_provider_name: str | None = Field(default=None, max_length=180)

    @field_validator("repair_code")
    @classmethod
    def clean_code(cls, value): return _clean(value).upper()


class MachineryRepairRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    breakdown_id: UUID | None
    repair_code: str
    status: str
    priority: str
    diagnosis: str | None
    work_performed: str | None
    external_assistance: bool
    external_provider_name: str | None
    started_at: datetime | None
    completed_at: datetime | None
    time_spent_minutes: int | None
    readiness_outcome: str | None
    restrictions: str | None
    test_results: str | None
    returned_to_service_at: datetime | None
    returned_to_service_by_employee_id: UUID | None
    cancelled_at: datetime | None
    cancelled_by_employee_id: UUID | None


class MachineryRepairTransition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["assessed", "awaiting_parts", "awaiting_external_assistance", "in_progress", "testing", "completed", "returned_to_service", "cancelled"]
    recorded_by_employee_id: UUID
    recorded_at: datetime
    notes: str = Field(min_length=1, max_length=5000)
    diagnosis: str | None = Field(default=None, max_length=5000)
    work_performed: str | None = Field(default=None, max_length=5000)
    time_spent_minutes: int | None = Field(default=None, ge=0)
    test_results: str | None = Field(default=None, max_length=5000)
    final_meter_reading_value: Decimal | None = Field(default=None, ge=0, max_digits=16, decimal_places=2)
    readiness_outcome: Literal["ready", "ready_with_restrictions", "further_work", "testing_required", "not_ready"] | None = None
    restrictions: str | None = Field(default=None, max_length=3000)
    safety_restriction_id: UUID | None = None

    @field_validator("recorded_at")
    @classmethod
    def timestamp_aware(cls, value): return _aware(value)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value): return _clean(value)

    @model_validator(mode="after")
    def readiness_rules(self):
        if self.status == "completed" and self.readiness_outcome is None:
            raise ValueError("A readiness outcome is required when completing repair work")
        if self.status == "completed" and not (self.test_results or "").strip():
            raise ValueError("Recorded test results are required when completing repair work")
        if self.readiness_outcome == "ready_with_restrictions":
            if not (self.restrictions or "").strip():
                raise ValueError("Restrictions are required for restricted readiness")
        if self.safety_restriction_id is not None and self.status != "returned_to_service":
            raise ValueError("A safety restriction may only be linked during the return-to-service transition")
        return self


class MachineryOperationalStatusEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    status: Literal[
        "available", "assigned", "maintenance_due", "under_maintenance",
        "breakdown", "awaiting_parts", "restricted", "out_of_service",
    ]
    safety_restriction_id: UUID | None
    effective_at: datetime
    reason: str
    notes: str | None
    recorded_by_user_id: UUID
    created_at: datetime


class MachineryOperationalOverviewRead(BaseModel):
    model_config = ConfigDict(extra="allow")
    generated_at: datetime
    due_within_days: int
    summary: dict
    breakdowns: list[dict]
    defects: list[dict]
    repairs: list[dict]
    maintenance: list[dict]
    truncated: dict


class MachineryRepairLabourEntryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    employee_id: UUID
    worked_at: datetime
    minutes_spent: int = Field(ge=1, le=1440)
    work_description: str = Field(min_length=1, max_length=3000)

    @field_validator("worked_at")
    @classmethod
    def timestamp_aware(cls, value): return _aware(value)

    @field_validator("work_description")
    @classmethod
    def clean_description(cls, value): return _clean(value)


class MachineryRepairLabourEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    repair_id: UUID
    employee_id: UUID
    recorded_by_user_id: UUID
    worked_at: datetime
    minutes_spent: int
    work_description: str
    created_at: datetime


class MachineryRepairLabourApprovalCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    approved_by_employee_id: UUID
    outcome: Literal["approved", "rejected"]
    decided_at: datetime
    notes: str = Field(min_length=1, max_length=3000)

    @field_validator("decided_at")
    @classmethod
    def timestamp_aware(cls, value): return _aware(value)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value): return _clean(value)


class MachineryRepairLabourApprovalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    labour_entry_id: UUID
    repair_id: UUID
    approved_by_employee_id: UUID
    recorded_by_user_id: UUID
    outcome: Literal["approved", "rejected"]
    decided_at: datetime
    notes: str
    created_at: datetime


class MachineryRepairAssignmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    employee_id: UUID
    assigned_at: datetime
    role: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("assigned_at")
    @classmethod
    def timestamp_aware(cls, value): return _aware(value)

    @field_validator("role", "notes")
    @classmethod
    def clean_optional_text(cls, value):
        return _clean(value) if value is not None else None


class MachineryRepairAssignmentEnd(BaseModel):
    model_config = ConfigDict(extra="forbid")
    unassigned_at: datetime

    @field_validator("unassigned_at")
    @classmethod
    def timestamp_aware(cls, value): return _aware(value)


class MachineryRepairAssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    repair_id: UUID
    employee_id: UUID
    assigned_by_user_id: UUID
    assigned_at: datetime
    unassigned_at: datetime | None
    role: str | None
    notes: str | None

 
class MachineryRepairAssignmentEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    repair_id: UUID
    assignment_id: UUID
    employee_id: UUID
    event_type: Literal["assigned", "unassigned"]
    recorded_by_user_id: UUID | None
    recorded_at: datetime
    notes: str
    created_at: datetime


class MachineryRepairHandoverAcknowledgementCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    acknowledged_by_employee_id: UUID
    acknowledged_at: datetime
    notes: str = Field(min_length=1, max_length=3000)

    @field_validator("acknowledged_at")
    @classmethod
    def timestamp_aware(cls, value): return _aware(value)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value): return _clean(value)


class MachineryRepairProgressEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    repair_id: UUID
    recorded_by_employee_id: UUID
    event_type: str
    recorded_at: datetime
    status_after: str | None
    notes: str
    created_at: datetime


class MachineryOperationalStatusCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal[
        "available", "assigned", "maintenance_due", "under_maintenance",
        "breakdown", "awaiting_parts", "restricted", "out_of_service",
    ]
    safety_restriction_id: UUID | None = None
    effective_at: datetime
    reason: str = Field(min_length=1, max_length=3000)
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("effective_at")
    @classmethod
    def timestamp_aware(cls, value): return _aware(value)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value): return _clean(value)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value):
        return _clean(value) if value is not None else None

    @model_validator(mode="after")
    def restriction_link_required(self):
        if (self.status == "restricted") != (self.safety_restriction_id is not None):
            raise ValueError("A safety restriction must be linked only to restricted status")
        return self


class MachineryOperationalStatusRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    status: str
    safety_restriction_id: UUID | None
    effective_at: datetime
    reason: str
    notes: str | None
    recorded_by_user_id: UUID
    created_at: datetime


class MachineryExternalServiceRecordCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    service_type: Literal["scheduled_service", "repair", "inspection", "warranty", "recall", "other"]
    provider_type: Literal["dealer", "workshop", "manufacturer", "mobile_mechanic", "other"]
    provider_name: str = Field(min_length=1, max_length=180)
    provider_contact_name: str | None = Field(default=None, max_length=160)
    provider_phone: str | None = Field(default=None, max_length=50)
    provider_email: str | None = Field(default=None, max_length=254)
    service_reference: str | None = Field(default=None, max_length=120)
    invoice_reference: str | None = Field(default=None, max_length=120)
    service_date: date
    service_completed_at: date | None = None
    meter_type: Literal["hour_meter", "odometer"] | None = None
    meter_reading_value: Decimal | None = Field(default=None, ge=0, max_digits=16, decimal_places=2)
    work_performed: str = Field(min_length=1, max_length=10000)
    findings: str | None = Field(default=None, max_length=5000)
    recommendations: str | None = Field(default=None, max_length=5000)
    follow_up_due_date: date | None = None
    service_cost: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)
    currency_code: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("provider_name", "work_performed")
    @classmethod
    def clean_required_text(cls, value): return _clean(value)

    @field_validator("provider_contact_name", "provider_phone", "provider_email",
                     "service_reference", "invoice_reference", "findings",
                     "recommendations", "notes")
    @classmethod
    def clean_optional_text(cls, value):
        return _clean(value) if value is not None else None

    @model_validator(mode="after")
    def validate_service_evidence(self):
        if (self.meter_type is None) != (self.meter_reading_value is None):
            raise ValueError("Meter type and meter reading must be provided together")
        if self.service_completed_at is not None and self.service_completed_at < self.service_date:
            raise ValueError("Completion date cannot precede service date")
        if self.currency_code is not None and self.service_cost is None:
            raise ValueError("Currency code requires a recorded service cost")
        if self.service_cost is not None and self.currency_code is None:
            raise ValueError("A currency code is required when recording service cost")
        return self


class MachineryExternalServiceRecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    service_type: str
    provider_type: str
    provider_name: str
    provider_contact_name: str | None
    provider_phone: str | None
    provider_email: str | None
    service_reference: str | None
    invoice_reference: str | None
    service_date: date
    service_completed_at: date | None
    meter_type: str | None
    meter_reading_value: Decimal | None
    meter_unit: str | None
    work_performed: str
    findings: str | None
    recommendations: str | None
    follow_up_due_date: date | None
    service_cost: Decimal | None
    currency_code: str | None
    notes: str | None
    created_by_user_id: UUID
    created_at: datetime


class MachineryFuelIssueCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stock_transaction_line_id: UUID
    operator_employee_id: UUID
    meter_type: Literal["hour_meter", "odometer"] | None = None
    meter_reading_value: Decimal | None = Field(default=None, ge=0, max_digits=16, decimal_places=2)
    measurement_method: Literal["metered", "manual"]
    notes: str | None = Field(default=None, max_length=3000)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value):
        return _clean(value) if value is not None else None

    @model_validator(mode="after")
    def validate_meter_pair(self):
        if (self.meter_type is None) != (self.meter_reading_value is None):
            raise ValueError("Meter type and meter reading must be provided together")
        return self


class MachineryFuelIssueRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    machinery_asset_id: UUID
    repair_id: UUID | None
    stock_issue_id: UUID
    stock_transaction_line_id: UUID
    item_id: UUID
    source_location_id: UUID
    camp_id: UUID | None
    project_id: UUID | None
    operator_employee_id: UUID
    issued_by_user_id: UUID
    issued_at: datetime
    quantity_litres: Decimal
    meter_type: str | None
    meter_reading_value: Decimal | None
    measurement_method: str
    notes: str | None
    created_by_user_id: UUID
    created_at: datetime


class MachineryRepairFuelIssueCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fuel_issue_id: UUID


class MachineryRepairFuelSummaryItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: UUID
    item_code: str
    item_name: str
    issue_count: int
    total_litres_issued: Decimal


class MachineryRepairPartIssueCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stock_transaction_line_id: UUID
    notes: str | None = Field(default=None, max_length=3000)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value):
        return _clean(value) if value is not None else None


class MachineryRepairPartIssueRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    repair_id: UUID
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


class MachineryRepairPartDispositionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    recorded_by_employee_id: UUID
    recorded_at: datetime
    installed_quantity: Decimal = Field(default=Decimal("0"), ge=0, max_digits=16, decimal_places=3)
    scrapped_quantity: Decimal = Field(default=Decimal("0"), ge=0, max_digits=16, decimal_places=3)
    retained_quantity: Decimal = Field(default=Decimal("0"), ge=0, max_digits=16, decimal_places=3)
    notes: str = Field(min_length=1, max_length=3000)

    @field_validator("recorded_at")
    @classmethod
    def timestamp_aware(cls, value):
        return _aware(value)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value):
        return _clean(value)

    @model_validator(mode="after")
    def positive_total(self):
        if self.installed_quantity + self.scrapped_quantity + self.retained_quantity <= 0:
            raise ValueError("At least one disposition quantity must be greater than zero")
        return self


class MachineryRepairPartDispositionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    part_issue_id: UUID
    recorded_by_employee_id: UUID
    recorded_by_user_id: UUID
    recorded_at: datetime
    installed_quantity: Decimal
    scrapped_quantity: Decimal
    retained_quantity: Decimal
    notes: str
    created_at: datetime


class MachineryFuelIssueSummaryRead(BaseModel):
    model_config = ConfigDict(extra="forbid")
    machinery_asset_id: UUID
    from_date: date | None
    to_date: date | None
    issue_count: int
    total_litres_issued: Decimal
    metered_issue_count: int
    manual_issue_count: int
    measure: Literal["issued_quantity_not_consumption"]


class MachineryFuelIssueOperatorSummaryItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operator_employee_id: UUID
    employee_number: str
    first_name: str
    last_name: str
    issue_count: int
    total_litres_issued: Decimal
    metered_issue_count: int
    manual_issue_count: int


class MachineryFuelIssueOperatorSummaryRead(BaseModel):
    model_config = ConfigDict(extra="forbid")
    machinery_asset_id: UUID
    from_date: date | None
    to_date: date | None
    issue_count: int
    total_litres_issued: Decimal
    operator_count: int
    operators: list[MachineryFuelIssueOperatorSummaryItem]
    limit: int
    offset: int
    measure: Literal["issued_quantity_not_consumption"]



class MachineryFuelIssueMeterIntervalRead(BaseModel):
    model_config = ConfigDict(extra="forbid")
    meter_type: Literal["hour_meter", "odometer"]
    previous_issue_id: UUID
    issue_id: UUID
    interval_start_at: datetime
    interval_end_at: datetime
    start_meter_reading: Decimal
    end_meter_reading: Decimal
    meter_delta: Decimal | None
    unit: Literal["hours", "km"]
    litres_issued: Decimal
    litres_issued_per_meter_unit: Decimal | None
    interval_status: Literal["valid", "non_increasing_meter"]
    measure: Literal["issued_quantity_per_meter_interval_not_consumption"]


class MachineryFuelIssueProjectSummaryItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_id: UUID | None
    project_code: str | None
    project_name: str | None
    assignment_status: Literal["assigned", "unassigned"]
    issue_count: int
    total_litres_issued: Decimal
    metered_issue_count: int
    manual_issue_count: int


class MachineryFuelIssueProjectSummaryRead(BaseModel):
    model_config = ConfigDict(extra="forbid")
    machinery_asset_id: UUID
    from_date: date | None
    to_date: date | None
    issue_count: int
    total_litres_issued: Decimal
    project_count: int
    unassigned_issue_count: int
    unassigned_litres_issued: Decimal
    projects: list[MachineryFuelIssueProjectSummaryItem]
    limit: int
    offset: int
    measure: Literal["issued_quantity_not_consumption"]


class MachineryRepairExecutionLabourSummaryItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    employee_id: UUID
    employee_number: str
    first_name: str
    last_name: str
    entry_count: int
    total_minutes: int


class MachineryRepairExecutionPartSummaryItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: UUID
    item_code: str
    item_name: str
    unit: str
    issue_count: int
    quantity_issued: Decimal
    quantity_returned: Decimal
    quantity_outstanding: Decimal


class MachineryRepairExecutionSummaryRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repair_id: UUID
    machinery_asset_id: UUID
    status: str
    started_at: datetime | None
    completed_at: datetime | None
    returned_to_service_at: datetime | None
    labour_entry_count: int
    total_labour_minutes: int
    labour_by_employee: list[MachineryRepairExecutionLabourSummaryItem]
    parts_issue_count: int
    parts_issued: list[MachineryRepairExecutionPartSummaryItem]
    fuel_issue_count: int
    total_fuel_litres_issued: Decimal
    fuel_issued: list[MachineryRepairFuelSummaryItem]
    measure: str


class MachineryRepairCompletionVerificationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verified_by_employee_id: UUID
    verified_at: datetime
    outcome: Literal["approved", "rework_required"]
    notes: str = Field(min_length=1, max_length=5000)

    @field_validator("verified_at")
    @classmethod
    def timestamp_aware(cls, value):
        return _aware(value)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value):
        return _clean(value)
