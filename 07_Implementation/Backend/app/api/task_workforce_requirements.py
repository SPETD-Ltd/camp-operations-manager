from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_project_permission
from app.database import get_db
from app.models import (
    AuthorisationDefinition,
    CompetencyDefinition,
    OperationalTask,
    OperationalTaskWorkforceRequirement,
    Position,
)
from app.schemas.competency import (
    TaskWorkforceRequirementCreate,
    TaskWorkforceRequirementEnd,
    TaskWorkforceRequirementRead,
    TaskWorkforceRequirementRevision,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.task_read_access import (
    serialize_task_read_record,
    serialize_task_read_records,
)
from app.services.sync_events import record_task_workforce_requirement_sync_event
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/projects/{project_id}/tasks/{task_id}/workforce-requirements",
    tags=["Task Workforce Requirements"],
)


def _audit(db, auth, request, company_id, entity_id, action, details):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action=action,
        entity_type="operational_task_workforce_requirement",
        entity_id=entity_id,
        details=details,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


def _get_task(db, company_id, project_id, task_id, *, lock=False):
    statement = select(OperationalTask).where(
        OperationalTask.id == task_id,
        OperationalTask.company_id == company_id,
        OperationalTask.project_id == project_id,
    )
    if lock:
        statement = statement.with_for_update()
    task = db.scalar(statement)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    return task


def _ensure_task_open(task):
    if task.status in {"completed", "verified", "cancelled"}:
        raise HTTPException(
            status_code=409,
            detail="Workforce requirements cannot be changed on a closed task.",
        )


def _validate_requirement(db, company_id, task, payload):
    if payload.required_competency_level and payload.competency_definition_id is None:
        raise HTTPException(
            status_code=422,
            detail="A competency level requires a competency definition.",
        )
    if payload.required_authorisation_level and payload.authorisation_definition_id is None:
        raise HTTPException(
            status_code=422,
            detail="An authorisation level requires an authorisation definition.",
        )

    if payload.required_position_id is not None:
        position = db.scalar(
            select(Position).where(
                Position.id == payload.required_position_id,
                Position.company_id == company_id,
            )
        )
        if position is None:
            raise HTTPException(status_code=404, detail="Required position not found.")
        if not position.is_active:
            raise HTTPException(status_code=409, detail="An inactive position cannot be required.")

    if payload.competency_definition_id is not None:
        competency = db.scalar(
            select(CompetencyDefinition).where(
                CompetencyDefinition.id == payload.competency_definition_id,
                CompetencyDefinition.company_id == company_id,
            )
        )
        if competency is None:
            raise HTTPException(status_code=404, detail="Competency definition not found.")
        if not competency.is_active:
            raise HTTPException(status_code=409, detail="An inactive competency cannot be required.")

    if payload.authorisation_definition_id is not None:
        authorisation = db.scalar(
            select(AuthorisationDefinition).where(
                AuthorisationDefinition.id == payload.authorisation_definition_id,
                AuthorisationDefinition.company_id == company_id,
            )
        )
        if authorisation is None:
            raise HTTPException(status_code=404, detail="Authorisation definition not found.")
        if not authorisation.is_active:
            raise HTTPException(status_code=409, detail="An inactive authorisation cannot be required.")

    task_start = task.planned_start_date
    task_end = task.target_completion_date
    requirement_start = payload.required_start_date
    requirement_end = payload.required_end_date

    if task_start is not None and requirement_start is not None and requirement_start < task_start:
        raise HTTPException(status_code=422, detail="Workforce requirement starts before the task.")
    if task_start is not None and requirement_end is not None and requirement_end < task_start:
        raise HTTPException(status_code=422, detail="Workforce requirement ends before the task starts.")
    if task_end is not None and requirement_start is not None and requirement_start > task_end:
        raise HTTPException(status_code=422, detail="Workforce requirement starts after the task target.")
    if task_end is not None and requirement_end is not None and requirement_end > task_end:
        raise HTTPException(status_code=422, detail="Workforce requirement ends after the task target.")


def _requirement_values(payload):
    return payload.model_dump()


@router.get("", response_model=list[TaskWorkforceRequirementRead])
def list_task_workforce_requirements(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    include_history: bool = True,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.read")
    _get_task(db, company_id, project_id, task_id)
    statement = select(OperationalTaskWorkforceRequirement).where(
        OperationalTaskWorkforceRequirement.company_id == company_id,
        OperationalTaskWorkforceRequirement.project_id == project_id,
        OperationalTaskWorkforceRequirement.task_id == task_id,
    )
    if not include_history:
        statement = statement.where(OperationalTaskWorkforceRequirement.is_current.is_(True))
    records = db.scalars(
        statement.order_by(
            OperationalTaskWorkforceRequirement.requirement_code,
            OperationalTaskWorkforceRequirement.version_number,
        )
    ).all()
    return serialize_task_read_records(
        db, auth, company_id, project_id,
        records, TaskWorkforceRequirementRead,
    )


@router.post("", response_model=TaskWorkforceRequirementRead, status_code=201)
def create_task_workforce_requirement(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    payload: TaskWorkforceRequirementCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.manage")
    task = _get_task(db, company_id, project_id, task_id, lock=True)
    _ensure_task_open(task)
    _validate_requirement(db, company_id, task, payload)

    current = db.scalar(
        select(OperationalTaskWorkforceRequirement.id).where(
            OperationalTaskWorkforceRequirement.company_id == company_id,
            OperationalTaskWorkforceRequirement.task_id == task_id,
            OperationalTaskWorkforceRequirement.requirement_code == payload.requirement_code,
            OperationalTaskWorkforceRequirement.is_current.is_(True),
        ).limit(1)
    )
    if current is not None:
        raise HTTPException(status_code=409, detail="A current requirement with this code already exists.")

    latest_version = db.scalar(
        select(func.max(OperationalTaskWorkforceRequirement.version_number)).where(
            OperationalTaskWorkforceRequirement.company_id == company_id,
            OperationalTaskWorkforceRequirement.task_id == task_id,
            OperationalTaskWorkforceRequirement.requirement_code == payload.requirement_code,
        )
    ) or 0
    requirement = OperationalTaskWorkforceRequirement(
        company_id=company_id,
        project_id=project_id,
        task_id=task_id,
        version_number=latest_version + 1,
        created_by_user_id=auth.user.id,
        is_current=True,
        **_requirement_values(payload),
    )
    db.add(requirement)
    try:
        db.flush()
        record_task_workforce_requirement_sync_event(
            db,
            requirement=requirement,
            actor_user_id=auth.user.id,
            operation_type="create",
        )
        _audit(
            db, auth, request, company_id, requirement.id,
            "operational_task.workforce_requirement_created",
            {
                "task_id": str(task_id),
                "requirement_code": requirement.requirement_code,
                "version_number": requirement.version_number,
                "required_headcount": requirement.required_headcount,
            },
        )
        db.commit()
        db.refresh(requirement)
        return serialize_task_read_record(
            db, auth, company_id, project_id,
            requirement, TaskWorkforceRequirementRead,
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The workforce requirement conflicts with an existing record.")
    except Exception:
        db.rollback()
        raise


@router.post(
    "/{requirement_id}/revise",
    response_model=TaskWorkforceRequirementRead,
    status_code=201,
)
def revise_task_workforce_requirement(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    requirement_id: UUID,
    payload: TaskWorkforceRequirementRevision,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.manage")
    task = _get_task(db, company_id, project_id, task_id, lock=True)
    _ensure_task_open(task)
    previous = db.scalar(
        select(OperationalTaskWorkforceRequirement).where(
            OperationalTaskWorkforceRequirement.id == requirement_id,
            OperationalTaskWorkforceRequirement.company_id == company_id,
            OperationalTaskWorkforceRequirement.project_id == project_id,
            OperationalTaskWorkforceRequirement.task_id == task_id,
        ).with_for_update()
    )
    if previous is None:
        raise HTTPException(status_code=404, detail="Workforce requirement not found.")
    if not previous.is_current:
        raise HTTPException(status_code=409, detail="Only the current requirement version can be revised.")
    if payload.requirement_code != previous.requirement_code:
        raise HTTPException(status_code=422, detail="A revision must retain the original requirement code.")
    _validate_requirement(db, company_id, task, payload)

    now = datetime.now(timezone.utc)
    previous.is_current = False
    previous.superseded_at = now
    previous.superseded_by_user_id = auth.user.id
    previous.supersede_reason = payload.revision_reason

    replacement = OperationalTaskWorkforceRequirement(
        company_id=company_id,
        project_id=project_id,
        task_id=task_id,
        version_number=previous.version_number + 1,
        created_by_user_id=auth.user.id,
        is_current=True,
        **payload.model_dump(exclude={"revision_reason"}),
    )
    db.add(replacement)
    try:
        db.flush()
        record_task_workforce_requirement_sync_event(
            db, requirement=previous, actor_user_id=auth.user.id,
            operation_type="update",
        )
        record_task_workforce_requirement_sync_event(
            db, requirement=replacement, actor_user_id=auth.user.id,
            operation_type="create",
        )
        _audit(
            db, auth, request, company_id, replacement.id,
            "operational_task.workforce_requirement_revised",
            {
                "task_id": str(task_id),
                "requirement_code": replacement.requirement_code,
                "previous_version": previous.version_number,
                "new_version": replacement.version_number,
                "required_headcount": replacement.required_headcount,
            },
        )
        db.commit()
        db.refresh(replacement)
        return serialize_task_read_record(
            db, auth, company_id, project_id,
            replacement, TaskWorkforceRequirementRead,
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The revised workforce requirement conflicts with an existing record.")
    except Exception:
        db.rollback()
        raise


@router.post(
    "/{requirement_id}/end",
    response_model=TaskWorkforceRequirementRead,
)
def end_task_workforce_requirement(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    requirement_id: UUID,
    payload: TaskWorkforceRequirementEnd,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.manage")
    task = _get_task(db, company_id, project_id, task_id, lock=True)
    _ensure_task_open(task)
    requirement = db.scalar(
        select(OperationalTaskWorkforceRequirement).where(
            OperationalTaskWorkforceRequirement.id == requirement_id,
            OperationalTaskWorkforceRequirement.company_id == company_id,
            OperationalTaskWorkforceRequirement.project_id == project_id,
            OperationalTaskWorkforceRequirement.task_id == task_id,
        ).with_for_update()
    )
    if requirement is None:
        raise HTTPException(status_code=404, detail="Workforce requirement not found.")
    if not requirement.is_current:
        raise HTTPException(status_code=409, detail="This workforce requirement version has already ended.")

    now = datetime.now(timezone.utc)
    requirement.is_current = False
    requirement.superseded_at = now
    requirement.superseded_by_user_id = auth.user.id
    requirement.supersede_reason = payload.reason
    try:
        db.flush()
        record_task_workforce_requirement_sync_event(
            db, requirement=requirement, actor_user_id=auth.user.id,
            operation_type="update",
        )
        _audit(
            db, auth, request, company_id, requirement.id,
            "operational_task.workforce_requirement_ended",
            {
                "task_id": str(task_id),
                "requirement_code": requirement.requirement_code,
                "version_number": requirement.version_number,
                "reason": payload.reason,
            },
        )
        db.commit()
        db.refresh(requirement)
        return serialize_task_read_record(
            db, auth, company_id, project_id,
            requirement, TaskWorkforceRequirementRead,
        )
    except Exception:
        db.rollback()
        raise
