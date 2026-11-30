import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


LocationRelationship = Literal[
    "main_work_site",
    "material_storage",
    "access_route",
    "supporting_facility",
    "secondary_work_area",
]


class ProjectLocationCreate(BaseModel):
    code: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=5000)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90, max_digits=9, decimal_places=6)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180, max_digits=9, decimal_places=6)
    site_id: uuid.UUID | None = None
    physical_description: str | None = Field(default=None, max_length=5000)
    access_roads: str | None = Field(default=None, max_length=5000)
    landmarks: str | None = Field(default=None, max_length=5000)

    @field_validator("code")
    @classmethod
    def clean_code(cls, value):
        value = value.strip().upper()
        if not value:
            raise ValueError("Location code cannot be blank.")
        return value

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Location name cannot be blank.")
        return value

    @field_validator(
        "description", "physical_description", "access_roads", "landmarks"
    )
    @classmethod
    def clean_text(cls, value):
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def coordinate_pair(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Latitude and longitude must be provided together.")
        return self


class ProjectLocationUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=30)
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=5000)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90, max_digits=9, decimal_places=6)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180, max_digits=9, decimal_places=6)
    site_id: uuid.UUID | None = None
    physical_description: str | None = Field(default=None, max_length=5000)
    access_roads: str | None = Field(default=None, max_length=5000)
    landmarks: str | None = Field(default=None, max_length=5000)
    is_active: bool | None = None

    @field_validator("code")
    @classmethod
    def clean_code(cls, value):
        if value is None:
            return None
        value = value.strip().upper()
        if not value:
            raise ValueError("Location code cannot be blank.")
        return value

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Location name cannot be blank.")
        return value

    @field_validator(
        "description", "physical_description", "access_roads", "landmarks"
    )
    @classmethod
    def clean_text(cls, value):
        return value.strip() or None if value is not None else None


class ProjectLocationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    code: str
    name: str
    description: str | None
    latitude: Decimal | None
    longitude: Decimal | None
    site_id: uuid.UUID | None
    physical_description: str | None
    access_roads: str | None
    landmarks: str | None
    is_active: bool
    recorded_by_user_id: uuid.UUID
    verified_by_user_id: uuid.UUID | None
    verified_at: datetime | None


class ProjectLocationAssignmentCreate(BaseModel):
    location_id: uuid.UUID
    relationship_type: LocationRelationship
    start_date: date
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value):
        return value.strip() or None if value is not None else None


class ProjectLocationAssignmentEnd(BaseModel):
    end_date: date


class ProjectLocationAssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    project_id: uuid.UUID
    location_id: uuid.UUID
    relationship_type: str
    start_date: date
    end_date: date | None
    assigned_by_user_id: uuid.UUID
    notes: str | None
    location: ProjectLocationRead
