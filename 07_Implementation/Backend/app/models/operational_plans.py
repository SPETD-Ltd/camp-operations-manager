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
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class OperationalPlan(TimestampMixin, Base):
    """Permanent identity for an operational plan within a project."""

    __tablename__ = "operational_plans"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", "project_id",
            name="uq_operational_plan_id_company_project",
        ),
        UniqueConstraint(
            "company_id", "project_id", "code",
            name="uq_operational_plan_project_code",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_operational_plan_project_company",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_plan_creator_membership",
        ),
        Index(
            "ix_operational_plan_project_active",
            "company_id", "project_id", "is_active",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )


class OperationalPlanRevision(TimestampMixin, Base):
    """Immutable-after-submission version of an operational plan proposal."""

    __tablename__ = "operational_plan_revisions"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", "project_id",
            name="uq_operational_plan_revision_id_company_project",
        ),
        UniqueConstraint(
            "company_id", "plan_id", "revision_number",
            name="uq_operational_plan_revision_number",
        ),
        ForeignKeyConstraint(
            ["plan_id", "company_id", "project_id"],
            ["operational_plans.id", "operational_plans.company_id", "operational_plans.project_id"],
            name="fk_operational_plan_revision_plan",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["project_location_id", "company_id"],
            ["project_locations.id", "project_locations.company_id"],
            name="fk_operational_plan_revision_location_company",
        ),
        ForeignKeyConstraint(
            ["responsible_team_leader_appointment_id", "company_id", "project_id"],
            [
                "project_team_appointments.id",
                "project_team_appointments.company_id",
                "project_team_appointments.project_id",
            ],
            name="fk_operational_plan_revision_team_leader_appointment",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_plan_revision_creator_membership",
        ),
        ForeignKeyConstraint(
            ["submitted_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_plan_revision_submitter_membership",
        ),
        ForeignKeyConstraint(
            ["decision_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_plan_revision_decider_membership",
        ),
        CheckConstraint(
            "revision_number >= 1",
            name="ck_operational_plan_revision_number_positive",
        ),
        CheckConstraint(
            "priority IN ('high', 'normal', 'low')",
            name="ck_operational_plan_revision_priority",
        ),
        CheckConstraint(
            "status IN ('draft', 'proposed', 'approved', 'rejected')",
            name="ck_operational_plan_revision_status",
        ),
        CheckConstraint(
            "planned_completion_date IS NULL OR planned_start_date IS NULL "
            "OR planned_completion_date >= planned_start_date",
            name="ck_operational_plan_revision_valid_dates",
        ),
        CheckConstraint(
            "estimated_duration_hours IS NULL OR estimated_duration_hours > 0",
            name="ck_operational_plan_revision_duration_positive",
        ),
        CheckConstraint(
            "status <> 'proposed' OR "
            "(submitted_at IS NOT NULL AND submitted_by_user_id IS NOT NULL)",
            name="ck_operational_plan_revision_submission",
        ),
        CheckConstraint(
            "status NOT IN ('approved', 'rejected') OR "
            "(decision_at IS NOT NULL AND decision_by_user_id IS NOT NULL "
            "AND decision_reason IS NOT NULL)",
            name="ck_operational_plan_revision_decision",
        ),
        Index(
            "ix_operational_plan_revision_project_status",
            "company_id", "project_id", "status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    plan_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    objective: Mapped[str | None] = mapped_column(Text)
    project_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    responsible_team_leader_appointment_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    planned_start_date: Mapped[date | None] = mapped_column(Date)
    planned_completion_date: Mapped[date | None] = mapped_column(Date)
    estimated_duration_hours: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    priority: Mapped[str] = mapped_column(
        String(20), default="normal", server_default="normal", nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20), default="draft", server_default="draft", nullable=False
    )
    revision_reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    submitted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decision_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    decision_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decision_reason: Mapped[str | None] = mapped_column(Text)
