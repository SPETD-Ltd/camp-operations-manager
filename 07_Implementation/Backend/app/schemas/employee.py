import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EmployeeCreate(BaseModel):
    company_id: uuid.UUID
    employee_number: str = Field(min_length=1, max_length=40)
    first_name: str = Field(min_length=1, max_length=100)
    middle_name: str | None = Field(default=None, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    preferred_name: str | None = Field(default=None, max_length=100)

    @field_validator("employee_number")
    @classmethod
    def normalize_employee_number(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("Employee number cannot be blank")
        return value

    @field_validator("first_name", "last_name")
    @classmethod
    def normalize_required_names(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be blank")
        return value

    @field_validator("middle_name", "preferred_name")
    @classmethod
    def normalize_optional_names(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class EmployeeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    employee_number: str
    first_name: str
    middle_name: str | None
    last_name: str
    preferred_name: str | None
    is_active: bool
