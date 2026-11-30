import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


_TASK_STATUSES = (
    "'proposed', 'awaiting_approval', 'approved', 'assigned', "
    "'acknowledged', 'in_progress', 'blocked', 'suspended', "
    "'completed', 'verified', 'cancelled'"
)


class OperationalTask(TimestampMixin, Base):
    """Project task with one accountable owner and a controlled status lifecycle."""

    __tablename__ = "operational_tasks"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", "project_id",
            name="uq_operational_task_id_company_project",
        ),
        UniqueConstraint(
            "company_id", "project_id", "task_code",
            name="uq_operational_task_project_code",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_operational_task_project_company",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["plan_revision_id", "company_id", "project_id"],
            [
                "operational_plan_revisions.id",
                "operational_plan_revisions.company_id",
                "operational_plan_revisions.project_id",
            ],
            name="fk_operational_task_plan_revision",
        ),
        ForeignKeyConstraint(
            ["stage_id", "company_id", "project_id", "plan_revision_id"],
            [
                "operational_work_stages.id",
                "operational_work_stages.company_id",
                "operational_work_stages.project_id",
                "operational_work_stages.plan_revision_id",
            ],
            name="fk_operational_task_stage",
        ),
        ForeignKeyConstraint(
            ["activity_id", "company_id", "project_id", "plan_revision_id"],
            [
                "operational_activities.id",
                "operational_activities.company_id",
                "operational_activities.project_id",
                "operational_activities.plan_revision_id",
            ],
            name="fk_operational_task_activity_revision",
        ),
        ForeignKeyConstraint(
            ["activity_id", "company_id", "project_id", "plan_revision_id", "stage_id"],
            [
                "operational_activities.id",
                "operational_activities.company_id",
                "operational_activities.project_id",
                "operational_activities.plan_revision_id",
                "operational_activities.stage_id",
            ],
            name="fk_operational_task_activity_stage",
        ),
        ForeignKeyConstraint(
            ["project_location_id", "company_id"],
            ["project_locations.id", "project_locations.company_id"],
            name="fk_operational_task_location",
        ),
        ForeignKeyConstraint(
            ["responsible_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_operational_task_responsible_employee",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_creator_membership",
        ),
        ForeignKeyConstraint(
            ["issuing_authority_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_issuing_authority_membership",
        ),
        ForeignKeyConstraint(
            ["acknowledged_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_acknowledger_membership",
        ),
        ForeignKeyConstraint(
            ["blocked_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_blocker_membership",
        ),
        ForeignKeyConstraint(
            ["suspended_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_suspender_membership",
        ),
        ForeignKeyConstraint(
            ["cancelled_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_canceller_membership",
        ),
        ForeignKeyConstraint(
            ["verified_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_verifier_membership",
        ),
        CheckConstraint(
            f"status IN ({_TASK_STATUSES})",
            name="ck_operational_task_status",
        ),
        CheckConstraint(
            "priority IN ('high', 'normal', 'low')",
            name="ck_operational_task_priority",
        ),
        CheckConstraint(
            "target_completion_date IS NULL OR planned_start_date IS NULL "
            "OR target_completion_date >= planned_start_date",
            name="ck_operational_task_dates",
        ),
        CheckConstraint(
            "expected_duration_hours IS NULL OR expected_duration_hours > 0",
            name="ck_operational_task_duration",
        ),
        CheckConstraint(
            "status NOT IN ('assigned', 'acknowledged', 'in_progress', 'blocked', 'suspended', 'completed', 'verified') "
            "OR responsible_employee_id IS NOT NULL",
            name="ck_operational_task_owner_required",
        ),
        CheckConstraint(
            "status <> 'acknowledged' OR (acknowledgement_required IS TRUE "
            "AND acknowledged_at IS NOT NULL AND acknowledged_by_user_id IS NOT NULL)",
            name="ck_operational_task_acknowledgement",
        ),
        CheckConstraint(
            "status <> 'in_progress' OR actual_start_at IS NOT NULL",
            name="ck_operational_task_actual_start",
        ),
        CheckConstraint(
            "status <> 'blocked' OR (blocked_at IS NOT NULL AND blocked_by_user_id IS NOT NULL "
            "AND blocked_reason IS NOT NULL)",
            name="ck_operational_task_blocked_reason",
        ),
        CheckConstraint(
            "status <> 'suspended' OR (suspended_at IS NOT NULL AND suspended_by_user_id IS NOT NULL "
            "AND suspension_reason IS NOT NULL)",
            name="ck_operational_task_suspended_reason",
        ),
        CheckConstraint(
            "status <> 'cancelled' OR (cancelled_at IS NOT NULL AND cancelled_by_user_id IS NOT NULL "
            "AND cancellation_reason IS NOT NULL)",
            name="ck_operational_task_cancelled_reason",
        ),
        CheckConstraint(
            "status NOT IN ('completed', 'verified') OR completed_at IS NOT NULL",
            name="ck_operational_task_completed_at",
        ),
        CheckConstraint(
            "status <> 'verified' OR (verification_required IS TRUE AND verified_at IS NOT NULL "
            "AND verified_by_user_id IS NOT NULL)",
            name="ck_operational_task_verified_state",
        ),
        CheckConstraint(
            "(verified_at IS NULL AND verified_by_user_id IS NULL) OR "
            "(verified_at IS NOT NULL AND verified_by_user_id IS NOT NULL)",
            name="ck_operational_task_verification_pair",
        ),
        CheckConstraint(
            "(acknowledged_at IS NULL AND acknowledged_by_user_id IS NULL) OR "
            "(acknowledged_at IS NOT NULL AND acknowledged_by_user_id IS NOT NULL)",
            name="ck_operational_task_acknowledgement_pair",
        ),
        Index(
            "ix_operational_task_project_status",
            "company_id", "project_id", "status",
        ),
        Index(
            "ix_operational_task_revision_stage",
            "company_id", "plan_revision_id", "stage_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    plan_revision_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    stage_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    activity_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    task_code: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    expected_outcome: Mapped[str | None] = mapped_column(Text)
    category_code: Mapped[str] = mapped_column(String(60), nullable=False)
    priority: Mapped[str] = mapped_column(
        String(20), default="normal", server_default="normal", nullable=False
    )
    project_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    responsible_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    issuing_authority_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    planned_start_date: Mapped[date | None] = mapped_column(Date)
    target_completion_date: Mapped[date | None] = mapped_column(Date)
    expected_duration_hours: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    completion_criteria: Mapped[str | None] = mapped_column(Text)
    approval_required: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )
    acknowledgement_required: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )
    verification_required: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(30), default="proposed", server_default="proposed", nullable=False
    )
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acknowledged_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    acknowledgement_note: Mapped[str | None] = mapped_column(Text)
    actual_start_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    blocked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    blocked_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    blocked_reason: Mapped[str | None] = mapped_column(Text)
    suspended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    suspended_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    suspension_reason: Mapped[str | None] = mapped_column(Text)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    cancellation_reason: Mapped[str | None] = mapped_column(Text)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)


class OperationalTaskStatusHistory(TimestampMixin, Base):
    __tablename__ = "operational_task_status_history"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", name="uq_operational_task_status_history_id_company"
        ),
        ForeignKeyConstraint(
            ["task_id", "company_id", "project_id"],
            [
                "operational_tasks.id",
                "operational_tasks.company_id",
                "operational_tasks.project_id",
            ],
            name="fk_operational_task_status_history_task",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["changed_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_status_history_actor",
        ),
        CheckConstraint(
            f"new_status IN ({_TASK_STATUSES})",
            name="ck_operational_task_status_history_new_status",
        ),
        Index(
            "ix_operational_task_status_history_task_time",
            "company_id", "task_id", "changed_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    task_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(30))
    new_status: Mapped[str] = mapped_column(String(30), nullable=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    changed_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)


class OperationalTaskAssignmentHistory(TimestampMixin, Base):
    __tablename__ = "operational_task_assignment_history"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", name="uq_operational_task_assignment_history_id_company"
        ),
        ForeignKeyConstraint(
            ["task_id", "company_id", "project_id"],
            [
                "operational_tasks.id",
                "operational_tasks.company_id",
                "operational_tasks.project_id",
            ],
            name="fk_operational_task_assignment_history_task",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["previous_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_operational_task_assignment_previous_employee",
        ),
        ForeignKeyConstraint(
            ["new_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_operational_task_assignment_new_employee",
        ),
        ForeignKeyConstraint(
            ["assigned_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_assignment_actor",
        ),
        CheckConstraint(
            "previous_employee_id IS NULL OR previous_employee_id <> new_employee_id",
            name="ck_operational_task_assignment_employee_changed",
        ),
        Index(
            "ix_operational_task_assignment_history_task_time",
            "company_id", "task_id", "assigned_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    task_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    previous_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    new_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
