import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class CompetencyDefinition(TimestampMixin, Base):
    """Company-controlled definition of a practical skill or competency."""

    __tablename__ = "competency_definitions"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_competency_definition_id_company"),
        UniqueConstraint("company_id", "code", name="uq_competency_definition_company_code"),
        Index("ix_competency_definition_active_category", "company_id", "is_active", "category_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category_code: Mapped[str] = mapped_column(String(60), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    applicable_activity: Mapped[str | None] = mapped_column(String(160))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)


class AuthorisationDefinition(TimestampMixin, Base):
    """Company-controlled definition of an operational permission or authorisation."""

    __tablename__ = "authorisation_definitions"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_authorisation_definition_id_company"),
        UniqueConstraint("company_id", "code", name="uq_authorisation_definition_company_code"),
        CheckConstraint(
            "scope_type IN ('activity', 'equipment_type', 'specific_machine', 'site', 'project')",
            name="ck_authorisation_definition_scope_type",
        ),
        Index("ix_authorisation_definition_active_scope", "company_id", "is_active", "scope_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    scope_type: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)


class OperationalTaskWorkforceRequirement(TimestampMixin, Base):
    """Task-specific workforce demand; DM-019 consumes this without duplicating it."""

    __tablename__ = "operational_task_workforce_requirements"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", name="uq_operational_task_workforce_requirement_id_company"
        ),
        UniqueConstraint(
            "company_id", "task_id", "requirement_code", "version_number",
            name="uq_operational_task_workforce_requirement_version",
        ),
        ForeignKeyConstraint(
            ["task_id", "company_id", "project_id"],
            [
                "operational_tasks.id",
                "operational_tasks.company_id",
                "operational_tasks.project_id",
            ],
            name="fk_operational_task_workforce_requirement_task",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["required_position_id", "company_id"],
            ["positions.id", "positions.company_id"],
            name="fk_operational_task_workforce_requirement_position",
        ),
        ForeignKeyConstraint(
            ["competency_definition_id", "company_id"],
            ["competency_definitions.id", "competency_definitions.company_id"],
            name="fk_operational_task_workforce_requirement_competency",
        ),
        ForeignKeyConstraint(
            ["authorisation_definition_id", "company_id"],
            ["authorisation_definitions.id", "authorisation_definitions.company_id"],
            name="fk_operational_task_workforce_requirement_authorisation",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_workforce_requirement_creator",
        ),
        ForeignKeyConstraint(
            ["superseded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_operational_task_workforce_requirement_superseder",
        ),
        CheckConstraint("required_headcount >= 1", name="ck_task_workforce_required_headcount"),
        CheckConstraint(
            "minimum_experience_months IS NULL OR minimum_experience_months >= 0",
            name="ck_task_workforce_minimum_experience",
        ),
        CheckConstraint(
            "estimated_hours_per_person IS NULL OR estimated_hours_per_person > 0",
            name="ck_task_workforce_estimated_hours",
        ),
        CheckConstraint(
            "required_end_date IS NULL OR required_start_date IS NULL OR required_end_date >= required_start_date",
            name="ck_task_workforce_valid_dates",
        ),
        CheckConstraint(
            "competency_definition_id IS NOT NULL OR required_competency_level IS NULL",
            name="ck_task_workforce_competency_level_reference",
        ),
        CheckConstraint(
            "authorisation_definition_id IS NOT NULL OR required_authorisation_level IS NULL",
            name="ck_task_workforce_authorisation_level_reference",
        ),
        CheckConstraint(
            "(is_current IS TRUE AND superseded_at IS NULL AND superseded_by_user_id IS NULL AND supersede_reason IS NULL) OR "
            "(is_current IS FALSE AND superseded_at IS NOT NULL AND superseded_by_user_id IS NOT NULL AND supersede_reason IS NOT NULL)",
            name="ck_task_workforce_requirement_current_state",
        ),
        CheckConstraint("version_number >= 1", name="ck_task_workforce_requirement_version"),
        Index(
            "uq_task_workforce_requirement_current_code",
            "company_id", "task_id", "requirement_code",
            unique=True,
            postgresql_where=text("is_current IS TRUE"),
        ),
        Index(
            "ix_task_workforce_requirement_task_current",
            "company_id", "task_id", "is_current",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    task_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    requirement_code: Mapped[str] = mapped_column(String(50), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    required_headcount: Mapped[int] = mapped_column(Integer, nullable=False)
    required_position_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    competency_definition_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    required_competency_level: Mapped[str | None] = mapped_column(String(50))
    authorisation_definition_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    required_authorisation_level: Mapped[str | None] = mapped_column(String(50))
    minimum_experience_months: Mapped[int | None] = mapped_column(Integer)
    supervision_required: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    required_start_date: Mapped[date | None] = mapped_column(Date)
    required_end_date: Mapped[date | None] = mapped_column(Date)
    estimated_hours_per_person: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    notes: Mapped[str | None] = mapped_column(Text)
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    superseded_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    supersede_reason: Mapped[str | None] = mapped_column(Text)



class EmployeeCompetencyAssessment(TimestampMixin, Base):
    """Append-only evidence that an employee was assessed for a competency."""

    __tablename__ = "employee_competency_assessments"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", "employee_id", "competency_definition_id",
            name="uq_employee_competency_assessment_identity",
        ),
        UniqueConstraint(
            "id", "company_id", "employee_id",
            name="uq_employee_competency_assessment_id_company_employee",
        ),
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_employee_competency_assessment_employee",
        ),
        ForeignKeyConstraint(
            ["competency_definition_id", "company_id"],
            ["competency_definitions.id", "competency_definitions.company_id"],
            name="fk_employee_competency_assessment_definition",
        ),
        ForeignKeyConstraint(
            ["assessed_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_employee_competency_assessment_assessor",
        ),
        ForeignKeyConstraint(
            [
                "previous_assessment_id",
                "company_id",
                "employee_id",
                "competency_definition_id",
            ],
            [
                "employee_competency_assessments.id",
                "employee_competency_assessments.company_id",
                "employee_competency_assessments.employee_id",
                "employee_competency_assessments.competency_definition_id",
            ],
            name="fk_employee_competency_assessment_previous",
        ),
        CheckConstraint(
            "assessment_method IN ('direct_observation', 'practical_demonstration', "
            "'supervised_operation', 'completed_work_review', 'technical_evaluation', "
            "'formal_examination', 'external_qualification', 'team_leader_feedback', "
            "'management_assessment')",
            name="ck_employee_competency_assessment_method",
        ),
        CheckConstraint(
            "outcome IN ('demonstrated', 'developing', 'not_demonstrated', 'inconclusive')",
            name="ck_employee_competency_assessment_outcome",
        ),
        CheckConstraint(
            "assessed_level IS NULL OR length(trim(assessed_level)) > 0",
            name="ck_employee_competency_assessment_level",
        ),
        CheckConstraint(
            "length(trim(findings)) > 0",
            name="ck_employee_competency_assessment_findings",
        ),
        Index(
            "ix_employee_competency_assessment_employee",
            "company_id", "employee_id", "competency_definition_id", "created_at",
        ),
        Index(
            "ix_employee_competency_assessment_definition",
            "company_id", "competency_definition_id", "assessed_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    competency_definition_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    previous_assessment_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    assessment_method: Mapped[str] = mapped_column(String(40), nullable=False)
    outcome: Mapped[str] = mapped_column(String(30), nullable=False)
    assessed_level: Mapped[str | None] = mapped_column(String(50))
    observed_conditions: Mapped[str | None] = mapped_column(Text)
    findings: Mapped[str] = mapped_column(Text, nullable=False)
    limitations: Mapped[str | None] = mapped_column(Text)
    recommended_development: Mapped[str | None] = mapped_column(Text)
    follow_up_action: Mapped[str | None] = mapped_column(Text)
    evidence_summary: Mapped[str | None] = mapped_column(Text)
    next_review_date: Mapped[date | None] = mapped_column(Date)
    assessed_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)



class EmployeeOperationalAuthorisation(TimestampMixin, Base):
    """A company decision granting an employee a defined operational permission."""

    __tablename__ = "employee_operational_authorisations"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", "employee_id",
            name="uq_employee_operational_authorisation_identity",
        ),
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_employee_operational_authorisation_employee",
        ),
        ForeignKeyConstraint(
            ["authorisation_definition_id", "company_id"],
            ["authorisation_definitions.id", "authorisation_definitions.company_id"],
            name="fk_employee_operational_authorisation_definition",
        ),
        ForeignKeyConstraint(
            ["granted_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_employee_operational_authorisation_grantor",
        ),
        ForeignKeyConstraint(
            ["site_id", "company_id"],
            ["sites.id", "sites.company_id"],
            name="fk_employee_operational_authorisation_site",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_employee_operational_authorisation_project",
        ),
        ForeignKeyConstraint(
            ["supporting_assessment_id", "company_id", "employee_id"],
            [
                "employee_competency_assessments.id",
                "employee_competency_assessments.company_id",
                "employee_competency_assessments.employee_id",
            ],
            name="fk_employee_operational_authorisation_assessment",
        ),
        CheckConstraint(
            "scope_type IN ('activity', 'equipment_type', 'site', 'project')",
            name="ck_employee_operational_authorisation_scope_type",
        ),
        CheckConstraint(
            "(scope_type IN ('activity', 'equipment_type') AND scope_code IS NOT NULL "
            "AND length(trim(scope_code)) > 0 AND site_id IS NULL AND project_id IS NULL) "
            "OR (scope_type = 'site' AND scope_code IS NULL AND site_id IS NOT NULL "
            "AND project_id IS NULL) "
            "OR (scope_type = 'project' AND scope_code IS NULL AND site_id IS NULL "
            "AND project_id IS NOT NULL)",
            name="ck_employee_operational_authorisation_scope_shape",
        ),
        CheckConstraint(
            "status IN ('active', 'suspended', 'withdrawn')",
            name="ck_employee_operational_authorisation_status",
        ),
        CheckConstraint(
            "expiry_date IS NULL OR expiry_date >= effective_start_date",
            name="ck_employee_operational_authorisation_valid_dates",
        ),
        CheckConstraint(
            "length(trim(authorisation_level)) > 0",
            name="ck_employee_operational_authorisation_level",
        ),
        CheckConstraint(
            "length(trim(grant_reason)) > 0",
            name="ck_employee_operational_authorisation_reason",
        ),
        Index(
            "ix_employee_operational_authorisation_employee",
            "company_id", "employee_id", "status",
        ),
        Index(
            "ix_employee_operational_authorisation_definition",
            "company_id", "authorisation_definition_id", "effective_start_date",
        ),
        Index(
            "ix_employee_operational_authorisation_expiry",
            "company_id", "status", "expiry_date",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    authorisation_definition_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    scope_type: Mapped[str] = mapped_column(String(30), nullable=False)
    scope_code: Mapped[str | None] = mapped_column(String(100))
    site_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    authorisation_level: Mapped[str] = mapped_column(String(50), nullable=False)
    effective_start_date: Mapped[date] = mapped_column(Date, nullable=False)
    expiry_date: Mapped[date | None] = mapped_column(Date)
    conditions: Mapped[str | None] = mapped_column(Text)
    restrictions: Mapped[str | None] = mapped_column(Text)
    supporting_assessment_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    grant_reason: Mapped[str] = mapped_column(Text, nullable=False)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    granted_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default="active", server_default="active", nullable=False
    )


class EmployeeAuthorisationEvent(TimestampMixin, Base):
    """Append-only history of an employee operational authorisation."""

    __tablename__ = "employee_authorisation_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["authorisation_id", "company_id", "employee_id"],
            [
                "employee_operational_authorisations.id",
                "employee_operational_authorisations.company_id",
                "employee_operational_authorisations.employee_id",
            ],
            name="fk_employee_authorisation_event_authorisation",
        ),
        ForeignKeyConstraint(
            ["actor_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_employee_authorisation_event_actor",
        ),
        CheckConstraint(
            "event_type IN ('granted', 'suspended', 'restored', 'withdrawn')",
            name="ck_employee_authorisation_event_type",
        ),
        CheckConstraint(
            "length(trim(reason)) > 0",
            name="ck_employee_authorisation_event_reason",
        ),
        Index(
            "ix_employee_authorisation_event_history",
            "company_id", "authorisation_id", "event_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    authorisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    event_type: Mapped[str] = mapped_column(String(20), nullable=False)
    event_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
