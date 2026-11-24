import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class MembershipRoleCreate(BaseModel):
    role_id: uuid.UUID
    scope_type: Literal["company", "site", "department", "project"] = "company"
    site_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def validate_scope(self):
        targets = {
            "site": self.site_id,
            "department": self.department_id,
            "project": self.project_id,
        }
        expected = self.scope_type
        for scope, value in targets.items():
            if (scope == expected) != (value is not None):
                raise ValueError(
                    f"Exactly the {expected}_id must be supplied for this scope."
                    if scope == expected
                    else f"{scope}_id is not valid for {expected} scope."
                )
        return self


class MembershipRoleStatusUpdate(BaseModel):
    is_active: bool


class MembershipRoleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    membership_id: uuid.UUID
    role_id: uuid.UUID
    scope_type: str
    site_id: uuid.UUID | None
    department_id: uuid.UUID | None
    project_id: uuid.UUID | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
