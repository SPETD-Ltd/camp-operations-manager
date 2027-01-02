import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


Confidentiality = Literal["general", "internal", "confidential", "restricted"]
DocumentStatus = Literal["active", "archived", "withdrawn"]


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=20000)
    category_id: uuid.UUID | None = None
    category_item_id: uuid.UUID | None = None
    confidentiality: Confidentiality = "internal"
    classification_reason: str | None = Field(default=None, max_length=5000)
    original_filename: str = Field(min_length=1, max_length=255)
    change_reason: str = Field(min_length=1, max_length=5000)
    captured_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Document title cannot be blank.")
        return value

    @field_validator("description", "classification_reason", "change_reason")
    @classmethod
    def clean_optional_text(cls, value):
        return value.strip() or None if value is not None else None

    @field_validator("change_reason")
    @classmethod
    def require_change_reason(cls, value):
        if not value:
            raise ValueError("A version change reason is required.")
        return value

    @field_validator("original_filename")
    @classmethod
    def clean_filename(cls, value):
        value = value.strip()
        if (
            not value
            or "/" in value
            or "\\" in value
            or any(ord(character) < 32 for character in value)
        ):
            raise ValueError("Use a filename without paths or control characters.")
        return value


class DocumentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=20000)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Document title cannot be blank.")
        return value

    @field_validator("description")
    @classmethod
    def clean_description(cls, value):
        return value.strip() or None if value is not None else None


class DocumentClassificationUpdate(BaseModel):
    confidentiality: Confidentiality
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A classification change reason is required.")
        return value


class DocumentArchive(BaseModel):
    status: Literal["archived", "withdrawn"]
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("An archive or withdrawal reason is required.")
        return value


class DocumentVersionCreate(BaseModel):
    original_filename: str = Field(min_length=1, max_length=255)
    change_reason: str = Field(min_length=1, max_length=5000)
    captured_at: datetime | None = None

    @field_validator("original_filename")
    @classmethod
    def clean_filename(cls, value):
        value = value.strip()
        if (
            not value
            or "/" in value
            or "\\" in value
            or any(ord(character) < 32 for character in value)
        ):
            raise ValueError("Use a filename without paths or control characters.")
        return value

    @field_validator("change_reason")
    @classmethod
    def clean_change_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A version change reason is required.")
        return value


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    title: str
    description: str | None
    category_id: uuid.UUID | None
    category_item_id: uuid.UUID | None
    confidentiality: Confidentiality
    status: DocumentStatus
    created_by_user_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class DocumentVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    document_id: uuid.UUID
    version_number: int
    original_filename: str
    mime_type: str | None
    file_size_bytes: int | None
    sha256_checksum: str | None
    upload_status: str
    captured_at: datetime | None
    uploaded_at: datetime | None
    change_reason: str | None
    created_by_user_id: uuid.UUID | None
    uploaded_by_user_id: uuid.UUID | None
    created_at: datetime



AttachmentPurpose = Literal[
    "project_evidence",
    "task_evidence",
    "inspection_evidence",
    "delivery_evidence",
    "completion_evidence",
    "permit",
    "work_instruction",
    "reference_material",
    "incident_evidence",
    "investigation_evidence",
    "corrective_action_evidence",
]


class DocumentAttachmentCreate(BaseModel):
    document_version_id: uuid.UUID
    target_record_type: Literal["project", "operational_task", "safety_incident"]
    target_record_id: uuid.UUID
    attachment_purpose: AttachmentPurpose


class DocumentAttachmentDetach(BaseModel):
    reason: str = Field(min_length=1, max_length=5000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("A detachment reason is required.")
        return value


class DocumentAttachmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    document_id: uuid.UUID
    document_version_id: uuid.UUID | None
    target_record_type: Literal["project", "operational_task", "safety_incident"]
    target_record_id: uuid.UUID
    attachment_purpose: AttachmentPurpose
    attached_at: datetime
    detached_at: datetime | None


class DocumentUploadSessionCreate(BaseModel):
    expected_size_bytes: int = Field(ge=1, le=1_073_741_824)
    expected_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    model_config = ConfigDict(extra="forbid")


class DocumentUploadSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    document_id: uuid.UUID
    document_version_id: uuid.UUID
    status: Literal[
        "open", "assembling", "quarantined", "verified", "failed", "expired"
    ]
    expected_size_bytes: int
    expected_sha256: str | None
    max_chunk_size_bytes: int
    received_size_bytes: int
    next_chunk_number: int
    expires_at: datetime
    quarantined_at: datetime | None
    created_at: datetime
