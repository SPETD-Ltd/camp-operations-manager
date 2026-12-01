"""Durable per-device sequencing primitives for future filtered Android feeds.

No HTTP route calls these functions yet. Android remains disabled until the
snapshot, invalidation, tombstone and end-to-end delivery protocol is complete.
"""

import hashlib
import json
import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models import (
    CompanyMembership,
    MembershipRole,
    Permission,
    Role,
    RolePermission,
    SyncDevice,
    SyncDeviceDeliveryEntry,
    SyncDeviceDeliveryState,
    SyncOutboxEvent,
)
from app.security import CurrentAuth
from app.services.sync_delivery import serialize_sync_entity
from app.authorization import require_company_permission


def build_device_policy_fingerprint(
    db: Session, *, user_id: uuid.UUID, company_id: uuid.UUID
) -> str:
    """Hash the current membership and effective scoped permission grants."""
    membership = db.scalar(
        select(CompanyMembership).where(
            CompanyMembership.user_id == user_id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
        )
    )
    if membership is None:
        raise HTTPException(status_code=404, detail="Company not found.")

    rows = db.execute(
        select(
            MembershipRole.id,
            MembershipRole.role_id,
            MembershipRole.scope_type,
            MembershipRole.site_id,
            MembershipRole.department_id,
            MembershipRole.project_id,
            Permission.code,
        )
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(
            MembershipRole.membership_id == membership.id,
            MembershipRole.company_id == company_id,
            MembershipRole.is_active.is_(True),
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
        )
        .order_by(
            MembershipRole.id,
            Permission.code,
        )
    ).all()

    grants = [
        {
            "membership_role_id": str(row.id),
            "role_id": str(row.role_id),
            "scope_type": row.scope_type,
            "site_id": str(row.site_id) if row.site_id else None,
            "department_id": str(row.department_id) if row.department_id else None,
            "project_id": str(row.project_id) if row.project_id else None,
            "permission": row.code,
        }
        for row in rows
    ]
    canonical = json.dumps(
        {"membership_id": str(membership.id), "grants": grants},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def get_or_refresh_device_delivery_state(
    db: Session, *, device: SyncDevice, auth: CurrentAuth
) -> SyncDeviceDeliveryState:
    """Create state or invalidate the old feed when effective grants change.

    A changed entitlement always requires a fresh snapshot. Existing delivery
    entries are discarded and the old sequence range is retired, so an old
    acknowledgement cannot advance the new policy epoch.
    """
    if device.device_type != "android":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Filtered delivery state is only defined for Android devices.",
        )
    if device.revoked_at is not None:
        raise HTTPException(status_code=401, detail="Device registration is revoked.")

    membership = require_company_permission(
        db, auth, device.company_id, "sync.connect"
    )
    if membership.id != device.membership_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Device is not authorised for this account.",
        )
    fingerprint = build_device_policy_fingerprint(
        db, user_id=auth.user.id, company_id=device.company_id
    )
    state = db.scalar(
        select(SyncDeviceDeliveryState)
        .where(SyncDeviceDeliveryState.device_id == device.id)
        .with_for_update()
    )
    if state is None:
        state = SyncDeviceDeliveryState(
            device_id=device.id,
            company_id=device.company_id,
            scanned_through_revision=0,
            next_delivery_sequence=1,
            last_acknowledged_sequence=0,
            policy_epoch=1,
            policy_fingerprint=fingerprint,
            snapshot_required=True,
        )
        db.add(state)
        db.flush()
        return state

    if state.policy_fingerprint != fingerprint:
        db.execute(
            delete(SyncDeviceDeliveryEntry).where(
                SyncDeviceDeliveryEntry.device_id == device.id
            )
        )
        state.policy_epoch += 1
        state.policy_fingerprint = fingerprint
        state.scanned_through_revision = 0
        state.last_acknowledged_sequence = state.next_delivery_sequence - 1
        state.snapshot_required = True
        db.flush()
    return state


def complete_device_snapshot(
    db: Session,
    *,
    state: SyncDeviceDeliveryState,
    snapshot_revision: int,
) -> None:
    """Finish a separately-authorised snapshot at a captured company revision."""
    if snapshot_revision < 0:
        raise ValueError("Snapshot revision cannot be negative.")
    if not state.snapshot_required:
        raise ValueError("A device snapshot is not currently required.")
    db.execute(
        delete(SyncDeviceDeliveryEntry).where(
            SyncDeviceDeliveryEntry.device_id == state.device_id
        )
    )
    state.scanned_through_revision = snapshot_revision
    state.last_acknowledged_sequence = state.next_delivery_sequence - 1
    state.snapshot_required = False
    db.flush()


def record_device_delivery(
    db: Session,
    *,
    state: SyncDeviceDeliveryState,
    event: SyncOutboxEvent,
    record,
) -> SyncDeviceDeliveryEntry:
    """Issue a currently-authorised record projection in the device sequence.

    The outbox payload is never copied into the delivery ledger. The caller
    must resolve the current record through the entity scope query; this
    function verifies identity and invokes the registered field serializer.
    Delete/tombstone delivery remains deliberately unsupported until its
    prior-recipient and cache-removal policy is implemented.
    """
    if state.snapshot_required:
        raise ValueError("A fresh device snapshot must complete before delta delivery.")
    if event.company_id != state.company_id:
        raise ValueError("Outbox event belongs to another company.")
    if event.is_tombstone or event.operation_type == "delete":
        raise ValueError("Tombstone delivery is not implemented; refusing to issue this event.")
    if getattr(record, "id", None) != event.entity_id or getattr(record, "company_id", None) != state.company_id:
        raise ValueError("Resolved record does not match the outbox event identity.")
    projection = serialize_sync_entity(event.entity_type, record)
    existing = db.scalar(
        select(SyncDeviceDeliveryEntry).where(
            SyncDeviceDeliveryEntry.device_id == state.device_id,
            SyncDeviceDeliveryEntry.outbox_event_id == event.id,
        )
    )
    if existing is not None:
        if existing.policy_epoch != state.policy_epoch:
            raise RuntimeError("Existing delivery entry belongs to an obsolete policy epoch.")
        return existing
    if event.company_revision <= state.scanned_through_revision:
        raise ValueError("Cannot issue an event behind the scanned-through watermark.")

    entry = SyncDeviceDeliveryEntry(
        device_id=state.device_id,
        company_id=state.company_id,
        delivery_sequence=state.next_delivery_sequence,
        outbox_event_id=event.id,
        company_revision=event.company_revision,
        entity_type=event.entity_type,
        entity_id=event.entity_id,
        entity_revision=event.entity_revision,
        operation_type=event.operation_type,
        is_tombstone=False,
        schema_version=event.schema_version,
        payload=projection,
        policy_epoch=state.policy_epoch,
    )
    state.next_delivery_sequence += 1
    db.add(entry)
    db.flush()
    return entry


def advance_device_scan_watermark(
    state: SyncDeviceDeliveryState, *, through_revision: int
) -> None:
    """Commit the global scan position after every event in that range is evaluated."""
    if state.snapshot_required:
        raise ValueError("Cannot scan deltas while a fresh snapshot is required.")
    if through_revision < state.scanned_through_revision:
        raise ValueError("Device scan watermark cannot move backwards.")
    state.scanned_through_revision = through_revision


def acknowledge_device_delivery(
    db: Session,
    state: SyncDeviceDeliveryState,
    *,
    through_sequence: int,
) -> None:
    """Acknowledge only a contiguous device-local sequence actually issued."""
    if state.snapshot_required:
        raise ValueError("Cannot acknowledge deltas while a fresh snapshot is required.")
    current = state.last_acknowledged_sequence
    highest_issued = state.next_delivery_sequence - 1
    if through_sequence < current:
        raise HTTPException(
            status_code=409, detail="Device delivery acknowledgement cannot move backwards."
        )
    if through_sequence > highest_issued:
        raise HTTPException(
            status_code=422, detail="Device cannot acknowledge a sequence not issued to it."
        )
    if through_sequence == current:
        return

    issued_count = db.scalar(
        select(func.count(SyncDeviceDeliveryEntry.id)).where(
            SyncDeviceDeliveryEntry.device_id == state.device_id,
            SyncDeviceDeliveryEntry.policy_epoch == state.policy_epoch,
            SyncDeviceDeliveryEntry.delivery_sequence > current,
            SyncDeviceDeliveryEntry.delivery_sequence <= through_sequence,
        )
    )
    if issued_count != through_sequence - current:
        raise HTTPException(
            status_code=409,
            detail="Device delivery sequence is incomplete; a fresh page is required.",
        )
    state.last_acknowledged_sequence = through_sequence


def list_pending_device_deliveries(
    db: Session, *, state: SyncDeviceDeliveryState, limit: int = 100
) -> list[SyncDeviceDeliveryEntry]:
    """Read stable, unacknowledged, pre-serialised deliveries in sequence order.

    This deliberately returns the delivery ledger projection, never the raw
    outbox event or its payload.
    """
    if not 1 <= limit <= 500:
        raise ValueError("Delivery page limit must be between 1 and 500.")
    if state.snapshot_required:
        return []
    return db.scalars(
        select(SyncDeviceDeliveryEntry)
        .where(
            SyncDeviceDeliveryEntry.device_id == state.device_id,
            SyncDeviceDeliveryEntry.policy_epoch == state.policy_epoch,
            SyncDeviceDeliveryEntry.delivery_sequence > state.last_acknowledged_sequence,
        )
        .order_by(SyncDeviceDeliveryEntry.delivery_sequence)
        .limit(limit)
    ).all()
