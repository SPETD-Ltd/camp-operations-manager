import uuid
from datetime import date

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


class ProjectSiteAssignment(TimestampMixin, Base):
    """Date-ranged relationship between a project and a camp/site."""

    __tablename__ = "project_site_assignments"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", name="uq_project_site_assignment_id_company"
        ),
        UniqueConstraint(
            "company_id", "project_id", "site_id", "relationship_type", "start_date",
            name="uq_project_site_assignment_start",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_project_site_assignment_project_company",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["site_id", "company_id"],
            ["sites.id", "sites.company_id"],
            name="fk_project_site_assignment_site_company",
        ),
        ForeignKeyConstraint(
            ["assigned_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_project_site_assignment_actor_membership",
        ),
        CheckConstraint(
            "relationship_type IN ('primary', 'supporting')",
            name="ck_project_site_assignment_type",
        ),
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_project_site_assignment_valid_dates",
        ),
        Index(
            "ix_project_site_assignment_project_dates",
            "company_id", "project_id", "start_date", "end_date",
        ),
        Index(
            "ix_project_site_assignment_site_dates",
            "company_id", "site_id", "start_date", "end_date",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    site_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    relationship_type: Mapped[str] = mapped_column(String(20), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date)
    assigned_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)


class ProjectDepartmentAssignment(TimestampMixin, Base):
    """Date-ranged relationship between a project and a department."""

    __tablename__ = "project_department_assignments"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id",
            name="uq_project_department_assignment_id_company",
        ),
        UniqueConstraint(
            "company_id", "project_id", "department_id",
            "relationship_type", "start_date",
            name="uq_project_department_assignment_start",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_project_department_assignment_project_company",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["department_id", "company_id"],
            ["departments.id", "departments.company_id"],
            name="fk_project_department_assignment_department_company",
        ),
        ForeignKeyConstraint(
            ["assigned_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_project_department_assignment_actor_membership",
        ),
        CheckConstraint(
            "relationship_type IN ('responsible', 'supporting')",
            name="ck_project_department_assignment_type",
        ),
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_project_department_assignment_valid_dates",
        ),
        Index(
            "ix_project_department_assignment_project_dates",
            "company_id", "project_id", "start_date", "end_date",
        ),
        Index(
            "ix_project_department_assignment_department_dates",
            "company_id", "department_id", "start_date", "end_date",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    department_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    relationship_type: Mapped[str] = mapped_column(String(20), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date)
    assigned_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
