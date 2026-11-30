import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class OperationalTaskProgressUpdate(TimestampMixin, Base):
    """Append-only progress observation for an operational task."""

    __tablename__ = "operational_task_progress_updates"
    __table_args__ = (
        UniqueConstraint(
            "company_id", "task_id", "update_number",
            name="uq_operational_task_progress_update_number",
        ),
        ForeignKeyConstraint(
            ["task_id", "company_id", "project_id"],
            [
                "operational_tasks.id",
                "operational_tasks.company_id",
                "operational_tasks.project_id",
            ],
            name="fk_operational_task_progress_update_task",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["reported_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_progress_update_reporter",
        ),
        ForeignKeyConstraint(
            ["reported_by_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_operational_task_progress_update_employee",
        ),
        CheckConstraint(
            "update_number >= 1",
            name="ck_operational_task_progress_update_number",
        ),
        Index(
            "ix_operational_task_progress_update_task_time",
            "company_id", "task_id", "reported_at",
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
    update_number: Mapped[int] = mapped_column(Integer, nullable=False)
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reported_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reported_by_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    work_completed: Mapped[str] = mapped_column(Text, nullable=False)
    remaining_work: Mapped[str | None] = mapped_column(Text)
    workforce_changes: Mapped[str | None] = mapped_column(Text)
    machinery_used: Mapped[str | None] = mapped_column(Text)
    materials_consumed: Mapped[str | None] = mapped_column(Text)
    difficulties: Mapped[str | None] = mapped_column(Text)
    revised_completion_estimate: Mapped[date | None] = mapped_column(Date)
    comments: Mapped[str | None] = mapped_column(Text)


class OperationalTaskCompletionReport(TimestampMixin, Base):
    """Versioned task completion submission and its independent management decision."""

    __tablename__ = "operational_task_completion_reports"
    __table_args__ = (
        UniqueConstraint(
            "company_id", "task_id", "report_number",
            name="uq_operational_task_completion_report_number",
        ),
        ForeignKeyConstraint(
            ["task_id", "company_id", "project_id"],
            [
                "operational_tasks.id",
                "operational_tasks.company_id",
                "operational_tasks.project_id",
            ],
            name="fk_operational_task_completion_report_task",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["reported_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_completion_report_reporter",
        ),
        ForeignKeyConstraint(
            ["reported_by_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_operational_task_completion_report_employee",
        ),
        ForeignKeyConstraint(
            ["decision_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_completion_report_decider",
        ),
        CheckConstraint(
            "report_number >= 1",
            name="ck_operational_task_completion_report_number",
        ),
        CheckConstraint(
            "status IN ('pending_verification', 'verified', 'returned', 'not_required')",
            name="ck_operational_task_completion_report_status",
        ),
        CheckConstraint(
            "(status = 'pending_verification' AND verification_required IS TRUE "
            "AND decision_at IS NULL AND decision_by_user_id IS NULL AND decision_reason IS NULL) OR "
            "(status IN ('verified', 'returned') AND verification_required IS TRUE "
            "AND decision_at IS NOT NULL AND decision_by_user_id IS NOT NULL "
            "AND decision_reason IS NOT NULL) OR "
            "(status = 'not_required' AND verification_required IS FALSE "
            "AND decision_at IS NULL AND decision_by_user_id IS NULL AND decision_reason IS NULL)",
            name="ck_operational_task_completion_report_verification",
        ),
        Index(
            "ix_operational_task_completion_report_task_time",
            "company_id", "task_id", "reported_at",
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
    report_number: Mapped[int] = mapped_column(Integer, nullable=False)
    actual_completion_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reported_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reported_by_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    work_performed: Mapped[str] = mapped_column(Text, nullable=False)
    outstanding_items: Mapped[str | None] = mapped_column(Text)
    completion_comments: Mapped[str | None] = mapped_column(Text)
    evidence_summary: Mapped[str | None] = mapped_column(Text)
    verification_required: Mapped[bool] = mapped_column(Boolean, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    decision_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    decision_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decision_reason: Mapped[str | None] = mapped_column(Text)
