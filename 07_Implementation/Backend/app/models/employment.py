import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint, Date, DateTime, ForeignKey, ForeignKeyConstraint,
    Index, String, Text, UniqueConstraint, Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class EmploymentPeriod(TimestampMixin, Base):
    """One continuous period of employment for a permanent employee identity."""

    __tablename__ = "employment_periods"
    __table_args__ = (
        UniqueConstraint("id", "company_id", "employee_id", name="uq_employment_period_id_company_employee"),
        UniqueConstraint("company_id", "employee_id", "start_date", name="uq_employment_period_employee_start"),
        ForeignKeyConstraint(["employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_employment_period_employee"),
        ForeignKeyConstraint(["status_changed_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_employment_period_status_actor"),
        CheckConstraint("status IN ('active', 'resigned', 'dismissed', 'deceased')", name="ck_employment_period_status"),
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="ck_employment_period_dates"),
        CheckConstraint(
            "(status = 'active' AND end_date IS NULL AND status_changed_at IS NULL "
            "AND status_changed_by_user_id IS NULL AND status_reason IS NULL) OR "
            "(status <> 'active' AND end_date IS NOT NULL AND status_changed_at IS NOT NULL "
            "AND status_changed_by_user_id IS NOT NULL AND status_reason IS NOT NULL "
            "AND length(trim(status_reason)) > 0)",
            name="ck_employment_period_status_shape",
        ),
        Index("uq_employment_period_one_active", "company_id", "employee_id", unique=True, postgresql_where="status = 'active'"),
        Index("ix_employment_period_history", "company_id", "employee_id", "start_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="active", server_default="active", nullable=False)
    status_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status_changed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    status_reason: Mapped[str | None] = mapped_column(Text)


class EmploymentStatusEvent(TimestampMixin, Base):
    """Append-only record of commencement, rehire and employment status decisions."""

    __tablename__ = "employment_status_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["employment_period_id", "company_id", "employee_id"],
            ["employment_periods.id", "employment_periods.company_id", "employment_periods.employee_id"],
            name="fk_employment_status_event_period",
        ),
        ForeignKeyConstraint(
            ["actor_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_employment_status_event_actor",
        ),
        CheckConstraint("event_type IN ('commenced', 'rehired', 'resigned', 'dismissed', 'deceased')", name="ck_employment_status_event_type"),
        CheckConstraint("to_status IN ('active', 'resigned', 'dismissed', 'deceased')", name="ck_employment_status_event_to_status"),
        CheckConstraint(
            "(event_type IN ('commenced', 'rehired') AND from_status IS NULL AND to_status = 'active' AND reason IS NULL) OR "
            "(event_type = 'resigned' AND from_status = 'active' AND to_status = 'resigned' AND reason IS NOT NULL AND length(trim(reason)) > 0) OR "
            "(event_type = 'dismissed' AND from_status = 'active' AND to_status = 'dismissed' AND reason IS NOT NULL AND length(trim(reason)) > 0) OR "
            "(event_type = 'deceased' AND from_status = 'active' AND to_status = 'deceased' AND reason IS NOT NULL AND length(trim(reason)) > 0)",
            name="ck_employment_status_event_shape",
        ),
        Index("ix_employment_status_event_history", "company_id", "employee_id", "effective_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employment_period_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    event_type: Mapped[str] = mapped_column(String(20), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(20))
    to_status: Mapped[str] = mapped_column(String(20), nullable=False)
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
