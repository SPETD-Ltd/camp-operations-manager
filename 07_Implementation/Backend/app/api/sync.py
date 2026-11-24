import uuid

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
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
)
from app.security import CurrentAuth, get_current_auth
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
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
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
