import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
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


class ProjectTeamAppointment(TimestampMixin, Base):
    """Date-ranged project Team Leader or Team Clerk appointment."""

    __tablename__ = "project_team_appointments"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", name="uq_project_team_appointment_id_company"
        ),
        UniqueConstraint(
            "id", "company_id", "project_id",
            name="uq_project_team_appointment_id_company_project",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_project_team_appointment_project_company",
        ),
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_project_team_appointment_employee_company",
        ),
        ForeignKeyConstraint(
            ["assigned_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_project_team_appointment_assigner_membership",
        ),
        CheckConstraint(
            "responsibility IN ('team_leader', 'team_clerk')",
            name="ck_project_team_appointment_responsibility",
        ),
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_project_team_appointment_valid_dates",
        ),
        Index(
            "ix_project_team_appointment_project_dates",
            "company_id", "project_id", "responsibility", "start_date", "end_date",
        ),
        Index(
            "ix_project_team_appointment_employee_dates",
            "company_id", "employee_id", "start_date", "end_date",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    responsibility: Mapped[str] = mapped_column(String(30), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date)
    assigned_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    scope_of_responsibility: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
