import json
import uuid

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.sync_policy import get_sync_entity_policy, validate_sync_payload


class SyncDeviceRegister(BaseModel):
    model_config = ConfigDict(extra="forbid")

    installation_id: uuid.UUID
    device_name: str = Field(min_length=1, max_length=120)
    device_type: Literal["gm_desktop", "android"]
    platform: str | None = Field(default=None, max_length=80)
    app_version: str | None = Field(default=None, max_length=40)
    device_credential: str = Field(min_length=32, max_length=128)

    @field_validator("device_name")
    @classmethod
    def normalize_device_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Device name cannot be blank.")
        return value


class SyncDeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    company_id: uuid.UUID
    installation_id: uuid.UUID
    device_name: str
    device_type: str
    credential_version: int
    platform: str | None
    app_version: str | None
    registered_at: datetime
    last_seen_at: datetime | None
    revoked_at: datetime | None
    last_delivered_revision: int
    last_acknowledged_revision: int


class SyncDeviceCredentialRotate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_credential: str = Field(min_length=32, max_length=128)
    new_credential: str = Field(min_length=32, max_length=128)
    expected_version: int = Field(ge=0)

    @model_validator(mode="after")
    def credentials_must_differ(self):
        if self.current_credential == self.new_credential:
            raise ValueError("The new credential must differ from the current credential.")
        return self


def _contains_null_character(value: Any) -> bool:
    if isinstance(value, str):
        return "\x00" in value
    if isinstance(value, dict):
        return any(
            _contains_null_character(key) or _contains_null_character(item)
            for key, item in value.items()
        )
    if isinstance(value, list):
        return any(_contains_null_character(item) for item in value)
    return False


class SyncChangeSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")

    change_id: uuid.UUID
    entity_type: str = Field(min_length=1, max_length=80)
    entity_id: uuid.UUID
    operation_type: Literal["create", "update", "delete"]
    occurred_at: datetime
    base_revision: int | None = Field(default=None, ge=0)
    # Optional for compatibility with clients that predate origin attribution.
    origin_user_id: uuid.UUID | None = None
    payload: dict[str, Any]

    @field_validator("entity_type")
    @classmethod
    def normalize_entity_type(cls, value: str) -> str:
        value = value.strip().casefold()
        try:
            get_sync_entity_policy(value)
        except ValueError as exc:
            raise ValueError(str(exc)) from exc
        return value

    @field_validator("occurred_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("occurred_at must include a timezone.")
        return value

    @model_validator(mode="after")
    def validate_registered_payload(self):
        try:
            validate_sync_payload(
                self.entity_type, self.operation_type, self.payload
            )
        except ValueError as exc:
            raise ValueError(str(exc)) from exc
        return self

    @field_validator("payload")
    @classmethod
    def limit_payload_size(cls, value: dict[str, Any]) -> dict[str, Any]:
        if _contains_null_character(value):
            raise ValueError("Payload cannot contain null characters.")
        try:
            size = len(json.dumps(value, separators=(",", ":"), allow_nan=False).encode("utf-8"))
        except (TypeError, ValueError) as exc:
            raise ValueError("Payload must contain valid JSON data.") from exc
        if size > 262144:
            raise ValueError("Payload exceeds the 256 KB limit.")
        return value


class SyncChangeBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    changes: list[SyncChangeSubmission] = Field(
        min_length=1, max_length=100
    )

    @model_validator(mode="after")
    def validate_unique_change_ids(self):
        change_ids = [change.change_id for change in self.changes]
        if len(change_ids) != len(set(change_ids)):
            raise ValueError("A batch cannot contain duplicate change IDs.")
        return self

    @model_validator(mode="after")
    def limit_total_payload_size(self):
        total_size = sum(
            len(json.dumps(
                change.payload,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("utf-8"))
            for change in self.changes
        )
        if total_size > 1_048_576:
            raise ValueError("Combined batch payload exceeds the 1 MB limit.")
        return self


class SyncChangeReceipt(BaseModel):
    change_id: uuid.UUID
    server_change_id: uuid.UUID
    status: str
    received_at: datetime
    duplicate: bool


class SyncChangeBatchReceipt(BaseModel):
    device_id: uuid.UUID
    results: list[SyncChangeReceipt]


class SyncOutboxEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_revision: int
    entity_type: str
    entity_id: uuid.UUID
    entity_revision: int
    operation_type: str
    is_tombstone: bool
    schema_version: int
    payload: dict[str, Any]
    actor_user_id: uuid.UUID | None
    origin_device_id: uuid.UUID | None
    source_change_id: uuid.UUID | None
    occurred_at: datetime
    recorded_at: datetime


class SyncChangePullRead(BaseModel):
    device_id: uuid.UUID
    after_revision: int
    through_revision: int
    has_more: bool
    changes: list[SyncOutboxEventRead]


class SyncChangeAcknowledgeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    through_revision: int = Field(ge=0)


class SyncChangeAcknowledgeRead(BaseModel):
    device_id: uuid.UUID
    last_delivered_revision: int
    last_acknowledged_revision: int


class SyncDeviceDeltaEntryRead(BaseModel):
    delivery_sequence: int
    company_revision: int
    entity_type: str
    entity_id: uuid.UUID
    entity_revision: int
    operation_type: str
    schema_version: int
    payload: dict[str, Any]
    issued_at: datetime


class SyncDeviceDeltaPullRead(BaseModel):
    device_id: uuid.UUID
    policy_epoch: int
    after_sequence: int
    through_sequence: int
    scanned_through_revision: int
    has_more: bool
    snapshot_required: bool
    changes: list[SyncDeviceDeltaEntryRead]


class SyncDeviceDeltaAcknowledgeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    policy_epoch: int = Field(ge=1)
    through_sequence: int = Field(ge=0)


class SyncDeviceDeltaAcknowledgeRead(BaseModel):
    device_id: uuid.UUID
    policy_epoch: int
    last_acknowledged_sequence: int
    next_delivery_sequence: int
    snapshot_required: bool


class SyncDeviceSnapshotRead(BaseModel):
    snapshot_id: uuid.UUID
    company_id: uuid.UUID
    device_id: uuid.UUID
    snapshot_revision: int
    policy_epoch: int
    item_count: int
    manifest_sha256: str
    page_size: int
    created_at: datetime
    expires_at: datetime


class SyncDeviceSnapshotItemRead(BaseModel):
    ordinal: int
    entity_type: str
    schema_version: int
    entity_revision: int
    entity_id: uuid.UUID
    payload: dict[str, Any]


class SyncDeviceSnapshotPageRead(BaseModel):
    snapshot_id: uuid.UUID
    snapshot_revision: int
    item_count: int
    manifest_sha256: str
    offset: int
    next_offset: int | None
    page_size: int
    items: list[SyncDeviceSnapshotItemRead]


class SyncDeviceSnapshotAcknowledgeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_count: int = Field(ge=0, le=100_000)
    manifest_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class SyncDeviceSnapshotAcknowledgeRead(BaseModel):
    snapshot_id: uuid.UUID
    snapshot_revision: int
    acknowledged: bool
    snapshot_required: bool
