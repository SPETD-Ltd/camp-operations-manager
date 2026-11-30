import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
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


class EmployeeQualification(TimestampMixin, Base):
    """An employee's reported or verified formal qualification or certificate."""

    __tablename__ = "employee_qualifications"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", "employee_id",
            name="uq_employee_qualification_id_company_employee",
        ),
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_employee_qualification_employee",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_employee_qualification_recorder",
        ),
        ForeignKeyConstraint(
            ["status_changed_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_employee_qualification_status_actor",
        ),
        ForeignKeyConstraint(
            ["superseded_by_qualification_id", "company_id", "employee_id"],
            [
                "employee_qualifications.id",
                "employee_qualifications.company_id",
                "employee_qualifications.employee_id",
            ],
            name="fk_employee_qualification_superseding_record",
        ),
        CheckConstraint(
            "expiry_date IS NULL OR issue_date IS NULL OR expiry_date >= issue_date",
            name="ck_employee_qualification_valid_dates",
        ),
        CheckConstraint(
            "record_status IN ('active', 'superseded', 'withdrawn')",
            name="ck_employee_qualification_record_status",
        ),
        CheckConstraint(
            "(record_status = 'active' AND superseded_by_qualification_id IS NULL "
            "AND status_changed_at IS NULL AND status_changed_by_user_id IS NULL "
            "AND status_reason IS NULL) OR "
            "(record_status = 'superseded' AND superseded_by_qualification_id IS NOT NULL "
            "AND status_changed_at IS NOT NULL AND status_changed_by_user_id IS NOT NULL "
            "AND status_reason IS NOT NULL) OR "
            "(record_status = 'withdrawn' AND superseded_by_qualification_id IS NULL "
            "AND status_changed_at IS NOT NULL AND status_changed_by_user_id IS NOT NULL "
            "AND status_reason IS NOT NULL)",
            name="ck_employee_qualification_status_shape",
        ),
        CheckConstraint(
            "length(trim(qualification_name)) > 0 "
            "AND length(trim(category_code)) > 0 "
            "AND length(trim(issuing_organisation)) > 0",
            name="ck_employee_qualification_required_text",
        ),
        Index(
            "ix_employee_qualification_employee",
            "company_id", "employee_id", "record_status", "recorded_at",
        ),
        Index(
            "ix_employee_qualification_expiry",
            "company_id", "expiry_date", "record_status",
        ),
        Index(
            "ix_employee_qualification_category",
            "company_id", "category_code", "record_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    qualification_name: Mapped[str] = mapped_column(String(200), nullable=False)
    category_code: Mapped[str] = mapped_column(String(60), nullable=False)
    issuing_organisation: Mapped[str] = mapped_column(String(200), nullable=False)
    certificate_number: Mapped[str | None] = mapped_column(String(120))
    issue_date: Mapped[date | None] = mapped_column(Date)
    expiry_date: Mapped[date | None] = mapped_column(Date)
    jurisdiction: Mapped[str | None] = mapped_column(String(160))
    applicable_activities: Mapped[str | None] = mapped_column(Text)
    evidence_summary: Mapped[str | None] = mapped_column(Text)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    record_status: Mapped[str] = mapped_column(
        String(20), default="active", server_default="active", nullable=False
    )
    superseded_by_qualification_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    status_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status_changed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    status_reason: Mapped[str | None] = mapped_column(Text)


class EmployeeQualificationEvent(TimestampMixin, Base):
    """Append-only qualification verification and lifecycle decision history."""

    __tablename__ = "employee_qualification_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["qualification_id", "company_id", "employee_id"],
            [
                "employee_qualifications.id",
                "employee_qualifications.company_id",
                "employee_qualifications.employee_id",
            ],
            name="fk_employee_qualification_event_record",
        ),
        ForeignKeyConstraint(
            ["actor_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_employee_qualification_event_actor",
        ),
        ForeignKeyConstraint(
            ["replacement_qualification_id", "company_id", "employee_id"],
            [
                "employee_qualifications.id",
                "employee_qualifications.company_id",
                "employee_qualifications.employee_id",
            ],
            name="fk_employee_qualification_event_replacement",
        ),
        CheckConstraint(
            "event_type IN ('verification_recorded', 'superseded', 'withdrawn')",
            name="ck_employee_qualification_event_type",
        ),
        CheckConstraint(
            "(event_type = 'verification_recorded' "
            "AND verification_outcome IN ('verified', 'not_verified', 'requires_follow_up') "
            "AND verification_method IN ('original_document', 'issuing_organisation', "
            "'official_registry', 'external_database', 'other') "
            "AND replacement_qualification_id IS NULL AND reason IS NULL) OR "
            "(event_type = 'superseded' AND verification_outcome IS NULL "
            "AND verification_method IS NULL AND replacement_qualification_id IS NOT NULL "
            "AND reason IS NOT NULL) OR "
            "(event_type = 'withdrawn' AND verification_outcome IS NULL "
            "AND verification_method IS NULL AND replacement_qualification_id IS NULL "
            "AND reason IS NOT NULL)",
            name="ck_employee_qualification_event_shape",
        ),
        Index(
            "ix_employee_qualification_event_history",
            "company_id", "qualification_id", "created_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    qualification_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    event_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    verification_outcome: Mapped[str | None] = mapped_column(String(30))
    verification_method: Mapped[str | None] = mapped_column(String(40))
    original_document_inspected: Mapped[bool | None] = mapped_column()
    issuing_organisation_checked: Mapped[bool | None] = mapped_column()
    verification_source: Mapped[str | None] = mapped_column(Text)
    concerns: Mapped[str | None] = mapped_column(Text)
    replacement_qualification_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    reason: Mapped[str | None] = mapped_column(Text)
