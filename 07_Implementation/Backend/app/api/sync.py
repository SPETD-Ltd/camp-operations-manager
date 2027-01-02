import uuid
from functools import wraps

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    CompanyMembership,
    SyncChange,
    SyncDevice,
    SyncDeviceDeliveryState,
    SyncDeviceDeliveryEntry,
    SyncDeviceSnapshot,
    SyncDeviceSnapshotItem,
    SyncOutboxEvent,
)
from app.schemas.sync import (
    SyncChangeBatch,
    SyncChangeBatchReceipt,
    SyncChangeReceipt,
    SyncDeviceRead,
    SyncDeviceRegister,
    SyncDeviceCredentialRotate,
    SyncChangePullRead,
    SyncOutboxEventRead,
    SyncChangeAcknowledgeRequest,
    SyncChangeAcknowledgeRead,
    SyncDeviceDeltaPullRead,
    SyncDeviceDeltaAcknowledgeRequest,
    SyncDeviceDeltaAcknowledgeRead,
    SyncDeviceSnapshotRead,
    SyncDeviceSnapshotPageRead,
    SyncDeviceSnapshotAcknowledgeRequest,
    SyncDeviceSnapshotAcknowledgeRead,
)
from app.security import (
    CurrentAuth,
    get_current_auth,
    hash_sync_device_credential,
    verify_sync_device_credential,
    revalidate_current_auth,
)
from app.services.audit import record_audit_event
from app.services.sync_auth import authenticate_sync_device
from app.services.sync_delivery import (
    build_task_assignment_history_serialization_context,
    build_task_contributor_serialization_context,
    build_task_workforce_requirement_serialization_context,
    resolve_sync_entity,
    serialize_sync_entity,
)
from app.services.sync_delivery_ledger import (
    acknowledge_device_delivery,
    begin_consistent_sync_snapshot_transaction,
    get_or_refresh_device_delivery_state,
    list_pending_device_deliveries,
    scan_android_device_outbox,
    require_current_gm_snapshot_entitlement,
    validate_device_scope_manifest_if_date_changed,
)
from app.services.sync_snapshot import (
    SNAPSHOT_PAGE_MAX_ITEMS,
    acknowledge_device_snapshot,
    list_device_snapshot_page,
    stage_device_snapshot,
    acknowledge_gm_device_snapshot,
    list_gm_device_snapshot_page,
    stage_gm_device_snapshot,
)
from app.request_context import get_client_ip
from app.sync_policy import SYNC_ENTITY_POLICIES


router = APIRouter(prefix="/sync", tags=["Synchronisation"])


def _require_android_entity_delivery_enabled(db: Session, capability: str) -> None:
    if not any(policy.android_enabled for policy in SYNC_ENTITY_POLICIES.values()):
        db.rollback()
        raise HTTPException(
            status_code=403,
            detail=f"Android {capability} is not enabled yet.",
        )



def _sync_marker_timestamp_matches(marker_value: object, stored_value: datetime) -> bool:
    """Compare timestamp markers by UTC instant, independent of ISO formatting."""
    if not isinstance(marker_value, str) or not isinstance(stored_value, datetime):
        return False
    try:
        parsed_value = datetime.fromisoformat(marker_value)
    except ValueError:
        return False
    if parsed_value.tzinfo is None or stored_value.tzinfo is None:
        return False
    return parsed_value.astimezone(timezone.utc) == stored_value.astimezone(timezone.utc)


def _begin_device_transaction(
    *,
    db: Session,
    auth: CurrentAuth,
    device_id: uuid.UUID,
    device_credential: str | None,
    request: Request,
) -> tuple[CurrentAuth, SyncDevice]:
    """Revalidate bearer and device credentials inside a fresh MVCC snapshot."""
    if db.new or db.dirty or db.deleted:
        raise RuntimeError("Cannot restart a sync snapshot transaction with pending ORM writes.")
    user_id = auth.user.id
    auth_session_id = auth.session.id
    db.rollback()
    begin_consistent_sync_snapshot_transaction(db)
    current_auth = revalidate_current_auth(
        db, user_id=user_id, auth_session_id=auth_session_id
    )
    device = authenticate_sync_device(
        db=db,
        auth=current_auth,
        device_id=device_id,
        device_credential=device_credential,
        request=request,
    )
    return current_auth, device


def _is_postgres_serialization_failure(error: DBAPIError) -> bool:
    original = error.orig
    diagnostic = getattr(original, "diag", None)
    return (
        getattr(original, "sqlstate", None) == "40001"
        or getattr(original, "pgcode", None) == "40001"
        or getattr(diagnostic, "sqlstate", None) == "40001"
    )


def _retry_sync_snapshot_serialization(operation):
    """Retry one complete snapshot request after a PostgreSQL 40001 conflict."""
    @wraps(operation)
    def wrapped(*args, **kwargs):
        db = kwargs.get("db")
        for attempt in range(2):
            try:
                return operation(*args, **kwargs)
            except DBAPIError as error:
                if not _is_postgres_serialization_failure(error):
                    raise
                if db is not None:
                    db.rollback()
                if attempt == 1:
                    raise HTTPException(
                        status_code=503,
                        detail=(
                            "Snapshot processing conflicted with concurrent device "
                            "activity. Retry the request."
                        ),
                    ) from error
        raise RuntimeError("Snapshot retry loop exited unexpectedly.")

    return wrapped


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

        previous_metadata = {
            "device_name": device.device_name,
            "platform": device.platform,
            "app_version": device.app_version,
        }
        updated_metadata = {
            "device_name": data.device_name,
            "platform": data.platform,
            "app_version": data.app_version,
        }
        changed_fields = sorted(
            key for key in previous_metadata
            if previous_metadata[key] != updated_metadata[key]
        )

        if changed_fields:
            device.device_name = data.device_name
            device.platform = data.platform
            device.app_version = data.app_version

            record_audit_event(
                db,
                actor_user_id=auth.user.id,
                company_id=company_id,
                action="sync.device_updated",
                entity_type="sync_device",
                entity_id=device.id,
                details={
                    "changed_fields": changed_fields,
                    "before": {
                        key: previous_metadata[key]
                        for key in changed_fields
                    },
                    "after": {
                        key: updated_metadata[key]
                        for key in changed_fields
                    },
                },
                ip_address=get_client_ip(request),
                user_agent=request.headers.get("user-agent", "")[:500] or None,
            )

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
            ip_address=get_client_ip(request),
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

    # Equal current/proposed values are permitted only for the exact retry
    # above, after the server has already committed this rotation.
    if data.current_credential == data.new_credential:
        raise HTTPException(
            status_code=422,
            detail="The new credential must differ from the current credential.",
        )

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
        ip_address=get_client_ip(request),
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
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:500] or None,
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
    device = authenticate_sync_device(
        db=db,
        auth=auth,
        device_id=device_id,
        device_credential=device_credential,
        request=request,
    )
    if device.device_type != "gm_desktop":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inbound change submission is not enabled for Android devices.",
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
                "changes": [
                    {
                        "change_id": str(item.change_id),
                        "server_change_id": str(result.server_change_id),
                        "origin_user_id": str(
                            item.origin_user_id or auth.user.id
                        ),
                        "entity_type": item.entity_type,
                        "entity_id": item.entity_id,
                        "operation_type": item.operation_type,
                        "duplicate": result.duplicate,
                    }
                    for item, result in zip(data.changes, results)
                ],
            },
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:500] or None,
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


def _gm_installed_task_ids(
    db: Session, *, device: SyncDevice
) -> set[uuid.UUID]:
    """Load the acknowledged GM replica's Task identity manifest once per page."""
    snapshot = db.scalar(
        select(SyncDeviceSnapshot)
        .where(
            SyncDeviceSnapshot.device_id == device.id,
            SyncDeviceSnapshot.company_id == device.company_id,
            SyncDeviceSnapshot.status == "acknowledged",
        )
        .order_by(
            SyncDeviceSnapshot.snapshot_revision.desc(),
            SyncDeviceSnapshot.created_at.desc(),
        )
        .limit(1)
    )
    if (
        snapshot is None
        or snapshot.snapshot_revision > device.last_acknowledged_revision
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An acknowledged GM snapshot is required before Task child delivery.",
        )

    installed_ids = set(
        db.scalars(
            select(SyncDeviceSnapshotItem.entity_id).where(
                SyncDeviceSnapshotItem.snapshot_id == snapshot.id,
                SyncDeviceSnapshotItem.entity_type == "task",
            )
        ).all()
    )
    # Task roots created after the snapshot become installed only when their
    # contiguous create event has been acknowledged by this device.
    installed_ids.update(
        db.scalars(
            select(SyncOutboxEvent.entity_id).where(
                SyncOutboxEvent.company_id == device.company_id,
                SyncOutboxEvent.entity_type == "task",
                SyncOutboxEvent.operation_type == "create",
                SyncOutboxEvent.company_revision > snapshot.snapshot_revision,
                SyncOutboxEvent.company_revision <= device.last_acknowledged_revision,
            )
        ).all()
    )
    return installed_ids


def _gm_child_event_payload(
    db: Session,
    *,
    auth: CurrentAuth,
    device: SyncDevice,
    change: SyncOutboxEvent,
    installed_task_ids: set[uuid.UUID],
) -> tuple[dict | None, set[uuid.UUID]]:
    """Resolve Task children against current recipient scope and installed parents."""
    record = resolve_sync_entity(
        db, auth, device.company_id, change.entity_type, change.entity_id
    )
    if change.entity_type == "task_dependency":
        parent_task_ids = {
            record.prerequisite_task_id,
            record.dependent_task_id,
        }
    else:
        parent_task_ids = {record.task_id}

    missing_parent_ids = parent_task_ids - installed_task_ids
    if missing_parent_ids:
        return None, missing_parent_ids

    # Status-history and dependency creates are also stored as minimal
    # producer markers. Validate each marker against the stored row before
    # returning it; updates remain allowlisted patches.
    if change.entity_type in {"task_status_history", "task_dependency"}:
        if change.operation_type != "create":
            return change.payload, set()
        if change.entity_type == "task_status_history":
            expected_marker = {
                "project_id": str(record.project_id),
                "task_id": str(record.task_id),
                "previous_status": record.previous_status,
                "new_status": record.new_status,
                "changed_at": record.changed_at.isoformat(),
            }
        else:
            expected_marker = {
                "project_id": str(record.project_id),
                "prerequisite_task_id": str(record.prerequisite_task_id),
                "dependent_task_id": str(record.dependent_task_id),
                "relationship_type": record.relationship_type,
                "lag_days": record.lag_days,
                "is_active": record.is_active,
                "created_at": record.created_at.isoformat(),
            }
        timestamp_field = (
            "changed_at" if change.entity_type == "task_status_history" else None
        )
        mismatched_fields = sorted(
            key
            for key in set(change.payload) | set(expected_marker)
            if (
                not _sync_marker_timestamp_matches(
                    change.payload.get(key),
                    getattr(record, key),
                )
                if key == timestamp_field
                else change.payload.get(key) != expected_marker.get(key)
            )
        )
        if mismatched_fields:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "A Task child change marker does not match its stored record. "
                    f"Entity: {change.entity_type}; mismatched fields: "
                    f"{', '.join(mismatched_fields)}. Replica recovery is required."
                ),
            )
        return change.payload, set()

    if change.operation_type != "create":
        return change.payload, set()

    if change.entity_type == "task_contributor":
        expected_marker = {
            "project_id": str(record.project_id),
            "task_id": str(record.task_id),
            "added_at": record.added_at.isoformat(),
        }
        context = build_task_contributor_serialization_context(
            db, auth, device.company_id, [record]
        )
    elif change.entity_type == "task_assignment_history":
        expected_marker = {
            "project_id": str(record.project_id),
            "task_id": str(record.task_id),
            "assigned_at": record.assigned_at.isoformat(),
        }
        context = build_task_assignment_history_serialization_context(
            db, auth, device.company_id, [record]
        )
    elif change.entity_type == "task_workforce_requirement":
        expected_marker = {
            "project_id": str(record.project_id),
            "task_id": str(record.task_id),
            "requirement_code": record.requirement_code,
            "version_number": record.version_number,
        }
        context = build_task_workforce_requirement_serialization_context(
            db, auth, device.company_id, [record]
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unsupported Task child event requires replica recovery.",
        )

    timestamp_fields = {
        "task_contributor": "added_at",
        "task_assignment_history": "assigned_at",
    }
    timestamp_field = timestamp_fields.get(change.entity_type)
    mismatched_fields = sorted(
        key
        for key in set(change.payload) | set(expected_marker)
        if (
            not _sync_marker_timestamp_matches(
                change.payload.get(key),
                getattr(record, key),
            )
            if key == timestamp_field
            else change.payload.get(key) != expected_marker.get(key)
        )
    )
    if mismatched_fields:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "A Task child change marker does not match its stored record. "
                f"Entity: {change.entity_type}; mismatched fields: "
                f"{', '.join(mismatched_fields)}. Replica recovery is required."
            ),
        )
    projection = serialize_sync_entity(
        change.entity_type, record, context=context
    )
    policy = SYNC_ENTITY_POLICIES[change.entity_type]
    if (
        set(projection) != policy.delivery_fields
        or projection.get("id") != str(change.entity_id)
        or projection.get("company_id") != str(device.company_id)
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A recipient-specific Task child projection is invalid. Replica recovery is required.",
        )
    return projection, set()


@router.get(
    "/devices/{device_id}/changes",
    response_model=SyncChangePullRead,
)
def pull_changes(
    device_id: uuid.UUID,
    request: Request,
    after_revision: int | None = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
    device_credential: str | None = Header(
        default=None,
        alias="X-Sync-Device-Token",
        min_length=32,
        max_length=128,
    ),
):
    current_auth, device = _begin_device_transaction(
        db=db,
        auth=auth,
        device_id=device_id,
        device_credential=device_credential,
        request=request,
    )
    if device.device_type != "gm_desktop":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Scoped Android change delivery is not enabled yet.",
        )
    # A full replica is a deliberate company-wide data grant, separate from
    # the permission to register a device or submit inbound changes.
    require_company_permission(
        db, current_auth, device.company_id, "sync.replica.full"
    )
    require_current_gm_snapshot_entitlement(db, device=device, auth=current_auth)
    if not 1 <= limit <= 500:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Change batch limit must be between 1 and 500.",
        )

    acknowledged = device.last_acknowledged_revision
    if after_revision is None:
        start_revision = acknowledged
    else:
        if after_revision < acknowledged or after_revision > device.last_delivered_revision:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Requested cursor is outside the device's delivered revision range.",
            )
        start_revision = after_revision

    changes = db.scalars(
        select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == device.company_id,
            SyncOutboxEvent.company_revision > start_revision,
        ).order_by(
            SyncOutboxEvent.company_revision,
        ).limit(limit)
    ).all()

    # Validate the registered event contract before advancing the company
    # cursor. Ordinary creates are immutable full projections; sensitive Task
    # child creates are safe markers resolved below for this recipient. Updates
    # are allowlisted patches and unsupported events fail closed.
    for change in changes:
        policy = SYNC_ENTITY_POLICIES.get(change.entity_type)
        if policy is None or change.schema_version != policy.delivery_schema_version:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "A GM delta event uses an unknown entity or schema contract. "
                    "Replica recovery is required."
                ),
            )
        if not isinstance(change.payload, dict):
            valid_payload = False
        elif change.operation_type == "create":
            if change.entity_type in {
                "task_status_history",
                "task_dependency",
                "task_contributor",
                "task_assignment_history",
                "task_workforce_requirement",
            }:
                valid_payload = set(change.payload) == policy.create_fields
            else:
                valid_payload = (
                    set(change.payload) == policy.delivery_fields
                    and change.payload.get("id") == str(change.entity_id)
                    and change.payload.get("company_id") == str(device.company_id)
                )
        elif change.operation_type == "update":
            valid_payload = bool(change.payload) and not (
                set(change.payload) - policy.update_fields
            )
        elif change.operation_type == "delete":
            valid_payload = (
                policy.delete_permission is not None
                and change.is_tombstone is True
                and change.payload in ({}, {"deleted": True})
            )
        else:
            valid_payload = False
        if not valid_payload:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "A GM delta event does not match the registered entity projection "
                    "contract. Replica recovery is required."
                ),
            )

    # Task child rows are not allowed to outrun their parent Tasks. If the
    # missing parent create is earlier in this same page, stop before the child
    # so the client can install and acknowledge the parent first. Otherwise a
    # missing parent means the replica needs a replacement snapshot.
    delivered_changes = []
    task_creates_in_page: set[uuid.UUID] = set()
    task_child_types = {
        "task_status_history",
        "task_assignment_history",
        "task_dependency",
        "task_contributor",
        "task_workforce_requirement",
    }
    installed_task_ids = (
        _gm_installed_task_ids(db, device=device)
        if any(change.entity_type in task_child_types for change in changes)
        else set()
    )
    for change in changes:
        payload = change.payload
        if change.entity_type in task_child_types:
            payload, missing_parent_ids = _gm_child_event_payload(
                db,
                auth=current_auth,
                device=device,
                change=change,
                installed_task_ids=installed_task_ids,
            )
            if payload is None:
                if missing_parent_ids and missing_parent_ids.issubset(
                    task_creates_in_page
                ):
                    break
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A Task child event has a parent missing from the acknowledged GM replica. Install a replacement snapshot before continuing.",
                )
        response_change = SyncOutboxEventRead.model_validate(change)
        response_updates = {"payload": payload}
        if change.entity_type in {
            "task",
            "task_status_history",
            "task_assignment_history",
            "task_dependency",
            "task_contributor",
            "task_workforce_requirement",
        }:
            # The database retains the actor for auditability; the replica
            # event envelope does not disclose that user's identity.
            response_updates["actor_user_id"] = None
        delivered_changes.append(
            response_change.model_copy(update=response_updates)
        )
        if change.entity_type == "task" and change.operation_type == "create":
            task_creates_in_page.add(change.entity_id)

    through_revision = (
        delivered_changes[-1].company_revision
        if delivered_changes else start_revision
    )
    if delivered_changes:
        device.last_delivered_revision = max(
            device.last_delivered_revision, through_revision
        )

    has_more = db.scalar(
        select(SyncOutboxEvent.id).where(
            SyncOutboxEvent.company_id == device.company_id,
            SyncOutboxEvent.company_revision > through_revision,
        ).limit(1)
    ) is not None
    device.last_seen_at = datetime.now(timezone.utc)
    db.commit()

    return SyncChangePullRead(
        device_id=device.id,
        after_revision=start_revision,
        through_revision=through_revision,
        has_more=has_more,
        changes=delivered_changes,
    )


@router.post(
    "/devices/{device_id}/acknowledge",
    response_model=SyncChangeAcknowledgeRead,
)
def acknowledge_changes(
    device_id: uuid.UUID,
    data: SyncChangeAcknowledgeRequest,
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
    current_auth, device = _begin_device_transaction(
        db=db,
        auth=auth,
        device_id=device_id,
        device_credential=device_credential,
        request=request,
    )
    if device.device_type != "gm_desktop":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Scoped Android change acknowledgement is not enabled yet.",
        )
    require_company_permission(
        db, current_auth, device.company_id, "sync.replica.full"
    )
    require_current_gm_snapshot_entitlement(db, device=device, auth=current_auth)

    if data.through_revision < device.last_acknowledged_revision:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An acknowledgement cannot move the device cursor backwards.",
        )
    if data.through_revision > device.last_delivered_revision:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="A device cannot acknowledge revisions that were not delivered to it.",
        )

    device.last_acknowledged_revision = data.through_revision
    device.last_seen_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(device)
    return SyncChangeAcknowledgeRead(
        device_id=device.id,
        last_delivered_revision=device.last_delivered_revision,
        last_acknowledged_revision=device.last_acknowledged_revision,
    )


@router.get(
    "/devices/{device_id}/delta",
    response_model=SyncDeviceDeltaPullRead,
)
def pull_android_device_delta(
    device_id: uuid.UUID,
    request: Request,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
    device_credential: str | None = Header(
        default=None,
        alias="X-Sync-Device-Token",
        min_length=32,
        max_length=128,
    ),
):
    current_auth, device = _begin_device_transaction(
        db=db,
        auth=auth,
        device_id=device_id,
        device_credential=device_credential,
        request=request,
    )
    _require_android_entity_delivery_enabled(db, "entity delta delivery")

    scan = scan_android_device_outbox(
        db, device=device, auth=current_auth, limit=limit
    )
    state = scan["state"]
    if state.snapshot_required:
        device.last_seen_at = datetime.now(timezone.utc)
        db.commit()
        raise HTTPException(
            status_code=409,
            detail="A current cache-replacing snapshot is required before delta delivery.",
        )

    pending = list_pending_device_deliveries(
        db, state=state, limit=limit
    )
    after_sequence = state.last_acknowledged_sequence
    through_sequence = (
        pending[-1].delivery_sequence if pending else after_sequence
    )
    has_pending_more = False
    if pending:
        has_pending_more = db.scalar(
            select(SyncDeviceDeliveryEntry.id).where(
                SyncDeviceDeliveryEntry.device_id == device.id,
                SyncDeviceDeliveryEntry.policy_epoch == state.policy_epoch,
                SyncDeviceDeliveryEntry.delivery_sequence > through_sequence,
            ).limit(1)
        ) is not None

    device.last_seen_at = datetime.now(timezone.utc)
    result = SyncDeviceDeltaPullRead(
        device_id=device.id,
        policy_epoch=state.policy_epoch,
        after_sequence=after_sequence,
        through_sequence=through_sequence,
        scanned_through_revision=state.scanned_through_revision,
        has_more=scan["has_more"] or has_pending_more,
        snapshot_required=False,
        changes=[
            {
                "delivery_sequence": item.delivery_sequence,
                "company_revision": item.company_revision,
                "entity_type": item.entity_type,
                "entity_id": item.entity_id,
                "entity_revision": item.entity_revision,
                "operation_type": item.operation_type,
                "schema_version": item.schema_version,
                "payload": item.payload,
                "issued_at": item.issued_at,
            }
            for item in pending
        ],
    )
    db.commit()
    return result


@router.post(
    "/devices/{device_id}/delta/acknowledge",
    response_model=SyncDeviceDeltaAcknowledgeRead,
)
def acknowledge_android_device_delta(
    device_id: uuid.UUID,
    data: SyncDeviceDeltaAcknowledgeRequest,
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
    current_auth, device = _begin_device_transaction(
        db=db,
        auth=auth,
        device_id=device_id,
        device_credential=device_credential,
        request=request,
    )
    _require_android_entity_delivery_enabled(db, "entity delta acknowledgement")

    state = get_or_refresh_device_delivery_state(
        db, device=device, auth=current_auth
    )
    if state.snapshot_required:
        device.last_seen_at = datetime.now(timezone.utc)
        db.commit()
        raise HTTPException(
            status_code=409,
            detail="A current cache-replacing snapshot is required before delta acknowledgement.",
        )
    if validate_device_scope_manifest_if_date_changed(
        db, state=state, auth=current_auth
    ):
        device.last_seen_at = datetime.now(timezone.utc)
        db.commit()
        raise HTTPException(
            status_code=409,
            detail="The authorised cache changed at a date boundary. Install a fresh snapshot.",
        )
    if data.policy_epoch != state.policy_epoch:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The delivery policy epoch has changed. Refresh the device snapshot.",
        )

    acknowledge_device_delivery(
        db, state, through_sequence=data.through_sequence
    )
    device.last_seen_at = datetime.now(timezone.utc)
    result = SyncDeviceDeltaAcknowledgeRead(
        device_id=device.id,
        policy_epoch=state.policy_epoch,
        last_acknowledged_sequence=state.last_acknowledged_sequence,
        next_delivery_sequence=state.next_delivery_sequence,
        snapshot_required=state.snapshot_required,
    )
    db.commit()
    return result



@router.post(
    "/devices/{device_id}/gm-snapshots",
    response_model=SyncDeviceSnapshotRead,
    status_code=status.HTTP_201_CREATED,
)
@_retry_sync_snapshot_serialization
def create_gm_device_snapshot(
    device_id: uuid.UUID,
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
    current_auth, device = _begin_device_transaction(
        db=db, auth=auth, device_id=device_id,
        device_credential=device_credential, request=request,
    )
    snapshot = stage_gm_device_snapshot(
        db, device_id=device.id, auth=current_auth
    )
    record_audit_event(
        db,
        actor_user_id=current_auth.user.id,
        company_id=device.company_id,
        action="sync.gm_snapshot_staged",
        entity_type="sync_device_snapshot",
        entity_id=snapshot.id,
        details={
            "device_id": str(device.id),
            "snapshot_revision": snapshot.snapshot_revision,
            "item_count": snapshot.item_count,
            "manifest_sha256": snapshot.manifest_sha256,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    device.last_seen_at = datetime.now(timezone.utc)
    result = SyncDeviceSnapshotRead(
        snapshot_id=snapshot.id,
        company_id=device.company_id,
        device_id=device.id,
        snapshot_revision=snapshot.snapshot_revision,
        policy_epoch=snapshot.policy_epoch,
        item_count=snapshot.item_count,
        manifest_sha256=snapshot.manifest_sha256,
        page_size=SNAPSHOT_PAGE_MAX_ITEMS,
        created_at=snapshot.created_at,
        expires_at=snapshot.expires_at,
    )
    db.commit()
    return result


@router.get(
    "/devices/{device_id}/gm-snapshots/{snapshot_id}/pages",
    response_model=SyncDeviceSnapshotPageRead,
)
@_retry_sync_snapshot_serialization
def get_gm_device_snapshot_page(
    device_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    request: Request,
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
    device_credential: str | None = Header(
        default=None,
        alias="X-Sync-Device-Token",
        min_length=32,
        max_length=128,
    ),
):
    current_auth, device = _begin_device_transaction(
        db=db, auth=auth, device_id=device_id,
        device_credential=device_credential, request=request,
    )
    page = list_gm_device_snapshot_page(
        db, device_id=device.id, snapshot_id=snapshot_id,
        auth=current_auth, offset=offset, limit=SNAPSHOT_PAGE_MAX_ITEMS,
    )
    if page.get("invalidated"):
        record_audit_event(
            db,
            actor_user_id=current_auth.user.id,
            company_id=device.company_id,
            action="sync.gm_snapshot_invalidated",
            entity_type="sync_device_snapshot",
            entity_id=snapshot_id,
            details={"device_id": str(device.id), "reason": page.get("reason", "unknown")},
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        raise HTTPException(
            status_code=409,
            detail="GM snapshot entitlement changed. Restart synchronisation.",
        )
    device.last_seen_at = datetime.now(timezone.utc)
    db.commit()
    return SyncDeviceSnapshotPageRead(**page, page_size=SNAPSHOT_PAGE_MAX_ITEMS)


@router.post(
    "/devices/{device_id}/gm-snapshots/{snapshot_id}/acknowledge",
    response_model=SyncDeviceSnapshotAcknowledgeRead,
)
@_retry_sync_snapshot_serialization
def acknowledge_gm_device_snapshot_route(
    device_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    data: SyncDeviceSnapshotAcknowledgeRequest,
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
    current_auth, device = _begin_device_transaction(
        db=db, auth=auth, device_id=device_id,
        device_credential=device_credential, request=request,
    )
    acknowledged = acknowledge_gm_device_snapshot(
        db,
        device_id=device.id,
        snapshot_id=snapshot_id,
        auth=current_auth,
        acknowledged_item_count=data.item_count,
        acknowledged_manifest_sha256=data.manifest_sha256,
    )
    snapshot = db.scalar(
        select(SyncDeviceSnapshot).where(
            SyncDeviceSnapshot.id == snapshot_id,
            SyncDeviceSnapshot.device_id == device.id,
            SyncDeviceSnapshot.company_id == device.company_id,
        )
    )
    if snapshot is None:
        raise HTTPException(status_code=404, detail="Snapshot not found.")
    device.last_seen_at = datetime.now(timezone.utc)
    record_audit_event(
        db,
        actor_user_id=current_auth.user.id,
        company_id=device.company_id,
        action=("sync.gm_snapshot_acknowledged" if acknowledged else "sync.gm_snapshot_acknowledgement_rejected"),
        entity_type="sync_device_snapshot",
        entity_id=snapshot.id,
        details={
            "device_id": str(device.id),
            "snapshot_revision": snapshot.snapshot_revision,
            "item_count": snapshot.item_count,
            "snapshot_status": snapshot.status,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    result = SyncDeviceSnapshotAcknowledgeRead(
        snapshot_id=snapshot.id,
        snapshot_revision=snapshot.snapshot_revision,
        acknowledged=acknowledged,
        snapshot_required=not acknowledged,
    )
    db.commit()
    return result


@router.post(
    "/devices/{device_id}/snapshots",
    response_model=SyncDeviceSnapshotRead,
    status_code=status.HTTP_201_CREATED,
)
@_retry_sync_snapshot_serialization
def create_android_snapshot(
    device_id: uuid.UUID,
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
    current_auth, device = _begin_device_transaction(
        db=db,
        auth=auth,
        device_id=device_id,
        device_credential=device_credential,
        request=request,
    )
    _require_android_entity_delivery_enabled(db, "snapshot creation")
    snapshot = stage_device_snapshot(
        db, device_id=device.id, auth=current_auth
    )
    record_audit_event(
        db,
        actor_user_id=current_auth.user.id,
        company_id=device.company_id,
        action="sync.snapshot_staged",
        entity_type="sync_device_snapshot",
        entity_id=snapshot.id,
        details={
            "device_id": str(device.id),
            "snapshot_revision": snapshot.snapshot_revision,
            "policy_epoch": snapshot.policy_epoch,
            "item_count": snapshot.item_count,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    device.last_seen_at = datetime.now(timezone.utc)
    result = SyncDeviceSnapshotRead(
        snapshot_id=snapshot.id,
        company_id=device.company_id,
        device_id=device.id,
        snapshot_revision=snapshot.snapshot_revision,
        policy_epoch=snapshot.policy_epoch,
        item_count=snapshot.item_count,
        manifest_sha256=snapshot.manifest_sha256,
        page_size=SNAPSHOT_PAGE_MAX_ITEMS,
        created_at=snapshot.created_at,
        expires_at=snapshot.expires_at,
    )
    db.commit()
    return result


@router.get(
    "/devices/{device_id}/snapshots/{snapshot_id}/pages",
    response_model=SyncDeviceSnapshotPageRead,
)
@_retry_sync_snapshot_serialization
def get_android_snapshot_page(
    device_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    request: Request,
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
    device_credential: str | None = Header(
        default=None,
        alias="X-Sync-Device-Token",
        min_length=32,
        max_length=128,
    ),
):
    current_auth, device = _begin_device_transaction(
        db=db,
        auth=auth,
        device_id=device_id,
        device_credential=device_credential,
        request=request,
    )
    _require_android_entity_delivery_enabled(db, "snapshot page delivery")
    page = list_device_snapshot_page(
        db,
        device_id=device.id,
        snapshot_id=snapshot_id,
        auth=current_auth,
        offset=offset,
        limit=SNAPSHOT_PAGE_MAX_ITEMS,
    )
    if page.get("invalidated"):
        record_audit_event(
            db,
            actor_user_id=current_auth.user.id,
            company_id=device.company_id,
            action="sync.snapshot_invalidated",
            entity_type="sync_device_snapshot",
            entity_id=snapshot_id,
            details={
                "device_id": str(device.id),
                "reason": page.get("reason", "unknown"),
            },
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        raise HTTPException(
            status_code=409,
            detail="Snapshot contents or permissions changed. Restart synchronisation.",
        )
    device.last_seen_at = datetime.now(timezone.utc)
    db.commit()  # Persist the page receipt before the response is sent.
    return SyncDeviceSnapshotPageRead(
        **page, page_size=SNAPSHOT_PAGE_MAX_ITEMS
    )


@router.post(
    "/devices/{device_id}/snapshots/{snapshot_id}/acknowledge",
    response_model=SyncDeviceSnapshotAcknowledgeRead,
)
@_retry_sync_snapshot_serialization
def acknowledge_android_snapshot(
    device_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    data: SyncDeviceSnapshotAcknowledgeRequest,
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
    current_auth, device = _begin_device_transaction(
        db=db,
        auth=auth,
        device_id=device_id,
        device_credential=device_credential,
        request=request,
    )
    _require_android_entity_delivery_enabled(db, "snapshot acknowledgement")
    acknowledged = acknowledge_device_snapshot(
        db,
        device_id=device.id,
        snapshot_id=snapshot_id,
        auth=current_auth,
        acknowledged_item_count=data.item_count,
        acknowledged_manifest_sha256=data.manifest_sha256,
    )
    state = db.get(SyncDeviceDeliveryState, device.id)
    snapshot = db.scalar(
        select(SyncDeviceSnapshot).where(
            SyncDeviceSnapshot.id == snapshot_id,
            SyncDeviceSnapshot.device_id == device.id,
        )
    )
    if state is None or snapshot is None:
        raise HTTPException(status_code=404, detail="Snapshot not found.")
    record_audit_event(
        db,
        actor_user_id=current_auth.user.id,
        company_id=device.company_id,
        action=(
            "sync.snapshot_acknowledged"
            if acknowledged
            else "sync.snapshot_acknowledgement_rejected"
        ),
        entity_type="sync_device_snapshot",
        entity_id=snapshot.id,
        details={
            "device_id": str(device.id),
            "snapshot_revision": snapshot.snapshot_revision,
            "item_count": snapshot.item_count,
            "snapshot_status": snapshot.status,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    device.last_seen_at = datetime.now(timezone.utc)
    result = SyncDeviceSnapshotAcknowledgeRead(
        snapshot_id=snapshot.id,
        snapshot_revision=snapshot.snapshot_revision,
        acknowledged=acknowledged,
        snapshot_required=state.snapshot_required,
    )
    db.commit()
    return result
