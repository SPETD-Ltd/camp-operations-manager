import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


AuthorisationScopeType = Literal["activity", "equipment_type", "site", "project"]
AuthorisationStatus = Literal["active", "suspended", "withdrawn"]
AuthorisationEffectiveStatus = Literal[
    "active", "not_yet_effective", "expired", "suspended", "withdrawn"
]
AuthorisationEventType = Literal["granted", "suspended", "restored", "withdrawn"]


class EmployeeOperationalAuthorisationCreate(BaseModel):
    authorisation_definition_id: uuid.UUID
    scope_code: str | None = Field(default=None, max_length=100)
    site_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None
    authorisation_level: str = Field(min_length=1, max_length=50)
    effective_start_date: date
    expiry_date: date | None = None
    conditions: str | None = Field(default=None, max_length=10000)
    restrictions: str | None = Field(default=None, max_length=10000)
    supporting_assessment_id: uuid.UUID | None = None
    grant_reason: str = Field(min_length=1, max_length=10000)

    @field_validator("scope_code", "authorisation_level")
    @classmethod
    def normalise_codes(cls, value):
        if value is None:
            return None
        value = value.strip().upper()
        return value or None

    @field_validator("conditions", "restrictions", "grant_reason")
    @classmethod
    def clean_text(cls, value):
        if value is None:
            return None
        return value.strip() or None

    @model_validator(mode="after")
    def validate_dates_and_scope_shape(self):
        if self.expiry_date is not None and self.expiry_date < self.effective_start_date:
            raise ValueError("Expiry date cannot precede the effective start date.")
        if not self.authorisation_level:
            raise ValueError("An authorisation level is required.")
        if not self.grant_reason:
            raise ValueError("A reason for granting the authorisation is required.")
        scope_count = sum(
            value is not None
            for value in (self.scope_code, self.site_id, self.project_id)
        )
        if scope_count != 1:
            raise ValueError(
                "Provide exactly one scope reference: scope_code, site_id or project_id."
            )
        return self


class EmployeeAuthorisationTransition(BaseModel):
    reason: str = Field(min_length=1, max_length=10000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A reason is required.")
        return value


class EmployeeOperationalAuthorisationRead(BaseModel):
    id: uuid.UUID
    company_id: uuid.UUID
    employee_id: uuid.UUID
    authorisation_definition_id: uuid.UUID
    authorisation_code: str
    authorisation_name: str
    scope_type: AuthorisationScopeType
    scope_code: str | None
    site_id: uuid.UUID | None
    site_code: str | None
    site_name: str | None
    project_id: uuid.UUID | None
    project_code: str | None
    project_name: str | None
    authorisation_level: str
    effective_start_date: date
    expiry_date: date | None
    conditions: str | None
    restrictions: str | None
    supporting_assessment_id: uuid.UUID | None
    grant_reason: str
    granted_at: datetime
    granted_by_user_id: uuid.UUID
    status: AuthorisationStatus
    effective_status: AuthorisationEffectiveStatus
    created_at: datetime
    updated_at: datetime


class EmployeeAuthorisationEventRead(BaseModel):
    id: uuid.UUID
    company_id: uuid.UUID
    authorisation_id: uuid.UUID
    employee_id: uuid.UUID
    event_type: AuthorisationEventType
    event_at: datetime
    effective_date: date
    reason: str
    actor_user_id: uuid.UUID
    created_at: datetime
