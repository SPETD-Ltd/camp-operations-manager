import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


AssessmentMethod = Literal[
    "direct_observation",
    "practical_demonstration",
    "supervised_operation",
    "completed_work_review",
    "technical_evaluation",
    "formal_examination",
    "external_qualification",
    "team_leader_feedback",
    "management_assessment",
]

AssessmentOutcome = Literal[
    "demonstrated",
    "developing",
    "not_demonstrated",
    "inconclusive",
]


class EmployeeCompetencyAssessmentCreate(BaseModel):
    competency_definition_id: uuid.UUID
    assessed_at: datetime
    assessment_method: AssessmentMethod
    outcome: AssessmentOutcome
    assessed_level: str | None = Field(default=None, max_length=50)
    observed_conditions: str | None = Field(default=None, max_length=10000)
    findings: str = Field(min_length=1, max_length=10000)
    limitations: str | None = Field(default=None, max_length=10000)
    recommended_development: str | None = Field(default=None, max_length=10000)
    follow_up_action: str | None = Field(default=None, max_length=10000)
    evidence_summary: str | None = Field(default=None, max_length=10000)
    next_review_date: date | None = None

    @field_validator("assessed_at")
    @classmethod
    def require_timezone(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("assessed_at must include a timezone.")
        return value

    @field_validator("assessed_level")
    @classmethod
    def clean_level(cls, value):
        if value is None:
            return None
        value = value.strip().upper()
        return value or None

    @field_validator(
        "observed_conditions",
        "findings",
        "limitations",
        "recommended_development",
        "follow_up_action",
        "evidence_summary",
    )
    @classmethod
    def clean_text(cls, value):
        if value is None:
            return None
        return value.strip() or None

    @model_validator(mode="after")
    def validate_review_date(self):
        if (
            self.next_review_date is not None
            and self.next_review_date < self.assessed_at.astimezone().date()
        ):
            raise ValueError("Next review date cannot precede the assessment date.")
        if self.findings is None:
            raise ValueError("Assessment findings are required.")
        return self


class EmployeeCompetencyAssessmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    employee_id: uuid.UUID
    competency_definition_id: uuid.UUID
    competency_code: str
    competency_name: str
    previous_assessment_id: uuid.UUID | None
    assessed_at: datetime
    assessment_method: str
    outcome: str
    assessed_level: str | None
    observed_conditions: str | None
    findings: str
    limitations: str | None
    recommended_development: str | None
    follow_up_action: str | None
    evidence_summary: str | None
    next_review_date: date | None
    assessed_by_user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
