import uuid

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.models import SyncAuthAuditThrottle, SyncDevice
from app.security import (
    CurrentAuth,
    verify_sync_device_credential,
)
from app.services.audit import record_audit_event
from app.request_context import get_client_ip


def authenticate_sync_device(
    db: Session,
    auth: CurrentAuth,
    device_id: uuid.UUID,
    device_credential: str | None,
    request: Request,
) -> SyncDevice:
    device_company_id = db.scalar(
        select(SyncDevice.company_id).where(SyncDevice.id == device_id)
    )
    if device_company_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found.",
        )

    try:
        membership = require_company_permission(
            db, auth, device_company_id, "sync.connect"
        )
    except HTTPException as exc:
        if exc.status_code in {
            status.HTTP_403_FORBIDDEN,
            status.HTTP_404_NOT_FOUND,
        }:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Device not found.",
            ) from exc
        raise

    # Acquire the mutation lock only after company authorisation succeeds.
    device = db.scalar(
        select(SyncDevice)
        .where(
            SyncDevice.id == device_id,
            SyncDevice.company_id == device_company_id,
        )
        .with_for_update()
    )
    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found.",
        )

    if (
        device.membership_id != membership.id
        or device.revoked_at is not None
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found.",
        )

    if device_credential is None or not verify_sync_device_credential(
        device_credential, device.device_token_hash
    ):
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(minutes=15)
        throttle = SyncAuthAuditThrottle.__table__

        statement = insert(throttle).values(
            device_id=device.id,
            last_audit_at=now,
        )
        statement = statement.on_conflict_do_update(
            index_elements=[throttle.c.device_id],
            set_={"last_audit_at": now},
            where=throttle.c.last_audit_at <= cutoff,
        ).returning(throttle.c.device_id)

        should_audit = db.execute(statement).scalar_one_or_none()

        if should_audit is not None:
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
                ip_address=get_client_ip(request),
                user_agent=request.headers.get("user-agent", "")[:500] or None,
            )

        db.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid device credential is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return device
