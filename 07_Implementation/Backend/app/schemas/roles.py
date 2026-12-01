import uuid

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RoleCreate(BaseModel):
    code: str = Field(min_length=2, max_length=60)
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    permission_codes: list[str] = Field(default_factory=list, max_length=512)

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        value = value.strip().casefold()
        if not value or not value[0].isalpha():
            raise ValueError("Role code must start with a letter.")
        if not all(c.isalnum() or c == "_" for c in value):
            raise ValueError("Role code may contain only letters, numbers and underscores.")
        return value

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Role name cannot be blank.")
        return value

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("permission_codes")
    @classmethod
    def normalize_permissions(cls, value: list[str]) -> list[str]:
        normalized = [item.strip().casefold() for item in value]
        if any(not item for item in normalized):
            raise ValueError("Permission codes cannot be blank.")
        if len(normalized) != len(set(normalized)):
            raise ValueError("Permission codes must be unique.")
        return normalized


class RoleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    permission_codes: list[str] | None = Field(default=None, max_length=512)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Role name cannot be blank.")
        return value

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("permission_codes")
    @classmethod
    def normalize_permissions(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        normalized = [item.strip().casefold() for item in value]
        if any(not item for item in normalized):
            raise ValueError("Permission codes cannot be blank.")
        if len(normalized) != len(set(normalized)):
            raise ValueError("Permission codes must be unique.")
        return normalized


class RoleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    code: str
    name: str
    description: str | None
    permission_codes: list[str]
    template_code: str | None
    template_version: str | None
    created_at: datetime
    updated_at: datetime


class PermissionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
    description: str | None
