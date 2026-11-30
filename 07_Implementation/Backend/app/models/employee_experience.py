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


class EmployeeExperienceRecord(TimestampMixin, Base):
    """A dated record of an employee's practical or professional experience."""

    __tablename__ = "employee_experience_records"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", "employee_id",
            name="uq_employee_experience_id_company_employee",
        ),
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_employee_experience_employee",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_employee_experience_recorder",
        ),
        ForeignKeyConstraint(
            ["status_changed_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_employee_experience_status_actor",
        ),
        CheckConstraint(
            "end_date IS NULL OR start_date IS NULL OR end_date >= start_date",
            name="ck_employee_experience_valid_dates",
        ),
        CheckConstraint(
            "experience_duration_months IS NULL OR experience_duration_months >= 0",
            name="ck_employee_experience_duration",
        ),
        CheckConstraint(
            "evidence_basis IN ('self_reported', 'reference_supported', "
            "'company_observed', 'external_documented')",
            name="ck_employee_experience_evidence_basis",
        ),
        CheckConstraint(
            "record_status IN ('active', 'withdrawn')",
            name="ck_employee_experience_record_status",
        ),
        CheckConstraint(
            "(record_status = 'active' AND status_changed_at IS NULL "
            "AND status_changed_by_user_id IS NULL AND status_reason IS NULL) OR "
            "(record_status = 'withdrawn' AND status_changed_at IS NOT NULL "
            "AND status_changed_by_user_id IS NOT NULL AND status_reason IS NOT NULL)",
            name="ck_employee_experience_status_shape",
        ),
        CheckConstraint(
            "length(trim(skill_or_activity)) > 0 AND length(trim(work_performed)) > 0",
            name="ck_employee_experience_required_text",
        ),
        CheckConstraint(
            "is_current IS FALSE OR end_date IS NULL",
            name="ck_employee_experience_current_end_date",
        ),
        Index(
            "ix_employee_experience_employee",
            "company_id", "employee_id", "record_status", "recorded_at",
        ),
        Index(
            "ix_employee_experience_skill",
            "company_id", "skill_or_activity", "evidence_basis",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    skill_or_activity: Mapped[str] = mapped_column(String(200), nullable=False)
    equipment_type_or_professional_area: Mapped[str | None] = mapped_column(String(200))
    employer_or_organisation: Mapped[str | None] = mapped_column(String(200))
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    experience_duration_months: Mapped[int | None] = mapped_column(Integer)
    operating_conditions: Mapped[str | None] = mapped_column(Text)
    work_performed: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_basis: Mapped[str] = mapped_column(String(30), nullable=False)
    evidence_summary: Mapped[str | None] = mapped_column(Text)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    record_status: Mapped[str] = mapped_column(
        String(20), default="active", server_default="active", nullable=False
    )
    status_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status_changed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    status_reason: Mapped[str | None] = mapped_column(Text)


class EmployeeExperienceEvent(TimestampMixin, Base):
    """Append-only review and withdrawal history for an experience record."""

    __tablename__ = "employee_experience_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["experience_id", "company_id", "employee_id"],
            [
                "employee_experience_records.id",
                "employee_experience_records.company_id",
                "employee_experience_records.employee_id",
            ],
            name="fk_employee_experience_event_record",
        ),
        ForeignKeyConstraint(
            ["actor_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_employee_experience_event_actor",
        ),
        CheckConstraint(
            "event_type IN ('review_recorded', 'withdrawn')",
            name="ck_employee_experience_event_type",
        ),
        CheckConstraint(
            "(event_type = 'review_recorded' "
            "AND review_outcome IN ('corroborated', 'not_corroborated', 'disputed', 'requires_follow_up') "
            "AND review_method IN ('reference_checked', 'company_work_records_reviewed', "
            "'practical_demonstration', 'external_document_checked', 'management_review', 'other') "
            "AND reason IS NULL) OR "
            "(event_type = 'withdrawn' AND review_outcome IS NULL "
            "AND review_method IS NULL AND reason IS NOT NULL)",
            name="ck_employee_experience_event_shape",
        ),
        Index(
            "ix_employee_experience_event_history",
            "company_id", "experience_id", "created_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    experience_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    event_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    review_outcome: Mapped[str | None] = mapped_column(String(30))
    review_method: Mapped[str | None] = mapped_column(String(50))
    review_source: Mapped[str | None] = mapped_column(Text)
    findings: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
