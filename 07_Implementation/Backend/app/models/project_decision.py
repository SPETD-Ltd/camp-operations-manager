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


class ProjectManagementDecision(TimestampMixin, Base):
    """Append-only record of a management decision governing a project."""

    __tablename__ = "project_management_decisions"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", name="uq_project_management_decision_id_company"
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_project_management_decision_project_company",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["decision_maker_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_project_management_decision_actor_membership",
        ),
        CheckConstraint(
            "decision_category IN ('approval', 'scope', 'objective', "
            "'team_responsibility', 'priority', 'lifecycle', 'target_completion', "
            "'financial_estimate', 'acceptance', 'closeout', 'reopening', 'other')",
            name="ck_project_management_decision_category",
        ),
        CheckConstraint(
            "(related_record_type IS NULL AND related_record_id IS NULL) OR "
            "(related_record_type IS NOT NULL AND related_record_id IS NOT NULL)",
            name="ck_project_management_decision_related_record_pair",
        ),
        Index(
            "ix_project_management_decision_project_date",
            "company_id", "project_id", "decision_date",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    decision_category: Mapped[str] = mapped_column(String(40), nullable=False)
    decision_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    effective_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decision_maker_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    matter_considered: Mapped[str] = mapped_column(Text, nullable=False)
    decision_outcome: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    related_record_type: Mapped[str | None] = mapped_column(String(60))
    related_record_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    supporting_record_references: Mapped[str | None] = mapped_column(Text)
