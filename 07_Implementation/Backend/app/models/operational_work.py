import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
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


class OperationalWorkStage(TimestampMixin, Base):
    """A significant planned phase within one operational plan revision."""

    __tablename__ = "operational_work_stages"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", "project_id", "plan_revision_id",
            name="uq_operational_work_stage_revision_scope",
        ),
        UniqueConstraint(
            "company_id", "plan_revision_id", "stage_code",
            name="uq_operational_work_stage_code",
        ),
        ForeignKeyConstraint(
            ["plan_revision_id", "company_id", "project_id"],
            [
                "operational_plan_revisions.id",
                "operational_plan_revisions.company_id",
                "operational_plan_revisions.project_id",
            ],
            name="fk_operational_work_stage_plan_revision",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["responsible_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_operational_work_stage_employee",
        ),
        ForeignKeyConstraint(
            ["project_location_id", "company_id"],
            ["project_locations.id", "project_locations.company_id"],
            name="fk_operational_work_stage_location",
        ),
        CheckConstraint(
            "sequence_no >= 1",
            name="ck_operational_work_stage_sequence",
        ),
        CheckConstraint(
            "planned_completion_date IS NULL OR planned_start_date IS NULL "
            "OR planned_completion_date >= planned_start_date",
            name="ck_operational_work_stage_dates",
        ),
        CheckConstraint(
            "estimated_duration_hours IS NULL OR estimated_duration_hours > 0",
            name="ck_operational_work_stage_duration",
        ),
        Index(
            "ix_operational_work_stage_revision_sequence",
            "company_id", "plan_revision_id", "sequence_no",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    plan_revision_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stage_code: Mapped[str] = mapped_column(String(30), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    sequence_no: Mapped[int] = mapped_column(Integer, nullable=False)
    responsible_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    planned_start_date: Mapped[date | None] = mapped_column(Date)
    planned_completion_date: Mapped[date | None] = mapped_column(Date)
    estimated_duration_hours: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    completion_conditions: Mapped[str | None] = mapped_column(Text)


class OperationalActivity(TimestampMixin, Base):
    """A defined operational operation or group of related tasks."""

    __tablename__ = "operational_activities"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", "project_id", "plan_revision_id", "stage_id",
            name="uq_operational_activity_revision_stage_scope",
        ),
        UniqueConstraint(
            "id", "company_id", "project_id", "plan_revision_id",
            name="uq_operational_activity_revision_scope",
        ),
        UniqueConstraint(
            "company_id", "plan_revision_id", "activity_code",
            name="uq_operational_activity_code",
        ),
        ForeignKeyConstraint(
            ["plan_revision_id", "company_id", "project_id"],
            [
                "operational_plan_revisions.id",
                "operational_plan_revisions.company_id",
                "operational_plan_revisions.project_id",
            ],
            name="fk_operational_activity_plan_revision",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["stage_id", "company_id", "project_id", "plan_revision_id"],
            [
                "operational_work_stages.id",
                "operational_work_stages.company_id",
                "operational_work_stages.project_id",
                "operational_work_stages.plan_revision_id",
            ],
            name="fk_operational_activity_stage",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["responsible_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_operational_activity_employee",
        ),
        ForeignKeyConstraint(
            ["project_location_id", "company_id"],
            ["project_locations.id", "project_locations.company_id"],
            name="fk_operational_activity_location",
        ),
        CheckConstraint(
            "sequence_no >= 1",
            name="ck_operational_activity_sequence",
        ),
        CheckConstraint(
            "planned_completion_date IS NULL OR planned_start_date IS NULL "
            "OR planned_completion_date >= planned_start_date",
            name="ck_operational_activity_dates",
        ),
        CheckConstraint(
            "estimated_duration_hours IS NULL OR estimated_duration_hours > 0",
            name="ck_operational_activity_duration",
        ),
        Index(
            "ix_operational_activity_revision_stage_sequence",
            "company_id", "plan_revision_id", "stage_id", "sequence_no",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    plan_revision_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stage_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    activity_code: Mapped[str] = mapped_column(String(30), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    expected_outcome: Mapped[str | None] = mapped_column(Text)
    sequence_no: Mapped[int] = mapped_column(Integer, nullable=False)
    responsible_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    planned_start_date: Mapped[date | None] = mapped_column(Date)
    planned_completion_date: Mapped[date | None] = mapped_column(Date)
    estimated_duration_hours: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    completion_criteria: Mapped[str | None] = mapped_column(Text)


class OperationalMilestone(TimestampMixin, Base):
    """A significant planned or achieved point within an operational plan."""

    __tablename__ = "operational_milestones"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", "project_id", "plan_revision_id",
            name="uq_operational_milestone_revision_scope",
        ),
        UniqueConstraint(
            "company_id", "plan_revision_id", "milestone_code",
            name="uq_operational_milestone_code",
        ),
        ForeignKeyConstraint(
            ["plan_revision_id", "company_id", "project_id"],
            [
                "operational_plan_revisions.id",
                "operational_plan_revisions.company_id",
                "operational_plan_revisions.project_id",
            ],
            name="fk_operational_milestone_plan_revision",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["stage_id", "company_id", "project_id", "plan_revision_id"],
            [
                "operational_work_stages.id",
                "operational_work_stages.company_id",
                "operational_work_stages.project_id",
                "operational_work_stages.plan_revision_id",
            ],
            name="fk_operational_milestone_stage",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["activity_id", "company_id", "project_id", "plan_revision_id"],
            [
                "operational_activities.id",
                "operational_activities.company_id",
                "operational_activities.project_id",
                "operational_activities.plan_revision_id",
            ],
            name="fk_operational_milestone_activity_revision",
            ondelete="RESTRICT",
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
            name="fk_operational_milestone_activity",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["responsible_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_operational_milestone_employee",
        ),
        CheckConstraint(
            "sequence_no >= 1",
            name="ck_operational_milestone_sequence",
        ),
        Index(
            "ix_operational_milestone_revision_date",
            "company_id", "plan_revision_id", "planned_date",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    plan_revision_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stage_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    activity_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    milestone_code: Mapped[str] = mapped_column(String(30), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    sequence_no: Mapped[int] = mapped_column(Integer, nullable=False)
    responsible_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    planned_date: Mapped[date | None] = mapped_column(Date)
    completion_evidence_requirements: Mapped[str | None] = mapped_column(Text)
