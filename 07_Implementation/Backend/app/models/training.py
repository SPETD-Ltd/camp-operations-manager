import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, ForeignKey, ForeignKeyConstraint,
    Index, Integer, Numeric, String, Text, UniqueConstraint, Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class TrainingProgram(TimestampMixin, Base):
    """A formal or informal training programme identity."""

    __tablename__ = "training_programmes"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_training_programme_id_company"),
        UniqueConstraint("company_id", "programme_code", name="uq_training_programme_code"),
        ForeignKeyConstraint(
            ["competency_definition_id", "company_id"],
            ["competency_definitions.id", "competency_definitions.company_id"],
            name="fk_training_programme_competency",
        ),
        ForeignKeyConstraint(
            ["responsible_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_training_programme_responsible_employee",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_training_programme_creator",
        ),
        CheckConstraint(
            "provider_type IN ('internal', 'external', 'mixed')",
            name="ck_training_programme_provider_type",
        ),
        CheckConstraint(
            "status IN ('draft', 'planned', 'in_progress', 'completed', 'cancelled')",
            name="ck_training_programme_status",
        ),
        CheckConstraint(
            "planned_end_date IS NULL OR planned_start_date IS NULL OR planned_end_date >= planned_start_date",
            name="ck_training_programme_dates",
        ),
        CheckConstraint(
            "provider_type = 'internal' OR (provider_name IS NOT NULL AND length(trim(provider_name)) > 0)",
            name="ck_training_programme_external_provider",
        ),
        CheckConstraint(
            "length(trim(programme_name)) > 0 AND length(trim(description)) >= 0",
            name="ck_training_programme_text",
        ),
        Index("ix_training_programme_company_status", "company_id", "status", "planned_start_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    programme_code: Mapped[str] = mapped_column(String(50), nullable=False)
    programme_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    category_code: Mapped[str] = mapped_column(String(60), nullable=False)
    competency_definition_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    provider_type: Mapped[str] = mapped_column(String(20), nullable=False)
    provider_name: Mapped[str | None] = mapped_column(String(200))
    location_description: Mapped[str | None] = mapped_column(String(250))
    planned_start_date: Mapped[date | None] = mapped_column(Date)
    planned_end_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft", server_default="draft")
    responsible_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class TrainingSession(TimestampMixin, Base):
    """One dated instructional session within a training programme."""

    __tablename__ = "training_sessions"
    __table_args__ = (
        UniqueConstraint("id", "company_id", "programme_id", name="uq_training_session_identity"),
        ForeignKeyConstraint(
            ["programme_id", "company_id"],
            ["training_programmes.id", "training_programmes.company_id"],
            name="fk_training_session_programme",
        ),
        ForeignKeyConstraint(
            ["trainer_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_training_session_trainer",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_training_session_creator",
        ),
        CheckConstraint("ends_at > starts_at", name="ck_training_session_time_order"),
        CheckConstraint("duration_minutes > 0", name="ck_training_session_duration"),
        CheckConstraint(
            "(trainer_employee_id IS NOT NULL AND external_trainer_name IS NULL) OR "
            "(trainer_employee_id IS NULL AND external_trainer_name IS NOT NULL AND length(trim(external_trainer_name)) > 0)",
            name="ck_training_session_trainer_shape",
        ),
        CheckConstraint("length(trim(subject)) > 0", name="ck_training_session_subject"),
        Index("ix_training_session_programme_date", "company_id", "programme_id", "starts_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    programme_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    location_description: Mapped[str | None] = mapped_column(String(250))
    trainer_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    external_trainer_name: Mapped[str | None] = mapped_column(String(200))
    subject: Mapped[str] = mapped_column(String(250), nullable=False)
    practical_activities: Mapped[str | None] = mapped_column(Text)
    session_notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class TrainingParticipation(TimestampMixin, Base):
    """An employee's enrolment and overall outcome in one programme."""

    __tablename__ = "training_participations"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_training_participation_id_company"),
        UniqueConstraint("id", "company_id", "programme_id", name="uq_training_participation_id_company_programme"),
        UniqueConstraint("company_id", "programme_id", "employee_id", name="uq_training_participation_employee"),
        UniqueConstraint("id", "company_id", "programme_id", "employee_id", name="uq_training_participation_programme_employee"),
        ForeignKeyConstraint(
            ["programme_id", "company_id"],
            ["training_programmes.id", "training_programmes.company_id"],
            name="fk_training_participation_programme",
        ),
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_training_participation_employee",
        ),
        ForeignKeyConstraint(
            ["practical_assessment_id", "company_id", "employee_id"],
            [
                "employee_competency_assessments.id",
                "employee_competency_assessments.company_id",
                "employee_competency_assessments.employee_id",
            ],
            name="fk_training_participation_assessment",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_training_participation_recorder",
        ),
        CheckConstraint(
            "participation_status IN ('enrolled', 'completed', 'unsuccessful', 'withdrawn')",
            name="ck_training_participation_status",
        ),
        CheckConstraint(
            "participation_status NOT IN ('completed', 'unsuccessful') OR "
            "(training_outcome IS NOT NULL AND length(trim(training_outcome)) > 0)",
            name="ck_training_participation_outcome",
        ),
        Index("ix_training_participation_employee", "company_id", "employee_id", "participation_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    programme_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    enrolled_on: Mapped[date] = mapped_column(Date, nullable=False)
    participation_status: Mapped[str] = mapped_column(String(20), nullable=False, default="enrolled", server_default="enrolled")
    training_outcome: Mapped[str | None] = mapped_column(Text)
    practical_assessment_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    comments: Mapped[str | None] = mapped_column(Text)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class TrainingSessionAttendance(TimestampMixin, Base):
    """Attendance outcome for one participant at one programme session."""

    __tablename__ = "training_session_attendance"
    __table_args__ = (
        UniqueConstraint("company_id", "session_id", "participation_id", name="uq_training_session_attendance"),
        ForeignKeyConstraint(
            ["session_id", "company_id", "programme_id"],
            ["training_sessions.id", "training_sessions.company_id", "training_sessions.programme_id"],
            name="fk_training_session_attendance_session",
        ),
        ForeignKeyConstraint(
            ["participation_id", "company_id", "programme_id"],
            ["training_participations.id", "training_participations.company_id", "training_participations.programme_id"],
            name="fk_training_session_attendance_participation",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_training_session_attendance_recorder",
        ),
        CheckConstraint(
            "attendance_status IN ('attended', 'partially_attended', 'absent')",
            name="ck_training_session_attendance_status",
        ),
        Index("ix_training_session_attendance_participation", "company_id", "participation_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    programme_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    participation_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    attendance_status: Mapped[str] = mapped_column(String(25), nullable=False)
    attendance_notes: Mapped[str | None] = mapped_column(Text)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SupervisedWorkRecord(TimestampMixin, Base):
    """A dated practical activity performed by a trainee under direct supervision."""

    __tablename__ = "supervised_work_records"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_supervised_work_id_company"),
        ForeignKeyConstraint(
            ["trainee_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_supervised_work_trainee",
        ),
        ForeignKeyConstraint(
            ["supervisor_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_supervised_work_supervisor",
        ),
        ForeignKeyConstraint(
            ["supervisor_authorisation_id", "company_id", "supervisor_employee_id"],
            [
                "employee_operational_authorisations.id",
                "employee_operational_authorisations.company_id",
                "employee_operational_authorisations.employee_id",
            ],
            name="fk_supervised_work_supervisor_authorisation",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_supervised_work_project",
        ),
        ForeignKeyConstraint(
            ["site_id", "company_id"],
            ["sites.id", "sites.company_id"],
            name="fk_supervised_work_site",
        ),
        ForeignKeyConstraint(
            ["task_id", "company_id", "project_id"],
            ["operational_tasks.id", "operational_tasks.company_id", "operational_tasks.project_id"],
            name="fk_supervised_work_task",
        ),
        ForeignKeyConstraint(
            ["programme_id", "company_id"],
            ["training_programmes.id", "training_programmes.company_id"],
            name="fk_supervised_work_programme",
        ),
        ForeignKeyConstraint(
            ["participation_id", "company_id", "programme_id", "trainee_employee_id"],
            ["training_participations.id", "training_participations.company_id", "training_participations.programme_id", "training_participations.employee_id"],
            name="fk_supervised_work_participation",
        ),
        ForeignKeyConstraint(
            ["competency_definition_id", "company_id"],
            ["competency_definitions.id", "competency_definitions.company_id"],
            name="fk_supervised_work_competency",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_supervised_work_recorder",
        ),
        CheckConstraint("trainee_employee_id <> supervisor_employee_id", name="ck_supervised_work_distinct_people"),
        CheckConstraint(
            "(programme_id IS NULL AND participation_id IS NULL) OR "
            "(programme_id IS NOT NULL AND participation_id IS NOT NULL)",
            name="ck_supervised_work_programme_participation_pair",
        ),
        CheckConstraint("task_id IS NULL OR project_id IS NOT NULL", name="ck_supervised_work_task_project_pair"),
        CheckConstraint("ends_at > starts_at", name="ck_supervised_work_time_order"),
        CheckConstraint("duration_minutes IS NULL OR duration_minutes > 0", name="ck_supervised_work_duration"),
        CheckConstraint("length(trim(activity_description)) > 0", name="ck_supervised_work_activity"),
        CheckConstraint("length(trim(work_performed)) > 0", name="ck_supervised_work_performed"),
        CheckConstraint("training_outcome IN ('familiarisation', 'in_progress', 'satisfactory', 'requires_follow_up', 'not_satisfactory')", name="ck_supervised_work_outcome"),
        CheckConstraint("direct_supervision_confirmed IS TRUE", name="ck_supervised_work_direct_supervision"),
        Index("ix_supervised_work_trainee", "company_id", "trainee_employee_id", "starts_at"),
        Index("ix_supervised_work_project", "company_id", "project_id", "starts_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    trainee_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    supervisor_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    supervisor_authorisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    activity_code: Mapped[str] = mapped_column(String(80), nullable=False)
    activity_description: Mapped[str] = mapped_column(String(250), nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    site_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    task_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    programme_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    participation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    competency_definition_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    direct_supervision_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    work_performed: Mapped[str] = mapped_column(Text, nullable=False)
    observations: Mapped[str | None] = mapped_column(Text)
    issues_encountered: Mapped[str | None] = mapped_column(Text)
    training_outcome: Mapped[str] = mapped_column(String(30), nullable=False)
    follow_up_requirements: Mapped[str | None] = mapped_column(Text)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class TrainingProgramEvent(TimestampMixin, Base):
    """Append-only lifecycle transition history for a training programme."""

    __tablename__ = "training_programme_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["programme_id", "company_id"],
            ["training_programmes.id", "training_programmes.company_id"],
            name="fk_training_programme_event_programme",
        ),
        ForeignKeyConstraint(
            ["actor_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_training_programme_event_actor",
        ),
        CheckConstraint(
            "previous_status IN ('draft', 'planned', 'in_progress') AND "
            "new_status IN ('planned', 'in_progress', 'completed', 'cancelled')",
            name="ck_training_programme_event_status",
        ),
        CheckConstraint("length(trim(reason)) > 0", name="ck_training_programme_event_reason"),
        Index("ix_training_programme_event_history", "company_id", "programme_id", "event_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    programme_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    previous_status: Mapped[str] = mapped_column(String(20), nullable=False)
    new_status: Mapped[str] = mapped_column(String(20), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    event_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class TrainingParticipationEvent(TimestampMixin, Base):
    """Append-only lifecycle and outcome history for one programme participant."""

    __tablename__ = "training_participation_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["participation_id", "company_id"],
            ["training_participations.id", "training_participations.company_id"],
            name="fk_training_participation_event_participation",
        ),
        ForeignKeyConstraint(
            ["actor_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_training_participation_event_actor",
        ),
        CheckConstraint(
            "previous_status = 'enrolled' AND "
            "new_status IN ('completed', 'unsuccessful', 'withdrawn')",
            name="ck_training_participation_event_status",
        ),
        CheckConstraint("length(trim(reason)) > 0", name="ck_training_participation_event_reason"),
        CheckConstraint(
            "new_status = 'withdrawn' OR (training_outcome IS NOT NULL AND length(trim(training_outcome)) > 0)",
            name="ck_training_participation_event_outcome",
        ),
        Index("ix_training_participation_event_history", "company_id", "participation_id", "event_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    participation_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    previous_status: Mapped[str] = mapped_column(String(20), nullable=False)
    new_status: Mapped[str] = mapped_column(String(20), nullable=False)
    training_outcome: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    event_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
