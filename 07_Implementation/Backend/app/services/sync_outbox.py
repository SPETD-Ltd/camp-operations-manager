import json
import uuid

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.sync_policy import get_sync_entity_policy, validate_sync_payload

from app.models import (
    SyncChange,
    SyncCompanySequence,
    SyncConflict,
    SyncEntityRevision,
    SyncOutboxEvent,
)


def _normalise_entity_type(value: str) -> str:
    value = value.strip().casefold()
    get_sync_entity_policy(value)
    return value


def record_sync_outbox_event(
    db: Session,
    *,
    company_id: uuid.UUID,
    entity_type: str,
    entity_id: uuid.UUID,
    operation_type: str,
    payload: dict[str, Any],
    actor_user_id: uuid.UUID,
    occurred_at: datetime | None = None,
    origin_device_id: uuid.UUID | None = None,
    source_change_id: uuid.UUID | None = None,
    schema_version: int = 1,
) -> SyncOutboxEvent:
    """Append one central change event inside the caller's transaction.

    The caller must commit or roll back the business mutation and this event
    together. This function deliberately does not commit.
    """
    entity_type = _normalise_entity_type(entity_type)
    if operation_type not in {"create", "update", "delete"}:
        raise ValueError("Unsupported synchronisation operation type.")
    if not isinstance(payload, dict):
        raise ValueError("Synchronisation payload must be a JSON object.")
    validate_sync_payload(entity_type, operation_type, payload, purpose="outbox")
    try:
        payload_size = len(
            json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8")
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("Synchronisation payload must be valid JSON data.") from exc
    if payload_size > 262144:
        raise ValueError("Synchronisation payload exceeds the 256 KB limit; media must use the separate file-transfer path.")
    if schema_version < 1:
        raise ValueError("Schema version must be positive.")

    occurred_at = occurred_at or datetime.now(timezone.utc)
    if occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
        raise ValueError("Synchronisation event time must include a timezone.")

    source_change = None
    if source_change_id is not None:
        if origin_device_id is None:
            raise ValueError("An inbound change event must retain its originating device.")
        source_change = db.scalar(
            select(SyncChange).where(
                SyncChange.id == source_change_id,
                SyncChange.company_id == company_id,
                SyncChange.device_id == origin_device_id,
            ).with_for_update()
        )
        if source_change is None:
            raise ValueError("The source change does not belong to this company and device.")

        existing = db.scalar(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == company_id,
                SyncOutboxEvent.source_change_id == source_change_id,
            )
        )
        if existing is not None:
            same_event = (
                existing.entity_type == entity_type
                and existing.entity_id == entity_id
                and existing.operation_type == operation_type
                and existing.payload == payload
                and existing.actor_user_id == actor_user_id
                and existing.origin_device_id == origin_device_id
            )
            if not same_event:
                raise ValueError("The source change was already committed with different event contents.")
            return existing

        if source_change.status != "received":
            raise ValueError("Only a newly received change can be centrally accepted.")
        if (
            source_change.entity_type != entity_type
            or source_change.entity_id != entity_id
            or source_change.operation_type != operation_type
            or source_change.payload != payload
            or source_change.origin_user_id != actor_user_id
            or source_change.occurred_at != occurred_at
        ):
            raise ValueError("The outbox event does not match its original device submission.")

    sequence_table = SyncCompanySequence.__table__
    db.execute(
        insert(sequence_table)
        .values(company_id=company_id, last_revision=0)
        .on_conflict_do_nothing(index_elements=[sequence_table.c.company_id])
    )
    sequence = db.scalar(
        select(SyncCompanySequence)
        .where(SyncCompanySequence.company_id == company_id)
        .with_for_update()
    )
    if sequence is None:
        raise RuntimeError("Could not initialise the company synchronisation sequence.")
    sequence.last_revision += 1

    entity_table = SyncEntityRevision.__table__
    db.execute(
        insert(entity_table)
        .values(
            id=uuid.uuid4(),
            company_id=company_id,
            entity_type=entity_type,
            entity_id=entity_id,
            current_revision=0,
        )
        .on_conflict_do_nothing(
            index_elements=[
                entity_table.c.company_id,
                entity_table.c.entity_type,
                entity_table.c.entity_id,
            ]
        )
    )
    entity_revision = db.scalar(
        select(SyncEntityRevision)
        .where(
            SyncEntityRevision.company_id == company_id,
            SyncEntityRevision.entity_type == entity_type,
            SyncEntityRevision.entity_id == entity_id,
        )
        .with_for_update()
    )
    if entity_revision is None:
        raise RuntimeError("Could not initialise the entity synchronisation revision.")
    entity_revision.current_revision += 1

    event = SyncOutboxEvent(
        company_id=company_id,
        company_revision=sequence.last_revision,
        entity_type=entity_type,
        entity_id=entity_id,
        entity_revision=entity_revision.current_revision,
        operation_type=operation_type,
        is_tombstone=(operation_type == "delete"),
        schema_version=schema_version,
        payload=payload,
        actor_user_id=actor_user_id,
        origin_device_id=origin_device_id,
        source_change_id=source_change_id,
        occurred_at=occurred_at,
    )
    db.add(event)
    db.flush()

    if source_change is not None:
        source_change.status = "accepted"
        source_change.processed_at = datetime.now(timezone.utc)

    return event


def record_sync_conflict(
    db: Session,
    *,
    company_id: uuid.UUID,
    sync_change_id: uuid.UUID,
    conflict_type: str,
    server_revision: int | None,
    details: dict[str, Any] | None = None,
) -> SyncConflict:
    """Preserve an incoming change as an unresolved conflict."""
    change = db.scalar(
        select(SyncChange)
        .where(
            SyncChange.id == sync_change_id,
            SyncChange.company_id == company_id,
        )
        .with_for_update()
    )
    if change is None:
        raise ValueError("Synchronisation change was not found in this company.")
    if change.status not in {"received", "conflict"}:
        raise ValueError("Only received changes can be placed into conflict.")
    if not isinstance(details or {}, dict):
        raise ValueError("Conflict details must be a JSON object.")
    try:
        details_size = len(
            json.dumps(details or {}, separators=(",", ":"), allow_nan=False).encode("utf-8")
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("Conflict details must be valid JSON data.") from exc
    if details_size > 262144:
        raise ValueError("Conflict details exceed the 256 KB limit.")

    existing = db.scalar(
        select(SyncConflict).where(
            SyncConflict.company_id == company_id,
            SyncConflict.sync_change_id == sync_change_id,
        )
    )
    if existing is not None:
        return existing

    conflict = SyncConflict(
        company_id=company_id,
        sync_change_id=change.id,
        entity_type=change.entity_type,
        entity_id=change.entity_id,
        base_revision=change.base_revision,
        server_revision=server_revision,
        conflict_type=conflict_type,
        status="open",
        details=details or {},
    )
    db.add(conflict)
    change.status = "conflict"
    db.flush()
    return conflict
