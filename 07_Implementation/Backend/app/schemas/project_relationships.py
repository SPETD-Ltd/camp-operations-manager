import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


ProjectSiteRelationship = Literal["primary", "supporting"]
ProjectDepartmentRelationship = Literal["responsible", "supporting"]


class ProjectSiteAssignmentCreate(BaseModel):
    site_id: uuid.UUID
    relationship_type: ProjectSiteRelationship
    start_date: date
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value):
        return value.strip() or None if value is not None else None


class ProjectDepartmentAssignmentCreate(BaseModel):
    department_id: uuid.UUID
    relationship_type: ProjectDepartmentRelationship
    start_date: date
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value):
        return value.strip() or None if value is not None else None


class ProjectRelationshipEnd(BaseModel):
    end_date: date


class SiteSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    code: str
    name: str
    description: str | None
    is_active: bool


class DepartmentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    code: str
    name: str
    description: str | None
    is_active: bool


class ProjectSiteAssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    site_id: uuid.UUID
    relationship_type: str
    start_date: date
    end_date: date | None
    assigned_by_user_id: uuid.UUID
    notes: str | None
    site: SiteSummary


class ProjectDepartmentAssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    department_id: uuid.UUID
    relationship_type: str
    start_date: date
    end_date: date | None
    assigned_by_user_id: uuid.UUID
    notes: str | None
    department: DepartmentSummary
