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


class ProjectTeamHandover(TimestampMixin, Base):
    """Auditable transition between two dated project-team appointments."""

    __tablename__ = "project_team_handovers"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_project_team_handover_id_company"),
        UniqueConstraint(
            "company_id", "outgoing_appointment_id",
            name="uq_project_team_handover_outgoing_appointment",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_project_team_handover_project_company",
        ),
        ForeignKeyConstraint(
            ["outgoing_appointment_id", "company_id", "project_id"],
            ["project_team_appointments.id", "project_team_appointments.company_id", "project_team_appointments.project_id"],
            name="fk_project_team_handover_outgoing_appointment",
        ),
        ForeignKeyConstraint(
            ["incoming_appointment_id", "company_id", "project_id"],
            ["project_team_appointments.id", "project_team_appointments.company_id", "project_team_appointments.project_id"],
            name="fk_project_team_handover_incoming_appointment",
        ),
        ForeignKeyConstraint(
            ["outgoing_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_project_team_handover_outgoing_employee",
        ),
        ForeignKeyConstraint(
            ["incoming_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_project_team_handover_incoming_employee",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_project_team_handover_creator_membership",
        ),
        ForeignKeyConstraint(
            ["outgoing_acknowledged_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_project_team_handover_outgoing_ack_membership",
        ),
        ForeignKeyConstraint(
            ["incoming_acknowledged_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_project_team_handover_incoming_ack_membership",
        ),
        CheckConstraint(
            "responsibility IN ('team_leader', 'team_clerk')",
            name="ck_project_team_handover_responsibility",
        ),
        CheckConstraint(
            "status IN ('awaiting_acknowledgement', 'completed', 'management_override')",
            name="ck_project_team_handover_status",
        ),
        CheckConstraint(
            "outgoing_employee_id <> incoming_employee_id",
            name="ck_project_team_handover_distinct_employees",
        ),
        CheckConstraint(
            "(outgoing_acknowledged_at IS NULL AND outgoing_acknowledged_by_user_id IS NULL) OR "
            "(outgoing_acknowledged_at IS NOT NULL AND outgoing_acknowledged_by_user_id IS NOT NULL)",
            name="ck_project_team_handover_outgoing_ack_pair",
        ),
        CheckConstraint(
            "(incoming_acknowledged_at IS NULL AND incoming_acknowledged_by_user_id IS NULL) OR "
            "(incoming_acknowledged_at IS NOT NULL AND incoming_acknowledged_by_user_id IS NOT NULL)",
            name="ck_project_team_handover_incoming_ack_pair",
        ),
        CheckConstraint(
            "outgoing_unavailable_reason IS NULL OR outgoing_acknowledged_at IS NULL",
            name="ck_project_team_handover_outgoing_ack_or_unavailable",
        ),
        CheckConstraint(
            "status <> 'completed' OR (incoming_acknowledged_at IS NOT NULL AND outgoing_acknowledged_at IS NOT NULL)",
            name="ck_project_team_handover_completed_acknowledgements",
        ),
        CheckConstraint(
            "status <> 'management_override' OR (incoming_acknowledged_at IS NOT NULL AND outgoing_unavailable_reason IS NOT NULL)",
            name="ck_project_team_handover_override_acknowledgement",
        ),
        Index(
            "ix_project_team_handover_project_date",
            "company_id", "project_id", "handover_date",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    responsibility: Mapped[str] = mapped_column(String(30), nullable=False)
    outgoing_appointment_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    incoming_appointment_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    outgoing_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    incoming_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    handover_date: Mapped[date] = mapped_column(Date, nullable=False)
    handover_summary: Mapped[str] = mapped_column(Text, nullable=False)
    current_stage_and_progress: Mapped[str | None] = mapped_column(Text)
    outstanding_work: Mapped[str | None] = mapped_column(Text)
    workforce_and_requirements: Mapped[str | None] = mapped_column(Text)
    machinery_status: Mapped[str | None] = mapped_column(Text)
    materials_and_purchases: Mapped[str | None] = mapped_column(Text)
    open_instructions: Mapped[str | None] = mapped_column(Text)
    delays_and_problems: Mapped[str | None] = mapped_column(Text)
    safety_concerns: Mapped[str | None] = mapped_column(Text)
    supporting_record_references: Mapped[str | None] = mapped_column(Text)
    outgoing_acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    outgoing_acknowledged_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    outgoing_acknowledgement_note: Mapped[str | None] = mapped_column(Text)
    incoming_acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    incoming_acknowledged_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    incoming_acknowledgement_note: Mapped[str | None] = mapped_column(Text)
    outgoing_unavailable_reason: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(40), default="awaiting_acknowledgement", server_default="awaiting_acknowledgement", nullable=False
    )
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    management_notes: Mapped[str | None] = mapped_column(Text)
