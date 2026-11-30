import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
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


class ProjectStatusHistory(TimestampMixin, Base):
    """Immutable history of formal project lifecycle status changes."""

    __tablename__ = "project_status_history"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", name="uq_project_status_history_id_company"
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_project_status_history_project_company",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["changed_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_project_status_history_actor_membership",
        ),
        CheckConstraint(
            "new_status IN ('planned', 'in_progress', 'suspended', 'completed', 'abandoned')",
            name="ck_project_status_history_new_status",
        ),
        CheckConstraint(
            "previous_status IS NULL OR previous_status IN "
            "('planned', 'in_progress', 'suspended', 'completed', 'abandoned')",
            name="ck_project_status_history_previous_status",
        ),
        CheckConstraint(
            "previous_status IS NULL OR previous_status <> new_status",
            name="ck_project_status_history_status_changed",
        ),
        Index(
            "ix_project_status_history_project_effective",
            "company_id", "project_id", "effective_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(20))
    new_status: Mapped[str] = mapped_column(String(20), nullable=False)
    effective_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    changed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
