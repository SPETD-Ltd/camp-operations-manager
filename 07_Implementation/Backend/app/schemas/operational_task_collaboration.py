import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


DependencyType = Literal[
    "finish_to_start",
    "start_to_start",
    "finish_to_finish",
    "start_to_finish",
]


class TaskContributorCreate(BaseModel):
    employee_id: uuid.UUID
    contribution_role: str | None = Field(default=None, max_length=60)
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("contribution_role", "notes")
    @classmethod
    def clean_text(cls, value):
        return value.strip() or None if value is not None else None


class TaskContributorEnd(BaseModel):
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A contributor end reason is required.")
        return value


class TaskContributorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    task_id: uuid.UUID
    employee_id: uuid.UUID | None
    employee_visibility: Literal["visible", "restricted", "none"] = "none"
    contribution_role: str | None
    notes: str | None
    added_by_user_id: uuid.UUID | None
    added_at: datetime
    ended_by_user_id: uuid.UUID | None
    ended_at: datetime | None
    end_reason: str | None


class TaskDependencyCreate(BaseModel):
    prerequisite_task_id: uuid.UUID
    relationship_type: DependencyType = "finish_to_start"
    lag_days: int = Field(default=0, ge=0, le=3650)
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A dependency reason is required.")
        return value


class TaskDependencyEnd(BaseModel):
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A dependency end reason is required.")
        return value


class TaskDependencyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    prerequisite_task_id: uuid.UUID
    dependent_task_id: uuid.UUID
    relationship_type: str
    lag_days: int
    reason: str | None
    created_by_user_id: uuid.UUID | None
    is_active: bool
    ended_by_user_id: uuid.UUID | None
    ended_at: datetime | None
    end_reason: str | None
    direction: Literal["predecessor", "successor"] = "predecessor"
