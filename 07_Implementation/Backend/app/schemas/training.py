import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


ProviderType = Literal["internal", "external", "mixed"]
ProgrammeStatus = Literal["draft", "planned", "in_progress", "completed", "cancelled"]
ParticipationStatus = Literal["enrolled", "completed", "unsuccessful"]
SessionAttendanceStatus = Literal["attended", "partially_attended", "absent"]
SupervisedOutcome = Literal[
    "familiarisation", "in_progress", "satisfactory",
    "requires_follow_up", "not_satisfactory",
]


def _clean(value: str | None):
    if value is None:
        return None
    return value.strip() or None


class TrainingProgramCreate(BaseModel):
    programme_code: str = Field(min_length=1, max_length=50)
    programme_name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=10000)
    category_code: str = Field(min_length=1, max_length=60)
    competency_definition_id: uuid.UUID | None = None
    provider_type: ProviderType
    provider_name: str | None = Field(default=None, max_length=200)
    location_description: str | None = Field(default=None, max_length=250)
    planned_start_date: date | None = None
    planned_end_date: date | None = None
    status: ProgrammeStatus = "planned"
    responsible_employee_id: uuid.UUID | None = None

    @field_validator("programme_code", "programme_name", "category_code")
    @classmethod
    def required_text(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank.")
        return value

    @field_validator("description", "provider_name", "location_description")
    @classmethod
    def optional_text(cls, value):
        return _clean(value)

    @model_validator(mode="after")
    def validate_programme(self):
        if self.planned_start_date and self.planned_end_date and self.planned_end_date < self.planned_start_date:
            raise ValueError("Programme end date cannot precede its start date.")
        if self.provider_type in ("external", "mixed") and not self.provider_name:
            raise ValueError("An external or mixed provider requires a provider name.")
        return self


class TrainingProgramRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    company_id: uuid.UUID
    programme_code: str
    programme_name: str
    description: str
    category_code: str
    competency_definition_id: uuid.UUID | None
    provider_type: str
    provider_name: str | None
    location_description: str | None
    planned_start_date: date | None
    planned_end_date: date | None
    status: str
    responsible_employee_id: uuid.UUID | None
    created_by_user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class TrainingSessionCreate(BaseModel):
    starts_at: datetime
    ends_at: datetime
    duration_minutes: int = Field(gt=0, le=1440)
    location_description: str | None = Field(default=None, max_length=250)
    trainer_employee_id: uuid.UUID | None = None
    external_trainer_name: str | None = Field(default=None, max_length=200)
    subject: str = Field(min_length=1, max_length=250)
    practical_activities: str | None = Field(default=None, max_length=10000)
    session_notes: str | None = Field(default=None, max_length=10000)

    @field_validator("starts_at", "ends_at")
    @classmethod
    def timezone_required(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Session timestamps must include a timezone.")
        return value

    @field_validator("location_description", "external_trainer_name", "practical_activities", "session_notes")
    @classmethod
    def clean_optional(cls, value):
        return _clean(value)

    @field_validator("subject")
    @classmethod
    def clean_subject(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Session subject cannot be blank.")
        return value

    @model_validator(mode="after")
    def validate_session(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("Session end must be after its start.")
        if (self.trainer_employee_id is None) == (self.external_trainer_name is None):
            raise ValueError("Specify exactly one internal employee trainer or external trainer name.")
        return self


class TrainingSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    company_id: uuid.UUID
    programme_id: uuid.UUID
    starts_at: datetime
    ends_at: datetime
    duration_minutes: int
    location_description: str | None
    trainer_employee_id: uuid.UUID | None
    external_trainer_name: str | None
    subject: str
    practical_activities: str | None
    session_notes: str | None
    created_by_user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class TrainingParticipationCreate(BaseModel):
    employee_id: uuid.UUID
    enrolled_on: date
    participation_status: ParticipationStatus = "enrolled"
    training_outcome: str | None = Field(default=None, max_length=5000)
    practical_assessment_id: uuid.UUID | None = None
    comments: str | None = Field(default=None, max_length=5000)

    @field_validator("training_outcome", "comments")
    @classmethod
    def clean_optional(cls, value):
        return _clean(value)


class TrainingParticipationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    company_id: uuid.UUID
    programme_id: uuid.UUID
    employee_id: uuid.UUID
    enrolled_on: date
    participation_status: str
    training_outcome: str | None
    practical_assessment_id: uuid.UUID | None
    comments: str | None
    recorded_by_user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class TrainingSessionAttendanceCreate(BaseModel):
    participation_id: uuid.UUID
    attendance_status: SessionAttendanceStatus
    attendance_notes: str | None = Field(default=None, max_length=5000)

    @field_validator("attendance_notes")
    @classmethod
    def clean_notes(cls, value):
        return _clean(value)


class TrainingSessionAttendanceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    company_id: uuid.UUID
    programme_id: uuid.UUID
    session_id: uuid.UUID
    participation_id: uuid.UUID
    attendance_status: str
    attendance_notes: str | None
    recorded_by_user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class SupervisedWorkCreate(BaseModel):
    trainee_employee_id: uuid.UUID
    supervisor_employee_id: uuid.UUID
    supervisor_authorisation_id: uuid.UUID
    activity_code: str = Field(min_length=1, max_length=80)
    activity_description: str = Field(min_length=1, max_length=250)
    project_id: uuid.UUID | None = None
    site_id: uuid.UUID | None = None
    task_id: uuid.UUID | None = None
    programme_id: uuid.UUID | None = None
    participation_id: uuid.UUID | None = None
    competency_definition_id: uuid.UUID | None = None
    starts_at: datetime
    ends_at: datetime
    duration_minutes: int | None = Field(default=None, gt=0, le=1440)
    direct_supervision_confirmed: Literal[True]
    work_performed: str = Field(min_length=1, max_length=10000)
    observations: str | None = Field(default=None, max_length=10000)
    issues_encountered: str | None = Field(default=None, max_length=10000)
    training_outcome: SupervisedOutcome
    follow_up_requirements: str | None = Field(default=None, max_length=10000)

    @field_validator("starts_at", "ends_at")
    @classmethod
    def timezone_required(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Supervised-work timestamps must include a timezone.")
        return value

    @field_validator("activity_code")
    @classmethod
    def clean_code(cls, value):
        value = value.strip().upper()
        if not value:
            raise ValueError("Activity code cannot be blank.")
        return value

    @field_validator(
        "activity_description", "work_performed", "observations",
        "issues_encountered", "follow_up_requirements",
    )
    @classmethod
    def clean_text(cls, value):
        return _clean(value)

    @model_validator(mode="after")
    def validate_period(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("Supervised-work end must be after its start.")
        if (self.programme_id is None) != (self.participation_id is None):
            raise ValueError("Programme and participation must be supplied together.")
        if self.task_id is not None and self.project_id is None:
            raise ValueError("A project is required when a task is supplied.")
        return self


class SupervisedWorkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    company_id: uuid.UUID
    trainee_employee_id: uuid.UUID
    supervisor_employee_id: uuid.UUID
    supervisor_authorisation_id: uuid.UUID
    activity_code: str
    activity_description: str
    project_id: uuid.UUID | None
    site_id: uuid.UUID | None
    task_id: uuid.UUID | None
    programme_id: uuid.UUID | None
    participation_id: uuid.UUID | None
    competency_definition_id: uuid.UUID | None
    starts_at: datetime
    ends_at: datetime
    duration_minutes: int | None
    direct_supervision_confirmed: bool
    work_performed: str
    observations: str | None
    issues_encountered: str | None
    training_outcome: str
    follow_up_requirements: str | None
    recorded_by_user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class TrainingProgramTransition(BaseModel):
    new_status: Literal["planned", "in_progress", "completed", "cancelled"]
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A transition reason is required.")
        return value


class TrainingProgramEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    company_id: uuid.UUID
    programme_id: uuid.UUID
    previous_status: str
    new_status: str
    reason: str
    event_at: datetime
    actor_user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class TrainingParticipationTransition(BaseModel):
    new_status: Literal["completed", "unsuccessful", "withdrawn"]
    training_outcome: str | None = Field(default=None, max_length=5000)
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("training_outcome", "reason")
    @classmethod
    def clean_transition_text(cls, value):
        return _clean(value)

    @model_validator(mode="after")
    def validate_transition(self):
        if self.new_status in ("completed", "unsuccessful") and not self.training_outcome:
            raise ValueError("Completed or unsuccessful participation requires an outcome.")
        if not self.reason:
            raise ValueError("A transition reason is required.")
        return self


class TrainingParticipationEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    company_id: uuid.UUID
    participation_id: uuid.UUID
    previous_status: str
    new_status: str
    training_outcome: str | None
    reason: str
    event_at: datetime
    actor_user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
