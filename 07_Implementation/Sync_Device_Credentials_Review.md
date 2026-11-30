# Camp Operations Manager — Sync Device Credential Review

Generated: 2026-11-24T20:27:05.232791+11:00

## Purpose

Independent technical and security review of the device credential implementation in the offline synchronisation foundation.

This package contains the current complete source files, database migration and tests. Review the implementation as it exists; do not assume that planned but unimplemented functionality is already present.

## Project status

- Current Git commit: `aca8b06`
- Git branch: `main`
- Working tree: `M app/api/sync.py
 M app/models/sync.py
 M app/schemas/sync.py
 M app/security.py
 M tests/test_sync.py
?? migrations/versions/4d8e2a6f91c3_add_sync_device_credentials.py
?? ../Backend_post_device_credentials_20261124.tar.gz`
- Latest full test result: 83 passed.
- Alembic model check: no new upgrade operations detected.
- Python compilation and `git diff --check`: passed.

## Architecture context

- The system is designed to work offline across geographically separate camps with unreliable connectivity.
- Both General Manager computers are intended to maintain complete local operational database replicas.
- Android devices receive only the operational data permitted by their roles.
- The central server remains authoritative for accepting and validating submitted changes.
- Local changes must survive application closure, network loss and failed transmission.
- Transmission is not acceptance. The server must validate authority, permissions, business rules and record state before accepting changes.
- Duplicate submissions must be idempotent. Important conflicting changes must be preserved for resolution rather than silently overwritten.
- Device credentials supplement normal user authentication; they do not replace it.

## Review scope

Please examine:

1. Cryptographic strength and handling of device credentials.
2. Registration, repeat registration and credential rotation.
3. Credential storage, verification and exposure risks.
4. Device revocation and company/membership isolation.
5. Authentication and authorisation enforcement.
6. Transaction handling, duplicate submissions and concurrency.
7. Audit events and sensitive-data leakage.
8. Missing tests, edge cases and security weaknesses.
9. Whether the implementation is a sound foundation for future download, acknowledgement and device-status endpoints.

Please distinguish confirmed vulnerabilities from suggestions, design preferences and future requirements. Do not recommend broad rewrites without a specific technical reason.

## Source files


### `app/api/sync.py`

```python
import secrets
import uuid

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import SyncChange, SyncDevice
from app.schemas.sync import (
    SyncChangeBatch,
    SyncChangeBatchReceipt,
    SyncChangeReceipt,
    SyncDeviceRead,
    SyncDeviceRegister,
    SyncDeviceRegistrationResponse,
)
from app.security import (
    CurrentAuth,
    get_current_auth,
    hash_sync_device_credential,
    verify_sync_device_credential,
)
from app.services.audit import record_audit_event


router = APIRouter(prefix="/sync", tags=["Synchronisation"])


@router.post(
    "/companies/{company_id}/devices",
    response_model=SyncDeviceRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_device(
    company_id: uuid.UUID,
    data: SyncDeviceRegister,
    response: Response,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    membership = require_company_permission(
        db, auth, company_id, "sync.connect"
    )

    device = db.scalar(
        select(SyncDevice).where(
            SyncDevice.company_id == company_id,
            SyncDevice.membership_id == membership.id,
            SyncDevice.installation_id == data.installation_id,
        )
    )

    if device is not None:
        if device.revoked_at is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This device registration has been revoked. "
                       "Register a new installation identity.",
            )
        if device.device_type != data.device_type:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A registered device cannot change its device type.",
            )
        device.device_name = data.device_name
        device.device_type = data.device_type
        device.platform = data.platform
        device.app_version = data.app_version
        issued_credential = None
        if device.device_token_hash is None:
            issued_credential = secrets.token_urlsafe(32)
            device.device_token_hash = hash_sync_device_credential(
                issued_credential
            )
            record_audit_event(
                db,
                actor_user_id=auth.user.id,
                company_id=company_id,
                action="sync.device_credential_issued",
                entity_type="sync_device",
                entity_id=device.id,
                details={"reason": "legacy_registration_upgrade"},
            )
        response.status_code = status.HTTP_200_OK
        db.commit()
        db.refresh(device)
        return SyncDeviceRegistrationResponse.model_validate(
            device
        ).model_copy(update={"device_credential": issued_credential})

    issued_credential = secrets.token_urlsafe(32)
    device = SyncDevice(
        company_id=company_id,
        membership_id=membership.id,
        installation_id=data.installation_id,
        device_name=data.device_name,
        device_type=data.device_type,
        platform=data.platform,
        app_version=data.app_version,
        device_token_hash=hash_sync_device_credential(issued_credential),
    )
    db.add(device)

    try:
        db.flush()
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=company_id,
            action="sync.device_registered",
            entity_type="sync_device",
            entity_id=device.id,
            details={
                "device_type": device.device_type,
                "device_name": device.device_name,
            },
        )
        db.commit()
        db.refresh(device)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Device registration already exists.",
        )
    except Exception:
        db.rollback()
        raise

    return SyncDeviceRegistrationResponse.model_validate(
        device
    ).model_copy(update={"device_credential": issued_credential})


@router.post(
    "/companies/{company_id}/devices/{device_id}/credential/rotate",
    response_model=SyncDeviceRegistrationResponse,
)
def rotate_device_credential(
    company_id: uuid.UUID,
    device_id: uuid.UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "sync.manage")

    device = db.scalar(
        select(SyncDevice).where(
            SyncDevice.id == device_id,
            SyncDevice.company_id == company_id,
        )
    )
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found.")
    if device.revoked_at is not None:
        raise HTTPException(
            status_code=409,
            detail="A revoked device cannot receive a new credential.",
        )

    issued_credential = secrets.token_urlsafe(32)
    device.device_token_hash = hash_sync_device_credential(
        issued_credential
    )
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="sync.device_credential_rotated",
        entity_type="sync_device",
        entity_id=device.id,
        details={"device_type": device.device_type},
    )
    db.commit()
    db.refresh(device)
    return SyncDeviceRegistrationResponse.model_validate(
        device
    ).model_copy(update={"device_credential": issued_credential})


@router.post(
    "/companies/{company_id}/devices/{device_id}/revoke",
    response_model=SyncDeviceRead,
)
def revoke_device(
    company_id: uuid.UUID,
    device_id: uuid.UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "sync.manage")

    device = db.scalar(
        select(SyncDevice).where(
            SyncDevice.id == device_id,
            SyncDevice.company_id == company_id,
        )
    )
    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found.",
        )

    if device.revoked_at is None:
        device.revoked_at = datetime.now(timezone.utc)
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=company_id,
            action="sync.device_revoked",
            entity_type="sync_device",
            entity_id=device.id,
            details={"device_type": device.device_type},
        )
        db.commit()
        db.refresh(device)

    return device


@router.post(
    "/devices/{device_id}/changes",
    response_model=SyncChangeBatchReceipt,
)
def receive_changes(
    device_id: uuid.UUID,
    data: SyncChangeBatch,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
    device_credential: str | None = Header(
        default=None,
        alias="X-Sync-Device-Token",
        min_length=32,
        max_length=128,
    ),
):
    device = db.scalar(
        select(SyncDevice).where(SyncDevice.id == device_id)
    )

    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found.",
        )

    membership = require_company_permission(
        db, auth, device.company_id, "sync.connect"
    )

    if (
        device.membership_id != membership.id
        or device.revoked_at is not None
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Device is not authorised for this account.",
        )

    if device_credential is None or not verify_sync_device_credential(
        device_credential, device.device_token_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid device credential is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    results = []

    try:
        for item in data.changes:
            existing = db.scalar(
                select(SyncChange).where(
                    SyncChange.device_id == device.id,
                    SyncChange.change_id == item.change_id,
                )
            )

            if existing is not None:
                same_submission = (
                    existing.company_id == device.company_id
                    and existing.actor_user_id == auth.user.id
                    and existing.entity_type == item.entity_type
                    and existing.entity_id == item.entity_id
                    and existing.operation_type == item.operation_type
                    and existing.occurred_at == item.occurred_at
                    and existing.base_revision == item.base_revision
                    and existing.payload == item.payload
                )
                if not same_submission:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=(
                            "A change ID was previously received with "
                            "different contents."
                        ),
                    )

                results.append(
                    SyncChangeReceipt(
                        change_id=existing.change_id,
                        server_change_id=existing.id,
                        status=existing.status,
                        received_at=existing.received_at,
                        duplicate=True,
                    )
                )
                continue

            change = SyncChange(
                company_id=device.company_id,
                device_id=device.id,
                change_id=item.change_id,
                actor_user_id=auth.user.id,
                entity_type=item.entity_type,
                entity_id=item.entity_id,
                operation_type=item.operation_type,
                occurred_at=item.occurred_at,
                base_revision=item.base_revision,
                payload=item.payload,
                status="received",
            )
            db.add(change)
            db.flush()

            results.append(
                SyncChangeReceipt(
                    change_id=change.change_id,
                    server_change_id=change.id,
                    status=change.status,
                    received_at=change.received_at,
                    duplicate=False,
                )
            )

        device.last_seen_at = datetime.now(timezone.utc)

        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=device.company_id,
            action="sync.changes_received",
            entity_type="sync_device",
            entity_id=device.id,
            details={
                "submitted_count": len(data.changes),
                "new_count": sum(not item.duplicate for item in results),
                "duplicate_count": sum(item.duplicate for item in results),
            },
        )
        db.commit()

    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A concurrent submission conflicted with this batch. "
                   "Retry the complete batch using the same change IDs.",
        )
    except Exception:
        db.rollback()
        raise

    return SyncChangeBatchReceipt(
        device_id=device.id,
        results=results,
    )

```

### `app/models/sync.py`

```python
import uuid

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SyncDevice(Base):
    __tablename__ = "sync_devices"
    __table_args__ = (
        ForeignKeyConstraint(
            ["membership_id", "company_id"],
            ["company_memberships.id", "company_memberships.company_id"],
            name="fk_sync_device_membership_company",
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "company_id", "membership_id", "installation_id",
            name="uq_sync_device_installation",
        ),
        UniqueConstraint(
            "id", "company_id",
            name="uq_sync_device_id_company",
        ),
        CheckConstraint(
            "device_type IN ('gm_desktop', 'android')",
            name="ck_sync_device_type",
        ),
        Index("ix_sync_devices_company", "company_id"),
        Index("ix_sync_devices_membership", "membership_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", name="fk_sync_devices_company", ondelete="CASCADE"),
        nullable=False,
    )
    membership_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, nullable=False
    )
    installation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, nullable=False
    )
    device_name: Mapped[str] = mapped_column(String(120), nullable=False)
    device_type: Mapped[str] = mapped_column(String(30), nullable=False)
    platform: Mapped[str | None] = mapped_column(String(80))
    app_version: Mapped[str | None] = mapped_column(String(40))
    device_token_hash: Mapped[str | None] = mapped_column(String(64))
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    last_seen_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )


class SyncChange(Base):
    __tablename__ = "sync_changes"
    __table_args__ = (
        ForeignKeyConstraint(
            ["device_id", "company_id"],
            ["sync_devices.id", "sync_devices.company_id"],
            name="fk_sync_change_device_company",
            ondelete="RESTRICT",
        ),
        UniqueConstraint(
            "device_id", "change_id",
            name="uq_sync_change_device_change",
        ),
        CheckConstraint(
            "status IN ('received', 'accepted', 'conflict', 'rejected')",
            name="ck_sync_change_status",
        ),
        CheckConstraint(
            "operation_type IN ('create', 'update', 'delete')",
            name="ck_sync_change_operation",
        ),
        CheckConstraint(
            "base_revision IS NULL OR base_revision >= 0",
            name="ck_sync_change_base_revision",
        ),
        Index(
            "ix_sync_changes_company_received",
            "company_id", "received_at",
        ),
        Index(
            "ix_sync_changes_company_entity",
            "company_id", "entity_type", "entity_id",
        ),
        Index(
            "ix_sync_changes_device_status",
            "device_id", "status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", name="fk_sync_changes_company", ondelete="CASCADE"),
        nullable=False,
    )
    device_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    change_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", name="fk_sync_changes_actor", ondelete="RESTRICT"),
        nullable=False,
    )
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    operation_type: Mapped[str] = mapped_column(String(20), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    base_revision: Mapped[int | None] = mapped_column(Integer)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="received"
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

```

### `app/schemas/sync.py`

```python
import json
import uuid

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class SyncDeviceRegister(BaseModel):
    model_config = ConfigDict(extra="forbid")

    installation_id: uuid.UUID
    device_name: str = Field(min_length=1, max_length=120)
    device_type: Literal["gm_desktop", "android"]
    platform: str | None = Field(default=None, max_length=80)
    app_version: str | None = Field(default=None, max_length=40)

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
    platform: str | None
    app_version: str | None
    registered_at: datetime
    last_seen_at: datetime | None
    revoked_at: datetime | None


class SyncDeviceRegistrationResponse(SyncDeviceRead):
    device_credential: str | None = None


class SyncChangeSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")

    change_id: uuid.UUID
    entity_type: str = Field(min_length=1, max_length=80)
    entity_id: uuid.UUID
    operation_type: Literal["create", "update", "delete"]
    occurred_at: datetime
    base_revision: int | None = Field(default=None, ge=0)
    payload: dict[str, Any]

    @field_validator("entity_type")
    @classmethod
    def normalize_entity_type(cls, value: str) -> str:
        value = value.strip().casefold()
        if not value or not all(
            char.isalnum() or char in "_." for char in value
        ):
            raise ValueError("Invalid entity type.")
        return value

    @field_validator("occurred_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("occurred_at must include a timezone.")
        return value

    @field_validator("payload")
    @classmethod
    def limit_payload_size(cls, value: dict[str, Any]) -> dict[str, Any]:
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

```

### `app/security.py`

```python
import hashlib
import hmac
import math
import os
import secrets
import uuid

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from pwdlib import PasswordHash
from sqlalchemy import case, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.auth import AuthSession, LoginRateLimit, User


password_hash = PasswordHash.recommended()

JWT_SECRET_KEY = os.environ["JWT_SECRET_KEY"]
if len(JWT_SECRET_KEY.encode()) < 32:
    raise RuntimeError("JWT_SECRET_KEY must contain at least 32 bytes.")

try:
    ACCESS_TOKEN_EXPIRE_MINUTES = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15")
    )
except ValueError as exc:
    raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES must be an integer.") from exc

if not 1 <= ACCESS_TOKEN_EXPIRE_MINUTES <= 1440:
    raise RuntimeError(
        "ACCESS_TOKEN_EXPIRE_MINUTES must be between 1 and 1440."
    )

JWT_ISSUER = "camp-operations-manager"
JWT_AUDIENCE = "camp-operations-manager-api"
JWT_ALGORITHM = "HS256"

RATE_WINDOW = timedelta(minutes=15)
RATE_BLOCK = timedelta(minutes=15)
IDENTIFIER_LIMIT = 10
IP_LIMIT = 60

_DUMMY_PASSWORD_HASH = password_hash.hash(secrets.token_urlsafe(32))
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class CurrentAuth:
    user: User
    session: AuthSession


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, stored_hash: str) -> bool:
    return password_hash.verify(password, stored_hash)


def hash_sync_device_credential(credential: str) -> str:
    return hashlib.sha256(credential.encode("utf-8")).hexdigest()


def verify_sync_device_credential(
    credential: str,
    stored_hash: str | None,
) -> bool:
    if not stored_hash:
        return False
    candidate_hash = hash_sync_device_credential(credential)
    return hmac.compare_digest(candidate_hash, stored_hash)


def login_rate_limit_key_hash(scope: str, value: str) -> str:
    normalized = value.strip().casefold()
    message = f"{scope}:{normalized}".encode()
    return hmac.new(
        JWT_SECRET_KEY.encode(),
        message,
        hashlib.sha256,
    ).hexdigest()


def _login_rate_keys(identifier: str, client_ip: str | None):
    keys = [
        (
            login_rate_limit_key_hash("identifier", identifier),
            IDENTIFIER_LIMIT,
        )
    ]
    if client_ip:
        keys.append(
            (login_rate_limit_key_hash("ip", client_ip), IP_LIMIT)
        )
    return keys


def ensure_login_not_rate_limited(
    db: Session,
    identifier: str,
    client_ip: str | None,
) -> None:
    keys = _login_rate_keys(identifier, client_ip)
    now = datetime.now(timezone.utc)
    key_hashes = [key_hash for key_hash, _ in keys]

    rows = db.scalars(
        select(LoginRateLimit).where(
            LoginRateLimit.key_hash.in_(key_hashes),
            LoginRateLimit.blocked_until.is_not(None),
            LoginRateLimit.blocked_until > now,
        )
    ).all()

    if rows:
        retry_seconds = max(
            math.ceil((row.blocked_until - now).total_seconds())
            for row in rows
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later.",
            headers={"Retry-After": str(max(1, retry_seconds))},
        )


def record_failed_login(
    db: Session,
    identifier: str,
    client_ip: str | None,
) -> None:
    now = datetime.now(timezone.utc)
    cutoff = now - RATE_WINDOW

    db.execute(
        delete(LoginRateLimit).where(
            (LoginRateLimit.blocked_until <= now)
            | (
                LoginRateLimit.blocked_until.is_(None)
                & (LoginRateLimit.window_started_at <= cutoff)
            )
        )
    )

    for key_hash, limit in _login_rate_keys(identifier, client_ip):
        expired_window = LoginRateLimit.window_started_at <= cutoff
        next_attempts = case(
            (expired_window, 1),
            else_=LoginRateLimit.attempts + 1,
        )
        next_blocked_until = case(
            (expired_window, None),
            (
                LoginRateLimit.attempts + 1 >= limit,
                now + RATE_BLOCK,
            ),
            else_=LoginRateLimit.blocked_until,
        )

        statement = insert(LoginRateLimit).values(
            key_hash=key_hash,
            window_started_at=now,
            attempts=1,
            blocked_until=None,
        )

        statement = statement.on_conflict_do_update(
            index_elements=[LoginRateLimit.key_hash],
            set_={
                "window_started_at": case(
                    (expired_window, now),
                    else_=LoginRateLimit.window_started_at,
                ),
                "attempts": next_attempts,
                "blocked_until": next_blocked_until,
            },
        )
        db.execute(statement)

    # Atomically count failures for an existing account.
    # An expired account lock starts a fresh attempt count.
    expired_lock = (
        User.locked_until.is_not(None)
        & (User.locked_until <= now)
    )
    next_account_attempts = case(
        (expired_lock, 1),
        else_=User.failed_login_attempts + 1,
    )
    next_account_lock = case(
        (expired_lock, None),
        (
            User.failed_login_attempts + 1 >= IDENTIFIER_LIMIT,
            now + RATE_BLOCK,
        ),
        else_=User.locked_until,
    )

    db.execute(
        update(User)
        .where(
            or_(
                func.lower(User.username) == identifier.strip().casefold(),
                func.lower(User.email) == identifier.strip().casefold(),
            )
        )
        .values(
            failed_login_attempts=next_account_attempts,
            locked_until=next_account_lock,
        )
    )


def create_access_token(user_id: uuid.UUID, token_jti: str):
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    payload = {
        "sub": str(user_id),
        "jti": token_jti,
        "iat": now,
        "exp": expires_at,
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
    }

    token = jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )
    return token, expires_at


def authenticate_user(
    db: Session,
    identifier: str,
    password: str,
) -> User | None:
    identifier = identifier.strip().casefold()

    statement = (
        select(User)
        .where(
            (func.lower(User.username) == identifier)
            | (func.lower(User.email) == identifier)
        )
        .limit(2)
    )
    matches = db.scalars(statement).all()

    if len(matches) != 1:
        verify_password(password, _DUMMY_PASSWORD_HASH)
        return None

    user = matches[0]
    password_valid = verify_password(password, user.password_hash)
    now = datetime.now(timezone.utc)

    if (
        not user.is_active
        or not password_valid
        or (
            user.locked_until is not None
            and user.locked_until > now
        )
    ):
        return None

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now
    return user


def get_current_auth(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> CurrentAuth:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required or session is no longer valid.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized

    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
            options={
                "require": ["exp", "iat", "sub", "jti", "iss", "aud"],
            },
        )
        user_id = uuid.UUID(payload["sub"])
        token_jti = payload["jti"]
        if not isinstance(token_jti, str) or not token_jti:
            raise ValueError("Invalid token identifier")
    except (InvalidTokenError, KeyError, TypeError, ValueError):
        raise unauthorized

    now = datetime.now(timezone.utc)

    auth_session = db.scalar(
        select(AuthSession).where(
            AuthSession.token_jti == token_jti,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > now,
        )
    )

    if auth_session is None or auth_session.user_id != user_id:
        raise unauthorized

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise unauthorized

    return CurrentAuth(user=user, session=auth_session)

```

### `app/authorization.py`

```python
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import Session

from app.models import (
    CompanyMembership,
    Employee,
    EmploymentAssignment,
    MembershipRole,
    Permission,
    Role,
    RolePermission,
)
from app.security import CurrentAuth


def require_company_permission(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    permission_code: str,
) -> CompanyMembership:
    """Require an active membership with company-wide permission."""

    membership = db.scalar(
        select(CompanyMembership).where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
        )
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found.",
        )

    permission_exists = db.scalar(
        select(Permission.id)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(MembershipRole, MembershipRole.role_id == RolePermission.role_id)
        .join(Role, Role.id == MembershipRole.role_id)
        .where(
            MembershipRole.membership_id == membership.id,
            MembershipRole.is_active.is_(True),
            MembershipRole.scope_type == "company",
            Role.company_id == membership.company_id,
            Role.is_system_role.is_(False),
            Permission.code == permission_code,
        )
        .limit(1)
    )

    if permission_exists is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action.",
        )

    return membership


def get_authorized_company_ids(
    db: Session,
    auth: CurrentAuth,
    permission_code: str,
) -> list[UUID]:
    """Return companies where the user has company-wide permission."""

    statement = (
        select(CompanyMembership.company_id)
        .join(
            MembershipRole,
            MembershipRole.membership_id == CompanyMembership.id,
        )
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(
            Role.company_id == CompanyMembership.company_id,
            Role.is_system_role.is_(False),
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.is_active.is_(True),
            MembershipRole.is_active.is_(True),
            MembershipRole.scope_type == "company",
            Permission.code == permission_code,
        )
        .distinct()
    )

    return list(db.scalars(statement).all())


def _employee_permission_statement(
    auth: CurrentAuth,
    permission_code: str,
    company_id: UUID | None = None,
):
    """Build a query limited to employees covered by the user's role scopes."""

    current_date = func.current_date()

    active_assignment = (
        select(EmploymentAssignment.id)
        .where(
            EmploymentAssignment.employee_id == Employee.id,
            EmploymentAssignment.company_id == Employee.company_id,
            EmploymentAssignment.start_date <= current_date,
            or_(
                EmploymentAssignment.end_date.is_(None),
                EmploymentAssignment.end_date >= current_date,
            ),
        )
    )

    site_assignment = exists(
        active_assignment.where(
            EmploymentAssignment.site_id == MembershipRole.site_id
        )
    )

    department_assignment = exists(
        active_assignment.where(
            EmploymentAssignment.department_id == MembershipRole.department_id
        )
    )

    project_assignment = exists(
        active_assignment.where(
            EmploymentAssignment.project_id == MembershipRole.project_id
        )
    )

    scope_matches_employee = or_(
        MembershipRole.scope_type == "company",
        and_(
            MembershipRole.scope_type == "site",
            site_assignment,
        ),
        and_(
            MembershipRole.scope_type == "department",
            department_assignment,
        ),
        and_(
            MembershipRole.scope_type == "project",
            project_assignment,
        ),
    )

    statement = (
        select(Employee)
        .join(
            CompanyMembership,
            CompanyMembership.company_id == Employee.company_id,
        )
        .join(
            MembershipRole,
            MembershipRole.membership_id == CompanyMembership.id,
        )
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.is_active.is_(True),
            Role.company_id == Employee.company_id,
            Role.is_system_role.is_(False),
            MembershipRole.is_active.is_(True),
            Permission.code == permission_code,
            scope_matches_employee,
        )
    )

    if company_id is not None:
        statement = statement.where(Employee.company_id == company_id)

    return statement.distinct()


def require_employee_company_permission(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    permission_code: str,
) -> CompanyMembership:
    """Require membership and the permission at any scope in that company."""

    membership = db.scalar(
        select(CompanyMembership).where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
        )
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found.",
        )

    permission_exists = db.scalar(
        select(Permission.id)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(MembershipRole, MembershipRole.role_id == RolePermission.role_id)
        .join(Role, Role.id == MembershipRole.role_id)
        .where(
            MembershipRole.membership_id == membership.id,
            MembershipRole.is_active.is_(True),
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
            Permission.code == permission_code,
        )
        .limit(1)
    )

    if permission_exists is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action.",
        )

    return membership


def get_authorized_employee_statement(
    auth: CurrentAuth,
    permission_code: str,
    company_id: UUID | None = None,
):
    """Return an employee query constrained by company and assignment scopes."""

    return _employee_permission_statement(
        auth,
        permission_code,
        company_id,
    )


def require_employee_permission(
    db: Session,
    auth: CurrentAuth,
    employee_id: UUID,
    permission_code: str,
) -> Employee:
    """Return an employee only if the user can access it at their assigned scope."""

    employee = db.scalar(
        _employee_permission_statement(auth, permission_code).where(
            Employee.id == employee_id
        ).limit(1)
    )

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found.",
        )

    return employee

```

### `app/services/audit.py`

```python
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.audit import AuditLog


_SENSITIVE_KEY_PARTS = (
    "password",
    "passwd",
    "token",
    "secret",
    "credential",
    "authorization",
    "cookie",
    "api_key",
    "private_key",
    "password_hash",
)


def _redact_sensitive_values(value: Any) -> Any:
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            key_text = str(key).casefold().replace("-", "_")
            if any(part in key_text for part in _SENSITIVE_KEY_PARTS):
                cleaned[str(key)] = "[REDACTED]"
            else:
                cleaned[str(key)] = _redact_sensitive_values(item)
        return cleaned

    if isinstance(value, (list, tuple)):
        return [_redact_sensitive_values(item) for item in value]

    return value


def record_audit_event(
    db: Session,
    *,
    actor_user_id: UUID | None,
    company_id: UUID | None,
    action: str,
    entity_type: str,
    entity_id: UUID | str | None = None,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuditLog:
    """Add an audit event to the current transaction; never commits it."""

    if not action.strip() or len(action) > 100:
        raise ValueError("Audit action must contain 1–100 characters.")

    if not entity_type.strip() or len(entity_type) > 100:
        raise ValueError("Audit entity type must contain 1–100 characters.")

    event = AuditLog(
        actor_user_id=actor_user_id,
        company_id=company_id,
        action=action.strip(),
        entity_type=entity_type.strip(),
        entity_id=str(entity_id) if entity_id is not None else None,
        details=_redact_sensitive_values(details) if details is not None else None,
        ip_address=ip_address,
        user_agent=user_agent[:500] if user_agent else None,
    )
    db.add(event)
    return event

```

### `app/models/__init__.py`

```python
from app.models.core import (
    Company,
    Department,
    Employee,
    EmploymentAssignment,
    Position,
    Project,
    Site,
)
from app.models.audit import AuditLog
from app.models.auth import (
    AuthSession,
    CompanyMembership,
    LoginRateLimit,
    MembershipRole,
    Permission,
    Role,
    RolePermission,
    User,
)

__all__ = [
    "Company",
    "Site",
    "Department",
    "Project",
    "Position",
    "Employee",
    "EmploymentAssignment",
    "User",
    "CompanyMembership",
    "Role",
    "Permission",
    "RolePermission",
    "MembershipRole",
    "AuthSession",
    "LoginRateLimit",
    "AuditLog",
    "SyncDevice",
    "SyncChange",
]

from app.models.sync import SyncChange, SyncDevice

```

### `migrations/versions/4d8e2a6f91c3_add_sync_device_credentials.py`

```python
"""Add hashed credentials to registered sync devices.

Revision ID: 4d8e2a6f91c3
Revises: c8f42a1d7b30
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "4d8e2a6f91c3"
down_revision: Union[str, Sequence[str], None] = "c8f42a1d7b30"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "sync_devices",
        sa.Column("device_token_hash", sa.String(length=64), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("sync_devices", "device_token_hash")

```

### `tests/test_sync.py`

```python
import uuid

from datetime import datetime, timezone

from sqlalchemy import select

from app.database import SessionLocal
from app.models import SyncChange, SyncDevice
from tests.test_api import api_context, client


def _register_device(context, installation_id=None):
    installation_id = installation_id or uuid.uuid4()
    response = client.post(
        f"/api/v1/sync/companies/{context['company']['id']}/devices",
        headers=context["headers"],
        json={
            "installation_id": str(installation_id),
            "device_name": "Test GM Computer",
            "device_type": "gm_desktop",
            "platform": "Linux",
            "app_version": "test",
        },
    )
    assert response.status_code == 201, response.text
    result = response.json()
    assert isinstance(result["device_credential"], str)
    assert len(result["device_credential"]) >= 32
    return result


def _device_headers(context, device):
    return {
        **context["headers"],
        "X-Sync-Device-Token": device["device_credential"],
    }


def _change(change_id=None):
    return {
        "change_id": str(change_id or uuid.uuid4()),
        "entity_type": "employee",
        "entity_id": str(uuid.uuid4()),
        "operation_type": "update",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "base_revision": 3,
        "payload": {"first_name": "Test"},
    }


def test_sync_device_registration_and_idempotency(api_context):
    device = _register_device(api_context)
    same = client.post(
        f"/api/v1/sync/companies/{api_context['company']['id']}/devices",
        headers=api_context["headers"],
        json={
            "installation_id": device["installation_id"],
            "device_name": "Renamed GM Computer",
            "device_type": "gm_desktop",
            "platform": "Linux",
            "app_version": "test",
        },
    )
    assert same.status_code == 200, same.text
    assert same.json()["id"] == device["id"]
    assert same.json()["device_name"] == "Renamed GM Computer"
    assert same.json()["device_credential"] is None


def test_sync_device_type_cannot_be_changed(api_context):
    device = _register_device(api_context)
    response = client.post(
        f"/api/v1/sync/companies/{api_context['company']['id']}/devices",
        headers=api_context["headers"],
        json={
            "installation_id": device["installation_id"],
            "device_name": "Test GM Computer",
            "device_type": "android",
            "platform": "Android",
            "app_version": "test",
        },
    )
    assert response.status_code == 409


def test_conflicting_batch_is_rolled_back_atomically(api_context):
    device = _register_device(api_context)
    url = f"/api/v1/sync/devices/{device['id']}/changes"

    original = _change()
    first = client.post(
        url, headers=_device_headers(api_context, device), json={"changes": [original]}
    )
    assert first.status_code == 200, first.text

    new_change = _change()
    altered_existing = dict(original)
    altered_existing["payload"] = {"first_name": "Changed"}

    response = client.post(
        url,
        headers=_device_headers(api_context, device),
        json={"changes": [new_change, altered_existing]},
    )
    assert response.status_code == 409

    with SessionLocal() as db:
        new_record = db.scalar(
            select(SyncChange).where(
                SyncChange.device_id == uuid.UUID(device["id"]),
                SyncChange.change_id == uuid.UUID(new_change["change_id"]),
            )
        )
        assert new_record is None


def test_sync_change_receipt_is_idempotent(api_context):
    device = _register_device(api_context)
    change = _change()
    url = f"/api/v1/sync/devices/{device['id']}/changes"

    first = client.post(
        url, headers=_device_headers(api_context, device), json={"changes": [change]}
    )
    assert first.status_code == 200, first.text
    assert first.json()["results"][0]["status"] == "received"
    assert first.json()["results"][0]["duplicate"] is False

    second = client.post(
        url, headers=_device_headers(api_context, device), json={"changes": [change]}
    )
    assert second.status_code == 200, second.text
    assert second.json()["results"][0]["duplicate"] is True
    assert (
        second.json()["results"][0]["server_change_id"]
        == first.json()["results"][0]["server_change_id"]
    )

    with SessionLocal() as db:
        records = db.scalars(
            select(SyncChange).where(
                SyncChange.device_id == uuid.UUID(device["id"]),
                SyncChange.change_id == uuid.UUID(change["change_id"]),
            )
        ).all()
        assert len(records) == 1
        assert records[0].status == "received"


def test_sync_change_id_cannot_be_reused_with_different_payload(api_context):
    device = _register_device(api_context)
    change = _change()
    url = f"/api/v1/sync/devices/{device['id']}/changes"

    first = client.post(
        url, headers=_device_headers(api_context, device), json={"changes": [change]}
    )
    assert first.status_code == 200, first.text

    altered = dict(change)
    altered["payload"] = {"first_name": "Different"}
    second = client.post(
        url,
        headers=_device_headers(api_context, device),
        json={"changes": [altered]},
    )
    assert second.status_code == 409


def test_revoked_device_cannot_submit_changes(api_context):
    device = _register_device(api_context)
    revoke = client.post(
        f"/api/v1/sync/companies/{api_context['company']['id']}"
        f"/devices/{device['id']}/revoke",
        headers=api_context["headers"],
    )
    assert revoke.status_code == 200, revoke.text
    assert revoke.json()["revoked_at"] is not None

    response = client.post(
        f"/api/v1/sync/devices/{device['id']}/changes",
        headers=api_context["headers"],
        json={"changes": [_change()]},
    )
    assert response.status_code == 403


def test_sync_changes_require_valid_device_credential(api_context):
    device = _register_device(api_context)
    url = f"/api/v1/sync/devices/{device['id']}/changes"
    payload = {"changes": [_change()]}

    missing = client.post(url, headers=api_context["headers"], json=payload)
    assert missing.status_code == 401

    invalid_headers = {
        **api_context["headers"],
        "X-Sync-Device-Token": "x" * 43,
    }
    invalid = client.post(url, headers=invalid_headers, json=payload)
    assert invalid.status_code == 401

    valid = client.post(
        url,
        headers=_device_headers(api_context, device),
        json=payload,
    )
    assert valid.status_code == 200, valid.text


def test_device_credential_rotation_invalidates_old_credential(api_context):
    device = _register_device(api_context)
    old_credential = device["device_credential"]

    rotation = client.post(
        f"/api/v1/sync/companies/{api_context['company']['id']}"
        f"/devices/{device['id']}/credential/rotate",
        headers=api_context["headers"],
    )
    assert rotation.status_code == 200, rotation.text
    new_credential = rotation.json()["device_credential"]
    assert new_credential
    assert new_credential != old_credential

    url = f"/api/v1/sync/devices/{device['id']}/changes"
    payload = {"changes": [_change()]}

    old_headers = {
        **api_context["headers"],
        "X-Sync-Device-Token": old_credential,
    }
    old_result = client.post(url, headers=old_headers, json=payload)
    assert old_result.status_code == 401

    new_headers = {
        **api_context["headers"],
        "X-Sync-Device-Token": new_credential,
    }
    new_result = client.post(url, headers=new_headers, json=payload)
    assert new_result.status_code == 200, new_result.text


def test_device_credential_is_stored_only_as_hash(api_context):
    device = _register_device(api_context)

    with SessionLocal() as db:
        stored = db.scalar(
            select(SyncDevice).where(
                SyncDevice.id == uuid.UUID(device["id"])
            )
        )
        assert stored is not None
        assert stored.device_token_hash is not None
        assert stored.device_token_hash != device["device_credential"]
        assert len(stored.device_token_hash) == 64

```
