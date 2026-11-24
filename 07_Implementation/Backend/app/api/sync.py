import uuid

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import CompanyMembership, SyncChange, SyncDevice
from app.schemas.sync import (
    SyncChangeBatch,
    SyncChangeBatchReceipt,
    SyncChangeReceipt,
    SyncDeviceRead,
    SyncDeviceRegister,
    SyncDeviceCredentialRotate,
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
    response_model=SyncDeviceRead,
    status_code=status.HTTP_201_CREATED,
)
def register_device(
    company_id: uuid.UUID,
    data: SyncDeviceRegister,
    response: Response,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    membership = require_company_permission(
        db, auth, company_id, "sync.connect"
    )

    device = db.scalar(
        select(SyncDevice)
        .where(
            SyncDevice.company_id == company_id,
            SyncDevice.membership_id == membership.id,
            SyncDevice.installation_id == data.installation_id,
        )
        .with_for_update()
    )

    if device is not None:
        if device.revoked_at is not None:
            raise HTTPException(
                status_code=409,
                detail="This device registration has been revoked. "
                       "Register a new installation identity.",
            )
        if device.device_type != data.device_type:
            raise HTTPException(
                status_code=409,
                detail="A registered device cannot change its device type.",
            )

        submitted_hash = hash_sync_device_credential(data.device_credential)

        if device.device_token_hash is not None:
            if not verify_sync_device_credential(
                data.device_credential, device.device_token_hash
            ):
                raise HTTPException(
                    status_code=409,
                    detail="This installation is already registered with "
                           "a different credential.",
                )
        else:
            raise HTTPException(
                status_code=409,
                detail="This older device registration requires an "
                       "administrator-led recovery before credentials "
                       "can be enrolled.",
            )

        device.device_name = data.device_name
        device.platform = data.platform
        device.app_version = data.app_version
        response.status_code = status.HTTP_200_OK
        db.commit()
        db.refresh(device)
        return device

    device = SyncDevice(
        company_id=company_id,
        membership_id=membership.id,
        installation_id=data.installation_id,
        device_name=data.device_name,
        device_type=data.device_type,
        platform=data.platform,
        app_version=data.app_version,
        device_token_hash=hash_sync_device_credential(data.device_credential),
        credential_version=0,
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
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(device)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Device registration already exists. Retry using the "
                   "same installation identity and credential.",
        )
    except Exception:
        db.rollback()
        raise

    return device


@router.post(
    "/companies/{company_id}/devices/{device_id}/credential/rotate",
    response_model=SyncDeviceRead,
)
def rotate_device_credential(
    company_id: uuid.UUID,
    device_id: uuid.UUID,
    data: SyncDeviceCredentialRotate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "sync.manage")

    device = db.scalar(
        select(SyncDevice)
        .where(
            SyncDevice.id == device_id,
            SyncDevice.company_id == company_id,
        )
        .with_for_update()
    )
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found.")
    if device.revoked_at is not None:
        raise HTTPException(
            status_code=409,
            detail="A revoked device cannot receive a new credential.",
        )

    new_hash = hash_sync_device_credential(data.new_credential)

    # A retry after a lost response is successful only when this exact
    # proposed credential is already current at the next version.
    if (
        device.device_token_hash == new_hash
        and device.credential_version == data.expected_version + 1
    ):
        return device

    if device.credential_version != data.expected_version:
        raise HTTPException(
            status_code=409,
            detail="Credential version has changed. Refresh device state "
                   "before attempting another rotation.",
        )

    if not verify_sync_device_credential(
        data.current_credential, device.device_token_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="The current device credential is invalid.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    device.device_token_hash = new_hash
    device.credential_version += 1

    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="sync.device_credential_rotated",
        entity_type="sync_device",
        entity_id=device.id,
        details={
            "device_type": device.device_type,
            "credential_version": device.credential_version,
        },
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    db.commit()
    db.refresh(device)
    return device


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
    request: Request,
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
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=device.company_id,
            action="sync.device_authentication_failed",
            entity_type="sync_device",
            entity_id=device.id,
            details={
                "reason": (
                    "missing_credential"
                    if device_credential is None
                    else "invalid_credential"
                ),
            },
            ip_address=request.client.host if request and request.client else None,
            user_agent=(
                request.headers.get("user-agent", "")[:500] or None
                if request else None
            ),
        )
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid device credential is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    results = []

    try:
        for item in data.changes:
            origin_user_id = item.origin_user_id or auth.user.id

            # Historical inactive memberships remain valid for attribution.
            # A user without membership in this company cannot be claimed.
            origin_membership = db.scalar(
                select(CompanyMembership.id).where(
                    CompanyMembership.user_id == origin_user_id,
                    CompanyMembership.company_id == device.company_id,
                )
            )
            if origin_membership is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="The change originator is not a member of this company.",
                )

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
                    and existing.origin_user_id == origin_user_id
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
                origin_user_id=origin_user_id,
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
