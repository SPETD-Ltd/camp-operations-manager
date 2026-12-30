import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    text,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class SafetyHazard(TimestampMixin, Base):
    """Permanent hazard report with optional operational entity links."""

    __tablename__ = "safety_hazards"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_safety_hazard_id_company"),
        UniqueConstraint("company_id", "hazard_code", name="uq_safety_hazard_company_code"),
        ForeignKeyConstraint(["reported_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_hazard_reporter_company"),
        ForeignKeyConstraint(["assigned_to_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_hazard_assignee_company"),
        ForeignKeyConstraint(["machinery_asset_id", "company_id"], ["machinery_assets.id", "machinery_assets.company_id"], name="fk_safety_hazard_asset_company"),
        ForeignKeyConstraint(["project_id", "company_id"], ["projects.id", "projects.company_id"], name="fk_safety_hazard_project_company"),
        ForeignKeyConstraint(["project_location_id", "company_id"], ["project_locations.id", "project_locations.company_id"], name="fk_safety_hazard_location_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_hazard_creator_membership"),
        CheckConstraint("hazard_code = upper(hazard_code)", name="ck_safety_hazard_code_upper"),
        CheckConstraint("length(trim(description)) > 0", name="ck_safety_hazard_description_nonempty"),
        CheckConstraint("length(trim(category)) > 0", name="ck_safety_hazard_category_nonempty"),
        CheckConstraint("severity IN ('critical', 'high', 'moderate', 'low')", name="ck_safety_hazard_severity"),
        CheckConstraint("status IN ('reported', 'acknowledged', 'immediate_action', 'under_assessment', 'action_assigned', 'monitoring', 'resolved', 'closed')", name="ck_safety_hazard_status"),
        CheckConstraint("status NOT IN ('resolved', 'closed') OR (resolved_at IS NOT NULL AND resolution_notes IS NOT NULL AND length(trim(resolution_notes)) > 0)", name="ck_safety_hazard_resolution_evidence"),
        Index("ix_safety_hazard_company_status_severity", "company_id", "status", "severity"),
        Index("ix_safety_hazard_asset_status", "company_id", "machinery_asset_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    hazard_code: Mapped[str] = mapped_column(String(60), nullable=False)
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
    immediate_action: Mapped[str | None] = mapped_column(Text)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution_notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyHazardRiskAssessmentEvent(Base):
    """Append-only, attributable snapshots of hazard risk assessments."""

    __tablename__ = "safety_hazard_risk_assessment_events"
    __table_args__ = (
        ForeignKeyConstraint(["hazard_id", "company_id"], ["safety_hazards.id", "safety_hazards.company_id"], name="fk_safety_hazard_risk_assessment_hazard_company"),
        ForeignKeyConstraint(["assessed_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_hazard_risk_assessment_assessor_company"),
        ForeignKeyConstraint(["recorded_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_hazard_risk_assessment_actor_membership"),
        CheckConstraint("inherent_likelihood BETWEEN 1 AND 5", name="ck_safety_hazard_risk_inherent_likelihood"),
        CheckConstraint("inherent_consequence BETWEEN 1 AND 5", name="ck_safety_hazard_risk_inherent_consequence"),
        CheckConstraint("residual_likelihood BETWEEN 1 AND 5", name="ck_safety_hazard_risk_residual_likelihood"),
        CheckConstraint("residual_consequence BETWEEN 1 AND 5", name="ck_safety_hazard_risk_residual_consequence"),
        CheckConstraint("length(trim(controls_considered)) > 0", name="ck_safety_hazard_risk_controls_nonempty"),
        CheckConstraint("length(trim(assessment_notes)) > 0", name="ck_safety_hazard_risk_notes_nonempty"),
        CheckConstraint("review_due_at IS NULL OR review_due_at >= assessed_at", name="ck_safety_hazard_risk_review_after_assessment"),
        Index("ix_safety_hazard_risk_assessment_timeline", "company_id", "hazard_id", "assessed_at", "id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    hazard_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assessed_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    inherent_likelihood: Mapped[int] = mapped_column(Integer, nullable=False)
    inherent_consequence: Mapped[int] = mapped_column(Integer, nullable=False)
    controls_considered: Mapped[str] = mapped_column(Text, nullable=False)
    residual_likelihood: Mapped[int] = mapped_column(Integer, nullable=False)
    residual_consequence: Mapped[int] = mapped_column(Integer, nullable=False)
    assessment_notes: Mapped[str] = mapped_column(Text, nullable=False)
    review_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyHazardAssignmentEvent(Base):
    """Append-only history of hazard responsibility assignments and transfers."""

    __tablename__ = "safety_hazard_assignment_events"
    __table_args__ = (
        ForeignKeyConstraint(["hazard_id", "company_id"], ["safety_hazards.id", "safety_hazards.company_id"], name="fk_safety_hazard_assignment_hazard_company"),
        ForeignKeyConstraint(["previous_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_hazard_assignment_previous_employee"),
        ForeignKeyConstraint(["new_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_hazard_assignment_new_employee"),
        ForeignKeyConstraint(["recorded_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_hazard_assignment_actor_membership"),
        CheckConstraint("previous_employee_id IS DISTINCT FROM new_employee_id", name="ck_safety_hazard_assignment_changed"),
        CheckConstraint("length(trim(details)) > 0", name="ck_safety_hazard_assignment_details_nonempty"),
        Index("ix_safety_hazard_assignment_timeline", "company_id", "hazard_id", "event_at", "id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    hazard_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    previous_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    new_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    event_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyStopWorkAction(TimestampMixin, Base):
    """Immediate stop-work decision and its later controlled resumption."""

    __tablename__ = "safety_stop_work_actions"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_safety_stop_work_id_company"),
        UniqueConstraint("company_id", "action_code", name="uq_safety_stop_work_company_code"),
        ForeignKeyConstraint(["hazard_id", "company_id"], ["safety_hazards.id", "safety_hazards.company_id"], name="fk_safety_stop_work_hazard_company"),
        ForeignKeyConstraint(["stopped_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_stop_work_stopper_company"),
        ForeignKeyConstraint(["resumed_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_stop_work_resumer_company"),
        ForeignKeyConstraint(["management_approved_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_stop_work_approver_membership"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_stop_work_creator_membership"),
        CheckConstraint("action_code = upper(action_code)", name="ck_safety_stop_work_code_upper"),
        CheckConstraint("scope_type IN ('employee', 'machine', 'team', 'work_area', 'project', 'facility', 'activity', 'other')", name="ck_safety_stop_work_scope"),
        CheckConstraint("status IN ('active', 'review_pending', 'resumed', 'cancelled')", name="ck_safety_stop_work_status"),
        CheckConstraint("length(trim(reason)) > 0", name="ck_safety_stop_work_reason_nonempty"),
        CheckConstraint("(management_approved_by_user_id IS NULL AND management_approved_at IS NULL) OR (management_approved_by_user_id IS NOT NULL AND management_approved_at IS NOT NULL)", name="ck_safety_stop_work_approval_pair"),
        CheckConstraint("status <> 'resumed' OR (resumed_at IS NOT NULL AND resumed_by_employee_id IS NOT NULL AND resume_notes IS NOT NULL AND length(trim(resume_notes)) > 0)", name="ck_safety_stop_work_resume_evidence"),
        CheckConstraint("status <> 'resumed' OR management_approval_required = false OR management_approved_by_user_id IS NOT NULL", name="ck_safety_stop_work_management_resume_approval"),
        CheckConstraint("resumed_at IS NULL OR resumed_at >= stopped_at", name="ck_safety_stop_work_resume_after_stop"),
        Index("ix_safety_stop_work_company_status", "company_id", "status", "stopped_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    action_code: Mapped[str] = mapped_column(String(60), nullable=False)
    hazard_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    stopped_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stopped_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    scope_type: Mapped[str] = mapped_column(String(30), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    protective_measures: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="active")
    management_approval_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    management_approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    management_approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resumed_by_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    resume_notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyStopWorkTarget(Base):
    """Typed target link for a stop-work action; exactly one target is populated."""

    __tablename__ = "safety_stop_work_targets"
    __table_args__ = (
        ForeignKeyConstraint(["stop_work_action_id", "company_id"], ["safety_stop_work_actions.id", "safety_stop_work_actions.company_id"], name="fk_safety_stop_work_target_action_company"),
        ForeignKeyConstraint(["employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_stop_work_target_employee_company"),
        ForeignKeyConstraint(["machinery_asset_id", "company_id"], ["machinery_assets.id", "machinery_assets.company_id"], name="fk_safety_stop_work_target_asset_company"),
        ForeignKeyConstraint(["project_id", "company_id"], ["projects.id", "projects.company_id"], name="fk_safety_stop_work_target_project_company"),
        ForeignKeyConstraint(["project_location_id", "company_id"], ["project_locations.id", "project_locations.company_id"], name="fk_safety_stop_work_target_location_company"),
        ForeignKeyConstraint(["department_id", "company_id"], ["departments.id", "departments.company_id"], name="fk_safety_stop_work_target_department_company"),
        CheckConstraint("(target_type = 'employee' AND employee_id IS NOT NULL AND machinery_asset_id IS NULL AND project_id IS NULL AND project_location_id IS NULL AND department_id IS NULL) OR (target_type = 'machine' AND employee_id IS NULL AND machinery_asset_id IS NOT NULL AND project_id IS NULL AND project_location_id IS NULL AND department_id IS NULL) OR (target_type = 'project' AND employee_id IS NULL AND machinery_asset_id IS NULL AND project_id IS NOT NULL AND project_location_id IS NULL AND department_id IS NULL) OR (target_type = 'location' AND employee_id IS NULL AND machinery_asset_id IS NULL AND project_id IS NULL AND project_location_id IS NOT NULL AND department_id IS NULL) OR (target_type = 'department' AND employee_id IS NULL AND machinery_asset_id IS NULL AND project_id IS NULL AND project_location_id IS NULL AND department_id IS NOT NULL)", name="ck_safety_stop_work_target_exactly_one"),
        CheckConstraint("target_type IN ('employee', 'machine', 'project', 'location', 'department')", name="ck_safety_stop_work_target_type"),
        Index("uq_safety_stop_work_target_employee", "company_id", "stop_work_action_id", "employee_id", unique=True, postgresql_where=text("target_type = 'employee'")),
        Index("uq_safety_stop_work_target_machine", "company_id", "stop_work_action_id", "machinery_asset_id", unique=True, postgresql_where=text("target_type = 'machine'")),
        Index("uq_safety_stop_work_target_project", "company_id", "stop_work_action_id", "project_id", unique=True, postgresql_where=text("target_type = 'project'")),
        Index("uq_safety_stop_work_target_location", "company_id", "stop_work_action_id", "project_location_id", unique=True, postgresql_where=text("target_type = 'location'")),
        Index("uq_safety_stop_work_target_department", "company_id", "stop_work_action_id", "department_id", unique=True, postgresql_where=text("target_type = 'department'")),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    stop_work_action_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    target_type: Mapped[str] = mapped_column(String(20), nullable=False)
    employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    machinery_asset_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    department_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)


class SafetyOperationalRestriction(TimestampMixin, Base):
    """Active/reviewed/cleared operational restriction independent of clinical data."""

    __tablename__ = "safety_operational_restrictions"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_safety_restriction_id_company"),
        UniqueConstraint("company_id", "restriction_code", name="uq_safety_restriction_company_code"),
        ForeignKeyConstraint(["hazard_id", "company_id"], ["safety_hazards.id", "safety_hazards.company_id"], name="fk_safety_restriction_hazard_company"),
        ForeignKeyConstraint(["stop_work_action_id", "company_id"], ["safety_stop_work_actions.id", "safety_stop_work_actions.company_id"], name="fk_safety_restriction_stop_work_company"),
        ForeignKeyConstraint(["imposed_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_restriction_imposer_company"),
        ForeignKeyConstraint(["management_approved_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_restriction_approver_membership"),
        ForeignKeyConstraint(["cleared_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_restriction_clearer_membership"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_restriction_creator_membership"),
        CheckConstraint("restriction_code = upper(restriction_code)", name="ck_safety_restriction_code_upper"),
        CheckConstraint("restriction_type IN ('machinery_prohibited', 'employee_task_restricted', 'location_access_restricted', 'activity_suspended', 'operating_condition', 'other')", name="ck_safety_restriction_type"),
        CheckConstraint("severity IN ('critical', 'high', 'moderate', 'low')", name="ck_safety_restriction_severity"),
        CheckConstraint("status IN ('active', 'review_pending', 'cleared', 'expired', 'cancelled')", name="ck_safety_restriction_status"),
        CheckConstraint("length(trim(reason)) > 0", name="ck_safety_restriction_reason_nonempty"),
        CheckConstraint("scope_code IS NULL OR length(trim(scope_code)) > 0", name="ck_safety_restriction_scope_code_nonempty"),
        CheckConstraint("review_due_at IS NULL OR review_due_at >= imposed_at", name="ck_safety_restriction_review_after_imposed"),
        CheckConstraint("expires_at IS NULL OR expires_at >= imposed_at", name="ck_safety_restriction_expiry_after_imposed"),
        CheckConstraint("(management_approved_by_user_id IS NULL AND management_approved_at IS NULL) OR (management_approved_by_user_id IS NOT NULL AND management_approved_at IS NOT NULL)", name="ck_safety_restriction_approval_pair"),
        CheckConstraint("status <> 'cleared' OR (cleared_at IS NOT NULL AND cleared_by_user_id IS NOT NULL AND clearance_notes IS NOT NULL AND length(trim(clearance_notes)) > 0)", name="ck_safety_restriction_clearance_evidence"),
        CheckConstraint("status <> 'cleared' OR management_approval_required = false OR management_approved_by_user_id IS NOT NULL", name="ck_safety_restriction_management_clearance_approval"),
        CheckConstraint("cleared_at IS NULL OR cleared_at >= imposed_at", name="ck_safety_restriction_clearance_after_imposed"),
        Index("ix_safety_restriction_company_status_severity", "company_id", "status", "severity"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    restriction_code: Mapped[str] = mapped_column(String(60), nullable=False)
    hazard_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    stop_work_action_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    restriction_type: Mapped[str] = mapped_column(String(40), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="active")
    management_approval_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    scope_code: Mapped[str | None] = mapped_column(String(100))
    controls: Mapped[str | None] = mapped_column(Text)
    imposed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    review_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    imposed_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    management_approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    management_approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cleared_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    cleared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    clearance_notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyRestrictionTarget(Base):
    """Typed target link for a safety restriction; exactly one target is populated."""

    __tablename__ = "safety_restriction_targets"
    __table_args__ = (
        ForeignKeyConstraint(["restriction_id", "company_id"], ["safety_operational_restrictions.id", "safety_operational_restrictions.company_id"], name="fk_safety_restriction_target_restriction_company"),
        ForeignKeyConstraint(["employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_restriction_target_employee_company"),
        ForeignKeyConstraint(["machinery_asset_id", "company_id"], ["machinery_assets.id", "machinery_assets.company_id"], name="fk_safety_restriction_target_asset_company"),
        ForeignKeyConstraint(["project_id", "company_id"], ["projects.id", "projects.company_id"], name="fk_safety_restriction_target_project_company"),
        ForeignKeyConstraint(["project_location_id", "company_id"], ["project_locations.id", "project_locations.company_id"], name="fk_safety_restriction_target_location_company"),
        ForeignKeyConstraint(["department_id", "company_id"], ["departments.id", "departments.company_id"], name="fk_safety_restriction_target_department_company"),
        CheckConstraint("(target_type = 'employee' AND employee_id IS NOT NULL AND machinery_asset_id IS NULL AND project_id IS NULL AND project_location_id IS NULL AND department_id IS NULL) OR (target_type = 'machine' AND employee_id IS NULL AND machinery_asset_id IS NOT NULL AND project_id IS NULL AND project_location_id IS NULL AND department_id IS NULL) OR (target_type = 'project' AND employee_id IS NULL AND machinery_asset_id IS NULL AND project_id IS NOT NULL AND project_location_id IS NULL AND department_id IS NULL) OR (target_type = 'location' AND employee_id IS NULL AND machinery_asset_id IS NULL AND project_id IS NULL AND project_location_id IS NOT NULL AND department_id IS NULL) OR (target_type = 'department' AND employee_id IS NULL AND machinery_asset_id IS NULL AND project_id IS NULL AND project_location_id IS NULL AND department_id IS NOT NULL)", name="ck_safety_restriction_target_exactly_one"),
        CheckConstraint("target_type IN ('employee', 'machine', 'project', 'location', 'department')", name="ck_safety_restriction_target_type"),
        Index("uq_safety_restriction_target_employee", "company_id", "restriction_id", "employee_id", unique=True, postgresql_where=text("target_type = 'employee'")),
        Index("uq_safety_restriction_target_machine", "company_id", "restriction_id", "machinery_asset_id", unique=True, postgresql_where=text("target_type = 'machine'")),
        Index("uq_safety_restriction_target_project", "company_id", "restriction_id", "project_id", unique=True, postgresql_where=text("target_type = 'project'")),
        Index("uq_safety_restriction_target_location", "company_id", "restriction_id", "project_location_id", unique=True, postgresql_where=text("target_type = 'location'")),
        Index("uq_safety_restriction_target_department", "company_id", "restriction_id", "department_id", unique=True, postgresql_where=text("target_type = 'department'")),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    restriction_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    target_type: Mapped[str] = mapped_column(String(20), nullable=False)
    employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    machinery_asset_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    department_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
