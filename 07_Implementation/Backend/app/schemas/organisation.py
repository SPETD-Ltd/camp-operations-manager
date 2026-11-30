import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class OrganisationCreate(BaseModel):
    code: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None

    @field_validator("code")
    @classmethod
    def clean_code(cls, value):
        value = value.strip().upper()
        if not value:
            raise ValueError("Code cannot be blank")
        return value

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be blank")
        return value

    @field_validator("description")
    @classmethod
    def clean_description(cls, value):
        return value.strip() or None if value is not None else None


class OrganisationUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=30)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    is_active: bool | None = None

    @field_validator("code")
    @classmethod
    def clean_code(cls, value):
        if value is None:
            return None
        value = value.strip().upper()
        if not value:
            raise ValueError("Code cannot be blank")
        return value

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be blank")
        return value

    @field_validator("description")
    @classmethod
    def clean_description(cls, value):
        return value.strip() or None if value is not None else None


class OrganisationShortNameCreate(OrganisationCreate):
    name: str = Field(min_length=1, max_length=150)


class OrganisationShortNameUpdate(OrganisationUpdate):
    name: str | None = Field(default=None, min_length=1, max_length=150)


class ProjectCreate(OrganisationCreate):
    start_date: date | None = None
    end_date: date | None = None
    priority: Literal["high", "normal", "low"] = "normal"

    @model_validator(mode="after")
    def valid_dates(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("End date cannot be before start date")
        return self


class ProjectUpdate(OrganisationUpdate):
    model_config = ConfigDict(extra="forbid")

    start_date: date | None = None
    end_date: date | None = None

    @model_validator(mode="after")
    def valid_dates(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("End date cannot be before start date")
        return self


class OrganisationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    code: str
    name: str
    description: str | None
    is_active: bool


class ProjectRead(OrganisationRead):
    start_date: date | None
    end_date: date | None
    status: str
    priority: str


class PositionCreate(OrganisationShortNameCreate):
    rain_day_eligible: bool = True


class PositionUpdate(OrganisationShortNameUpdate):
    rain_day_eligible: bool | None = None


class PositionRead(OrganisationRead):
    rain_day_eligible: bool
