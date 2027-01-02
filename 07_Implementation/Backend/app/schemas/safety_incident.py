from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class SafetyIncidentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    incident_code: str = Field(min_length=1, max_length=60)
    occurred_at: datetime
    reported_at: datetime
    reported_by_employee_id: UUID
    assigned_to_employee_id: UUID | None = None
    machinery_asset_id: UUID | None = None
    project_id: UUID | None = None
    project_location_id: UUID | None = None
    category: str = Field(min_length=1, max_length=60)
    severity: Literal["critical", "high", "moderate", "low"]
    description: str = Field(min_length=1, max_length=12000)
    immediate_response: str | None = Field(default=None, max_length=6000)

    @field_validator("incident_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Incident code cannot be blank")
        return value

    @field_validator("category", "description", "immediate_response")
    @classmethod
    def clean_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @field_validator("occurred_at", "reported_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Incident timestamps must include a timezone")
        return value

    @model_validator(mode="after")
    def validate_report(self):
        if self.reported_at < self.occurred_at:
            raise ValueError("Reported timestamp cannot precede occurrence")
        if not self.category or not self.description:
            raise ValueError("Category and factual description are required")
        return self


class SafetyIncidentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    incident_code: str
    occurred_at: datetime
    reported_at: datetime
    reported_by_employee_id: UUID
    assigned_to_employee_id: UUID | None
    machinery_asset_id: UUID | None
    project_id: UUID | None
    project_location_id: UUID | None
    category: str
    severity: str
    status: str
    description: str
    immediate_response: str | None
    resolved_at: datetime | None
    resolution_notes: str | None
    created_by_user_id: UUID
    created_at: datetime
    updated_at: datetime


class SafetyIncidentEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    incident_id: UUID
    event_type: str
    event_at: datetime
    recorded_by_user_id: UUID
    previous_status: str | None
    new_status: str | None
    previous_assigned_to_employee_id: UUID | None
    new_assigned_to_employee_id: UUID | None
    details: str


class SafetyIncidentAssignment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assigned_to_employee_id: UUID | None
    event_at: datetime
    details: str = Field(min_length=1, max_length=6000)

    @field_validator("event_at")
    @classmethod
    def require_assignment_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Assignment timestamp must include a timezone")
        return value

    @field_validator("details")
    @classmethod
    def clean_assignment_details(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Assignment details cannot be blank")
        return value



class SafetyIncidentClosureReviewCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reviewer_employee_id: UUID
    event_at: datetime
    findings_summary: str = Field(min_length=1, max_length=12000)
    completed_actions_summary: str = Field(min_length=1, max_length=8000)
    outstanding_actions_summary: str = Field(min_length=1, max_length=8000)
    management_decision: str | None = Field(default=None, max_length=8000)

    @field_validator("event_at")
    @classmethod
    def require_closure_review_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Closure review timestamp must include a timezone")
        return value

    @field_validator("findings_summary", "completed_actions_summary", "outstanding_actions_summary")
    @classmethod
    def clean_required_closure_review_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Closure review summaries cannot be blank")
        return value

    @field_validator("management_decision")
    @classmethod
    def clean_optional_closure_review_decision(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def require_management_decision_for_outstanding_actions(self):
        if self.outstanding_actions_summary.strip().lower() not in {"none", "nil", "no outstanding actions"} and not self.management_decision:
            raise ValueError("A management decision is required when outstanding matters remain")
        return self

class SafetyIncidentClosureReviewRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    incident_id: UUID
    reviewer_employee_id: UUID
    reviewed_at: datetime
    findings_summary: str
    completed_actions_summary: str
    outstanding_actions_summary: str
    management_decision: str | None
    recorded_by_user_id: UUID


class SafetyIncidentTransition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    new_status: Literal[
        "acknowledged",
        "under_investigation",
        "action_assigned",
        "monitoring",
        "resolved",
        "closed",
    ]
    event_at: datetime
    details: str = Field(min_length=1, max_length=6000)
    resolution_notes: str | None = Field(default=None, max_length=6000)
    reopening_reason: str | None = Field(default=None, max_length=6000)

    @field_validator("event_at")
    @classmethod
    def require_event_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Event timestamp must include a timezone")
        return value

    @field_validator("details", "resolution_notes", "reopening_reason")
    @classmethod
    def clean_transition_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def require_resolution_evidence(self):
        if self.new_status == "resolved" and not self.resolution_notes:
            raise ValueError("Resolution notes are required when resolving an incident")
        return self


class SafetyIncidentActionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=8000)
    assigned_to_employee_id: UUID | None = None
    due_at: datetime
    event_at: datetime
    details: str = Field(min_length=1, max_length=6000)

    @field_validator("title", "description", "details")
    @classmethod
    def clean_action_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Corrective action text cannot be blank")
        return value

    @field_validator("due_at", "event_at")
    @classmethod
    def require_action_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Corrective action timestamps must include a timezone")
        return value

    @model_validator(mode="after")
    def due_after_creation(self):
        if self.due_at < self.event_at:
            raise ValueError("Corrective action due date cannot precede its creation")
        return self


class SafetyIncidentActionTransition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    new_status: Literal["in_progress", "completed", "cancelled"]
    event_at: datetime
    details: str = Field(min_length=1, max_length=6000)
    completion_notes: str | None = Field(default=None, max_length=6000)
    completed_by_employee_id: UUID | None = None
    cancellation_reason: str | None = Field(default=None, max_length=6000)

    @field_validator("event_at")
    @classmethod
    def require_action_event_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Corrective action event timestamp must include a timezone")
        return value

    @field_validator("details", "completion_notes", "cancellation_reason")
    @classmethod
    def clean_action_transition_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def require_completion_evidence(self):
        if self.new_status == "completed" and not self.completion_notes:
            raise ValueError("Completion notes are required when completing a corrective action")
        if self.new_status == "completed" and self.completed_by_employee_id is None:
            raise ValueError("A completing employee is required when completing a corrective action")
        if self.new_status == "cancelled" and not self.cancellation_reason:
            raise ValueError("A cancellation reason is required when cancelling a corrective action")
        return self


class SafetyIncidentActionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    incident_id: UUID
    title: str
    description: str
    assigned_to_employee_id: UUID | None
    due_at: datetime
    status: str
    completed_at: datetime | None
    completed_by_employee_id: UUID | None
    completion_notes: str | None
    cancellation_reason: str | None
    created_by_user_id: UUID
    created_at: datetime
    updated_at: datetime



class SafetyIncidentActionAssignmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    new_employee_id: UUID | None = Field(...)
    event_at: datetime
    details: str = Field(min_length=1, max_length=6000)

    @field_validator("event_at")
    @classmethod
    def require_assignment_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Assignment event timestamp must include a timezone")
        return value

    @field_validator("details")
    @classmethod
    def clean_assignment_details(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Assignment details cannot be blank")
        return value


class SafetyIncidentActionAssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    incident_id: UUID
    action_id: UUID
    previous_employee_id: UUID | None
    new_employee_id: UUID | None
    event_at: datetime
    details: str
    recorded_by_user_id: UUID



class SafetyIncidentActionProgressCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    progress_at: datetime
    progress_summary: str = Field(min_length=1, max_length=6000)
    blockers: str | None = Field(default=None, max_length=6000)
    next_steps: str | None = Field(default=None, max_length=6000)
    reported_by_employee_id: UUID

    @field_validator("progress_at")
    @classmethod
    def require_progress_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Progress timestamp must include a timezone")
        return value

    @field_validator("progress_summary", "blockers", "next_steps")
    @classmethod
    def clean_progress_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def require_summary(self):
        if not self.progress_summary:
            raise ValueError("Progress summary cannot be blank")
        return self


class SafetyIncidentActionProgressRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    incident_id: UUID
    action_id: UUID
    progress_at: datetime
    progress_summary: str
    blockers: str | None
    next_steps: str | None
    reported_by_employee_id: UUID
    recorded_by_user_id: UUID


class SafetyIncidentActionVerificationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    outcome: Literal["effective", "ineffective", "requires_follow_up"]
    notes: str = Field(min_length=1, max_length=6000)
    verified_at: datetime
    verified_by_employee_id: UUID
    details: str = Field(min_length=1, max_length=6000)

    @field_validator("notes", "details")
    @classmethod
    def clean_verification_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Verification notes and details cannot be blank")
        return value

    @field_validator("verified_at")
    @classmethod
    def require_verification_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Verification timestamp must include a timezone")
        return value


class SafetyIncidentActionVerificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    incident_id: UUID
    action_id: UUID
    outcome: str
    notes: str
    verified_at: datetime
    verified_by_employee_id: UUID
    recorded_by_user_id: UUID


class SafetyIncidentFindingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    finding_type: Literal[
        "confirmed_fact",
        "witness_statement",
        "preliminary_observation",
        "unverified_assumption",
        "unresolved_question",
    ]
    statement: str = Field(min_length=1, max_length=12000)
    source_person: str | None = Field(default=None, max_length=200)
    observed_at: datetime | None = None
    event_at: datetime
    details: str = Field(min_length=1, max_length=6000)

    @field_validator("statement", "source_person", "details")
    @classmethod
    def clean_finding_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @field_validator("observed_at", "event_at")
    @classmethod
    def require_finding_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Investigation timestamps must include a timezone")
        return value


class SafetyIncidentFindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    incident_id: UUID
    finding_type: str
    statement: str
    source_person: str | None
    observed_at: datetime | None
    recorded_at: datetime
    recorded_by_user_id: UUID


class SafetyIncidentFindingReviewCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    review_outcome: Literal[
        "corroborated",
        "disputed",
        "not_substantiated",
        "requires_follow_up",
        "not_relevant",
    ]
    review_notes: str = Field(min_length=1, max_length=8000)
    event_at: datetime
    details: str = Field(min_length=1, max_length=6000)

    @field_validator("review_notes", "details")
    @classmethod
    def clean_finding_review_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Finding review notes cannot be blank")
        return value

    @field_validator("event_at")
    @classmethod
    def require_finding_review_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Finding review timestamp must include a timezone")
        return value


class SafetyIncidentFindingReviewRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    incident_id: UUID
    finding_id: UUID
    review_outcome: str
    review_notes: str
    reviewed_at: datetime
    reviewed_by_user_id: UUID


class SafetyIncidentFindingSupersessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    replacement_finding_id: UUID
    reason: str = Field(min_length=1, max_length=8000)
    event_at: datetime
    details: str = Field(min_length=1, max_length=6000)

    @field_validator("reason", "details")
    @classmethod
    def clean_supersession_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Supersession reason and details cannot be blank")
        return value

    @field_validator("event_at")
    @classmethod
    def require_supersession_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Supersession timestamp must include a timezone")
        return value


class SafetyIncidentFindingSupersessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    incident_id: UUID
    superseded_finding_id: UUID
    replacement_finding_id: UUID
    reason: str
    superseded_at: datetime
    superseded_by_user_id: UUID


class SafetyIncidentInvestigationConclusionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    conclusion_type: Literal["substantiated", "partially_substantiated", "not_substantiated", "inconclusive"]
    summary: str = Field(min_length=1, max_length=12000)
    basis: str = Field(min_length=1, max_length=16000)
    limitations: str = Field(min_length=1, max_length=8000)
    event_at: datetime

    @field_validator("summary", "basis", "limitations")
    @classmethod
    def clean_conclusion_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Conclusion text fields cannot be blank")
        return value

    @field_validator("event_at")
    @classmethod
    def require_conclusion_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Conclusion timestamp must include a timezone")
        return value


class SafetyIncidentInvestigationConclusionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    incident_id: UUID
    conclusion_type: str
    summary: str
    basis: str
    limitations: str
    recorded_at: datetime
    recorded_by_user_id: UUID


class SafetyIncidentActionDueDateRevisionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    new_due_at: datetime
    revised_at: datetime
    reason: str = Field(min_length=1, max_length=6000)

    @field_validator("new_due_at", "revised_at")
    @classmethod
    def require_due_revision_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Due-date revision timestamps must include a timezone")
        return value

    @field_validator("reason")
    @classmethod
    def clean_due_revision_reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("A reason is required for a due-date revision")
        return value


class SafetyIncidentActionDueDateRevisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    incident_id: UUID
    action_id: UUID
    previous_due_at: datetime
    new_due_at: datetime
    revised_at: datetime
    reason: str
    recorded_by_user_id: UUID


class SafetyIncidentEvacuationActivationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    travel_classification: Literal["company_emergency", "personal_non_company", "other_authorised"]
    activation_status: Literal["requested", "activated", "declined", "cancelled", "completed", "not_activated", "unable_to_confirm"]
    event_at: datetime
    provider_or_arrangement: str | None = Field(default=None, max_length=250)
    service_reference: str | None = Field(default=None, max_length=300)
    activation_confirmation_reference: str | None = Field(default=None, max_length=300)
    cost_treatment: Literal["company_emergency", "personal_non_company", "other_authorised", "pending", "not_applicable"]
    cost_reference: str | None = Field(default=None, max_length=300)
    details: str = Field(min_length=1, max_length=4000)

    @field_validator("provider_or_arrangement", "service_reference", "activation_confirmation_reference", "cost_reference", "details")
    @classmethod
    def clean_evacuation_record_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @field_validator("event_at")
    @classmethod
    def require_evacuation_event_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Evacuation event timestamp must include a timezone")
        return value

    @model_validator(mode="after")
    def validate_evacuation_activation_evidence(self):
        if not self.details:
            raise ValueError("Factual evacuation record details are required")
        if self.activation_status in {"activated", "completed"}:
            if not self.provider_or_arrangement or not self.activation_confirmation_reference:
                raise ValueError("Confirmed activation requires the actual provider/arrangement and confirmation reference")
        expected = {
            "company_emergency": {"company_emergency", "pending", "not_applicable"},
            "personal_non_company": {"personal_non_company", "not_applicable"},
            "other_authorised": {"other_authorised", "pending", "not_applicable"},
        }
        if self.cost_treatment not in expected[self.travel_classification]:
            raise ValueError("Cost treatment must be consistent with the travel classification")
        return self


class SafetyIncidentEmergencyActionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action_type: Literal["immediate_response", "evacuation", "assistance", "people_accountability", "isolation", "transport", "other"]
    action_taken: str = Field(min_length=1, max_length=6000)
    action_at: datetime
    people_affected_summary: str | None = Field(default=None, max_length=2000)
    people_accounted_for_status: Literal["not_assessed", "all_accounted_for", "people_unaccounted_for", "not_applicable"] = "not_assessed"
    management_contact: str | None = Field(default=None, max_length=200)
    arrangement_details: str | None = Field(default=None, max_length=4000)
    evidence_reference: str | None = Field(default=None, max_length=300)
    follow_up: str | None = Field(default=None, max_length=4000)
    details: str = Field(min_length=1, max_length=4000)

    @field_validator("action_taken", "people_affected_summary", "management_contact", "arrangement_details", "evidence_reference", "follow_up", "details")
    @classmethod
    def clean_emergency_action_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @field_validator("action_at")
    @classmethod
    def require_emergency_action_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Emergency action timestamp must include a timezone")
        return value

    @model_validator(mode="after")
    def require_emergency_action_evidence(self):
        if not self.action_taken or not self.details:
            raise ValueError("Action taken and factual details are required")
        if self.people_accounted_for_status == "people_unaccounted_for" and not self.people_affected_summary:
            raise ValueError("A people-affected summary is required when people remain unaccounted for")
        return self


class SafetyIncidentEmergencyContactNotificationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    contact_name: str = Field(min_length=1, max_length=200)
    organisation: str | None = Field(default=None, max_length=200)
    contact_reference: str | None = Field(default=None, max_length=200)
    method: Literal["phone", "radio", "satellite_phone", "email", "in_person", "other"]
    outcome: Literal["reached", "no_answer", "message_left", "declined", "unable_to_confirm"]
    notified_at: datetime
    details: str = Field(min_length=1, max_length=4000)

    @field_validator("contact_name", "organisation", "contact_reference", "details")
    @classmethod
    def clean_notification_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @field_validator("notified_at")
    @classmethod
    def require_notification_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Contact notification timestamp must include a timezone")
        return value

    @model_validator(mode="after")
    def require_contact_name_and_details(self):
        if not self.contact_name or not self.details:
            raise ValueError("Contact name and notification details are required")
        return self


class SafetyHazardCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hazard_code: str = Field(min_length=1, max_length=60)
    reported_at: datetime
    reported_by_employee_id: UUID
    assigned_to_employee_id: UUID | None = None
    machinery_asset_id: UUID | None = None
    project_id: UUID | None = None
    project_location_id: UUID | None = None
    category: str = Field(min_length=1, max_length=60)
    severity: Literal["critical", "high", "moderate", "low"]
    description: str = Field(min_length=1, max_length=12000)
    immediate_action: str | None = Field(default=None, max_length=6000)

    @field_validator("hazard_code")
    @classmethod
    def clean_hazard_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Hazard code cannot be blank")
        return value

    @field_validator("category", "description", "immediate_action")
    @classmethod
    def clean_hazard_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @field_validator("reported_at")
    @classmethod
    def require_hazard_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Hazard report timestamp must include a timezone")
        return value

    @model_validator(mode="after")
    def require_hazard_content(self):
        if not self.category or not self.description:
            raise ValueError("Category and factual hazard description are required")
        return self


class SafetyHazardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    hazard_code: str
    reported_at: datetime
    reported_by_employee_id: UUID
    assigned_to_employee_id: UUID | None
    machinery_asset_id: UUID | None
    project_id: UUID | None
    project_location_id: UUID | None
    category: str
    severity: str
    status: str
    description: str
    immediate_action: str | None
    resolved_at: datetime | None
    resolution_notes: str | None
    created_by_user_id: UUID
    created_at: datetime
    updated_at: datetime



class SafetyHazardTransition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    new_status: Literal[
        "acknowledged", "immediate_action", "under_assessment",
        "action_assigned", "monitoring", "resolved", "closed"
    ]
    event_at: datetime
    notes: str = Field(min_length=1, max_length=6000)
    resolution_notes: str | None = Field(default=None, max_length=6000)

    @field_validator("event_at")
    @classmethod
    def require_transition_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Hazard transition timestamp must include a timezone")
        return value

    @field_validator("notes", "resolution_notes")
    @classmethod
    def clean_transition_notes(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def require_resolution_notes(self):
        if self.new_status == "resolved" and not self.resolution_notes:
            raise ValueError("Resolution notes are required when resolving a hazard")
        return self


class SafetyHazardStatusChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal[
        "acknowledged", "immediate_action", "under_assessment",
        "action_assigned", "monitoring", "resolved", "closed"
    ]
    event_at: datetime
    notes: str = Field(min_length=1, max_length=6000)
    assigned_to_employee_id: UUID | None = None

    @field_validator("event_at")
    @classmethod
    def require_status_event_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Hazard status timestamp must include a timezone")
        return value

    @field_validator("notes")
    @classmethod
    def clean_status_notes(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Hazard status notes are required")
        return value


class SafetyHazardAssignmentChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assigned_to_employee_id: UUID | None
    event_at: datetime
    notes: str = Field(min_length=1, max_length=6000)

    @field_validator("event_at")
    @classmethod
    def require_assignment_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Hazard assignment timestamp must include a timezone")
        return value

    @field_validator("notes")
    @classmethod
    def clean_assignment_notes(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Hazard assignment notes are required")
        return value


class SafetyHazardAssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    hazard_id: UUID
    previous_employee_id: UUID | None
    new_employee_id: UUID | None
    event_at: datetime
    details: str
    recorded_by_user_id: UUID



class SafetyHazardRiskAssessmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assessed_by_employee_id: UUID
    assessed_at: datetime
    inherent_likelihood: int = Field(ge=1, le=5)
    inherent_consequence: int = Field(ge=1, le=5)
    controls_considered: str = Field(min_length=1, max_length=6000)
    residual_likelihood: int = Field(ge=1, le=5)
    residual_consequence: int = Field(ge=1, le=5)
    assessment_notes: str = Field(min_length=1, max_length=6000)
    review_due_at: datetime | None = None

    @field_validator("assessed_at", "review_due_at")
    @classmethod
    def require_risk_assessment_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Risk assessment timestamps must include a timezone")
        return value

    @field_validator("controls_considered", "assessment_notes")
    @classmethod
    def clean_risk_assessment_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Risk controls and assessment notes are required")
        return value

    @model_validator(mode="after")
    def validate_risk_review_date(self):
        if self.review_due_at is not None and self.review_due_at < self.assessed_at:
            raise ValueError("Risk review due time cannot predate the assessment")
        return self


class SafetyHazardRiskAssessmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    hazard_id: UUID
    assessed_by_employee_id: UUID
    assessed_at: datetime
    inherent_likelihood: int
    inherent_consequence: int
    controls_considered: str
    residual_likelihood: int
    residual_consequence: int
    assessment_notes: str
    review_due_at: datetime | None
    recorded_by_user_id: UUID


class SafetyHazardStatusHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    actor_user_id: UUID | None
    previous_status: str
    new_status: str
    event_at: datetime
    recorded_at: datetime
    notes: str
    assigned_to_employee_id: UUID | None = None
    previous_resolution: dict[str, str | None] | None = None



class SafetyStopWorkTargetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_type: Literal["employee", "machine", "project", "location", "department"]
    target_id: UUID


class SafetyStopWorkTargetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    target_type: str
    employee_id: UUID | None
    machinery_asset_id: UUID | None
    project_id: UUID | None
    project_location_id: UUID | None
    department_id: UUID | None


class SafetyStopWorkActionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action_code: str = Field(min_length=1, max_length=60)
    hazard_id: UUID | None = None
    stopped_by_employee_id: UUID
    stopped_at: datetime
    scope_type: Literal["employee", "machine", "team", "work_area", "project", "facility", "activity", "other"]
    reason: str = Field(min_length=1, max_length=6000)
    protective_measures: str | None = Field(default=None, max_length=6000)
    management_approval_required: bool = False
    targets: list[SafetyStopWorkTargetCreate] = Field(default_factory=list, max_length=50)

    @field_validator("action_code")
    @classmethod
    def normalize_stop_work_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Stop-work action code is required")
        return value

    @field_validator("stopped_at")
    @classmethod
    def require_stop_work_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Stop-work timestamp must include a timezone")
        return value

    @field_validator("reason", "protective_measures")
    @classmethod
    def clean_stop_work_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Stop-work text cannot be blank")
        return value

    @model_validator(mode="after")
    def unique_stop_work_targets(self):
        keys = [(target.target_type, target.target_id) for target in self.targets]
        if len(keys) != len(set(keys)):
            raise ValueError("Stop-work targets must be unique")
        return self


class SafetyStopWorkResumeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resumed_by_employee_id: UUID
    resumed_at: datetime
    resume_notes: str = Field(min_length=1, max_length=6000)

    @field_validator("resumed_at")
    @classmethod
    def require_resume_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Resumption timestamp must include a timezone")
        return value

    @field_validator("resume_notes")
    @classmethod
    def clean_resume_notes(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Resumption notes are required")
        return value


class SafetyStopWorkActionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    action_code: str
    hazard_id: UUID | None
    stopped_by_employee_id: UUID
    stopped_at: datetime
    scope_type: str
    reason: str
    protective_measures: str | None
    status: str
    management_approval_required: bool
    management_approved_by_user_id: UUID | None
    management_approved_at: datetime | None
    resumed_at: datetime | None
    resumed_by_employee_id: UUID | None
    resume_notes: str | None
    created_by_user_id: UUID
    targets: list[SafetyStopWorkTargetRead] = Field(default_factory=list)


class SafetyRestrictionTargetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_type: Literal["employee", "machine", "project", "location", "department"]
    target_id: UUID


class SafetyRestrictionTargetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    target_type: str
    employee_id: UUID | None
    machinery_asset_id: UUID | None
    project_id: UUID | None
    project_location_id: UUID | None
    department_id: UUID | None


class SafetyOperationalRestrictionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    restriction_code: str = Field(min_length=1, max_length=60)
    hazard_id: UUID | None = None
    stop_work_action_id: UUID | None = None
    restriction_type: Literal["machinery_prohibited", "employee_task_restricted", "location_access_restricted", "activity_suspended", "operating_condition", "other"]
    severity: Literal["critical", "high", "moderate", "low"]
    management_approval_required: bool = False
    reason: str = Field(min_length=1, max_length=6000)
    scope_code: str | None = Field(default=None, max_length=100)
    controls: str | None = Field(default=None, max_length=6000)
    imposed_at: datetime
    review_due_at: datetime | None = None
    expires_at: datetime | None = None
    imposed_by_employee_id: UUID
    targets: list[SafetyRestrictionTargetCreate] = Field(default_factory=list, max_length=50)

    @field_validator("restriction_code")
    @classmethod
    def normalize_restriction_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Restriction code is required")
        return value

    @field_validator("imposed_at", "review_due_at", "expires_at")
    @classmethod
    def require_restriction_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Restriction timestamps must include a timezone")
        return value

    @field_validator("reason", "scope_code", "controls")
    @classmethod
    def clean_restriction_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Restriction text cannot be blank")
        return value

    @model_validator(mode="after")
    def validate_restriction_dates_and_targets(self):
        if self.review_due_at is not None and self.review_due_at < self.imposed_at:
            raise ValueError("Review due time cannot predate restriction imposition")
        if self.expires_at is not None and self.expires_at < self.imposed_at:
            raise ValueError("Restriction expiry cannot predate imposition")
        keys = [(target.target_type, target.target_id) for target in self.targets]
        if len(keys) != len(set(keys)):
            raise ValueError("Restriction targets must be unique")
        return self


class SafetyRestrictionManagementApprovalCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Retained for request compatibility only. The API records server time.
    approved_at: datetime | None = None

    @field_validator("approved_at")
    @classmethod
    def require_restriction_approval_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Management approval timestamp must include a timezone")
        return value


class SafetyRestrictionClearCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Retained for request compatibility only. The API records server time.
    cleared_at: datetime | None = None
    clearance_notes: str = Field(min_length=1, max_length=6000)

    @field_validator("cleared_at")
    @classmethod
    def require_restriction_clearance_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Clearance timestamp must include a timezone")
        return value

    @field_validator("clearance_notes")
    @classmethod
    def clean_restriction_clearance_notes(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Clearance notes are required")
        return value


class SafetyOperationalRestrictionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company_id: UUID
    restriction_code: str
    hazard_id: UUID | None
    stop_work_action_id: UUID | None
    restriction_type: str
    severity: str
    status: str
    management_approval_required: bool
    reason: str
    scope_code: str | None
    controls: str | None
    imposed_at: datetime
    review_due_at: datetime | None
    expires_at: datetime | None
    imposed_by_employee_id: UUID
    management_approved_by_user_id: UUID | None
    management_approved_at: datetime | None
    cleared_by_user_id: UUID | None
    cleared_at: datetime | None
    clearance_notes: str | None
    created_by_user_id: UUID
    targets: list[SafetyRestrictionTargetRead] = Field(default_factory=list)
