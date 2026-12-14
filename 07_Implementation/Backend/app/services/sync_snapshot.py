"""Immutable staged snapshots for GM full replicas and future Android feeds.

Snapshot creation is separate from client acknowledgement. Each manifest is
generated and persisted under one PostgreSQL REPEATABLE READ view; the device
pages through immutable stored projections and must acknowledge the exact
schema-versioned manifest before its delta cursor is activated.
"""

import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone
import math

from fastapi import HTTPException, status
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.models import (
    Project,
    Employee,
    OperationalTask,
    OperationalTaskStatusHistory,
    OperationalTaskDependency,
    OperationalTaskContributor,
    OperationalTaskAssignmentHistory,
    OperationalTaskWorkforceRequirement,
    SyncCompanySequence,
    SyncEntityRevision,
    SyncDevice,
    SyncDeviceDeliveryState,
    SyncDeviceDeliveredEntity,
    SyncDeviceSnapshot,
    SyncDeviceSnapshotItem,
    SyncDeviceSnapshotPageRead,
)
from app.security import CurrentAuth
from app.services.sync_delivery import (
    build_android_delivery_statement,
    build_sync_entity_scope_statement,
    SYNC_ENTITY_MODELS,
    serialize_sync_entity,
    build_task_serialization_context,
    build_task_contributor_serialization_context,
    build_task_assignment_history_serialization_context,
    build_task_workforce_requirement_serialization_context,
)
from app.services.sync_delivery_ledger import (
    build_device_policy_fingerprint,
    require_gm_replica_reference_permissions,
    get_or_refresh_device_delivery_state,
    invalidate_device_delivery_state,
)
from app.sync_policy import SYNC_ENTITY_POLICIES


SNAPSHOT_DEFAULT_TTL_SECONDS = 1800
SNAPSHOT_MAX_TTL_SECONDS = 7200
SNAPSHOT_PAGE_MAX_ITEMS = 500
SNAPSHOT_MAX_ITEMS = 100_000
SNAPSHOT_MAX_BYTES = 64 * 1024 * 1024
_ENTITY_MODELS = {
    "employee": Employee,
    "project": Project,
    "task": OperationalTask,
    "task_status_history": OperationalTaskStatusHistory,
    "task_dependency": OperationalTaskDependency,
    "task_contributor": OperationalTaskContributor,
    "task_assignment_history": OperationalTaskAssignmentHistory,
    "task_workforce_requirement": OperationalTaskWorkforceRequirement,
}


def _canonical_manifest_item(
    ordinal: int, entity_type: str, entity_id: uuid.UUID, payload: dict,
    schema_version: int = 1, entity_revision: int = 0,
) -> dict:
    return {
        "ordinal": ordinal,
        "entity_type": entity_type,
        "schema_version": schema_version,
        "entity_revision": entity_revision,
        "entity_id": str(entity_id),
        "payload": payload,
    }


def compute_snapshot_manifest_sha256(items: list[dict]) -> str:
    """Hash the complete ordered manifest using canonical UTF-8 JSON."""
    canonical = json.dumps(
        items,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _require_repeatable_read_snapshot_transaction(db: Session) -> None:
    if not db.in_transaction():
        raise RuntimeError(
            "A consistent snapshot transaction must already be active."
        )
    isolation = db.scalar(text("SELECT current_setting('transaction_isolation')"))
    if isolation != "repeatable read":
        raise RuntimeError(
            "Device snapshots require a PostgreSQL REPEATABLE READ transaction."
        )


def _current_authorised_manifest(
    db: Session, *, auth: CurrentAuth, company_id: uuid.UUID
) -> list[dict]:
    """Build the current full Android projection set in stable registry order."""
    manifest: list[dict] = []
    manifest_bytes = 2  # JSON list brackets.
    for policy in sorted(
        SYNC_ENTITY_POLICIES.values(), key=lambda item: item.entity_type
    ):
        if not policy.android_enabled:
            continue
        model = _ENTITY_MODELS.get(policy.scope_kind)
        if model is None:
            raise RuntimeError(
                f"No snapshot model is registered for '{policy.entity_type}'."
            )
        statement = build_android_delivery_statement(
            db, auth, company_id, policy.entity_type
        ).order_by(model.id)
        records = db.scalars(statement).all()
        entity_revisions = {}
        if records:
            entity_revisions = dict(db.execute(
                select(SyncEntityRevision.entity_id, SyncEntityRevision.current_revision).where(
                    SyncEntityRevision.company_id == company_id,
                    SyncEntityRevision.entity_type == policy.entity_type,
                    SyncEntityRevision.entity_id.in_([record.id for record in records]),
                )
            ).all())
        if policy.entity_type == "task":
            context = build_task_serialization_context(db, auth, company_id, records)
        elif policy.entity_type == "task_contributor":
            context = build_task_contributor_serialization_context(
                db, auth, company_id, records
            )
        elif policy.entity_type == "task_assignment_history":
            context = build_task_assignment_history_serialization_context(
                db, auth, company_id, records
            )
        elif policy.entity_type == "task_workforce_requirement":
            context = build_task_workforce_requirement_serialization_context(db, auth, company_id, records)
        else:
            context = None
        for record in records:
            payload = serialize_sync_entity(policy.entity_type, record, context=context)
            ordinal = len(manifest)
            manifest_item = _canonical_manifest_item(
                ordinal, policy.entity_type, record.id, payload,
                schema_version=policy.delivery_schema_version,
                entity_revision=entity_revisions.get(record.id, 0),
            )
            encoded_item = json.dumps(
                manifest_item,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            ).encode("utf-8")
            manifest_bytes += len(encoded_item) + (1 if manifest else 0)
            if manifest_bytes > SNAPSHOT_MAX_BYTES:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="Snapshot exceeds the maximum supported size.",
                )
            manifest.append(manifest_item)
            if len(manifest) > SNAPSHOT_MAX_ITEMS:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="Snapshot exceeds the maximum supported item count.",
                )
    return manifest


def stage_device_snapshot(
    db: Session,
    *,
    device_id: uuid.UUID,
    auth: CurrentAuth,
    ttl_seconds: int = SNAPSHOT_DEFAULT_TTL_SECONDS,
) -> SyncDeviceSnapshot:
    """Persist a complete immutable snapshot from one REPEATABLE READ view.

    The caller must have explicitly ended any authentication preflight
    transaction and started REPEATABLE READ using
    begin_consistent_sync_snapshot_transaction before calling this function.
    The caller commits the transaction before returning snapshot metadata.
    """
    if ttl_seconds < 60 or ttl_seconds > SNAPSHOT_MAX_TTL_SECONDS:
        raise ValueError("Snapshot expiry must be between 60 and 7200 seconds.")
    _require_repeatable_read_snapshot_transaction(db)
    device = db.scalar(
        select(SyncDevice).where(SyncDevice.id == device_id).with_for_update()
    )
    if device is None or device.revoked_at is not None:
        raise HTTPException(status_code=401, detail="Device registration is unavailable.")
    if device.device_type != "android":
        raise HTTPException(
            status_code=403,
            detail="Snapshots are only defined for Android devices.",
        )

    state = get_or_refresh_device_delivery_state(db, device=device, auth=auth)
    if not state.snapshot_required:
        raise HTTPException(
            status_code=409,
            detail="A replacement snapshot is not currently required.",
        )

    enabled_policies = [
        policy
        for policy in SYNC_ENTITY_POLICIES.values()
        if policy.android_enabled
    ]
    if not enabled_policies:
        raise HTTPException(
            status_code=409,
            detail="No Android synchronisation entity types are enabled.",
        )

    # Supersede older incomplete downloads. Their pages can no longer be read
    # and their acknowledgements cannot activate a cursor.
    db.execute(
        update(SyncDeviceSnapshot)
        .where(
            SyncDeviceSnapshot.device_id == device.id,
            SyncDeviceSnapshot.status == "ready",
        )
        .values(status="invalidated")
    )

    # This revision and all entity rows below are read from the same MVCC view.
    snapshot_revision = db.scalar(
        select(SyncCompanySequence.last_revision).where(
            SyncCompanySequence.company_id == device.company_id
        )
    ) or 0
    manifest = _current_authorised_manifest(
        db, auth=auth, company_id=device.company_id
    )
    # get_or_refresh_device_delivery_state computed this fingerprint inside
    # the same REPEATABLE READ transaction and persisted it on the locked state.
    fingerprint = state.policy_fingerprint
    now = datetime.now(timezone.utc)
    snapshot = SyncDeviceSnapshot(
        device_id=device.id,
        company_id=device.company_id,
        policy_epoch=state.policy_epoch,
        policy_fingerprint=fingerprint,
        snapshot_revision=snapshot_revision,
        status="building",
        item_count=len(manifest),
        manifest_sha256=compute_snapshot_manifest_sha256(manifest),
        created_at=now,
        expires_at=now + timedelta(seconds=ttl_seconds),
    )
    db.add(snapshot)
    db.flush()
    db.add_all(
        SyncDeviceSnapshotItem(
            snapshot_id=snapshot.id,
            ordinal=item["ordinal"],
            device_id=device.id,
            company_id=device.company_id,
            entity_type=item["entity_type"],
            entity_id=uuid.UUID(item["entity_id"]),
            schema_version=item["schema_version"],
            entity_revision=item["entity_revision"],
            payload=item["payload"],
        )
        for item in manifest
    )
    db.flush()
    # Only a fully materialised manifest can become visible to page readers.
    snapshot.status = "ready"
    db.flush()
    return snapshot


def list_device_snapshot_page(
    db: Session,
    *,
    device_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    auth: CurrentAuth,
    offset: int,
    limit: int = SNAPSHOT_PAGE_MAX_ITEMS,
) -> dict:
    """Return a stable page from the persisted snapshot, never live records."""
    _require_repeatable_read_snapshot_transaction(db)
    if (
        offset < 0
        or offset % SNAPSHOT_PAGE_MAX_ITEMS != 0
        or limit != SNAPSHOT_PAGE_MAX_ITEMS
    ):
        raise HTTPException(
            status_code=422,
            detail=(
                "Snapshot pages must use fixed offsets and a limit of "
                f"{SNAPSHOT_PAGE_MAX_ITEMS}."
            ),
        )
    device = db.scalar(
        select(SyncDevice)
        .where(SyncDevice.id == device_id)
        .with_for_update(read=True)
    )
    if (
        device is None
        or device.revoked_at is not None
        or device.device_type != "android"
    ):
        raise HTTPException(
            status_code=401, detail="Device registration is unavailable."
        )
    membership = require_company_permission(db, auth, device.company_id, "sync.connect")
    if membership.id != device.membership_id:
        raise HTTPException(status_code=403, detail="Device is not authorised for this account.")

    state = db.scalar(
        select(SyncDeviceDeliveryState)
        .where(SyncDeviceDeliveryState.device_id == device.id)
        .with_for_update()
    )
    snapshot = db.scalar(
        select(SyncDeviceSnapshot).where(
            SyncDeviceSnapshot.id == snapshot_id,
            SyncDeviceSnapshot.device_id == device.id,
            SyncDeviceSnapshot.company_id == device.company_id,
        )
        .with_for_update()
    )
    if snapshot is None or state is None:
        raise HTTPException(status_code=404, detail="Snapshot not found.")
    if (
        snapshot.status != "ready"
        or snapshot.expires_at <= datetime.now(timezone.utc)
    ):
        raise HTTPException(
            status_code=410, detail="Snapshot is no longer available."
        )
    fingerprint = build_device_policy_fingerprint(
        db, user_id=auth.user.id, company_id=device.company_id
    )
    if state.policy_fingerprint != fingerprint:
        invalidate_device_delivery_state(db, state=state)
        state.policy_fingerprint = fingerprint
        return {
            "invalidated": True,
            "reason": "policy_changed",
            "snapshot_id": snapshot.id,
        }
    if (
        state.snapshot_required is not True
        or snapshot.policy_epoch != state.policy_epoch
        or snapshot.policy_fingerprint != fingerprint
    ):
        raise HTTPException(
            status_code=409,
            detail="Snapshot entitlement changed; restart synchronisation.",
        )

    # Role grants alone do not capture assignment and record-state changes.
    # Re-evaluate the complete current authorised set before returning any page
    # so a record that has left scope is never sent in a later page.
    current_manifest = _current_authorised_manifest(
        db, auth=auth, company_id=device.company_id
    )
    if compute_snapshot_manifest_sha256(current_manifest) != snapshot.manifest_sha256:
        invalidate_device_delivery_state(db, state=state)
        return {
            "invalidated": True,
            "reason": "authorised_dataset_changed",
            "snapshot_id": snapshot.id,
        }

    if snapshot.item_count and offset >= snapshot.item_count:
        raise HTTPException(
            status_code=416,
            detail="Snapshot page offset is beyond the manifest.",
        )

    rows = db.scalars(
        select(SyncDeviceSnapshotItem)
        .where(SyncDeviceSnapshotItem.snapshot_id == snapshot.id)
        .order_by(SyncDeviceSnapshotItem.ordinal)
        .offset(offset)
        .limit(limit)
    ).all()
    if rows:
        db.execute(
            pg_insert(SyncDeviceSnapshotPageRead)
            .values(
                snapshot_id=snapshot.id,
                page_number=offset // SNAPSHOT_PAGE_MAX_ITEMS,
                device_id=device.id,
                company_id=device.company_id,
            )
            .on_conflict_do_nothing(
                index_elements=["snapshot_id", "page_number"]
            )
        )
    return {
        "snapshot_id": snapshot.id,
        "snapshot_revision": snapshot.snapshot_revision,
        "item_count": snapshot.item_count,
        "manifest_sha256": snapshot.manifest_sha256,
        "offset": offset,
        "next_offset": offset + len(rows) if offset + len(rows) < snapshot.item_count else None,
        "items": [
            {
                "ordinal": row.ordinal,
                "entity_type": row.entity_type,
                "entity_id": row.entity_id,
                "schema_version": row.schema_version,
                "entity_revision": row.entity_revision,
                "payload": row.payload,
            }
            for row in rows
        ],
    }


def acknowledge_device_snapshot(
    db: Session,
    *,
    device_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    auth: CurrentAuth,
    acknowledged_item_count: int,
    acknowledged_manifest_sha256: str,
) -> bool:
    """Activate the delta cursor only after the exact current snapshot is installed.

    The caller must run this operation inside a fresh PostgreSQL REPEATABLE
    READ transaction so the complete live entitlement manifest is evaluated
    from one MVCC view.

    Returns False after invalidating the device epoch if the underlying
    authorised dataset changed while pages were being downloaded. The caller
    must commit that invalidation and ask the client to restart.
    """
    _require_repeatable_read_snapshot_transaction(db)
    device = db.scalar(
        select(SyncDevice).where(SyncDevice.id == device_id).with_for_update()
    )
    if device is None or device.revoked_at is not None or device.device_type != "android":
        raise HTTPException(status_code=401, detail="Device registration is unavailable.")
    membership = require_company_permission(db, auth, device.company_id, "sync.connect")
    if membership.id != device.membership_id:
        raise HTTPException(status_code=403, detail="Device is not authorised for this account.")
    state = db.scalar(
        select(SyncDeviceDeliveryState)
        .where(SyncDeviceDeliveryState.device_id == device.id)
        .with_for_update()
    )
    if state is None:
        raise HTTPException(status_code=404, detail="Device delivery state not found.")
    current_fingerprint = build_device_policy_fingerprint(
        db, user_id=auth.user.id, company_id=device.company_id
    )
    if state.policy_fingerprint != current_fingerprint:
        invalidate_device_delivery_state(db, state=state)
        state.policy_fingerprint = current_fingerprint
        return False

    snapshot = db.scalar(
        select(SyncDeviceSnapshot)
        .where(
            SyncDeviceSnapshot.id == snapshot_id,
            SyncDeviceSnapshot.device_id == device.id,
            SyncDeviceSnapshot.company_id == device.company_id,
        )
        .with_for_update()
    )
    if snapshot is None:
        raise HTTPException(status_code=404, detail="Snapshot not found.")

    # A retry after a lost acknowledgement response is safe and idempotent.
    if snapshot.status == "acknowledged":
        return (
            acknowledged_item_count == snapshot.item_count
            and acknowledged_manifest_sha256 == snapshot.manifest_sha256
            and state.snapshot_required is False
            and state.scanned_through_revision == snapshot.snapshot_revision
        )
    if snapshot.status != "ready" or not state.snapshot_required:
        raise HTTPException(status_code=409, detail="Snapshot is not awaiting acknowledgement.")
    if snapshot.expires_at <= datetime.now(timezone.utc):
        snapshot.status = "expired"
        return False
    if snapshot.policy_epoch != state.policy_epoch:
        snapshot.status = "invalidated"
        return False

    expected_page_count = math.ceil(snapshot.item_count / SNAPSHOT_PAGE_MAX_ITEMS)
    served_page_numbers = db.scalars(
        select(SyncDeviceSnapshotPageRead.page_number)
        .where(SyncDeviceSnapshotPageRead.snapshot_id == snapshot.id)
        .order_by(SyncDeviceSnapshotPageRead.page_number)
    ).all()
    if served_page_numbers != list(range(expected_page_count)):
        raise HTTPException(
            status_code=409,
            detail="The complete snapshot has not yet been requested from the server.",
        )

    stored_rows = db.scalars(
        select(SyncDeviceSnapshotItem)
        .where(SyncDeviceSnapshotItem.snapshot_id == snapshot.id)
        .order_by(SyncDeviceSnapshotItem.ordinal)
    ).all()
    stored_manifest = [
        _canonical_manifest_item(
            row.ordinal, row.entity_type, row.entity_id, row.payload,
            schema_version=row.schema_version,
            entity_revision=row.entity_revision,
        )
        for row in stored_rows
    ]
    actual_digest = compute_snapshot_manifest_sha256(stored_manifest)
    if (
        len(stored_rows) != snapshot.item_count
        or actual_digest != snapshot.manifest_sha256
        or acknowledged_item_count != snapshot.item_count
        or acknowledged_manifest_sha256 != snapshot.manifest_sha256
    ):
        snapshot.status = "invalidated"
        invalidate_device_delivery_state(db, state=state)
        return False

    if current_fingerprint != snapshot.policy_fingerprint:
        snapshot.status = "invalidated"
        invalidate_device_delivery_state(db, state=state)
        state.policy_fingerprint = current_fingerprint
        return False

    # Re-query the entire authorised set, not only the rows already in the
    # snapshot. This detects both lost access and newly visible records caused
    # by assignment/scope changes that do not alter role-grant fingerprints.
    current_manifest = _current_authorised_manifest(
        db, auth=auth, company_id=device.company_id
    )
    if compute_snapshot_manifest_sha256(current_manifest) != snapshot.manifest_sha256:
        snapshot.status = "invalidated"
        invalidate_device_delivery_state(db, state=state)
        return False

    db.execute(
        update(SyncDeviceSnapshot)
        .where(
            SyncDeviceSnapshot.device_id == device.id,
            SyncDeviceSnapshot.id != snapshot.id,
            SyncDeviceSnapshot.status == "ready",
        )
        .values(status="invalidated")
    )
    db.execute(
        # Any previous cache manifest belongs to the retired epoch.
        SyncDeviceDeliveredEntity.__table__.delete().where(
            SyncDeviceDeliveredEntity.device_id == device.id
        )
    )
    db.add_all(
        SyncDeviceDeliveredEntity(
            device_id=device.id,
            company_id=device.company_id,
            entity_type=row.entity_type,
            entity_id=row.entity_id,
            policy_epoch=state.policy_epoch,
            last_delivered_company_revision=snapshot.snapshot_revision,
        )
        for row in stored_rows
    )
    state.scanned_through_revision = snapshot.snapshot_revision
    state.last_acknowledged_sequence = state.next_delivery_sequence - 1
    state.snapshot_required = False
    state.last_scope_validation_date = db.scalar(select(func.current_date()))
    snapshot.status = "acknowledged"
    snapshot.acknowledged_at = datetime.now(timezone.utc)
    db.flush()
    return True


def cleanup_device_snapshots(
    db: Session,
    *,
    now: datetime | None = None,
    terminal_retention_days: int = 7,
    batch_size: int = 500,
) -> dict[str, int]:
    """Expire overdue snapshots and purge terminal payloads in bounded batches.

    Invoke from a trusted maintenance job, not from a device-facing route.
    Acknowledged, invalidated and expired snapshots are retained for a short
    retry/diagnostic window, then deleted with their page receipts and items by
    database cascade.
    """
    if not 1 <= terminal_retention_days <= 90:
        raise ValueError("Snapshot retention must be between 1 and 90 days.")
    if not 1 <= batch_size <= 5000:
        raise ValueError("Snapshot cleanup batch size must be between 1 and 5000.")
    now = now or datetime.now(timezone.utc)
    expired_result = db.execute(
        update(SyncDeviceSnapshot)
        .where(
            SyncDeviceSnapshot.status == "ready",
            SyncDeviceSnapshot.expires_at <= now,
        )
        .values(status="expired")
    )
    cutoff = now - timedelta(days=terminal_retention_days)
    candidate_ids = select(SyncDeviceSnapshot.id).where(
        SyncDeviceSnapshot.status.in_(
            ("acknowledged", "invalidated", "expired")
        ),
        SyncDeviceSnapshot.created_at <= cutoff,
    ).order_by(SyncDeviceSnapshot.created_at).limit(batch_size)
    deleted_result = db.execute(
        delete(SyncDeviceSnapshot).where(
            SyncDeviceSnapshot.id.in_(candidate_ids)
        )
    )
    return {
        "expired_count": max(expired_result.rowcount or 0, 0),
        "purged_count": max(deleted_result.rowcount or 0, 0),
    }



def _current_gm_manifest(
    db: Session, *, auth: CurrentAuth, company_id: uuid.UUID
) -> list[dict]:
    """Build the complete registered company-wide GM projection manifest."""
    require_company_permission(db, auth, company_id, "sync.replica.full")
    require_gm_replica_reference_permissions(
        db, auth=auth, company_id=company_id
    )
    manifest: list[dict] = []
    manifest_bytes = 2
    for policy in sorted(
        SYNC_ENTITY_POLICIES.values(), key=lambda item: item.entity_type
    ):
        model = SYNC_ENTITY_MODELS.get(policy.entity_type)
        if model is None:
            raise RuntimeError(
                f"GM snapshot has no model mapping for '{policy.entity_type}'."
            )
        # The full GM snapshot retains inactive projects for historical and
        # relationship integrity. Other entities use their explicit current
        # domain-scope resolver and per-entity delivery gate.
        if policy.entity_type == "project":
            require_company_permission(
                db, auth, company_id, policy.delivery_permission
            )
            require_company_permission(db, auth, company_id, policy.read_permission)
            statement = select(model).where(model.company_id == company_id)
        else:
            statement = build_sync_entity_scope_statement(
                db, auth, company_id, policy.entity_type
            )
        records = db.scalars(statement.order_by(model.id)).all()
        entity_revisions = {}
        if records:
            entity_revisions = dict(db.execute(
                select(SyncEntityRevision.entity_id, SyncEntityRevision.current_revision).where(
                    SyncEntityRevision.company_id == company_id,
                    SyncEntityRevision.entity_type == policy.entity_type,
                    SyncEntityRevision.entity_id.in_([record.id for record in records]),
                )
            ).all())
        if policy.entity_type == "task":
            context = build_task_serialization_context(db, auth, company_id, records)
        elif policy.entity_type == "task_contributor":
            context = build_task_contributor_serialization_context(
                db, auth, company_id, records
            )
        elif policy.entity_type == "task_assignment_history":
            context = build_task_assignment_history_serialization_context(
                db, auth, company_id, records
            )
        elif policy.entity_type == "task_workforce_requirement":
            context = build_task_workforce_requirement_serialization_context(
                db, auth, company_id, records
            )
        else:
            context = None
        for record in records:
            payload = serialize_sync_entity(
                policy.entity_type, record, context=context
            )
            ordinal = len(manifest)
            item = _canonical_manifest_item(
                ordinal, policy.entity_type, record.id, payload,
                schema_version=policy.delivery_schema_version,
                entity_revision=entity_revisions.get(record.id, 0),
            )
            encoded = json.dumps(
                item, separators=(",", ":"), ensure_ascii=False, allow_nan=False
            ).encode("utf-8")
            manifest_bytes += len(encoded) + (1 if manifest else 0)
            if manifest_bytes > SNAPSHOT_MAX_BYTES:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="GM snapshot exceeds the maximum supported size.",
                )
            manifest.append(item)
            if len(manifest) > SNAPSHOT_MAX_ITEMS:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="GM snapshot exceeds the maximum supported item count.",
                )
    return manifest


def stage_gm_device_snapshot(
    db: Session,
    *,
    device_id: uuid.UUID,
    auth: CurrentAuth,
    ttl_seconds: int = SNAPSHOT_DEFAULT_TTL_SECONDS,
) -> SyncDeviceSnapshot:
    """Stage a company-wide GM snapshot under one repeatable-read view."""
    if ttl_seconds < 60 or ttl_seconds > SNAPSHOT_MAX_TTL_SECONDS:
        raise ValueError("Snapshot expiry must be between 60 and 7200 seconds.")
    _require_repeatable_read_snapshot_transaction(db)
    device = db.scalar(
        select(SyncDevice).where(SyncDevice.id == device_id).with_for_update()
    )
    if device is None or device.revoked_at is not None:
        raise HTTPException(status_code=401, detail="Device registration is unavailable.")
    if device.device_type != "gm_desktop":
        raise HTTPException(
            status_code=403, detail="Full company snapshots are reserved for GM desktop devices."
        )
    membership = require_company_permission(db, auth, device.company_id, "sync.connect")
    if membership.id != device.membership_id:
        raise HTTPException(status_code=403, detail="Device is not authorised for this account.")
    require_company_permission(db, auth, device.company_id, "sync.replica.full")

    db.execute(
        update(SyncDeviceSnapshot)
        .where(
            SyncDeviceSnapshot.device_id == device.id,
            SyncDeviceSnapshot.status == "ready",
        )
        .values(status="invalidated")
    )
    snapshot_revision = db.scalar(
        select(SyncCompanySequence.last_revision).where(
            SyncCompanySequence.company_id == device.company_id
        )
    ) or 0
    if snapshot_revision < device.last_acknowledged_revision:
        raise HTTPException(
            status_code=409,
            detail="The company revision is older than this device's acknowledged cursor.",
        )
    fingerprint = build_device_policy_fingerprint(
        db, user_id=auth.user.id, company_id=device.company_id
    )
    manifest = _current_gm_manifest(
        db, auth=auth, company_id=device.company_id
    )
    now = datetime.now(timezone.utc)
    snapshot = SyncDeviceSnapshot(
        device_id=device.id,
        company_id=device.company_id,
        policy_epoch=1,
        policy_fingerprint=fingerprint,
        snapshot_revision=snapshot_revision,
        status="building",
        item_count=len(manifest),
        manifest_sha256=compute_snapshot_manifest_sha256(manifest),
        created_at=now,
        expires_at=now + timedelta(seconds=ttl_seconds),
    )
    db.add(snapshot)
    db.flush()
    db.add_all(
        SyncDeviceSnapshotItem(
            snapshot_id=snapshot.id,
            ordinal=item["ordinal"],
            device_id=device.id,
            company_id=device.company_id,
            entity_type=item["entity_type"],
            entity_id=uuid.UUID(item["entity_id"]),
            schema_version=item["schema_version"],
            entity_revision=item["entity_revision"],
            payload=item["payload"],
        )
        for item in manifest
    )
    db.flush()
    snapshot.status = "ready"
    db.flush()
    return snapshot


def list_gm_device_snapshot_page(
    db: Session,
    *,
    device_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    auth: CurrentAuth,
    offset: int,
    limit: int = SNAPSHOT_PAGE_MAX_ITEMS,
) -> dict:
    """Read a fixed GM snapshot page after revalidating full-replica authority."""
    _require_repeatable_read_snapshot_transaction(db)
    if offset < 0 or offset % SNAPSHOT_PAGE_MAX_ITEMS != 0 or limit != SNAPSHOT_PAGE_MAX_ITEMS:
        raise HTTPException(
            status_code=422,
            detail=f"Snapshot pages must use fixed offsets and a limit of {SNAPSHOT_PAGE_MAX_ITEMS}.",
        )
    device = db.scalar(
        select(SyncDevice).where(SyncDevice.id == device_id).with_for_update(read=True)
    )
    if device is None or device.revoked_at is not None or device.device_type != "gm_desktop":
        raise HTTPException(status_code=401, detail="Device registration is unavailable.")
    membership = require_company_permission(db, auth, device.company_id, "sync.connect")
    if membership.id != device.membership_id:
        raise HTTPException(status_code=403, detail="Device is not authorised for this account.")
    require_company_permission(db, auth, device.company_id, "sync.replica.full")
    snapshot = db.scalar(
        select(SyncDeviceSnapshot).where(
            SyncDeviceSnapshot.id == snapshot_id,
            SyncDeviceSnapshot.device_id == device.id,
            SyncDeviceSnapshot.company_id == device.company_id,
        ).with_for_update()
    )
    if snapshot is None:
        raise HTTPException(status_code=404, detail="Snapshot not found.")
    if snapshot.status != "ready" or snapshot.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=410, detail="Snapshot is no longer available.")
    fingerprint = build_device_policy_fingerprint(
        db, user_id=auth.user.id, company_id=device.company_id
    )
    if snapshot.policy_fingerprint != fingerprint:
        snapshot.status = "invalidated"
        return {"invalidated": True, "reason": "entitlement_changed", "snapshot_id": snapshot.id}
    require_gm_replica_reference_permissions(
        db, auth=auth, company_id=device.company_id
    )
    if snapshot.item_count and offset >= snapshot.item_count:
        raise HTTPException(status_code=416, detail="Snapshot page offset is beyond the manifest.")
    rows = db.scalars(
        select(SyncDeviceSnapshotItem)
        .where(SyncDeviceSnapshotItem.snapshot_id == snapshot.id)
        .order_by(SyncDeviceSnapshotItem.ordinal)
        .offset(offset)
        .limit(limit)
    ).all()
    if rows:
        db.execute(
            pg_insert(SyncDeviceSnapshotPageRead)
            .values(
                snapshot_id=snapshot.id,
                page_number=offset // SNAPSHOT_PAGE_MAX_ITEMS,
                device_id=device.id,
                company_id=device.company_id,
            )
            .on_conflict_do_nothing(index_elements=["snapshot_id", "page_number"])
        )
    return {
        "snapshot_id": snapshot.id,
        "snapshot_revision": snapshot.snapshot_revision,
        "item_count": snapshot.item_count,
        "manifest_sha256": snapshot.manifest_sha256,
        "offset": offset,
        "next_offset": offset + len(rows) if offset + len(rows) < snapshot.item_count else None,
        "items": [
            {
                "ordinal": row.ordinal,
                "entity_type": row.entity_type,
                "entity_id": row.entity_id,
                "schema_version": row.schema_version,
                "entity_revision": row.entity_revision,
                "payload": row.payload,
            }
            for row in rows
        ],
    }


def acknowledge_gm_device_snapshot(
    db: Session,
    *,
    device_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    auth: CurrentAuth,
    acknowledged_item_count: int,
    acknowledged_manifest_sha256: str,
) -> bool:
    """Activate the GM delta cursor only after the exact snapshot is installed."""
    _require_repeatable_read_snapshot_transaction(db)
    device = db.scalar(
        select(SyncDevice).where(SyncDevice.id == device_id).with_for_update()
    )
    if device is None or device.revoked_at is not None or device.device_type != "gm_desktop":
        raise HTTPException(status_code=401, detail="Device registration is unavailable.")
    membership = require_company_permission(db, auth, device.company_id, "sync.connect")
    if membership.id != device.membership_id:
        raise HTTPException(status_code=403, detail="Device is not authorised for this account.")
    require_company_permission(db, auth, device.company_id, "sync.replica.full")
    require_gm_replica_reference_permissions(
        db, auth=auth, company_id=device.company_id
    )
    snapshot = db.scalar(
        select(SyncDeviceSnapshot).where(
            SyncDeviceSnapshot.id == snapshot_id,
            SyncDeviceSnapshot.device_id == device.id,
            SyncDeviceSnapshot.company_id == device.company_id,
        ).with_for_update()
    )
    if snapshot is None:
        raise HTTPException(status_code=404, detail="Snapshot not found.")
    if snapshot.status == "acknowledged":
        return (
            acknowledged_item_count == snapshot.item_count
            and acknowledged_manifest_sha256 == snapshot.manifest_sha256
            and device.last_acknowledged_revision >= snapshot.snapshot_revision
        )
    if snapshot.status != "ready":
        raise HTTPException(status_code=409, detail="Snapshot is not awaiting acknowledgement.")
    if snapshot.expires_at <= datetime.now(timezone.utc):
        snapshot.status = "expired"
        return False
    fingerprint = build_device_policy_fingerprint(
        db, user_id=auth.user.id, company_id=device.company_id
    )
    if fingerprint != snapshot.policy_fingerprint:
        snapshot.status = "invalidated"
        return False
    expected_page_count = math.ceil(snapshot.item_count / SNAPSHOT_PAGE_MAX_ITEMS)
    served_page_numbers = db.scalars(
        select(SyncDeviceSnapshotPageRead.page_number)
        .where(SyncDeviceSnapshotPageRead.snapshot_id == snapshot.id)
        .order_by(SyncDeviceSnapshotPageRead.page_number)
    ).all()
    if served_page_numbers != list(range(expected_page_count)):
        raise HTTPException(
            status_code=409,
            detail="The complete GM snapshot has not yet been requested from the server.",
        )
    stored_rows = db.scalars(
        select(SyncDeviceSnapshotItem)
        .where(SyncDeviceSnapshotItem.snapshot_id == snapshot.id)
        .order_by(SyncDeviceSnapshotItem.ordinal)
    ).all()
    stored_manifest = [
        _canonical_manifest_item(
            row.ordinal, row.entity_type, row.entity_id, row.payload,
            schema_version=row.schema_version,
            entity_revision=row.entity_revision,
        )
        for row in stored_rows
    ]
    actual_digest = compute_snapshot_manifest_sha256(stored_manifest)
    if (
        len(stored_rows) != snapshot.item_count
        or actual_digest != snapshot.manifest_sha256
        or acknowledged_item_count != snapshot.item_count
        or acknowledged_manifest_sha256 != snapshot.manifest_sha256
        or snapshot.snapshot_revision < device.last_acknowledged_revision
    ):
        snapshot.status = "invalidated"
        return False
    db.execute(
        update(SyncDeviceSnapshot)
        .where(
            SyncDeviceSnapshot.device_id == device.id,
            SyncDeviceSnapshot.id != snapshot.id,
            SyncDeviceSnapshot.status == "ready",
        )
        .values(status="invalidated")
    )
    device.last_delivered_revision = max(
        device.last_delivered_revision, snapshot.snapshot_revision
    )
    device.last_acknowledged_revision = snapshot.snapshot_revision
    device.last_seen_at = datetime.now(timezone.utc)
    snapshot.status = "acknowledged"
    snapshot.acknowledged_at = datetime.now(timezone.utc)
    db.flush()
    return True
