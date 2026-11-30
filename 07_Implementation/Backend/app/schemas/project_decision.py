import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


ProjectDecisionCategory = Literal[
    "approval",
    "scope",
    "objective",
    "team_responsibility",
    "priority",
    "lifecycle",
    "target_completion",
    "financial_estimate",
    "acceptance",
    "closeout",
    "reopening",
    "other",
]


class ProjectManagementDecisionCreate(BaseModel):
    decision_category: ProjectDecisionCategory
    matter_considered: str = Field(min_length=1, max_length=10000)
    decision_outcome: str = Field(min_length=1, max_length=10000)
    reason: str = Field(min_length=1, max_length=10000)
    effective_at: datetime | None = None
    related_record_type: str | None = Field(default=None, max_length=60)
    related_record_id: uuid.UUID | None = None
    supporting_record_references: str | None = Field(default=None, max_length=10000)

    @field_validator(
        "matter_considered", "decision_outcome", "reason",
        "related_record_type", "supporting_record_references",
    )
    @classmethod
    def clean_text(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        return value

    @field_validator("effective_at")
    @classmethod
    def require_timezone(cls, value):
        if value is not None and (
            value.tzinfo is None or value.utcoffset() is None
        ):
            raise ValueError("effective_at must include a timezone.")
        return value

    @model_validator(mode="after")
    def related_reference_pair(self):
        if (self.related_record_type is None) != (self.related_record_id is None):
            raise ValueError(
                "related_record_type and related_record_id must be provided together."
            )
        return self


class ProjectManagementDecisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    decision_category: str
    decision_date: datetime
    effective_at: datetime | None
    decision_maker_user_id: uuid.UUID
    matter_considered: str
    decision_outcome: str
    reason: str
    related_record_type: str | None
    related_record_id: uuid.UUID | None
    supporting_record_references: str | None
