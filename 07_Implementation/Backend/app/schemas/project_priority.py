import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


ProjectPriority = Literal["high", "normal", "low"]


class ProjectPriorityChange(BaseModel):
    new_priority: ProjectPriority
    reason: str = Field(min_length=1, max_length=5000)
    effective_at: datetime | None = None

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A reason is required for a project priority change.")
        return value

    @field_validator("effective_at")
    @classmethod
    def require_timezone(cls, value):
        if value is not None and (
            value.tzinfo is None or value.utcoffset() is None
        ):
            raise ValueError("effective_at must include a timezone.")
        return value


class ProjectPriorityHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    previous_priority: str | None
    new_priority: str
    effective_at: datetime
    changed_by_user_id: uuid.UUID | None
    reason: str
