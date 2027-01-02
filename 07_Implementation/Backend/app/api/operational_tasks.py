from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_project_permission
from app.database import get_db
from app.models import (
    Employee,
    OperationalActivity,
    OperationalPlanRevision,
    OperationalTask,
    OperationalTaskAssignmentHistory,
    OperationalTaskContributor,
    OperationalTaskDependency,
    OperationalTaskStatusHistory,
    OperationalWorkStage,
    Project,
    ProjectLocation,
    ProjectLocationAssignment,
)
from app.schemas.operational_tasks import (
    OperationalTaskAcknowledge,
    OperationalTaskApprovalDecision,
    OperationalTaskAssignmentCreate,
    OperationalTaskCreate,
    OperationalTaskRead,
    OperationalTaskStatusChange,
    OperationalTaskStatusHistoryRead,
    OperationalTaskAssignmentHistoryRead,
    OperationalTaskUpdate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.employment_eligibility import (
    require_employee_employment_interval,
    require_employee_employment_on,
)
from app.services.safety_restrictions import (
    get_effective_safety_restrictions,
    get_overlapping_safety_restrictions,
)
from app.services.task_read_access import (
    serialize_task_read_record,
    serialize_task_read_records,
)
from app.services.sync_events import (
    record_task_assignment_history_sync_event,
    record_task_status_history_sync_event,
    record_task_sync_event,
)
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/projects/{project_id}/tasks",
    tags=["Operational Tasks"],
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


def _get_project(db, company_id, project_id, *, lock=False):
    statement = select(Project).where(
        Project.id == project_id,
        Project.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()
    project = db.scalar(statement)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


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


def _record_status(db, task, auth, new_status, reason, now=None):
    now = now or datetime.now(timezone.utc)
    previous_status = task.status
    task.status = new_status
    history = OperationalTaskStatusHistory(
        company_id=task.company_id,
        project_id=task.project_id,
        task_id=task.id,
        previous_status=previous_status,
        new_status=new_status,
        changed_at=now,
        changed_by_user_id=auth.user.id,
        reason=reason,
    )
    db.add(history)
    record_task_status_history_sync_event(
        db, history=history, actor_user_id=auth.user.id
    )
    return previous_status


def _validate_task_structure(
    db,
    company_id,
    project_id,
    *,
    plan_revision_id,
    stage_id,
    activity_id,
    project_location_id,
    planned_start_date,
    target_completion_date,
):
    if (
        planned_start_date is not None
        and target_completion_date is not None
        and target_completion_date < planned_start_date
    ):
        raise HTTPException(
            status_code=422,
            detail="Task target completion cannot precede its planned start.",
        )

    revision = None
    if plan_revision_id is None:
        if stage_id is not None or activity_id is not None:
            raise HTTPException(
                status_code=422,
                detail="A stage or activity reference requires an approved plan revision.",
            )
    else:
        revision = db.scalar(
            select(OperationalPlanRevision).where(
                OperationalPlanRevision.id == plan_revision_id,
                OperationalPlanRevision.company_id == company_id,
                OperationalPlanRevision.project_id == project_id,
            )
        )
        if revision is None:
            raise HTTPException(status_code=404, detail="Operational plan revision not found.")
        if revision.status != "approved":
            raise HTTPException(
                status_code=409,
                detail="Tasks can only be linked to an approved operational plan revision.",
            )

    stage = None
    if stage_id is not None:
        stage = db.scalar(
            select(OperationalWorkStage).where(
                OperationalWorkStage.id == stage_id,
                OperationalWorkStage.company_id == company_id,
                OperationalWorkStage.project_id == project_id,
                OperationalWorkStage.plan_revision_id == plan_revision_id,
            )
        )
        if stage is None:
            raise HTTPException(status_code=404, detail="Work stage not found in the approved plan revision.")

    activity = None
    if activity_id is not None:
        activity = db.scalar(
            select(OperationalActivity).where(
                OperationalActivity.id == activity_id,
                OperationalActivity.company_id == company_id,
                OperationalActivity.project_id == project_id,
                OperationalActivity.plan_revision_id == plan_revision_id,
            )
        )
        if activity is None:
            raise HTTPException(status_code=404, detail="Activity not found in the approved plan revision.")
        if stage_id is None:
            stage_id = activity.stage_id
            if stage_id is not None:
                stage = db.scalar(
                    select(OperationalWorkStage).where(
                        OperationalWorkStage.id == stage_id,
                        OperationalWorkStage.company_id == company_id,
                        OperationalWorkStage.project_id == project_id,
                        OperationalWorkStage.plan_revision_id == plan_revision_id,
                    )
                )
        elif stage_id != activity.stage_id:
            raise HTTPException(
                status_code=409,
                detail="The task's stage must match the stage containing its activity.",
            )

    if revision is not None:
        if (
            revision.planned_start_date is not None
            and planned_start_date is not None
            and planned_start_date < revision.planned_start_date
        ):
            raise HTTPException(status_code=422, detail="Task cannot start before the plan revision.")
        if (
            revision.planned_completion_date is not None
            and target_completion_date is not None
            and target_completion_date > revision.planned_completion_date
        ):
            raise HTTPException(status_code=422, detail="Task cannot finish after the plan revision.")
    if stage is not None:
        if (
            stage.planned_start_date is not None
            and planned_start_date is not None
            and planned_start_date < stage.planned_start_date
        ):
            raise HTTPException(status_code=422, detail="Task cannot start before its stage.")
        if (
            stage.planned_completion_date is not None
            and target_completion_date is not None
            and target_completion_date > stage.planned_completion_date
        ):
            raise HTTPException(status_code=422, detail="Task cannot finish after its stage.")
    if activity is not None:
        if (
            activity.planned_start_date is not None
            and planned_start_date is not None
            and planned_start_date < activity.planned_start_date
        ):
            raise HTTPException(status_code=422, detail="Task cannot start before its activity.")
        if (
            activity.planned_completion_date is not None
            and target_completion_date is not None
            and target_completion_date > activity.planned_completion_date
        ):
            raise HTTPException(status_code=422, detail="Task cannot finish after its activity.")

    if project_location_id is not None:
        location = db.scalar(
            select(ProjectLocation).where(
                ProjectLocation.id == project_location_id,
                ProjectLocation.company_id == company_id,
            )
        )
        if location is None:
            raise HTTPException(status_code=404, detail="Project location not found.")
        if not location.is_active:
            raise HTTPException(status_code=409, detail="An inactive project location cannot be used.")
        target_start = planned_start_date or (
            revision.planned_start_date if revision is not None else None
        ) or date.today()
        target_end = target_completion_date or (
            revision.planned_completion_date if revision is not None else None
        )
        assignment = select(ProjectLocationAssignment.id).where(
            ProjectLocationAssignment.company_id == company_id,
            ProjectLocationAssignment.project_id == project_id,
            ProjectLocationAssignment.location_id == project_location_id,
            ProjectLocationAssignment.start_date <= target_start,
            (
                ProjectLocationAssignment.end_date.is_(None)
                | (ProjectLocationAssignment.end_date >= target_start)
            ),
        )
        if target_end is not None:
            assignment = assignment.where(
                ProjectLocationAssignment.end_date.is_(None)
                | (ProjectLocationAssignment.end_date >= target_end)
            )
        if db.scalar(assignment.limit(1)) is None:
            raise HTTPException(
                status_code=409,
                detail="The task location is not assigned to this project for the planned period.",
            )

    return stage_id



def _require_no_task_assignment_safety_restriction(db, company_id, project_id, employee_id, at):
    restriction = get_effective_safety_restrictions(
        db,
        company_id,
        at,
        targets=[("employee", employee_id), ("project", project_id)],
        restriction_types={"employee_task_restricted", "activity_suspended"},
        limit=1,
    )
    if restriction:
        raise HTTPException(
            status_code=409,
            detail="An effective safety restriction prevents starting this task or suspends activity on the project.",
        )


def _require_no_task_assignment_safety_restriction_for_interval(
    db, company_id, project_id, employee_id, start_at, end_at
):
    restrictions = get_overlapping_safety_restrictions(
        db,
        company_id,
        start_at,
        end_at,
        target_restriction_types=[
            ("employee", employee_id, ("employee_task_restricted", "activity_suspended")),
            ("project", project_id, ("employee_task_restricted", "activity_suspended")),
        ],
        for_update=True,
        limit=1,
    )
    if restrictions:
        raise HTTPException(
            status_code=409,
            detail="An effective safety restriction overlaps the planned task period and prevents this assignment.",
        )


def _validate_employee(db, company_id, employee_id):
    employee = db.scalar(
        select(Employee).where(
            Employee.id == employee_id,
            Employee.company_id == company_id,
        ).with_for_update()
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found.")
    return employee


@router.get("", response_model=list[OperationalTaskRead])
def list_tasks(
    company_id: UUID,
    project_id: UUID,
    status: str | None = None,
    stage_id: UUID | None = None,
    activity_id: UUID | None = None,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.read")
    _get_project(db, company_id, project_id)
    statement = select(OperationalTask).where(
        OperationalTask.company_id == company_id,
        OperationalTask.project_id == project_id,
    )
    if status is not None:
        statement = statement.where(OperationalTask.status == status)
    if stage_id is not None:
        statement = statement.where(OperationalTask.stage_id == stage_id)
    if activity_id is not None:
        statement = statement.where(OperationalTask.activity_id == activity_id)
    records = db.scalars(
        statement.order_by(
            OperationalTask.planned_start_date.nulls_last(),
            OperationalTask.task_code,
        )
    ).all()
    return serialize_task_read_records(
        db, auth, company_id, project_id, records, OperationalTaskRead
    )


@router.post("", response_model=OperationalTaskRead, status_code=201)
def create_task(
    company_id: UUID,
    project_id: UUID,
    payload: OperationalTaskCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.propose")
    project = _get_project(db, company_id, project_id, lock=True)
    if not project.is_active or project.status in {"completed", "abandoned"}:
        raise HTTPException(status_code=409, detail="A task cannot be created for an inactive or closed project.")

    initial_status = "proposed"
    if not payload.approval_required:
        require_project_permission(db, auth, company_id, project_id, "tasks.approve")
        initial_status = "approved"

    stage_id = _validate_task_structure(
        db, company_id, project_id,
        plan_revision_id=payload.plan_revision_id,
        stage_id=payload.stage_id,
        activity_id=payload.activity_id,
        project_location_id=payload.project_location_id,
        planned_start_date=payload.planned_start_date,
        target_completion_date=payload.target_completion_date,
    )
    task = OperationalTask(
        company_id=company_id,
        project_id=project_id,
        plan_revision_id=payload.plan_revision_id,
        stage_id=stage_id,
        activity_id=payload.activity_id,
        task_code=payload.task_code,
        title=payload.title,
        description=payload.description,
        expected_outcome=payload.expected_outcome,
        category_code=payload.category_code,
        priority=payload.priority,
        project_location_id=payload.project_location_id,
        issuing_authority_user_id=auth.user.id,
        created_by_user_id=auth.user.id,
        planned_start_date=payload.planned_start_date,
        target_completion_date=payload.target_completion_date,
        expected_duration_hours=payload.expected_duration_hours,
        completion_criteria=payload.completion_criteria,
        approval_required=payload.approval_required,
        acknowledgement_required=payload.acknowledgement_required,
        verification_required=payload.verification_required,
        status=initial_status,
    )
    db.add(task)
    try:
        db.flush()
        record_task_sync_event(
            db, task=task, actor_user_id=auth.user.id, operation_type="create"
        )
        now = datetime.now(timezone.utc)
        initial_history = OperationalTaskStatusHistory(
            company_id=company_id,
            project_id=project_id,
            task_id=task.id,
            previous_status=None,
            new_status=initial_status,
            changed_at=now,
            changed_by_user_id=auth.user.id,
            reason=(
                "Task created as a proposal requiring management approval."
                if payload.approval_required
                else "Task created and approved by authorised management."
            ),
        )
        db.add(initial_history)
        record_task_status_history_sync_event(
            db, history=initial_history, actor_user_id=auth.user.id
        )
        _audit(
            db, auth, request, company_id, "operational_task", task.id,
            "operational_task.proposed",
            {
                "project_id": str(project_id),
                "task_code": task.task_code,
                "approval_required": task.approval_required,
                "initial_status": initial_status,
                "plan_revision_id": str(task.plan_revision_id) if task.plan_revision_id else None,
                "stage_id": str(task.stage_id) if task.stage_id else None,
                "activity_id": str(task.activity_id) if task.activity_id else None,
            },
        )
        db.commit()
        db.refresh(task)
        return serialize_task_read_record(
            db, auth, company_id, project_id, task, OperationalTaskRead
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The task code or plan relationship conflicts with this project.")
    except Exception:
        db.rollback()
        raise


@router.get("/{task_id}", response_model=OperationalTaskRead)
def get_task(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.read")
    task = _get_task(db, company_id, project_id, task_id)
    return serialize_task_read_record(
        db, auth, company_id, project_id, task, OperationalTaskRead
    )


@router.patch("/{task_id}", response_model=OperationalTaskRead)
def update_proposed_task(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    payload: OperationalTaskUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.propose")
    _get_project(db, company_id, project_id)
    task = _get_task(db, company_id, project_id, task_id, lock=True)
    if task.status != "proposed":
        raise HTTPException(status_code=409, detail="Only a proposed task can be edited.")

    changes = payload.model_dump(exclude_unset=True)
    if "title" in changes and changes["title"] is None:
        raise HTTPException(status_code=422, detail="Task title cannot be cleared.")
    if "category_code" in changes and changes["category_code"] is None:
        raise HTTPException(status_code=422, detail="Task category cannot be cleared.")
    if "priority" in changes and changes["priority"] is None:
        raise HTTPException(status_code=422, detail="Task priority cannot be cleared.")

    merged = {
        "plan_revision_id": changes.get("plan_revision_id", task.plan_revision_id),
        "stage_id": changes.get("stage_id", task.stage_id),
        "activity_id": changes.get("activity_id", task.activity_id),
        "project_location_id": changes.get("project_location_id", task.project_location_id),
        "planned_start_date": changes.get("planned_start_date", task.planned_start_date),
        "target_completion_date": changes.get("target_completion_date", task.target_completion_date),
    }
    merged_stage_id = _validate_task_structure(
        db, company_id, project_id, **merged
    )
    changes["stage_id"] = merged_stage_id

    changed = {}
    for field, value in changes.items():
        previous = getattr(task, field)
        if previous != value:
            changed[field] = {
                "from": str(previous) if previous is not None else None,
                "to": str(value) if value is not None else None,
            }
            setattr(task, field, value)
    if not changed:
        return serialize_task_read_record(
            db, auth, company_id, project_id, task, OperationalTaskRead
        )

    try:
        db.flush()
        record_task_sync_event(
            db, task=task, actor_user_id=auth.user.id,
            operation_type="update", changed_fields=changed.keys(),
        )
        _audit(
            db, auth, request, company_id, "operational_task", task.id,
            "operational_task.proposed_updated", {"changes": changed},
        )
        db.commit()
        db.refresh(task)
        return serialize_task_read_record(
            db, auth, company_id, project_id, task, OperationalTaskRead
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The proposed task update conflicts with existing project records.")
    except Exception:
        db.rollback()
        raise


@router.post("/{task_id}/decision", response_model=OperationalTaskRead)
def decide_task(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    payload: OperationalTaskApprovalDecision,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.approve")
    _get_project(db, company_id, project_id)
    task = _get_task(db, company_id, project_id, task_id, lock=True)
    if not task.approval_required:
        raise HTTPException(
            status_code=409,
            detail="This task was created as approved by authorised management.",
        )
    if task.status not in {"proposed", "awaiting_approval"}:
        raise HTTPException(status_code=409, detail="Only a proposed task can receive an approval decision.")

    now = datetime.now(timezone.utc)
    if payload.decision == "approve":
        _record_status(db, task, auth, "approved", payload.reason, now)
        action = "operational_task.approved"
    else:
        _record_status(db, task, auth, "cancelled", f"Rejected by management: {payload.reason}", now)
        task.cancelled_at = now
        task.cancelled_by_user_id = auth.user.id
        task.cancellation_reason = f"Rejected by management: {payload.reason}"
        action = "operational_task.rejected"

    try:
        db.flush()
        changed_fields = {"status"}
        if payload.decision == "reject":
            changed_fields.add("cancelled_at")
        record_task_sync_event(
            db, task=task, actor_user_id=auth.user.id,
            operation_type="update", changed_fields=changed_fields,
        )
        _audit(
            db, auth, request, company_id, "operational_task", task.id,
            action, {"decision": payload.decision, "reason": payload.reason},
        )
        db.commit()
        db.refresh(task)
        return serialize_task_read_record(
            db, auth, company_id, project_id, task, OperationalTaskRead
        )
    except Exception:
        db.rollback()
        raise


@router.post("/{task_id}/assign", response_model=OperationalTaskRead)
def assign_task(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    payload: OperationalTaskAssignmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.assign")
    _get_project(db, company_id, project_id)
    task = _get_task(db, company_id, project_id, task_id, lock=True)
    if task.status not in {"approved", "assigned"}:
        raise HTTPException(
            status_code=409,
            detail="Only an approved or currently assigned task can be assigned or reassigned.",
        )
    employee = _validate_employee(db, company_id, payload.employee_id)
    require_employee_employment_interval(
        db,
        employee,
        task.planned_start_date or date.today(),
        task.target_completion_date,
        detail="The task's planned dates must fall within the employee's recorded employment period.",
    )
    planned_start_date = task.planned_start_date or datetime.now(timezone.utc).date()
    planned_start_at = datetime.combine(
        planned_start_date,
        datetime.min.time(),
        tzinfo=timezone.utc,
    )
    planned_end_at = (
        datetime.combine(
            task.target_completion_date,
            datetime.max.time(),
            tzinfo=timezone.utc,
        )
        if task.target_completion_date is not None
        else planned_start_at
    )
    _require_no_task_assignment_safety_restriction_for_interval(
        db,
        company_id,
        project_id,
        employee.id,
        planned_start_at,
        planned_end_at,
    )
    if task.responsible_employee_id == employee.id:
        raise HTTPException(status_code=409, detail="This employee is already the accountable task owner.")
    active_contributor = db.scalar(
        select(OperationalTaskContributor.id).where(
            OperationalTaskContributor.company_id == company_id,
            OperationalTaskContributor.task_id == task_id,
            OperationalTaskContributor.employee_id == employee.id,
            OperationalTaskContributor.ended_at.is_(None),
        ).limit(1)
    )
    if active_contributor is not None:
        raise HTTPException(
            status_code=409,
            detail="End this employee's contributor record before assigning them as the accountable owner.",
        )

    previous_employee_id = task.responsible_employee_id
    task.responsible_employee_id = employee.id
    now = datetime.now(timezone.utc)
    assignment_history = OperationalTaskAssignmentHistory(
        company_id=company_id,
        project_id=project_id,
        task_id=task.id,
        previous_employee_id=previous_employee_id,
        new_employee_id=employee.id,
        assigned_by_user_id=auth.user.id,
        assigned_at=now,
        reason=payload.reason,
    )
    db.add(assignment_history)
    if task.status == "approved":
        _record_status(db, task, auth, "assigned", payload.reason, now)

    try:
        db.flush()
        record_task_assignment_history_sync_event(
            db, history=assignment_history, actor_user_id=auth.user.id
        )
        record_task_sync_event(
            db, task=task, actor_user_id=auth.user.id,
            operation_type="update",
            changed_fields={"responsible_employee_id", "status"},
        )
        _audit(
            db, auth, request, company_id, "operational_task", task.id,
            "operational_task.assigned",
            {
                "previous_employee_id": str(previous_employee_id) if previous_employee_id else None,
                "new_employee_id": str(employee.id),
                "reason": payload.reason,
            },
        )
        db.commit()
        db.refresh(task)
        return serialize_task_read_record(
            db, auth, company_id, project_id, task, OperationalTaskRead
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The task assignment conflicts with existing records.")
    except Exception:
        db.rollback()
        raise


@router.post("/{task_id}/acknowledge", response_model=OperationalTaskRead)
def acknowledge_task(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    payload: OperationalTaskAcknowledge,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.acknowledge")
    _get_project(db, company_id, project_id)
    task = _get_task(db, company_id, project_id, task_id, lock=True)
    if task.status != "assigned":
        raise HTTPException(status_code=409, detail="Only an assigned task can be acknowledged.")
    if not task.acknowledgement_required:
        raise HTTPException(
            status_code=409,
            detail="This task does not require a separate acknowledgement.",
        )
    now = datetime.now(timezone.utc)
    task.acknowledged_at = now
    task.acknowledged_by_user_id = auth.user.id
    task.acknowledgement_note = payload.note
    _record_status(
        db, task, auth, "acknowledged",
        payload.note or "Management recorded acknowledgement by the assigned employee.",
        now,
    )
    try:
        db.flush()
        record_task_sync_event(
            db, task=task, actor_user_id=auth.user.id,
            operation_type="update", changed_fields={"acknowledged_at", "status"},
        )
        _audit(
            db, auth, request, company_id, "operational_task", task.id,
            "operational_task.acknowledged",
            {"responsible_employee_id": str(task.responsible_employee_id), "note": payload.note},
        )
        db.commit()
        db.refresh(task)
        return serialize_task_read_record(
            db, auth, company_id, project_id, task, OperationalTaskRead
        )
    except Exception:
        db.rollback()
        raise


@router.post("/{task_id}/status", response_model=OperationalTaskRead)
def change_task_status(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    payload: OperationalTaskStatusChange,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.manage")
    _get_project(db, company_id, project_id)
    task = _get_task(db, company_id, project_id, task_id, lock=True)
    transitions = {
        "proposed": {"cancelled"},
        "awaiting_approval": {"cancelled"},
        "approved": {"cancelled"},
        "assigned": {"in_progress", "suspended", "cancelled"},
        "acknowledged": {"in_progress", "suspended", "cancelled"},
        "in_progress": {"blocked", "suspended", "cancelled"},
        "blocked": {"in_progress", "suspended", "cancelled"},
        "suspended": {"in_progress", "cancelled"},
        "cancelled": set(),
    }
    if payload.new_status not in transitions.get(task.status, set()):
        raise HTTPException(
            status_code=409,
            detail=f"The task cannot move from {task.status} to {payload.new_status}.",
        )
    if payload.new_status == "in_progress":
        if task.responsible_employee_id is not None:
            accountable_employee = db.scalar(
                select(Employee).where(
                    Employee.id == task.responsible_employee_id,
                    Employee.company_id == company_id,
                ).with_for_update()
            )
            if accountable_employee is None or not accountable_employee.is_active:
                raise HTTPException(
                    status_code=409,
                    detail="The accountable employee is no longer active. Reassign the task before starting work.",
                )
            require_employee_employment_on(
                db,
                accountable_employee,
                datetime.now(timezone.utc).date(),
                detail="The accountable employee is not employed today. Reassign the task before starting work.",
            )
        _require_no_task_assignment_safety_restriction(
            db, company_id, project_id, task.responsible_employee_id,
            datetime.now(timezone.utc),
        )
        if (
            task.acknowledgement_required
            and task.actual_start_at is None
            and task.status != "acknowledged"
        ):
            raise HTTPException(
                status_code=409,
                detail="This task must be acknowledged before work can start.",
            )
        dependencies = db.scalars(
            select(OperationalTaskDependency).where(
                OperationalTaskDependency.company_id == company_id,
                OperationalTaskDependency.project_id == project_id,
                OperationalTaskDependency.dependent_task_id == task_id,
                OperationalTaskDependency.is_active.is_(True),
            )
        ).all()
        for dependency in dependencies:
            prerequisite = _get_task(
                db, company_id, project_id, dependency.prerequisite_task_id
            )
            if (
                dependency.relationship_type == "finish_to_start"
                and prerequisite.status not in {"completed", "verified"}
            ):
                raise HTTPException(
                    status_code=409,
                    detail="A finish-to-start prerequisite task must be completed or verified before this task can start.",
                )
            if (
                dependency.relationship_type == "start_to_start"
                and prerequisite.actual_start_at is None
            ):
                raise HTTPException(
                    status_code=409,
                    detail="A start-to-start prerequisite task must have started before this task can start.",
                )
        if task.actual_start_at is None:
            task.actual_start_at = datetime.now(timezone.utc)
    now = datetime.now(timezone.utc)
    if payload.new_status == "blocked":
        task.blocked_at = now
        task.blocked_by_user_id = auth.user.id
        task.blocked_reason = payload.reason
    elif payload.new_status == "suspended":
        task.suspended_at = now
        task.suspended_by_user_id = auth.user.id
        task.suspension_reason = payload.reason
    elif payload.new_status == "cancelled":
        task.cancelled_at = now
        task.cancelled_by_user_id = auth.user.id
        task.cancellation_reason = payload.reason

    previous_status = _record_status(
        db, task, auth, payload.new_status, payload.reason, now
    )
    try:
        db.flush()
        changed_fields = {"status"}
        if payload.new_status == "in_progress":
            changed_fields.add("actual_start_at")
        elif payload.new_status == "blocked":
            changed_fields.add("blocked_at")
        elif payload.new_status == "suspended":
            changed_fields.add("suspended_at")
        elif payload.new_status == "cancelled":
            changed_fields.add("cancelled_at")
        record_task_sync_event(
            db, task=task, actor_user_id=auth.user.id,
            operation_type="update", changed_fields=changed_fields,
        )
        _audit(
            db, auth, request, company_id, "operational_task", task.id,
            "operational_task.status_changed",
            {
                "previous_status": previous_status,
                "new_status": payload.new_status,
                "reason": payload.reason,
            },
        )
        db.commit()
        db.refresh(task)
        return serialize_task_read_record(
            db, auth, company_id, project_id, task, OperationalTaskRead
        )
    except Exception:
        db.rollback()
        raise


@router.get("/{task_id}/status-history", response_model=list[OperationalTaskStatusHistoryRead])
def list_task_status_history(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.read")
    _get_task(db, company_id, project_id, task_id)
    records = db.scalars(
        select(OperationalTaskStatusHistory)
        .where(
            OperationalTaskStatusHistory.company_id == company_id,
            OperationalTaskStatusHistory.task_id == task_id,
        )
        .order_by(OperationalTaskStatusHistory.changed_at, OperationalTaskStatusHistory.id)
    ).all()
    return serialize_task_read_records(
        db, auth, company_id, project_id, records, OperationalTaskStatusHistoryRead
    )


@router.get("/{task_id}/assignment-history", response_model=list[OperationalTaskAssignmentHistoryRead])
def list_task_assignment_history(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.read")
    _get_task(db, company_id, project_id, task_id)
    records = db.scalars(
        select(OperationalTaskAssignmentHistory)
        .where(
            OperationalTaskAssignmentHistory.company_id == company_id,
            OperationalTaskAssignmentHistory.task_id == task_id,
        )
        .order_by(OperationalTaskAssignmentHistory.assigned_at, OperationalTaskAssignmentHistory.id)
    ).all()
    return serialize_task_read_records(
        db, auth, company_id, project_id, records, OperationalTaskAssignmentHistoryRead
    )
