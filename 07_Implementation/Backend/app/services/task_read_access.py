"""Permission-aware construction of operational Task API read responses."""

from collections.abc import Iterable
from typing import TypeVar
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.authorization import (
    get_authorized_employee_statement,
    has_scoped_permission,
)
from app.models import (
    AuthorisationDefinition,
    CompetencyDefinition,
    Employee,
    Position,
)
from app.security import CurrentAuth

SchemaT = TypeVar("SchemaT", bound=BaseModel)

_ACTOR_FIELDS = {
    "issuing_authority_user_id",
    "created_by_user_id",
    "acknowledged_by_user_id",
    "blocked_by_user_id",
    "suspended_by_user_id",
    "cancelled_by_user_id",
    "verified_by_user_id",
    "changed_by_user_id",
    "assigned_by_user_id",
    "added_by_user_id",
    "ended_by_user_id",
    "reported_by_user_id",
    "decision_by_user_id",
    "superseded_by_user_id",
}

_NOTE_FIELDS = {
    "description",
    "expected_outcome",
    "completion_criteria",
    "acknowledgement_note",
    "blocked_reason",
    "suspension_reason",
    "cancellation_reason",
    "reason",
    "notes",
    "contribution_role",
    "end_reason",
    "work_completed",
    "remaining_work",
    "workforce_changes",
    "machinery_used",
    "materials_consumed",
    "difficulties",
    "comments",
    "work_performed",
    "outstanding_items",
    "completion_comments",
    "evidence_summary",
    "decision_reason",
    "supersede_reason",
}

_EMPLOYEE_VISIBILITY_FIELDS = {
    "responsible_employee_id": "responsible_employee_visibility",
    "previous_employee_id": "previous_employee_visibility",
    "new_employee_id": "new_employee_visibility",
    "employee_id": "employee_visibility",
    "reported_by_employee_id": "reported_by_employee_visibility",
}

_REFERENCE_PERMISSION_FIELDS = {
    "plan_revision_id": (
        "plan_revision_visibility", "operational_plans.read", None
    ),
    "stage_id": ("stage_visibility", "operational_plans.read", None),
    "activity_id": ("activity_visibility", "operational_plans.read", None),
    "project_location_id": (
        "project_location_visibility", "project_locations.read", None
    ),
    "required_position_id": (
        "position_visibility", "positions.read", Position
    ),
    "competency_definition_id": (
        "competency_visibility", "competencies.read", CompetencyDefinition
    ),
    "authorisation_definition_id": (
        "authorisation_visibility", "authorisations.read", AuthorisationDefinition
    ),
}


def serialize_task_read_records(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    project_id: UUID,
    records: Iterable[object],
    schema: type[SchemaT],
) -> list[dict]:
    """Serialize records with independent audit, notes and reference permissions.

    Employee references use the assignment-scoped employees.read resolver.
    Project structure and location references use their corresponding
    project-scoped permissions. Catalogue references use company-scoped
    permissions and are checked against same-company definitions.
    """
    source_records = list(records)
    payloads = [
        schema.model_validate(record).model_dump()
        for record in source_records
    ]
    if not payloads:
        return []

    can_read_audit = has_scoped_permission(
        db, auth, company_id, "tasks.audit.read", project_id=project_id
    )
    can_read_notes = has_scoped_permission(
        db, auth, company_id, "tasks.notes.read", project_id=project_id
    )

    employee_ids = {
        payload[field]
        for payload in payloads
        for field in _EMPLOYEE_VISIBILITY_FIELDS
        if field in payload and payload[field] is not None
    }
    visible_employee_ids: set[UUID] = set()
    if employee_ids:
        statement = get_authorized_employee_statement(
            auth, "employees.read", company_id
        ).where(Employee.id.in_(employee_ids))
        visible_employee_ids = set(
            db.scalars(statement.with_only_columns(Employee.id)).all()
        )

    visible_reference_ids: dict[str, set[UUID]] = {}
    for field, (_visibility_field, permission_code, model) in (
        _REFERENCE_PERMISSION_FIELDS.items()
    ):
        reference_ids = {
            payload[field]
            for payload in payloads
            if field in payload and payload[field] is not None
        }
        if not reference_ids:
            visible_reference_ids[field] = set()
            continue

        if model is None:
            permitted = has_scoped_permission(
                db,
                auth,
                company_id,
                permission_code,
                project_id=project_id,
            )
            visible_reference_ids[field] = (
                reference_ids if permitted else set()
            )
            continue

        permitted = has_scoped_permission(
            db, auth, company_id, permission_code
        )
        if not permitted:
            visible_reference_ids[field] = set()
            continue

        visible_reference_ids[field] = set(
            db.scalars(
                select(model.id).where(
                    model.company_id == company_id,
                    model.id.in_(reference_ids),
                )
            ).all()
        )

    for payload in payloads:
        if not can_read_audit:
            for field in _ACTOR_FIELDS.intersection(payload):
                payload[field] = None
        if not can_read_notes:
            for field in _NOTE_FIELDS.intersection(payload):
                payload[field] = None

        for field, visibility_field in _EMPLOYEE_VISIBILITY_FIELDS.items():
            if field not in payload:
                continue
            employee_id = payload[field]
            if employee_id is None:
                visibility = "none"
            elif employee_id in visible_employee_ids:
                visibility = "visible"
            else:
                payload[field] = None
                visibility = "restricted"
            if visibility_field in payload:
                payload[visibility_field] = visibility

        for field, (visibility_field, _permission_code, _model) in (
            _REFERENCE_PERMISSION_FIELDS.items()
        ):
            if field not in payload:
                continue
            reference_id = payload[field]
            if reference_id is None:
                visibility = "none"
            elif reference_id in visible_reference_ids.get(field, set()):
                visibility = "visible"
            else:
                payload[field] = None
                visibility = "restricted"
            if visibility_field in payload:
                payload[visibility_field] = visibility

    return payloads


def serialize_task_read_record(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    project_id: UUID,
    record: object,
    schema: type[SchemaT],
) -> dict:
    """Singular convenience wrapper over the batch serializer."""
    return serialize_task_read_records(
        db, auth, company_id, project_id, [record], schema
    )[0]
