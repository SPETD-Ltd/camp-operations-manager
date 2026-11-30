import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProjectTeamHandoverCreate(BaseModel):
    incoming_employee_id: uuid.UUID
    handover_date: date
    handover_summary: str = Field(min_length=1, max_length=10000)
    current_stage_and_progress: str | None = Field(default=None, max_length=10000)
    outstanding_work: str | None = Field(default=None, max_length=10000)
    workforce_and_requirements: str | None = Field(default=None, max_length=10000)
    machinery_status: str | None = Field(default=None, max_length=10000)
    materials_and_purchases: str | None = Field(default=None, max_length=10000)
    open_instructions: str | None = Field(default=None, max_length=10000)
    delays_and_problems: str | None = Field(default=None, max_length=10000)
    safety_concerns: str | None = Field(default=None, max_length=10000)
    supporting_record_references: str | None = Field(default=None, max_length=10000)
    outgoing_unavailable_reason: str | None = Field(default=None, max_length=5000)
    management_notes: str | None = Field(default=None, max_length=5000)
    incoming_scope_of_responsibility: str | None = Field(default=None, max_length=5000)

    @field_validator(
        "handover_summary", "current_stage_and_progress", "outstanding_work",
        "workforce_and_requirements", "machinery_status", "materials_and_purchases",
        "open_instructions", "delays_and_problems", "safety_concerns",
        "supporting_record_references", "outgoing_unavailable_reason",
        "management_notes", "incoming_scope_of_responsibility",
    )
    @classmethod
    def clean_text(cls, value):
        return value.strip() or None if value is not None else None


class ProjectTeamHandoverAcknowledge(BaseModel):
    person: Literal["outgoing", "incoming"]
    acknowledgement_note: str | None = Field(default=None, max_length=5000)

    @field_validator("acknowledgement_note")
    @classmethod
    def clean_note(cls, value):
        return value.strip() or None if value is not None else None


class ProjectTeamHandoverRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    responsibility: str
    outgoing_appointment_id: uuid.UUID
    incoming_appointment_id: uuid.UUID
    outgoing_employee_id: uuid.UUID
    incoming_employee_id: uuid.UUID
    handover_date: date
    handover_summary: str
    current_stage_and_progress: str | None
    outstanding_work: str | None
    workforce_and_requirements: str | None
    machinery_status: str | None
    materials_and_purchases: str | None
    open_instructions: str | None
    delays_and_problems: str | None
    safety_concerns: str | None
    supporting_record_references: str | None
    outgoing_acknowledged_at: datetime | None
    outgoing_acknowledged_by_user_id: uuid.UUID | None
    outgoing_acknowledgement_note: str | None
    incoming_acknowledged_at: datetime | None
    incoming_acknowledged_by_user_id: uuid.UUID | None
    incoming_acknowledgement_note: str | None
    outgoing_unavailable_reason: str | None
    status: str
    created_by_user_id: uuid.UUID
    management_notes: str | None
