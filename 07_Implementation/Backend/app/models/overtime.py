import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean, CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint,
    Index, JSON, Numeric, String, Text, Uuid, Date, UniqueConstraint, text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class OvertimeRecord(TimestampMixin, Base):
    """Durable overtime record independent of replaceable attendance work entries."""

    __tablename__ = "overtime_records"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_overtime_record_id_company"),
        ForeignKeyConstraint(
            ["attendance_id", "company_id"],
            ["attendance_records.id", "attendance_records.company_id"],
            name="fk_overtime_attendance_company",
        ),
        ForeignKeyConstraint(
            ["assignment_id", "company_id", "employee_id"],
            [
                "employment_assignments.id",
                "employment_assignments.company_id",
                "employment_assignments.employee_id",
            ],
            name="fk_overtime_assignment_employee",
        ),
        ForeignKeyConstraint(
            ["site_id", "company_id"],
            ["sites.id", "sites.company_id"],
            name="fk_overtime_site_company",
        ),
        ForeignKeyConstraint(
            ["department_id", "company_id"],
            ["departments.id", "departments.company_id"],
            name="fk_overtime_department_company",
        ),
        ForeignKeyConstraint(
            ["position_id", "company_id"],
            ["positions.id", "positions.company_id"],
            name="fk_overtime_position_company",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_overtime_project_company",
        ),
        CheckConstraint(
            "category IN ('weekday', 'saturday_afternoon', 'sunday', "
            "'public_holiday', 'security_exception')",
            name="ck_overtime_category",
        ),
        CheckConstraint(
            "approval_status IN ('not_requested', 'pending', 'approved', 'rejected')",
            name="ck_overtime_approval_status",
        ),
        CheckConstraint(
            "requested_hours >= 0 AND requested_hours <= 24 "
            "AND approved_hours >= 0 AND approved_hours <= 24 "
            "AND actual_hours >= 0 AND actual_hours <= 24",
            name="ck_overtime_hours",
        ),
        CheckConstraint(
            "approved_hours <= requested_hours",
            name="ck_overtime_approved_not_over_requested",
        ),
        Index("ix_overtime_company_date", "company_id", "work_date"),
        Index("ix_overtime_attendance", "company_id", "attendance_id"),
        Index("ix_overtime_employee_date", "company_id", "employee_id", "work_date"),
        Index("ix_overtime_review_queue", "company_id", "review_required", "approval_status"),
        Index(
            "uq_overtime_allocation_no_project",
            "company_id", "attendance_id", "employee_id", "assignment_id",
            "site_id", "position_id",
            unique=True,
            postgresql_where=text("project_id IS NULL"),
        ),
        Index(
            "uq_overtime_allocation_with_project",
            "company_id", "attendance_id", "employee_id", "assignment_id",
            "site_id", "position_id", "project_id",
            unique=True,
            postgresql_where=text("project_id IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    attendance_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assignment_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    site_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    department_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    position_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    work_date: Mapped[date] = mapped_column(Date, nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    requested_hours: Mapped[Decimal] = mapped_column(
        Numeric(6, 2), nullable=False, default=Decimal("0"), server_default="0"
    )
    approved_hours: Mapped[Decimal] = mapped_column(
        Numeric(6, 2), nullable=False, default=Decimal("0"), server_default="0"
    )
    actual_hours: Mapped[Decimal] = mapped_column(
        Numeric(6, 2), nullable=False, default=Decimal("0"), server_default="0"
    )
    approval_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="not_requested",
        server_default="not_requested",
    )
    requested_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    actual_recorded_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id")
    )
    actual_recorded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    review_required: Mapped[bool] = mapped_column(
        nullable=False, default=False, server_default="false"
    )
    attendance_reconciliation_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    review_reason: Mapped[str | None] = mapped_column(Text)
    attendance_revision: Mapped[int] = mapped_column(nullable=False, default=1)
    notes: Mapped[str | None] = mapped_column(Text)


class OvertimeReviewEvent(Base):
    """Append-only history of overtime requests, decisions and corrections."""

    __tablename__ = "overtime_review_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["overtime_id", "company_id"],
            ["overtime_records.id", "overtime_records.company_id"],
            name="fk_overtime_review_record_company",
        ),
        Index(
            "ix_overtime_review_history",
            "company_id", "overtime_id", "created_at",
        ),
        CheckConstraint(
            "action IN ('created', 'approved', 'rejected', "
            "'actual_recorded', 'reconciliation_required', 'reconciled')",
            name="ck_overtime_review_action",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    overtime_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(40), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    details: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default="now()"
    )
