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


def _full_company_create_projection(
    db: Session, *, company_id: uuid.UUID, entity_type: str, entity_id: uuid.UUID
) -> dict[str, Any]:
    """Capture an immutable safe projection or approved Task child marker."""
    # Imported lazily so the outbox's policy/validation layer remains the
    # lower-level dependency during application startup.
    from app.models import (
        AuthorisationDefinition,
        CompetencyDefinition,
        Employee,
        Position,
        Project,
        ProjectLocationAssignment,
    )
    from app.services.sync_delivery import (
        SYNC_ENTITY_MODELS,
        SyncSerializationContext,
        serialize_sync_entity,
    )

    model = SYNC_ENTITY_MODELS.get(entity_type)
    if model is None:
        raise ValueError(
            f"No immutable create projection model is registered for '{entity_type}'."
        )

    # The caller's business mutation and this event share one transaction.
    # Flush first so newly-created aggregate roots and their child rows can be
    # resolved and serialised from this exact transaction, never at pull time.
    db.flush()
    record = db.get(model, entity_id)
    if record is None or record.company_id != company_id:
        raise ValueError(
            f"The '{entity_type}' create event does not resolve to its company record."
        )

    # Task children deliberately store producer-approved change markers,
    # not full delivery projections. Recipient-specific projections are built
    # only when an authorised GM pulls the event.
    if entity_type == "task_status_history":
        return {
            "project_id": str(record.project_id),
            "task_id": str(record.task_id),
            "previous_status": record.previous_status,
            "new_status": record.new_status,
            "changed_at": record.changed_at.isoformat(),
        }
    if entity_type == "task_dependency":
        return {
            "project_id": str(record.project_id),
            "prerequisite_task_id": str(record.prerequisite_task_id),
            "dependent_task_id": str(record.dependent_task_id),
            "relationship_type": record.relationship_type,
            "lag_days": record.lag_days,
            "is_active": record.is_active,
            "created_at": record.created_at.isoformat(),
        }
    if entity_type == "task_contributor":
        return {
            "project_id": str(record.project_id),
            "task_id": str(record.task_id),
            "added_at": record.added_at.isoformat(),
        }
    if entity_type == "task_assignment_history":
        return {
            "project_id": str(record.project_id),
            "task_id": str(record.task_id),
            "assigned_at": record.assigned_at.isoformat(),
        }
    if entity_type == "task_workforce_requirement":
        return {
            "project_id": str(record.project_id),
            "task_id": str(record.task_id),
            "requirement_code": record.requirement_code,
            "version_number": record.version_number,
        }

    context = None
    if entity_type == "task":
        employee_ids = (
            {record.responsible_employee_id}
            if record.responsible_employee_id is not None else set()
        )
        visible_employee_ids = frozenset(
            db.scalars(
                select(Employee.id).where(
                    Employee.company_id == company_id,
                    Employee.id.in_(employee_ids),
                )
            ).all()
        ) if employee_ids else frozenset()
        plan_project_ids = frozenset(
            db.scalars(
                select(Project.id).where(
                    Project.company_id == company_id,
                    Project.id == record.project_id,
                )
            ).all()
        )
        visible_location_pairs = frozenset(
            (row.project_id, row.location_id)
            for row in db.execute(
                select(
                    ProjectLocationAssignment.project_id,
                    ProjectLocationAssignment.location_id,
                ).where(
                    ProjectLocationAssignment.company_id == company_id,
                    ProjectLocationAssignment.project_id == record.project_id,
                    ProjectLocationAssignment.location_id == record.project_location_id,
                )
            ).all()
        ) if record.project_location_id is not None else frozenset()
        context = SyncSerializationContext(
            visible_employee_ids=visible_employee_ids,
            plan_project_ids=plan_project_ids,
            location_project_ids=frozenset(
                {record.project_id} if visible_location_pairs else set()
            ),
            visible_location_pairs=visible_location_pairs,
        )
    elif entity_type in {"task_contributor", "task_assignment_history"}:
        employee_ids = (
            {record.employee_id}
            if entity_type == "task_contributor" and record.employee_id is not None
            else {
                employee_id for employee_id in (
                    record.previous_employee_id, record.new_employee_id
                ) if employee_id is not None
            }
        )
        visible_employee_ids = frozenset(
            db.scalars(
                select(Employee.id).where(
                    Employee.company_id == company_id,
                    Employee.id.in_(employee_ids),
                )
            ).all()
        ) if employee_ids else frozenset()
        context = SyncSerializationContext(
            visible_employee_ids=visible_employee_ids
        )
    elif entity_type == "task_workforce_requirement":
        def company_ids(model, value):
            if value is None:
                return frozenset()
            return frozenset(
                db.scalars(
                    select(model.id).where(
                        model.company_id == company_id,
                        model.id == value,
                    )
                ).all()
            )

        context = SyncSerializationContext(
            visible_position_ids=company_ids(Position, record.required_position_id),
            visible_competency_ids=company_ids(
                CompetencyDefinition, record.competency_definition_id
            ),
            visible_authorisation_ids=company_ids(
                AuthorisationDefinition, record.authorisation_definition_id
            ),
        )

    projection = serialize_sync_entity(entity_type, record, context=context)
    policy = get_sync_entity_policy(entity_type)
    if set(projection) != policy.delivery_fields:
        raise RuntimeError(
            f"The '{entity_type}' create projection does not match its delivery contract."
        )
    if projection.get("id") != str(entity_id) or projection.get("company_id") != str(company_id):
        raise RuntimeError(
            f"The '{entity_type}' create projection has an invalid identity."
        )
    return projection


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
    schema_version: int | None = None,
) -> SyncOutboxEvent:
    """Append one central change event inside the caller's transaction.

    The caller must commit or roll back the business mutation and this event
    together. This function deliberately does not commit.
    """
    entity_type = _normalise_entity_type(entity_type)
    policy = get_sync_entity_policy(entity_type)
    if schema_version is None:
        schema_version = policy.delivery_schema_version
    elif schema_version != policy.delivery_schema_version:
        raise ValueError(
            "Synchronisation event schema version does not match the registered delivery contract."
        )
    if operation_type not in {"create", "update", "delete"}:
        raise ValueError("Unsupported synchronisation operation type.")
    if not isinstance(payload, dict):
        raise ValueError("Synchronisation payload must be a JSON object.")
    submitted_payload = payload
    if operation_type == "create":
        unsupported_create_fields = set(payload) - policy.create_fields
        if unsupported_create_fields:
            raise ValueError(
                "Create event input contains fields outside the producer allowlist: "
                + ", ".join(sorted(unsupported_create_fields))
            )
    validate_sync_payload(entity_type, operation_type, payload, purpose="outbox")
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
                and existing.source_change_id == source_change_id
                and existing.actor_user_id == actor_user_id
                and existing.origin_device_id == origin_device_id
                and existing.schema_version == schema_version
                and (
                    (
                        operation_type == "create"
                        and isinstance(existing.payload, dict)
                        and (
                            (
                                entity_type in {
                                    "task_status_history",
                                    "task_dependency",
                                    "task_contributor",
                                    "task_assignment_history",
                                    "task_workforce_requirement",
                                }
                                and set(existing.payload) == policy.create_fields
                            )
                            or (
                                set(existing.payload) == policy.delivery_fields
                                and existing.payload.get("id") == str(entity_id)
                                and existing.payload.get("company_id") == str(company_id)
                            )
                        )
                    )
                    or (
                        operation_type != "create"
                        and existing.payload == submitted_payload
                    )
                )
                and source_change.entity_type == entity_type
                and source_change.entity_id == entity_id
                and source_change.operation_type == operation_type
                and source_change.payload == submitted_payload
                and source_change.origin_user_id == actor_user_id
                and source_change.occurred_at == occurred_at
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
            or source_change.payload != submitted_payload
            or source_change.origin_user_id != actor_user_id
            or source_change.occurred_at != occurred_at
        ):
            raise ValueError("The outbox event does not match its original device submission.")

    if operation_type == "create":
        # Always resolve and validate the stored record and its company scope.
        # Task-child creates deliberately retain their minimal central marker;
        # recipient-specific projections are built only when delivering the
        # event to an authorised device.
        full_projection = _full_company_create_projection(
            db, company_id=company_id, entity_type=entity_type, entity_id=entity_id
        )
        # The stored record is authoritative for every create event.
        # For Task children, _full_company_create_projection returns only
        # the approved minimal marker, never the sensitive full projection.
        payload = full_projection
        validate_sync_payload(entity_type, operation_type, payload, purpose="outbox")

    try:
        payload_size = len(
            json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8")
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("Synchronisation payload must be valid JSON data.") from exc
    if payload_size > 262144:
        raise ValueError("Synchronisation payload exceeds the 256 KB limit; media must use the separate file-transfer path.")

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
