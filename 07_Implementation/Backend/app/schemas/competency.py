import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


AuthorisationScopeType = Literal[
    "activity", "equipment_type", "specific_machine", "site", "project"
]


class CompetencyDefinitionCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=160)
    category_code: str = Field(min_length=1, max_length=60)
    description: str | None = Field(default=None, max_length=10000)
    applicable_activity: str | None = Field(default=None, max_length=160)

    @field_validator("code", "category_code")
    @classmethod
    def clean_code(cls, value):
        value = value.strip().upper()
        if not value:
            raise ValueError("Code cannot be blank.")
        return value

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be blank.")
        return value

    @field_validator("description", "applicable_activity")
    @classmethod
    def clean_text(cls, value):
        return value.strip() or None if value is not None else None


class AuthorisationDefinitionCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=160)
    scope_type: AuthorisationScopeType
    description: str | None = Field(default=None, max_length=10000)

    @field_validator("code")
    @classmethod
    def clean_code(cls, value):
        value = value.strip().upper()
        if not value:
            raise ValueError("Code cannot be blank.")
        return value

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be blank.")
        return value

    @field_validator("description")
    @classmethod
    def clean_description(cls, value):
        return value.strip() or None if value is not None else None


class DefinitionActiveUpdate(BaseModel):
    is_active: bool


class CompetencyDefinitionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    code: str
    name: str
    category_code: str
    description: str | None
    applicable_activity: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AuthorisationDefinitionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    code: str
    name: str
    scope_type: str
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class TaskWorkforceRequirementCreate(BaseModel):
    requirement_code: str = Field(min_length=1, max_length=50)
    required_headcount: int = Field(ge=1, le=500)
    required_position_id: uuid.UUID | None = None
    competency_definition_id: uuid.UUID | None = None
    required_competency_level: str | None = Field(default=None, max_length=50)
    authorisation_definition_id: uuid.UUID | None = None
    required_authorisation_level: str | None = Field(default=None, max_length=50)
    minimum_experience_months: int | None = Field(default=None, ge=0, le=600)
    supervision_required: bool = False
    required_start_date: date | None = None
    required_end_date: date | None = None
    estimated_hours_per_person: Decimal | None = Field(
        default=None, gt=0, max_digits=10, decimal_places=2
    )
    notes: str | None = Field(default=None, max_length=10000)

    @field_validator("requirement_code")
    @classmethod
    def clean_requirement_code(cls, value):
        value = value.strip().upper()
        if not value:
            raise ValueError("Requirement code cannot be blank.")
        return value

    @field_validator("required_competency_level", "required_authorisation_level")
    @classmethod
    def clean_level_code(cls, value):
        if value is None:
            return None
        value = value.strip().upper()
        if not value:
            return None
        return value

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value):
        return value.strip() or None if value is not None else None

    @field_validator("required_end_date")
    @classmethod
    def validate_requirement_dates(cls, value, info):
        start = info.data.get("required_start_date")
        if value is not None and start is not None and value < start:
            raise ValueError("Requirement end date cannot precede its start date.")
        return value


class TaskWorkforceRequirementRevision(TaskWorkforceRequirementCreate):
    revision_reason: str = Field(min_length=1, max_length=5000)

    @field_validator("revision_reason")
    @classmethod
    def clean_revision_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A revision reason is required.")
        return value


class TaskWorkforceRequirementEnd(BaseModel):
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A reason is required.")
        return value


class TaskWorkforceRequirementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    task_id: uuid.UUID
    requirement_code: str
    version_number: int
    required_headcount: int
    required_position_id: uuid.UUID | None
    position_visibility: Literal["visible", "restricted", "none"] = "none"
    competency_definition_id: uuid.UUID | None
    competency_visibility: Literal["visible", "restricted", "none"] = "none"
    required_competency_level: str | None
    authorisation_definition_id: uuid.UUID | None
    authorisation_visibility: Literal["visible", "restricted", "none"] = "none"
    required_authorisation_level: str | None
    minimum_experience_months: int | None
    supervision_required: bool
    required_start_date: date | None
    required_end_date: date | None
    estimated_hours_per_person: Decimal | None
    notes: str | None
    is_current: bool
    created_by_user_id: uuid.UUID | None
    superseded_at: datetime | None
    superseded_by_user_id: uuid.UUID | None
    supersede_reason: str | None
    created_at: datetime
    updated_at: datetime
