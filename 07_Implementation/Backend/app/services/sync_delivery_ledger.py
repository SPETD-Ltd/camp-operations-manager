"""Durable per-device sequencing primitives for filtered Android feeds.

The snapshot and filtered-delta APIs share the transaction-boundary helper
below. Android entity delivery remains disabled in the registry until domain
invalidation, tombstones and end-to-end recovery are complete.
"""

import hashlib
import json
import uuid

from sqlalchemy import delete, func, select, text, update
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models import (
    CompanyMembership,
    Employee,
    Project,
    OperationalTask,
    OperationalTaskStatusHistory,
    OperationalTaskDependency,
    OperationalTaskContributor,
    OperationalTaskAssignmentHistory,
    OperationalTaskWorkforceRequirement,
    MembershipRole,
    Permission,
    Role,
    RolePermission,
    SyncDevice,
    SyncDeviceDeliveryEntry,
    SyncDeviceDeliveryState,
    SyncDeviceDeliveredEntity,
    SyncDeviceSnapshot,
    SyncOutboxEvent,
    SyncCompanySequence,
)
from app.security import CurrentAuth
from app.services.sync_delivery import (
    build_android_delivery_statement,
    resolve_android_sync_entity,
    serialize_sync_entity,
    build_task_serialization_context,
    build_task_contributor_serialization_context,
    build_task_assignment_history_serialization_context,
    build_task_workforce_requirement_serialization_context,
)
from app.sync_policy import SYNC_ENTITY_POLICIES, get_sync_entity_policy
from app.authorization import require_company_permission


GM_REQUIRED_REFERENCE_PERMISSIONS = (
    "employees.read",
    "operational_plans.read",
    "project_locations.read",
    "positions.read",
    "competencies.read",
    "authorisations.read",
)


def gm_replica_required_permissions() -> frozenset[str]:
    """Return every domain read permission needed for a complete GM projection."""
    return frozenset(
        {policy.read_permission for policy in SYNC_ENTITY_POLICIES.values()}
        | set(GM_REQUIRED_REFERENCE_PERMISSIONS)
    )


def require_gm_replica_company_permissions(
    db: Session, *, auth: CurrentAuth, company_id: uuid.UUID
) -> None:
    """Require all GM projection read permissions at company scope in one query.

    GM deltas are a contiguous company-wide event stream. A scoped read grant
    can be sufficient for an ordinary endpoint while silently producing only
    part of a snapshot. That partial baseline must never authorise the full
    company stream, even when its permission fingerprint remains unchanged.
    """
    required = gm_replica_required_permissions()
    membership = db.scalar(
        select(CompanyMembership).where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
        )
    )
    if membership is None:
        raise HTTPException(status_code=404, detail="Company not found.")

    granted = set(
        db.scalars(
            select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .join(Role, Role.id == RolePermission.role_id)
            .join(MembershipRole, MembershipRole.role_id == Role.id)
            .where(
                MembershipRole.membership_id == membership.id,
                MembershipRole.company_id == company_id,
                MembershipRole.is_active.is_(True),
                MembershipRole.scope_type == "company",
                Role.company_id == company_id,
                Role.is_system_role.is_(False),
                Permission.code.in_(required),
            )
            .distinct()
        ).all()
    )
    if granted != required:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Complete company-wide read permissions are required for a GM replica.",
        )


def require_gm_replica_reference_permissions(
    db: Session, *, auth: CurrentAuth, company_id: uuid.UUID
) -> None:
    """Backward-compatible alias for the complete GM projection entitlement."""
    require_gm_replica_company_permissions(
        db, auth=auth, company_id=company_id
    )


def begin_consistent_sync_snapshot_transaction(db: Session) -> None:
    """Restart a read-only preflight session as a PostgreSQL repeatable-read transaction.

    FastAPI authentication dependencies may already have queried through this
    Session, so a snapshot endpoint cannot safely change isolation in-place.
    Call this after preflight authentication and after the caller has explicitly
    rolled back the read-only preflight transaction, but before reading the
    snapshot revision or any entity rows. It starts REPEATABLE READ and makes
    the first subsequent data query establish the MVCC snapshot used for both
    the company revision and all snapshot data.

    The caller must revalidate the auth session, user, device, membership and
    sync.connect permission inside the new transaction. This function refuses
    pending ORM writes and refuses to run inside any active transaction, so it
    cannot silently roll back flushed writes. The transaction remains read/write
    because snapshot metadata and cache-manifest rows may be persisted in it.
    """
    if db.new or db.dirty or db.deleted:
        raise RuntimeError(
            "Cannot restart a sync snapshot transaction with pending ORM writes."
        )

    if db.in_transaction():
        raise RuntimeError(
            "The read-only preflight transaction must be ended before starting "
            "a consistent sync snapshot transaction."
        )

    db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))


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
    registry = [
        {
            "entity_type": policy.entity_type,
            "delivery_permission": policy.delivery_permission,
            "read_permission": policy.read_permission,
            "scope_kind": policy.scope_kind,
            "delivery_fields": sorted(policy.delivery_fields),
            "schema_version": policy.delivery_schema_version,
            "android_enabled": policy.android_enabled,
        }
        for policy in sorted(
            SYNC_ENTITY_POLICIES.values(), key=lambda item: item.entity_type
        )
    ]
    canonical = json.dumps(
        {"membership_id": str(membership.id), "grants": grants, "registry": registry},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def require_current_gm_snapshot_entitlement(
    db: Session, *, device: SyncDevice, auth: CurrentAuth
) -> None:
    """Refuse GM deltas unless the snapshot and current grants are complete.

    The legacy GM feed is a contiguous company-revision stream, so it cannot
    silently filter individual events. Its permission boundary is the complete
    acknowledged GM snapshot. Every pull and acknowledgement must retain all
    required company-wide read grants and match the baseline fingerprint.
    """
    if device.device_type != "gm_desktop":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The full-company entitlement check is reserved for GM devices.",
        )

    # A matching fingerprint only proves that grants have not changed. It does
    # not prove that the original snapshot was complete. Recheck the required
    # company-wide projection permissions on every GM delta pull/acknowledgement.
    require_gm_replica_company_permissions(
        db, auth=auth, company_id=device.company_id
    )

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
    if snapshot is None or snapshot.snapshot_revision > device.last_acknowledged_revision:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A complete acknowledged GM snapshot is required before delta delivery.",
        )

    current_fingerprint = build_device_policy_fingerprint(
        db, user_id=auth.user.id, company_id=device.company_id
    )
    if snapshot.policy_fingerprint != current_fingerprint:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="GM replica permissions changed. Install a replacement snapshot before continuing.",
        )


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
        invalidate_device_delivery_state(db, state=state)
        state.policy_fingerprint = fingerprint
        db.flush()
    return state


def invalidate_device_delivery_state(
    db: Session, *, state: SyncDeviceDeliveryState
) -> None:
    """Retire all issued deltas and require a cache-replacing snapshot."""
    db.execute(
        delete(SyncDeviceDeliveryEntry).where(
            SyncDeviceDeliveryEntry.device_id == state.device_id
        )
    )
    db.execute(
        delete(SyncDeviceDeliveredEntity).where(
            SyncDeviceDeliveredEntity.device_id == state.device_id
        )
    )
    db.execute(
        update(SyncDeviceSnapshot)
        .where(
            SyncDeviceSnapshot.device_id == state.device_id,
            SyncDeviceSnapshot.status == "ready",
        )
        .values(status="invalidated")
    )
    state.policy_epoch += 1
    state.scanned_through_revision = 0
    state.last_acknowledged_sequence = state.next_delivery_sequence - 1
    state.snapshot_required = True
    state.last_scope_validation_date = None
    db.flush()


def validate_device_scope_manifest_if_date_changed(
    db: Session,
    *,
    state: SyncDeviceDeliveryState,
    auth: CurrentAuth,
) -> bool:
    """Reconcile the complete authorised identity set when the calendar date changes.

    Employee access is based on assignments whose start/end dates are active
    today. Those boundaries can change visibility without a business write or
    outbox event at midnight. On the first delta pull of a new database-local
    date, compare the complete current authorised identity set with the device
    cache manifest. Any addition or removal forces a cache-replacing snapshot.
    """
    today = db.scalar(select(func.current_date()))
    if state.last_scope_validation_date == today:
        return False

    current_identities: set[tuple[str, uuid.UUID]] = set()
    task_employee_reference_reconciliation_required = False
    entity_models = {
        "employee": Employee,
        "project": Project,
        "task": OperationalTask,
        "task_status_history": OperationalTaskStatusHistory,
        "task_dependency": OperationalTaskDependency,
        "task_contributor": OperationalTaskContributor,
        "task_assignment_history": OperationalTaskAssignmentHistory,
        "task_workforce_requirement": OperationalTaskWorkforceRequirement,
    }
    for policy in sorted(
        SYNC_ENTITY_POLICIES.values(), key=lambda item: item.entity_type
    ):
        if not policy.android_enabled:
            continue
        model = entity_models.get(policy.scope_kind)
        if model is None:
            raise RuntimeError(
                f"No delivery model is registered for '{policy.entity_type}'."
            )
        try:
            records = db.scalars(
                build_android_delivery_statement(
                    db, auth, state.company_id, policy.entity_type
                ).order_by(model.id).limit(100_001)
            ).all()
        except HTTPException as exc:
            if exc.status_code == 403:
                continue
            raise
        if len(records) > 100_000:
            invalidate_device_delivery_state(db, state=state)
            db.flush()
            return True
        if policy.entity_type == "task" and any(
            record.responsible_employee_id is not None for record in records
        ):
            # Employee read visibility can change at assignment date boundaries
            # without a task write. The cache ledger stores identities, not
            # caller-specific reference visibility, so force a fresh snapshot.
            task_employee_reference_reconciliation_required = True
        if policy.entity_type == "task_contributor" and any(
            record.employee_id is not None for record in records
        ):
            # Contributor employee IDs are independently redacted by employees.read.
            # Assignment date boundaries can therefore change the serialized
            # reference without changing the contributor row itself.
            task_employee_reference_reconciliation_required = True
        if policy.entity_type == "task_assignment_history" and any(
            record.previous_employee_id is not None or record.new_employee_id is not None
            for record in records
        ):
            # Either assignment endpoint can gain or lose employees.read visibility
            # at an assignment date boundary without a history-row mutation.
            task_employee_reference_reconciliation_required = True
        current_identities.update(
            (policy.entity_type, record.id) for record in records
        )
        if len(current_identities) > 100_000:
            invalidate_device_delivery_state(db, state=state)
            db.flush()
            return True

    if task_employee_reference_reconciliation_required:
        invalidate_device_delivery_state(db, state=state)
        db.flush()
        return True

    delivered_identities = set(
        db.execute(
            select(
                SyncDeviceDeliveredEntity.entity_type,
                SyncDeviceDeliveredEntity.entity_id,
            ).where(
                SyncDeviceDeliveredEntity.device_id == state.device_id,
                SyncDeviceDeliveredEntity.company_id == state.company_id,
                SyncDeviceDeliveredEntity.policy_epoch == state.policy_epoch,
            )
        ).all()
    )
    if current_identities != delivered_identities:
        invalidate_device_delivery_state(db, state=state)
        db.flush()
        return True

    state.last_scope_validation_date = today
    db.flush()
    return False


def complete_device_snapshot(
    db: Session,
    *,
    state: SyncDeviceDeliveryState,
    auth: CurrentAuth,
    snapshot_revision: int,
    snapshot_entities: list[tuple[str, object]],
) -> bool:
    """Legacy internal snapshot-manifest validator retained for ledger tests.

    Do not expose this function through an HTTP route. The staged
    sync_snapshot.acknowledge_device_snapshot flow is the only planned Android
    cursor activation path.

    Returns False after invalidating the attempted snapshot if effective grants
    changed or any supplied record no longer resolves through its current
    Android scope query. The caller must commit that invalidation and restart
    snapshot generation; it must not send the stale snapshot to the device.
    """
    if snapshot_revision < 0:
        raise ValueError("Snapshot revision cannot be negative.")
    if not state.snapshot_required:
        raise ValueError("A device snapshot is not currently required.")

    device = db.scalar(
        select(SyncDevice)
        .where(SyncDevice.id == state.device_id)
        .with_for_update()
    )
    if device is None or device.revoked_at is not None:
        raise HTTPException(status_code=401, detail="Device registration is unavailable.")
    if device.device_type != "android":
        raise HTTPException(status_code=403, detail="Snapshot delivery is only defined for Android devices.")
    membership = require_company_permission(
        db, auth, state.company_id, "sync.connect"
    )
    if membership.id != device.membership_id:
        raise HTTPException(
            status_code=403,
            detail="Device is not authorised for this account.",
        )
    latest_company_revision = db.scalar(
        select(SyncCompanySequence.last_revision).where(
            SyncCompanySequence.company_id == state.company_id
        )
    ) or 0
    if snapshot_revision > latest_company_revision:
        raise ValueError("Snapshot revision cannot be ahead of the company outbox.")

    current_fingerprint = build_device_policy_fingerprint(
        db, user_id=auth.user.id, company_id=state.company_id
    )
    if current_fingerprint != state.policy_fingerprint:
        invalidate_device_delivery_state(db, state=state)
        state.policy_fingerprint = current_fingerprint
        db.flush()
        return False

    seen: set[tuple[str, uuid.UUID]] = set()
    resolved_entities: list[tuple[str, object]] = []
    for entity_type, submitted_record in snapshot_entities:
        policy = get_sync_entity_policy(entity_type)
        if not policy.android_enabled:
            raise ValueError(
                f"Snapshot includes Android-disabled entity '{policy.entity_type}'."
            )
        try:
            record = resolve_android_sync_entity(
                db,
                auth,
                state.company_id,
                policy.entity_type,
                submitted_record.id,
            )
        except HTTPException as exc:
            if exc.status_code not in {403, 404}:
                raise
            invalidate_device_delivery_state(db, state=state)
            db.flush()
            return False
        identity = (policy.entity_type, record.id)
        if identity in seen:
            raise ValueError("Snapshot contains a duplicate entity identity.")
        seen.add(identity)
        resolved_entities.append((policy.entity_type, record))

    task_records = [
        record for entity_type, record in resolved_entities
        if entity_type == "task"
    ]
    task_context = (
        build_task_serialization_context(
            db, auth, state.company_id, task_records
        )
        if task_records else None
    )
    for entity_type, record in resolved_entities:
        serialize_sync_entity(
            entity_type,
            record,
            context=task_context if entity_type == "task" else None,
        )

    # Recheck after resolving the complete snapshot manifest. A role or policy
    # change during generation invalidates the snapshot rather than blessing it.
    final_fingerprint = build_device_policy_fingerprint(
        db, user_id=auth.user.id, company_id=state.company_id
    )
    if final_fingerprint != state.policy_fingerprint:
        invalidate_device_delivery_state(db, state=state)
        state.policy_fingerprint = final_fingerprint
        db.flush()
        return False

    db.execute(
        delete(SyncDeviceDeliveryEntry).where(
            SyncDeviceDeliveryEntry.device_id == state.device_id
        )
    )
    db.execute(
        delete(SyncDeviceDeliveredEntity).where(
            SyncDeviceDeliveredEntity.device_id == state.device_id
        )
    )
    for entity_type, record in resolved_entities:
        db.add(
            SyncDeviceDeliveredEntity(
                device_id=state.device_id,
                company_id=state.company_id,
                entity_type=entity_type,
                entity_id=record.id,
                policy_epoch=state.policy_epoch,
                last_delivered_company_revision=snapshot_revision,
            )
        )
    state.scanned_through_revision = snapshot_revision
    state.last_acknowledged_sequence = state.next_delivery_sequence - 1
    state.snapshot_required = False
    state.last_scope_validation_date = db.scalar(select(func.current_date()))
    db.flush()
    return True


def record_device_delivery(
    db: Session,
    *,
    state: SyncDeviceDeliveryState,
    event: SyncOutboxEvent,
    record,
    auth: CurrentAuth | None = None,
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
    policy = get_sync_entity_policy(event.entity_type)
    if not policy.android_enabled:
        raise ValueError("Android delivery is not enabled for this entity type.")
    context = None
    if event.entity_type == "task":
        if auth is None:
            raise ValueError("Task delivery requires authenticated reference visibility context.")
        context = build_task_serialization_context(db, auth, state.company_id, [record])
    elif event.entity_type == "task_contributor":
        if auth is None:
            raise ValueError("Task contributor delivery requires employee visibility context.")
        context = build_task_contributor_serialization_context(
            db, auth, state.company_id, [record]
        )
    elif event.entity_type == "task_assignment_history":
        if auth is None:
            raise ValueError("Task assignment history delivery requires employee visibility context.")
        context = build_task_assignment_history_serialization_context(
            db, auth, state.company_id, [record]
        )
    elif event.entity_type == "task_workforce_requirement":
        if auth is None:
            raise ValueError("Task workforce requirement delivery requires catalogue visibility context.")
        context = build_task_workforce_requirement_serialization_context(
            db, auth, state.company_id, [record]
        )
    projection = serialize_sync_entity(event.entity_type, record, context=context)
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
        schema_version=policy.delivery_schema_version,
        payload=projection,
        policy_epoch=state.policy_epoch,
    )
    state.next_delivery_sequence += 1
    db.add(entry)
    delivered_entity = db.scalar(
        select(SyncDeviceDeliveredEntity)
        .where(
            SyncDeviceDeliveredEntity.device_id == state.device_id,
            SyncDeviceDeliveredEntity.entity_type == event.entity_type,
            SyncDeviceDeliveredEntity.entity_id == event.entity_id,
        )
        .with_for_update()
    )
    if delivered_entity is None:
        delivered_entity = SyncDeviceDeliveredEntity(
            device_id=state.device_id,
            company_id=state.company_id,
            entity_type=event.entity_type,
            entity_id=event.entity_id,
            policy_epoch=state.policy_epoch,
            last_delivered_company_revision=event.company_revision,
        )
        db.add(delivered_entity)
    else:
        delivered_entity.policy_epoch = state.policy_epoch
        delivered_entity.last_delivered_company_revision = event.company_revision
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


def scan_android_device_outbox(
    db: Session,
    *,
    device: SyncDevice,
    auth: CurrentAuth,
    limit: int = 100,
) -> dict:
    """Scan a bounded company outbox range into this device's filtered ledger.

    Disabled entity types are deliberately skipped. Current record scope is
    resolved in SQL before serialisation. If an entity that was previously
    delivered becomes inaccessible or is deleted, the device is forced into
    a full cache-replacing snapshot instead of silently retaining stale data.
    All entries and the scanned-through watermark belong to the caller's
    transaction, so a rollback cannot lose filtered or delivered events.
    """
    if not 1 <= limit <= 500:
        raise ValueError("Outbox scan limit must be between 1 and 500.")
    state = get_or_refresh_device_delivery_state(db, device=device, auth=auth)
    if state.snapshot_required:
        return {
            "state": state,
            "scanned_count": 0,
            "delivered_count": 0,
            "skipped_count": 0,
            "has_more": False,
            "snapshot_required": True,
        }

    if validate_device_scope_manifest_if_date_changed(
        db, state=state, auth=auth
    ):
        return {
            "state": state,
            "scanned_count": 0,
            "delivered_count": 0,
            "skipped_count": 0,
            "has_more": False,
            "snapshot_required": True,
        }

    events = db.scalars(
        select(SyncOutboxEvent)
        .where(
            SyncOutboxEvent.company_id == device.company_id,
            SyncOutboxEvent.company_revision > state.scanned_through_revision,
        )
        .order_by(SyncOutboxEvent.company_revision)
        .limit(limit)
    ).all()

    delivered_count = 0
    skipped_count = 0
    processed_count = 0
    for event in events:
        processed_count += 1
        try:
            policy = get_sync_entity_policy(event.entity_type)
        except ValueError as exc:
            raise HTTPException(
                status_code=409,
                detail="An outbox entity has no current delivery policy; device recovery is required.",
            ) from exc

        if (
            event.entity_type == "employee"
            and "is_active" in event.payload
            and SYNC_ENTITY_POLICIES["task"].android_enabled
        ):
            # Employee assignment/scope-refresh events can change whether a
            # cached Task may disclose its responsible employee UUID. The
            # device ledger stores Task identities, not reference visibility.
            # If any Task is cached, replace the cache before processing more
            # events, even when employee profile delivery itself is disabled.
            cached_task_exists = db.scalar(
                select(SyncDeviceDeliveredEntity.id).where(
                    SyncDeviceDeliveredEntity.device_id == device.id,
                    SyncDeviceDeliveredEntity.entity_type == "task",
                    SyncDeviceDeliveredEntity.policy_epoch == state.policy_epoch,
                ).limit(1)
            ) is not None
            if cached_task_exists:
                invalidate_device_delivery_state(db, state=state)
                return {
                    "state": state,
                    "scanned_count": processed_count,
                    "delivered_count": delivered_count,
                    "skipped_count": skipped_count,
                    "has_more": False,
                    "snapshot_required": True,
                }

        if not policy.android_enabled:
            skipped_count += 1
            continue

        previously_delivered = db.scalar(
            select(SyncDeviceDeliveredEntity.id).where(
                SyncDeviceDeliveredEntity.device_id == device.id,
                SyncDeviceDeliveredEntity.entity_type == event.entity_type,
                SyncDeviceDeliveredEntity.entity_id == event.entity_id,
                SyncDeviceDeliveredEntity.policy_epoch == state.policy_epoch,
            ).limit(1)
        ) is not None

        if event.is_tombstone or event.operation_type == "delete":
            if previously_delivered:
                invalidate_device_delivery_state(db, state=state)
                return {
                    "state": state,
                    "scanned_count": processed_count,
                    "delivered_count": delivered_count,
                    "skipped_count": skipped_count,
                    "has_more": False,
                    "snapshot_required": True,
                }
            skipped_count += 1
            continue

        try:
            record = resolve_android_sync_entity(
                db, auth, device.company_id, event.entity_type, event.entity_id
            )
        except HTTPException as exc:
            if exc.status_code not in {403, 404}:
                raise
            if previously_delivered:
                invalidate_device_delivery_state(db, state=state)
                return {
                    "state": state,
                    "scanned_count": processed_count,
                    "delivered_count": delivered_count,
                    "skipped_count": skipped_count,
                    "has_more": False,
                    "snapshot_required": True,
                }
            skipped_count += 1
            continue

        if not previously_delivered and event.operation_type != "create":
            # An update cannot initialise a record the device has never cached.
            # This occurs, for example, when an employee becomes visible after
            # an assignment change. Require a complete cache replacement.
            invalidate_device_delivery_state(db, state=state)
            return {
                "state": state,
                "scanned_count": processed_count,
                "delivered_count": delivered_count,
                "skipped_count": skipped_count,
                "has_more": False,
                "snapshot_required": True,
            }

        if event.entity_type in {
            "task_status_history", "task_dependency", "task_contributor",
            "task_assignment_history", "task_workforce_requirement",
        }:
            parent_task_ids = (
                (record.task_id,)
                if event.entity_type in {
                    "task_status_history", "task_contributor", "task_assignment_history",
                    "task_workforce_requirement"
                }
                else (record.prerequisite_task_id, record.dependent_task_id)
            )
            cached_parent_count = db.scalar(
                select(func.count(SyncDeviceDeliveredEntity.id)).where(
                    SyncDeviceDeliveredEntity.device_id == device.id,
                    SyncDeviceDeliveredEntity.company_id == device.company_id,
                    SyncDeviceDeliveredEntity.entity_type == "task",
                    SyncDeviceDeliveredEntity.entity_id.in_(parent_task_ids),
                    SyncDeviceDeliveredEntity.policy_epoch == state.policy_epoch,
                )
            ) or 0
            if cached_parent_count != len(set(parent_task_ids)):
                # Never let a child row or relationship appear without all
                # of its parent Task roots in this device's current manifest.
                invalidate_device_delivery_state(db, state=state)
                return {
                    "state": state,
                    "scanned_count": processed_count,
                    "delivered_count": delivered_count,
                    "skipped_count": skipped_count,
                    "has_more": False,
                    "snapshot_required": True,
                }

        record_device_delivery(
            db, state=state, event=event, record=record, auth=auth
        )
        delivered_count += 1

    if events:
        advance_device_scan_watermark(
            state, through_revision=events[-1].company_revision
        )
    has_more = db.scalar(
        select(SyncOutboxEvent.id)
        .where(
            SyncOutboxEvent.company_id == device.company_id,
            SyncOutboxEvent.company_revision > state.scanned_through_revision,
        )
        .limit(1)
    ) is not None
    return {
        "state": state,
        "scanned_count": len(events),
        "delivered_count": delivered_count,
        "skipped_count": skipped_count,
        "has_more": has_more,
        "snapshot_required": state.snapshot_required,
    }
