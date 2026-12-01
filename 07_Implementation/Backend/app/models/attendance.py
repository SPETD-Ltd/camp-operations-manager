import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint, Date, ForeignKey, ForeignKeyConstraint, Index,
    DateTime, Integer, JSON, Numeric, String, Text, UniqueConstraint, Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class AttendanceRecord(TimestampMixin, Base):
    """One employee's attendance status for a work date and shift."""

    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_attendance_record_id_company"),
        UniqueConstraint(
            "company_id", "employee_id", "work_date", "shift_type",
            name="uq_attendance_employee_date_shift",
        ),
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_attendance_employee_company",
        ),
        CheckConstraint(
            "status IN ('present', 'absent', 'sick', 'leave')",
            name="ck_attendance_record_status",
        ),
        CheckConstraint(
            "shift_type IN ('standard', 'security_day', 'security_night')",
            name="ck_attendance_record_shift_type",
        ),
        CheckConstraint("revision >= 1", name="ck_attendance_record_revision"),
        CheckConstraint(
            "workflow_status IN ('draft', 'returned', 'submitted', 'approved')",
            name="ck_attendance_record_workflow_status",
        ),
        Index("ix_attendance_company_date", "company_id", "work_date"),
        Index("ix_attendance_employee_date", "company_id", "employee_id", "work_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    work_date: Mapped[date] = mapped_column(Date, nullable=False)
    shift_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="standard", server_default="standard"
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    revision: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    workflow_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="draft", server_default="draft"
    )
    submitted_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", name="fk_attendance_records_submitted_by_users")
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", name="fk_attendance_records_approved_by_users")
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AttendanceReviewEvent(Base):
    """Append-only history of attendance submission and review actions."""

    __tablename__ = "attendance_review_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["attendance_id", "company_id"],
            ["attendance_records.id", "attendance_records.company_id"],
            name="fk_attendance_review_record_company",
        ),
        Index(
            "ix_attendance_review_record_created",
            "company_id", "attendance_id", "created_at",
        ),
        CheckConstraint(
            "action IN ('submitted', 'approved', 'correction_requested', 'corrected', 'draft_updated')",
            name="ck_attendance_review_event_action",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    attendance_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(30), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    details: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default="now()"
    )


class AttendanceWorkEntry(TimestampMixin, Base):
    """A separately allocated block of ordinary work within attendance."""

    __tablename__ = "attendance_work_entries"
    __table_args__ = (
        ForeignKeyConstraint(
            ["attendance_id", "company_id"],
            ["attendance_records.id", "attendance_records.company_id"],
            name="fk_attendance_work_entry_record_company",
        ),
        ForeignKeyConstraint(
            ["assignment_id", "company_id", "employee_id"],
            [
                "employment_assignments.id",
                "employment_assignments.company_id",
                "employment_assignments.employee_id",
            ],
            name="fk_attendance_work_entry_assignment_employee",
        ),
        ForeignKeyConstraint(
            ["site_id", "company_id"],
            ["sites.id", "sites.company_id"],
            name="fk_attendance_work_entry_site_company",
        ),
        ForeignKeyConstraint(
            ["position_id", "company_id"],
            ["positions.id", "positions.company_id"],
            name="fk_attendance_work_entry_position_company",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_attendance_work_entry_project_company",
        ),
        CheckConstraint(
            "ordinary_hours >= 0 AND rain_hours >= 0 "
            "AND ordinary_hours + rain_hours > 0 "
            "AND ordinary_hours + rain_hours <= 24",
            name="ck_attendance_work_entry_hours",
        ),
        CheckConstraint(
            "(rain_hours = 0 AND rain_rate_snapshot IS NULL) OR "
            "(rain_hours > 0 AND rain_rate_snapshot IS NOT NULL "
            "AND rain_rate_snapshot >= 0)",
            name="ck_attendance_work_entry_rain_snapshot",
        ),
        Index("ix_attendance_work_entry_record", "company_id", "attendance_id"),
        Index("ix_attendance_work_entry_assignment", "company_id", "assignment_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    attendance_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assignment_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    site_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    position_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    ordinary_hours: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    rain_hours: Mapped[Decimal] = mapped_column(
        Numeric(6, 2), nullable=False, default=Decimal("0"),
        server_default="0",
    )
    rain_rate_snapshot: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    notes: Mapped[str | None] = mapped_column(Text)
