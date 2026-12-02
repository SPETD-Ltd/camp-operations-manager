"""Domain-safe outbox event helpers for supported operational entities."""

from typing import Iterable

from sqlalchemy.orm import Session

from app.models import Project
from app.services.sync_outbox import record_sync_outbox_event
from app.sync_policy import get_sync_entity_policy


def _project_sync_values(project: Project) -> dict:
    return {
        "code": project.code,
        "name": project.name,
        "description": project.description,
        "start_date": project.start_date.isoformat() if project.start_date else None,
        "end_date": project.end_date.isoformat() if project.end_date else None,
        "status": project.status,
        "priority": project.priority,
        "is_active": project.is_active,
    }


def record_project_sync_event(
    db: Session,
    *,
    project: Project,
    actor_user_id,
    operation_type: str,
    changed_fields: Iterable[str] | None = None,
):
    """Record the allowlisted project fields changed by one business mutation.

    Call only after the project row has been flushed, in the same transaction
    as the project mutation. Project visibility is company/project scoped;
    site and department relationship rows do not grant project-register access.
    """
    policy = get_sync_entity_policy("project")
    values = _project_sync_values(project)
    if operation_type == "create":
        allowed_fields = policy.create_fields
        selected_fields = allowed_fields
    elif operation_type == "update":
        allowed_fields = policy.update_fields
        selected_fields = set(changed_fields or ())
    else:
        raise ValueError("Project sync events support create and update only.")

    unsupported = set(selected_fields) - allowed_fields
    if unsupported:
        raise ValueError(
            "Project sync event contains fields outside the registry: "
            + ", ".join(sorted(unsupported))
        )
    payload = {
        field: values[field]
        for field in sorted(selected_fields)
    }
    if not payload:
        raise ValueError("A project sync event must contain at least one changed field.")

    return record_sync_outbox_event(
        db,
        company_id=project.company_id,
        entity_type="project",
        entity_id=project.id,
        operation_type=operation_type,
        payload=payload,
        actor_user_id=actor_user_id,
    )
