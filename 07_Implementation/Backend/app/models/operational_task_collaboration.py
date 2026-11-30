import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class OperationalTaskContributor(TimestampMixin, Base):
    """Supporting employee recorded separately from the accountable task owner."""

    __tablename__ = "operational_task_contributors"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", name="uq_operational_task_contributor_id_company"
        ),
        ForeignKeyConstraint(
            ["task_id", "company_id", "project_id"],
            [
                "operational_tasks.id",
                "operational_tasks.company_id",
                "operational_tasks.project_id",
            ],
            name="fk_operational_task_contributor_task",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_operational_task_contributor_employee",
        ),
        ForeignKeyConstraint(
            ["added_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_contributor_adder",
        ),
        ForeignKeyConstraint(
            ["ended_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_contributor_ender",
        ),
        CheckConstraint(
            "(ended_at IS NULL AND ended_by_user_id IS NULL AND end_reason IS NULL) OR "
            "(ended_at IS NOT NULL AND ended_by_user_id IS NOT NULL AND end_reason IS NOT NULL)",
            name="ck_operational_task_contributor_end_state",
        ),
        Index(
            "uq_operational_task_contributor_active_employee",
            "company_id", "task_id", "employee_id",
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
        ),
        Index(
            "ix_operational_task_contributor_task_active",
            "company_id", "task_id", "ended_at",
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
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    contribution_role: Mapped[str | None] = mapped_column(String(60))
    notes: Mapped[str | None] = mapped_column(Text)
    added_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    end_reason: Mapped[str | None] = mapped_column(Text)


class OperationalTaskDependency(TimestampMixin, Base):
    """A directed prerequisite relationship between tasks in the same project."""

    __tablename__ = "operational_task_dependencies"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", name="uq_operational_task_dependency_id_company"
        ),
        ForeignKeyConstraint(
            ["prerequisite_task_id", "company_id", "project_id"],
            [
                "operational_tasks.id",
                "operational_tasks.company_id",
                "operational_tasks.project_id",
            ],
            name="fk_operational_task_dependency_prerequisite",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["dependent_task_id", "company_id", "project_id"],
            [
                "operational_tasks.id",
                "operational_tasks.company_id",
                "operational_tasks.project_id",
            ],
            name="fk_operational_task_dependency_dependent",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_dependency_creator",
        ),
        ForeignKeyConstraint(
            ["ended_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_dependency_ender",
        ),
        CheckConstraint(
            "prerequisite_task_id <> dependent_task_id",
            name="ck_operational_task_dependency_not_self",
        ),
        CheckConstraint(
            "relationship_type IN ('finish_to_start', 'start_to_start', 'finish_to_finish', 'start_to_finish')",
            name="ck_operational_task_dependency_type",
        ),
        CheckConstraint(
            "lag_days >= 0",
            name="ck_operational_task_dependency_lag",
        ),
        CheckConstraint(
            "(is_active IS TRUE AND ended_at IS NULL AND ended_by_user_id IS NULL AND end_reason IS NULL) OR "
            "(is_active IS FALSE AND ended_at IS NOT NULL AND ended_by_user_id IS NOT NULL AND end_reason IS NOT NULL)",
            name="ck_operational_task_dependency_end_state",
        ),
        Index(
            "uq_operational_task_dependency_active_pair",
            "company_id", "prerequisite_task_id", "dependent_task_id",
            unique=True,
            postgresql_where=text("is_active IS TRUE"),
        ),
        Index(
            "ix_operational_task_dependency_dependent",
            "company_id", "dependent_task_id", "is_active",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    prerequisite_task_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    dependent_task_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    relationship_type: Mapped[str] = mapped_column(String(30), nullable=False)
    lag_days: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )
    ended_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    end_reason: Mapped[str | None] = mapped_column(Text)
