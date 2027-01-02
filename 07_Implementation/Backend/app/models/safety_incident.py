import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin

SAFETY_INCIDENT_EVENT_TYPES = (
    "reported",
    "acknowledged",
    "investigation_started",
    "status_changed",
    "assignment_changed",
    "note_added",
    "evidence_linked",
    "corrective_action_created",
    "corrective_action_status_changed",
    "corrective_action_completed",
    "corrective_action_due_date_changed",
    "corrective_action_verification_recorded",
    "corrective_action_assignment_changed",
    "corrective_action_progress_recorded",
    "finding_recorded",
    "finding_review_recorded",
    "finding_superseded",
    "emergency_contact_notified",
    "emergency_action_recorded",
    "emergency_evacuation_recorded",
    "investigation_concluded",
    "closure_review_recorded",
    "reopened",
    "resolved",
    "closed",
)
SAFETY_INCIDENT_EVENT_TYPE_CHECK = (
    "event_type IN ("
    + ", ".join(f"'{event_type}'" for event_type in SAFETY_INCIDENT_EVENT_TYPES)
    + ")"
)


class SafetyIncident(TimestampMixin, Base):
    """Company-scoped factual incident record, separate from clinical records."""

    __tablename__ = "safety_incidents"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_safety_incident_id_company"),
        UniqueConstraint("company_id", "incident_code", name="uq_safety_incident_company_code"),
        ForeignKeyConstraint(
            ["reported_by_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_safety_incident_reporter_company",
        ),
        ForeignKeyConstraint(
            ["assigned_to_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_safety_incident_assignee_company",
        ),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_safety_incident_asset_company",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_safety_incident_project_company",
        ),
        ForeignKeyConstraint(
            ["project_location_id", "company_id"],
            ["project_locations.id", "project_locations.company_id"],
            name="fk_safety_incident_location_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_incident_creator_membership",
        ),
        CheckConstraint("incident_code = upper(incident_code)", name="ck_safety_incident_code_upper"),
        CheckConstraint("length(trim(category)) > 0", name="ck_safety_incident_category_nonempty"),
        CheckConstraint("length(trim(description)) > 0", name="ck_safety_incident_description_nonempty"),
        CheckConstraint("severity IN ('critical', 'high', 'moderate', 'low')", name="ck_safety_incident_severity"),
        CheckConstraint(
            "status IN ('reported', 'acknowledged', 'under_investigation', 'action_assigned', 'monitoring', 'resolved', 'closed')",
            name="ck_safety_incident_status",
        ),
        CheckConstraint(
            "status NOT IN ('resolved', 'closed') OR "
            "(resolved_at IS NOT NULL AND resolution_notes IS NOT NULL AND length(trim(resolution_notes)) > 0)",
            name="ck_safety_incident_resolution_evidence",
        ),
        CheckConstraint(
            "resolved_at IS NULL OR resolved_at >= occurred_at",
            name="ck_safety_incident_resolution_after_occurrence",
        ),
        Index("ix_safety_incident_company_status_severity", "company_id", "status", "severity"),
        Index("ix_safety_incident_asset_status", "company_id", "machinery_asset_id", "status"),
        Index("ix_safety_incident_occurred_at", "company_id", "occurred_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    incident_code: Mapped[str] = mapped_column(String(60), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reported_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_to_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    machinery_asset_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="reported")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    immediate_response: Mapped[str | None] = mapped_column(Text)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution_notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)



class SafetyIncidentAction(TimestampMixin, Base):
    """Company-scoped corrective action with auditable status history."""
    __tablename__ = "safety_incident_actions"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_safety_incident_action_id_company"),
        UniqueConstraint("id", "company_id", "incident_id", name="uq_safety_incident_action_scope"),
        ForeignKeyConstraint(["incident_id", "company_id"], ["safety_incidents.id", "safety_incidents.company_id"], name="fk_safety_incident_action_incident_company"),
        ForeignKeyConstraint(["assigned_to_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_incident_action_assignee_company"),
        ForeignKeyConstraint(["completed_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_incident_action_completer_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_incident_action_creator_membership"),
        CheckConstraint("status IN ('open', 'in_progress', 'completed', 'cancelled')", name="ck_safety_incident_action_status"),
        CheckConstraint("length(trim(title)) > 0", name="ck_safety_incident_action_title_nonempty"),
        CheckConstraint("length(trim(description)) > 0", name="ck_safety_incident_action_description_nonempty"),
        CheckConstraint("status != 'completed' OR (completed_at IS NOT NULL AND completion_notes IS NOT NULL AND length(trim(completion_notes)) > 0)", name="ck_safety_incident_action_completion_evidence"),
        CheckConstraint("status != 'cancelled' OR (cancellation_reason IS NOT NULL AND length(trim(cancellation_reason)) > 0)", name="ck_safety_incident_action_cancellation_evidence"),
        Index("ix_safety_incident_action_company_incident_status", "company_id", "incident_id", "status"),
        Index("ix_safety_incident_action_due", "company_id", "status", "due_at"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    incident_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    assigned_to_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="open")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_by_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    completion_notes: Mapped[str | None] = mapped_column(Text)
    cancellation_reason: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyIncidentFinding(Base):
    """Append-only investigation statement with an explicit evidence classification."""
    __tablename__ = "safety_incident_findings"
    __table_args__ = (
        ForeignKeyConstraint(
            ["incident_id", "company_id"],
            ["safety_incidents.id", "safety_incidents.company_id"],
            name="fk_safety_incident_finding_incident_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_incident_finding_recorder_membership",
        ),
        CheckConstraint(
            "finding_type IN ('confirmed_fact', 'witness_statement', 'preliminary_observation', 'unverified_assumption', 'unresolved_question')",
            name="ck_safety_incident_finding_type",
        ),
        CheckConstraint("length(trim(statement)) > 0", name="ck_safety_incident_finding_statement_nonempty"),
        UniqueConstraint("id", "company_id", "incident_id", name="uq_safety_incident_finding_scope"),
        Index("ix_safety_incident_finding_timeline", "company_id", "incident_id", "recorded_at", "id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    incident_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    finding_type: Mapped[str] = mapped_column(String(32), nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    source_person: Mapped[str | None] = mapped_column(String(200))
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default="now()")
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyIncidentFindingReview(Base):
    """Append-only review assessment of an investigation finding."""
    __tablename__ = "safety_incident_finding_reviews"
    __table_args__ = (
        ForeignKeyConstraint(
            ["finding_id", "company_id", "incident_id"],
            ["safety_incident_findings.id", "safety_incident_findings.company_id", "safety_incident_findings.incident_id"],
            name="fk_safety_incident_finding_review_finding_scope",
        ),
        ForeignKeyConstraint(
            ["reviewed_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_incident_finding_review_reviewer_membership",
        ),
        CheckConstraint(
            "review_outcome IN ('corroborated', 'disputed', 'not_substantiated', 'requires_follow_up', 'not_relevant')",
            name="ck_safety_incident_finding_review_outcome",
        ),
        CheckConstraint("length(trim(review_notes)) > 0", name="ck_safety_incident_finding_review_notes_nonempty"),
        Index("ix_safety_incident_finding_review_timeline", "company_id", "incident_id", "finding_id", "reviewed_at", "id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    incident_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    finding_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    review_outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    review_notes: Mapped[str] = mapped_column(Text, nullable=False)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default="now()")
    reviewed_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyIncidentEvent(Base):
    """Append-only factual timeline for incident acknowledgement and handling."""

    __tablename__ = "safety_incident_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["incident_id", "company_id"],
            ["safety_incidents.id", "safety_incidents.company_id"],
            name="fk_safety_incident_event_incident_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_incident_event_recorder_membership",
        ),
        ForeignKeyConstraint(
            ["previous_assigned_to_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_safety_incident_event_previous_assignee_company",
        ),
        ForeignKeyConstraint(
            ["new_assigned_to_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_safety_incident_event_new_assignee_company",
        ),
        CheckConstraint(
            SAFETY_INCIDENT_EVENT_TYPE_CHECK,
            name="ck_safety_incident_event_type",
        ),
        CheckConstraint("length(trim(details)) > 0", name="ck_safety_incident_event_details_nonempty"),
        CheckConstraint(
            "previous_status IS NULL OR previous_status IN ('reported', 'acknowledged', 'under_investigation', 'action_assigned', 'monitoring', 'resolved', 'closed')",
            name="ck_safety_incident_event_previous_status",
        ),
        CheckConstraint(
            "new_status IS NULL OR new_status IN ('reported', 'acknowledged', 'under_investigation', 'action_assigned', 'monitoring', 'resolved', 'closed')",
            name="ck_safety_incident_event_new_status",
        ),
        Index("ix_safety_incident_event_timeline", "company_id", "incident_id", "event_at", "id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    incident_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    event_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(30))
    new_status: Mapped[str | None] = mapped_column(String(30))
    previous_assigned_to_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    new_assigned_to_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    details: Mapped[str] = mapped_column(Text, nullable=False)


class SafetyIncidentFindingSupersession(Base):
    """Append-only link recording that a later finding supersedes an earlier one."""
    __tablename__ = "safety_incident_finding_supersessions"
    __table_args__ = (
        ForeignKeyConstraint(["superseded_finding_id", "company_id", "incident_id"], ["safety_incident_findings.id", "safety_incident_findings.company_id", "safety_incident_findings.incident_id"], name="fk_safety_incident_finding_supersession_old_scope"),
        ForeignKeyConstraint(["replacement_finding_id", "company_id", "incident_id"], ["safety_incident_findings.id", "safety_incident_findings.company_id", "safety_incident_findings.incident_id"], name="fk_safety_incident_finding_supersession_new_scope"),
        ForeignKeyConstraint(["superseded_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_incident_finding_supersession_actor_membership"),
        CheckConstraint("superseded_finding_id <> replacement_finding_id", name="ck_safety_incident_finding_supersession_distinct"),
        CheckConstraint("length(trim(reason)) > 0", name="ck_safety_incident_finding_supersession_reason_nonempty"),
        UniqueConstraint("superseded_finding_id", name="uq_safety_incident_finding_superseded_once"),
        UniqueConstraint("replacement_finding_id", name="uq_safety_incident_finding_replacement_once"),
        Index("ix_safety_incident_finding_supersession_timeline", "company_id", "incident_id", "superseded_at", "id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    incident_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    superseded_finding_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    replacement_finding_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    superseded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default="now()")
    superseded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyIncidentInvestigationConclusion(Base):
    """Immutable formal conclusion of an incident investigation."""
    __tablename__ = "safety_incident_investigation_conclusions"
    __table_args__ = (
        ForeignKeyConstraint(["incident_id", "company_id"], ["safety_incidents.id", "safety_incidents.company_id"], name="fk_safety_incident_conclusion_incident_scope"),
        ForeignKeyConstraint(["recorded_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_incident_conclusion_actor_membership"),
        CheckConstraint("conclusion_type IN ('substantiated', 'partially_substantiated', 'not_substantiated', 'inconclusive')", name="ck_safety_incident_conclusion_type"),
        CheckConstraint("length(trim(summary)) > 0", name="ck_safety_incident_conclusion_summary_nonempty"),
        CheckConstraint("length(trim(basis)) > 0", name="ck_safety_incident_conclusion_basis_nonempty"),
        CheckConstraint("length(trim(limitations)) > 0", name="ck_safety_incident_conclusion_limitations_nonempty"),
        Index("ix_safety_incident_conclusion_company_recorded", "company_id", "recorded_at", "id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    incident_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    conclusion_type: Mapped[str] = mapped_column(String(40), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    basis: Mapped[str] = mapped_column(Text, nullable=False)
    limitations: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)



class SafetyIncidentActionVerification(Base):
    """Append-only independent assessment of corrective action effectiveness."""
    __tablename__ = "safety_incident_action_verifications"
    __table_args__ = (
        ForeignKeyConstraint(
            ["action_id", "company_id", "incident_id"],
            ["safety_incident_actions.id", "safety_incident_actions.company_id", "safety_incident_actions.incident_id"],
            name="fk_safety_incident_action_verification_action_scope",
        ),
        ForeignKeyConstraint(
            ["verified_by_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_safety_incident_action_verification_employee_scope",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_incident_action_verification_actor_membership",
        ),
        CheckConstraint("outcome IN ('effective', 'ineffective', 'requires_follow_up')", name="ck_safety_incident_action_verification_outcome"),
        CheckConstraint("length(trim(notes)) > 0", name="ck_safety_incident_action_verification_notes_nonempty"),
        Index("ix_safety_incident_action_verification_timeline", "company_id", "incident_id", "action_id", "verified_at", "id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    incident_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    action_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    verified_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)



class SafetyIncidentActionProgressUpdate(Base):
    """Append-only operational progress report for a corrective action."""
    __tablename__ = "safety_incident_action_progress_updates"
    __table_args__ = (
        ForeignKeyConstraint(
            ["action_id", "company_id", "incident_id"],
            ["safety_incident_actions.id", "safety_incident_actions.company_id", "safety_incident_actions.incident_id"],
            name="fk_safety_incident_action_progress_action_scope",
        ),
        ForeignKeyConstraint(
            ["reported_by_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_safety_incident_action_progress_employee_scope",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_incident_action_progress_actor_membership",
        ),
        CheckConstraint("length(trim(progress_summary)) > 0", name="ck_safety_incident_action_progress_summary_nonempty"),
        CheckConstraint("blockers IS NULL OR length(trim(blockers)) > 0", name="ck_safety_incident_action_progress_blockers_nonempty"),
        CheckConstraint("next_steps IS NULL OR length(trim(next_steps)) > 0", name="ck_safety_incident_action_progress_next_steps_nonempty"),
        Index("ix_safety_incident_action_progress_timeline", "company_id", "incident_id", "action_id", "progress_at", "id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    incident_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    action_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    progress_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    progress_summary: Mapped[str] = mapped_column(Text, nullable=False)
    blockers: Mapped[str | None] = mapped_column(Text)
    next_steps: Mapped[str | None] = mapped_column(Text)
    reported_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyIncidentActionAssignmentEvent(Base):
    """Append-only corrective action responsibility transfer history."""
    __tablename__ = "safety_incident_action_assignment_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["action_id", "company_id", "incident_id"],
            ["safety_incident_actions.id", "safety_incident_actions.company_id", "safety_incident_actions.incident_id"],
            name="fk_safety_incident_action_assignment_action_scope",
        ),
        ForeignKeyConstraint(
            ["previous_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_safety_incident_action_assignment_previous_employee",
        ),
        ForeignKeyConstraint(
            ["new_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_safety_incident_action_assignment_new_employee",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_incident_action_assignment_actor_membership",
        ),
        CheckConstraint(
            "previous_employee_id IS DISTINCT FROM new_employee_id",
            name="ck_safety_incident_action_assignment_changed",
        ),
        CheckConstraint("length(trim(details)) > 0", name="ck_safety_incident_action_assignment_details_nonempty"),
        Index("ix_safety_incident_action_assignment_timeline", "company_id", "incident_id", "action_id", "event_at", "id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    incident_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    action_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    previous_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    new_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    event_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyIncidentActionDueDateRevision(Base):
    """Append-only record of a corrective action due-date change."""
    __tablename__ = "safety_incident_action_due_date_revisions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["action_id", "company_id", "incident_id"],
            ["safety_incident_actions.id", "safety_incident_actions.company_id", "safety_incident_actions.incident_id"],
            name="fk_safety_incident_action_due_revision_action_scope",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_incident_action_due_revision_actor_membership",
        ),
        CheckConstraint("previous_due_at <> new_due_at", name="ck_safety_incident_action_due_revision_changed"),
        CheckConstraint("length(trim(reason)) > 0", name="ck_safety_incident_action_due_revision_reason_nonempty"),
        Index("ix_safety_incident_action_due_revision_timeline", "company_id", "incident_id", "action_id", "revised_at", "id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    incident_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    action_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    previous_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    new_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revised_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)



class SafetyIncidentClosureReview(Base):
    """Append-only management review required before final incident closure."""
    __tablename__ = "safety_incident_closure_reviews"
    __table_args__ = (
        ForeignKeyConstraint(
            ["incident_id", "company_id"],
            ["safety_incidents.id", "safety_incidents.company_id"],
            name="fk_safety_incident_closure_review_incident_scope",
        ),
        ForeignKeyConstraint(
            ["reviewer_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_safety_incident_closure_review_employee_scope",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_incident_closure_review_actor_membership",
        ),
        CheckConstraint("length(trim(findings_summary)) > 0", name="ck_safety_incident_closure_review_findings_nonempty"),
        CheckConstraint("length(trim(completed_actions_summary)) > 0", name="ck_safety_incident_closure_review_completed_nonempty"),
        CheckConstraint("length(trim(outstanding_actions_summary)) > 0", name="ck_safety_incident_closure_review_outstanding_nonempty"),
        CheckConstraint("management_decision IS NULL OR length(trim(management_decision)) > 0", name="ck_safety_incident_closure_review_decision_nonempty"),
        CheckConstraint(
            "management_decision IS NOT NULL OR lower(trim(outstanding_actions_summary)) IN ('none', 'nil', 'no outstanding actions')",
            name="ck_safety_incident_closure_review_outstanding_decision",
        ),
        Index("ix_safety_incident_closure_review_timeline", "company_id", "incident_id", "reviewed_at", "id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    incident_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reviewer_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    findings_summary: Mapped[str] = mapped_column(Text, nullable=False)
    completed_actions_summary: Mapped[str] = mapped_column(Text, nullable=False)
    outstanding_actions_summary: Mapped[str] = mapped_column(Text, nullable=False)
    management_decision: Mapped[str | None] = mapped_column(Text)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
