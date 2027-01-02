from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_project_permission
from app.database import get_db
from app.models import (
    Employee,
    OperationalTask,
    OperationalTaskContributor,
    OperationalTaskDependency,
    SafetyOperationalRestriction,
    SafetyRestrictionTarget,
)
from app.schemas.operational_task_collaboration import (
    TaskContributorCreate,
    TaskContributorEnd,
    TaskContributorRead,
    TaskDependencyCreate,
    TaskDependencyEnd,
    TaskDependencyRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.task_read_access import (
    serialize_task_read_record,
    serialize_task_read_records,
)
from app.services.sync_events import (
    record_task_contributor_sync_event,
    record_task_dependency_sync_event,
)
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/projects/{project_id}/tasks/{task_id}",
    tags=["Task Contributors and Dependencies"],
)


def _audit(db, auth, request, company_id, entity_type, entity_id, action, details):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action=action,
        entity_type=entity_type,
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


def _require_no_task_contributor_safety_restriction(db, company_id, project_id, employee_id, at):
    restriction = db.scalar(
        select(SafetyOperationalRestriction)
        .join(
            SafetyRestrictionTarget,
            (SafetyRestrictionTarget.restriction_id == SafetyOperationalRestriction.id)
            & (SafetyRestrictionTarget.company_id == SafetyOperationalRestriction.company_id),
        )
        .where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
            SafetyOperationalRestriction.imposed_at <= at,
            (SafetyOperationalRestriction.expires_at.is_(None))
            | (SafetyOperationalRestriction.expires_at >= at),
            (
                (
                    (SafetyRestrictionTarget.target_type == "employee")
                    & (SafetyRestrictionTarget.employee_id == employee_id)
                    & (SafetyOperationalRestriction.restriction_type == "employee_task_restricted")
                )
                | (
                    (SafetyRestrictionTarget.target_type == "project")
                    & (SafetyRestrictionTarget.project_id == project_id)
                    & (SafetyOperationalRestriction.restriction_type == "activity_suspended")
                )
            ),
        )
        .limit(1)
    )
    if restriction is not None:
        raise HTTPException(
            status_code=409,
            detail="An effective safety restriction prevents adding this employee as a task contributor or suspends activity on the project.",
        )


def _get_active_employee(db, company_id, employee_id):
    employee = db.scalar(
        select(Employee).where(
            Employee.id == employee_id,
            Employee.company_id == company_id,
        )
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found.")
    if not employee.is_active:
        raise HTTPException(status_code=409, detail="An inactive employee cannot contribute to a task.")
    return employee


@router.get("/contributors", response_model=list[TaskContributorRead])
def list_task_contributors(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    include_history: bool = True,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.read")
    _get_task(db, company_id, project_id, task_id)
    statement = select(OperationalTaskContributor).where(
        OperationalTaskContributor.company_id == company_id,
        OperationalTaskContributor.project_id == project_id,
        OperationalTaskContributor.task_id == task_id,
    )
    if not include_history:
        statement = statement.where(OperationalTaskContributor.ended_at.is_(None))
    records = db.scalars(
        statement.order_by(
            OperationalTaskContributor.added_at,
            OperationalTaskContributor.id,
        )
    ).all()
    return serialize_task_read_records(
        db, auth, company_id, project_id, records, TaskContributorRead
    )


@router.post("/contributors", response_model=TaskContributorRead, status_code=201)
def add_task_contributor(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    payload: TaskContributorCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.assign")
    task = _get_task(db, company_id, project_id, task_id, lock=True)
    if task.status in {"cancelled", "completed", "verified"}:
        raise HTTPException(status_code=409, detail="A closed task cannot receive contributors.")
    employee = _get_active_employee(db, company_id, payload.employee_id)
    _require_no_task_contributor_safety_restriction(
        db, company_id, project_id, employee.id, datetime.now(timezone.utc)
    )
    if task.responsible_employee_id == employee.id:
        raise HTTPException(
            status_code=409,
            detail="The accountable task owner must not also be recorded as a contributor.",
        )
    existing = db.scalar(
        select(OperationalTaskContributor.id).where(
            OperationalTaskContributor.company_id == company_id,
            OperationalTaskContributor.task_id == task_id,
            OperationalTaskContributor.employee_id == employee.id,
            OperationalTaskContributor.ended_at.is_(None),
        ).limit(1)
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="This employee is already an active task contributor.")

    contributor = OperationalTaskContributor(
        company_id=company_id,
        project_id=project_id,
        task_id=task_id,
        employee_id=employee.id,
        contribution_role=payload.contribution_role,
        notes=payload.notes,
        added_by_user_id=auth.user.id,
        added_at=datetime.now(timezone.utc),
    )
    db.add(contributor)
    try:
        db.flush()
        record_task_contributor_sync_event(
            db, contributor=contributor, actor_user_id=auth.user.id,
            operation_type="create",
        )
        _audit(
            db, auth, request, company_id,
            "operational_task_contributor", contributor.id,
            "operational_task.contributor_added",
            {
                "task_id": str(task_id),
                "employee_id": str(employee.id),
                "contribution_role": payload.contribution_role,
            },
        )
        db.commit()
        db.refresh(contributor)
        return serialize_task_read_record(
            db, auth, company_id, project_id, contributor, TaskContributorRead
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The contributor is already active on this task.")
    except Exception:
        db.rollback()
        raise


@router.post(
    "/contributors/{contributor_id}/end",
    response_model=TaskContributorRead,
)
def end_task_contributor(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    contributor_id: UUID,
    payload: TaskContributorEnd,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.assign")
    _get_task(db, company_id, project_id, task_id, lock=True)
    contributor = db.scalar(
        select(OperationalTaskContributor).where(
            OperationalTaskContributor.id == contributor_id,
            OperationalTaskContributor.company_id == company_id,
            OperationalTaskContributor.project_id == project_id,
            OperationalTaskContributor.task_id == task_id,
        ).with_for_update()
    )
    if contributor is None:
        raise HTTPException(status_code=404, detail="Task contributor record not found.")
    if contributor.ended_at is not None:
        raise HTTPException(status_code=409, detail="This contributor record has already ended.")

    now = datetime.now(timezone.utc)
    contributor.ended_at = now
    contributor.ended_by_user_id = auth.user.id
    contributor.end_reason = payload.reason
    try:
        db.flush()
        record_task_contributor_sync_event(
            db, contributor=contributor, actor_user_id=auth.user.id,
            operation_type="update",
        )
        _audit(
            db, auth, request, company_id,
            "operational_task_contributor", contributor.id,
            "operational_task.contributor_ended",
            {"task_id": str(task_id), "employee_id": str(contributor.employee_id),
             "reason": payload.reason},
        )
        db.commit()
        db.refresh(contributor)
        return serialize_task_read_record(
            db, auth, company_id, project_id, contributor, TaskContributorRead
        )
    except Exception:
        db.rollback()
        raise


def _would_create_cycle(db, company_id, project_id, prerequisite_task_id, dependent_task_id):
    edges = db.execute(
        select(
            OperationalTaskDependency.prerequisite_task_id,
            OperationalTaskDependency.dependent_task_id,
        ).where(
            OperationalTaskDependency.company_id == company_id,
            OperationalTaskDependency.project_id == project_id,
            OperationalTaskDependency.is_active.is_(True),
        )
    ).all()
    graph = {}
    for source, target in edges:
        graph.setdefault(source, set()).add(target)

    pending = [dependent_task_id]
    visited = set()
    while pending:
        current = pending.pop()
        if current == prerequisite_task_id:
            return True
        if current in visited:
            continue
        visited.add(current)
        pending.extend(graph.get(current, ()))
    return False


@router.get("/dependencies", response_model=list[TaskDependencyRead])
def list_task_dependencies(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    include_history: bool = True,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.read")
    _get_task(db, company_id, project_id, task_id)
    statement = select(OperationalTaskDependency).where(
        OperationalTaskDependency.company_id == company_id,
        OperationalTaskDependency.project_id == project_id,
        or_(
            OperationalTaskDependency.prerequisite_task_id == task_id,
            OperationalTaskDependency.dependent_task_id == task_id,
        ),
    )
    if not include_history:
        statement = statement.where(OperationalTaskDependency.is_active.is_(True))
    records = db.scalars(
        statement.order_by(OperationalTaskDependency.created_at, OperationalTaskDependency.id)
    ).all()
    directional_records = [
        TaskDependencyRead.model_validate(record).model_copy(
            update={
                "direction": (
                    "predecessor"
                    if record.dependent_task_id == task_id
                    else "successor"
                )
            }
        )
        for record in records
    ]
    return serialize_task_read_records(
        db, auth, company_id, project_id,
        directional_records, TaskDependencyRead,
    )


@router.post("/dependencies", response_model=TaskDependencyRead, status_code=201)
def add_task_dependency(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    payload: TaskDependencyCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.manage")
    # Lock both endpoints in a deterministic order so concurrent attempts to
    # create reverse dependencies cannot deadlock through opposite lock order.
    locked_tasks = {}
    for locked_id in sorted(
        {task_id, payload.prerequisite_task_id},
        key=str,
    ):
        locked_tasks[locked_id] = _get_task(
            db, company_id, project_id, locked_id, lock=True
        )
    dependent = locked_tasks[task_id]
    prerequisite = locked_tasks[payload.prerequisite_task_id]
    if dependent.id == prerequisite.id:
        raise HTTPException(status_code=409, detail="A task cannot depend on itself.")
    if dependent.status not in {"proposed", "approved"} or prerequisite.status not in {"proposed", "approved"}:
        raise HTTPException(
            status_code=409,
            detail="Task dependencies can only be changed before either task is assigned.",
        )
    duplicate = db.scalar(
        select(OperationalTaskDependency.id).where(
            OperationalTaskDependency.company_id == company_id,
            OperationalTaskDependency.prerequisite_task_id == prerequisite.id,
            OperationalTaskDependency.dependent_task_id == dependent.id,
            OperationalTaskDependency.is_active.is_(True),
        ).limit(1)
    )
    if duplicate is not None:
        raise HTTPException(status_code=409, detail="This task dependency already exists.")
    if _would_create_cycle(db, company_id, project_id, prerequisite.id, dependent.id):
        raise HTTPException(
            status_code=409,
            detail="This dependency would create a circular task sequence.",
        )

    dependency = OperationalTaskDependency(
        company_id=company_id,
        project_id=project_id,
        prerequisite_task_id=prerequisite.id,
        dependent_task_id=dependent.id,
        relationship_type=payload.relationship_type,
        lag_days=payload.lag_days,
        reason=payload.reason,
        created_by_user_id=auth.user.id,
        is_active=True,
    )
    db.add(dependency)
    try:
        db.flush()
        record_task_dependency_sync_event(
            db, dependency=dependency, actor_user_id=auth.user.id,
            operation_type="create",
        )
        _audit(
            db, auth, request, company_id,
            "operational_task_dependency", dependency.id,
            "operational_task.dependency_added",
            {
                "prerequisite_task_id": str(prerequisite.id),
                "dependent_task_id": str(dependent.id),
                "relationship_type": dependency.relationship_type,
                "lag_days": dependency.lag_days,
                "reason": payload.reason,
            },
        )
        db.commit()
        db.refresh(dependency)
        directional_record = TaskDependencyRead.model_validate(
            dependency
        ).model_copy(update={"direction": "predecessor"})
        return serialize_task_read_record(
            db, auth, company_id, project_id,
            directional_record, TaskDependencyRead,
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The task dependency conflicts with an existing relationship.")
    except Exception:
        db.rollback()
        raise


@router.post(
    "/dependencies/{dependency_id}/end",
    response_model=TaskDependencyRead,
)
def end_task_dependency(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    dependency_id: UUID,
    payload: TaskDependencyEnd,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.manage")
    _get_task(db, company_id, project_id, task_id, lock=True)
    dependency = db.scalar(
        select(OperationalTaskDependency).where(
            OperationalTaskDependency.id == dependency_id,
            OperationalTaskDependency.company_id == company_id,
            OperationalTaskDependency.project_id == project_id,
            or_(
                OperationalTaskDependency.prerequisite_task_id == task_id,
                OperationalTaskDependency.dependent_task_id == task_id,
            ),
        ).with_for_update()
    )
    if dependency is None:
        raise HTTPException(status_code=404, detail="Task dependency not found.")
    if not dependency.is_active:
        raise HTTPException(status_code=409, detail="This dependency has already ended.")

    dependent = _get_task(db, company_id, project_id, dependency.dependent_task_id)
    prerequisite = _get_task(db, company_id, project_id, dependency.prerequisite_task_id)
    if dependent.status not in {"proposed", "approved"} or prerequisite.status not in {"proposed", "approved"}:
        raise HTTPException(
            status_code=409,
            detail="A dependency cannot be removed after either task has been assigned.",
        )

    now = datetime.now(timezone.utc)
    dependency.is_active = False
    dependency.ended_at = now
    dependency.ended_by_user_id = auth.user.id
    dependency.end_reason = payload.reason
    try:
        db.flush()
        record_task_dependency_sync_event(
            db, dependency=dependency, actor_user_id=auth.user.id,
            operation_type="update",
        )
        _audit(
            db, auth, request, company_id,
            "operational_task_dependency", dependency.id,
            "operational_task.dependency_ended",
            {"reason": payload.reason},
        )
        db.commit()
        db.refresh(dependency)
        direction = "predecessor" if dependency.dependent_task_id == task_id else "successor"
        directional_record = TaskDependencyRead.model_validate(
            dependency
        ).model_copy(update={"direction": direction})
        return serialize_task_read_record(
            db, auth, company_id, project_id,
            directional_record, TaskDependencyRead,
        )
    except Exception:
        db.rollback()
        raise
