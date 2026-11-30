import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ReferenceCategoryCreate(BaseModel):
    code: str = Field(min_length=2, max_length=60, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
    name: str = Field(min_length=1, max_length=160)
    description: str | None = None
    owner_module: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z][A-Za-z0-9_-]*$")
    allow_custom_values: bool = True
    is_hierarchical: bool = False

    @field_validator("code")
    @classmethod
    def normalise_code(cls, value):
        return value.strip().upper()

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

    @field_validator("owner_module")
    @classmethod
    def normalise_owner_module(cls, value):
        return value.strip().lower()


class ReferenceCategoryActiveUpdate(BaseModel):
    is_active: bool


class ReferenceCategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    code: str
    name: str
    description: str | None
    owner_module: str
    allow_custom_values: bool
    is_hierarchical: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ReferenceItemCreate(BaseModel):
    code: str = Field(min_length=1, max_length=60, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
    display_name: str = Field(min_length=1, max_length=160)
    description: str | None = None
    parent_item_id: uuid.UUID | None = None
    effective_from: date = Field(default_factory=date.today)
    change_reason: str = Field(min_length=5, max_length=1000)

    @field_validator("code")
    @classmethod
    def normalise_code(cls, value):
        return value.strip().upper()

    @field_validator("display_name")
    @classmethod
    def clean_display_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Display name cannot be blank.")
        return value

    @field_validator("description")
    @classmethod
    def clean_description(cls, value):
        return value.strip() or None if value is not None else None

    @field_validator("change_reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if len(value) < 5:
            raise ValueError("A meaningful change reason is required.")
        return value


class ReferenceItemVersionCreate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = None
    parent_item_id: uuid.UUID | None = None
    effective_from: date
    is_active: bool | None = None
    change_reason: str = Field(min_length=5, max_length=1000)

    @field_validator("display_name")
    @classmethod
    def clean_display_name(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Display name cannot be blank.")
        return value

    @field_validator("description")
    @classmethod
    def clean_description(cls, value):
        return value.strip() or None if value is not None else None

    @field_validator("change_reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if len(value) < 5:
            raise ValueError("A meaningful change reason is required.")
        return value

    @model_validator(mode="after")
    def require_change(self):
        if not any(
            field in self.model_fields_set
            for field in ("display_name", "description", "parent_item_id", "is_active")
        ):
            raise ValueError("A version must change at least one reference value attribute.")
        return self


class ReferenceItemVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    category_id: uuid.UUID
    item_id: uuid.UUID
    version_number: int
    display_name: str
    description: str | None
    parent_item_id: uuid.UUID | None
    effective_from: date
    is_active: bool
    change_reason: str
    created_by_user_id: uuid.UUID
    created_at: datetime


class ReferenceItemRead(BaseModel):
    id: uuid.UUID
    company_id: uuid.UUID
    category_id: uuid.UUID
    code: str
    created_by_user_id: uuid.UUID
    created_at: datetime
    current_version: ReferenceItemVersionRead | None
