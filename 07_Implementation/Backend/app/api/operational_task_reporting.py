from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.authorization import require_project_permission
from app.database import get_db
from app.models import (
    Employee,
    OperationalTask,
    OperationalTaskCompletionReport,
    OperationalTaskDependency,
    OperationalTaskProgressUpdate,
    OperationalTaskStatusHistory,
    SafetyOperationalRestriction,
    SafetyRestrictionTarget,
)
from app.schemas.operational_task_reporting import (
    OperationalTaskCompletionDecision,
    OperationalTaskCompletionReportCreate,
    OperationalTaskCompletionReportRead,
    OperationalTaskProgressUpdateCreate,
    OperationalTaskProgressUpdateRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.task_read_access import (
    serialize_task_read_record,
    serialize_task_read_records,
)
from app.services.sync_events import (
    record_task_status_history_sync_event,
    record_task_sync_event,
)
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/projects/{project_id}/tasks/{task_id}",
    tags=["Task Progress and Completion"],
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



def _require_no_completion_safety_restriction(db, company_id, project_id, employee_id, completed_at):
    targets = [
        (
            (SafetyRestrictionTarget.target_type == "project")
            & (SafetyRestrictionTarget.project_id == project_id)
            & (SafetyOperationalRestriction.restriction_type == "activity_suspended")
        )
    ]
    if employee_id is not None:
        targets.append(
            (SafetyRestrictionTarget.target_type == "employee")
            & (SafetyRestrictionTarget.employee_id == employee_id)
            & (SafetyOperationalRestriction.restriction_type == "employee_task_restricted")
        )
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
            SafetyOperationalRestriction.imposed_at <= completed_at,
            (SafetyOperationalRestriction.expires_at.is_(None))
            | (SafetyOperationalRestriction.expires_at >= completed_at),
            or_(*targets),
        )
        .limit(1)
    )
    if restriction is not None:
        raise HTTPException(
            status_code=409,
            detail="An effective safety restriction prevents certifying task completion at the recorded completion time.",
        )

def _require_no_progress_reporter_safety_restriction(db, company_id, employee_id, reported_at):
    if employee_id is None:
        return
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
            SafetyOperationalRestriction.imposed_at <= reported_at,
            (SafetyOperationalRestriction.expires_at.is_(None))
            | (SafetyOperationalRestriction.expires_at >= reported_at),
            SafetyRestrictionTarget.target_type == "employee",
            SafetyRestrictionTarget.employee_id == employee_id,
            SafetyOperationalRestriction.restriction_type == "employee_task_restricted",
        )
        .limit(1)
    )
    if restriction is not None:
        raise HTTPException(
            status_code=409,
            detail="An effective safety restriction prevents recording a progress update under this employee's name.",
        )


def _require_no_progress_accountable_employee_safety_restriction(db, company_id, employee_id, reported_at):
    if employee_id is None:
        return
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
            SafetyOperationalRestriction.imposed_at <= reported_at,
            (SafetyOperationalRestriction.expires_at.is_(None))
            | (SafetyOperationalRestriction.expires_at >= reported_at),
            SafetyRestrictionTarget.target_type == "employee",
            SafetyRestrictionTarget.employee_id == employee_id,
            SafetyOperationalRestriction.restriction_type == "employee_task_restricted",
        )
        .limit(1)
    )
    if restriction is not None:
        raise HTTPException(
            status_code=409,
            detail="An effective safety restriction prevents recording progress for this task's accountable employee.",
        )


def _require_no_suspended_project_progress_update(db, company_id, project_id, reported_at):
    restriction = db.scalar(
        select(SafetyOperationalRestriction)
        .join(
            SafetyRestrictionTarget,
            (SafetyRestrictionTarget.restriction_id == SafetyOperationalRestriction.id)
            & (SafetyRestrictionTarget.company_id == SafetyOperationalRestriction.company_id),
        )
        .where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.restriction_type == "activity_suspended",
            SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
            SafetyOperationalRestriction.imposed_at <= reported_at,
            (SafetyOperationalRestriction.expires_at.is_(None))
            | (SafetyOperationalRestriction.expires_at >= reported_at),
            SafetyRestrictionTarget.target_type == "project",
            SafetyRestrictionTarget.project_id == project_id,
        )
        .limit(1)
    )
    if restriction is not None:
        raise HTTPException(
            status_code=409,
            detail="An effective safety restriction prevents recording task progress for this suspended project.",
        )


def _validate_reporter_employee(db, company_id, employee_id):
    if employee_id is None:
        return
    employee = db.scalar(
        select(Employee).where(
            Employee.id == employee_id,
            Employee.company_id == company_id,
        )
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="Reporting employee not found.")
    if not employee.is_active:
        raise HTTPException(status_code=409, detail="An inactive employee cannot be recorded as the reporting employee.")


def _record_status(db, task, auth, new_status, reason, now):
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


@router.get("/progress-updates", response_model=list[OperationalTaskProgressUpdateRead])
def list_task_progress_updates(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.read")
    _get_task(db, company_id, project_id, task_id)
    records = db.scalars(
        select(OperationalTaskProgressUpdate)
        .where(
            OperationalTaskProgressUpdate.company_id == company_id,
            OperationalTaskProgressUpdate.project_id == project_id,
            OperationalTaskProgressUpdate.task_id == task_id,
        )
        .order_by(
            OperationalTaskProgressUpdate.update_number,
            OperationalTaskProgressUpdate.id,
        )
    ).all()
    return serialize_task_read_records(
        db, auth, company_id, project_id,
        records, OperationalTaskProgressUpdateRead,
    )


@router.post(
    "/progress-updates",
    response_model=OperationalTaskProgressUpdateRead,
    status_code=201,
)
def create_task_progress_update(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    payload: OperationalTaskProgressUpdateCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.manage")
    task = _get_task(db, company_id, project_id, task_id, lock=True)
    if task.status not in {"in_progress", "blocked", "suspended"}:
        raise HTTPException(
            status_code=409,
            detail="Progress updates can only be recorded for work that has started and is not closed.",
        )
    _validate_reporter_employee(db, company_id, payload.reported_by_employee_id)
    now = datetime.now(timezone.utc)
    _require_no_progress_reporter_safety_restriction(
        db, company_id, payload.reported_by_employee_id, now
    )
    _require_no_progress_accountable_employee_safety_restriction(
        db, company_id, task.responsible_employee_id, now
    )
    _require_no_suspended_project_progress_update(
        db, company_id, project_id, now
    )
    current_number = db.scalar(
        select(func.max(OperationalTaskProgressUpdate.update_number)).where(
            OperationalTaskProgressUpdate.company_id == company_id,
            OperationalTaskProgressUpdate.task_id == task_id,
        )
    ) or 0
    update = OperationalTaskProgressUpdate(
        company_id=company_id,
        project_id=project_id,
        task_id=task_id,
        update_number=current_number + 1,
        reported_at=now,
        reported_by_user_id=auth.user.id,
        **payload.model_dump(),
    )
    db.add(update)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "operational_task_progress_update", update.id,
            "operational_task.progress_updated",
            {
                "task_id": str(task_id),
                "update_number": update.update_number,
                "reported_by_employee_id": (
                    str(update.reported_by_employee_id)
                    if update.reported_by_employee_id else None
                ),
                "revised_completion_estimate": (
                    update.revised_completion_estimate.isoformat()
                    if update.revised_completion_estimate else None
                ),
            },
        )
        db.commit()
        db.refresh(update)
        return serialize_task_read_record(
            db, auth, company_id, project_id,
            update, OperationalTaskProgressUpdateRead,
        )
    except Exception:
        db.rollback()
        raise


@router.get(
    "/completion-reports",
    response_model=list[OperationalTaskCompletionReportRead],
)
def list_task_completion_reports(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.read")
    _get_task(db, company_id, project_id, task_id)
    records = db.scalars(
        select(OperationalTaskCompletionReport)
        .where(
            OperationalTaskCompletionReport.company_id == company_id,
            OperationalTaskCompletionReport.project_id == project_id,
            OperationalTaskCompletionReport.task_id == task_id,
        )
        .order_by(
            OperationalTaskCompletionReport.report_number,
            OperationalTaskCompletionReport.id,
        )
    ).all()
    return serialize_task_read_records(
        db, auth, company_id, project_id,
        records, OperationalTaskCompletionReportRead,
    )


@router.post(
    "/completion-reports",
    response_model=OperationalTaskCompletionReportRead,
    status_code=201,
)
def submit_task_completion_report(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    payload: OperationalTaskCompletionReportCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.manage")
    task = _get_task(db, company_id, project_id, task_id, lock=True)
    if task.status != "in_progress":
        raise HTTPException(
            status_code=409,
            detail="Only an in-progress task can receive a completion report.",
        )
    _validate_reporter_employee(db, company_id, payload.reported_by_employee_id)

    completion_dependencies = db.scalars(
        select(OperationalTaskDependency).where(
            OperationalTaskDependency.company_id == company_id,
            OperationalTaskDependency.project_id == project_id,
            OperationalTaskDependency.dependent_task_id == task_id,
            OperationalTaskDependency.is_active.is_(True),
            OperationalTaskDependency.relationship_type.in_(
                ("finish_to_finish", "start_to_finish")
            ),
        )
    ).all()
    for dependency in completion_dependencies:
        prerequisite = db.scalar(
            select(OperationalTask).where(
                OperationalTask.id == dependency.prerequisite_task_id,
                OperationalTask.company_id == company_id,
                OperationalTask.project_id == project_id,
            )
        )
        if prerequisite is None:
            raise HTTPException(status_code=409, detail="A task prerequisite is no longer available.")
        if (
            dependency.relationship_type == "finish_to_finish"
            and prerequisite.status not in {"completed", "verified"}
        ):
            raise HTTPException(
                status_code=409,
                detail="A finish-to-finish prerequisite must be completed or verified before this task can be completed.",
            )
        if (
            dependency.relationship_type == "start_to_finish"
            and prerequisite.actual_start_at is None
        ):
            raise HTTPException(
                status_code=409,
                detail="A start-to-finish prerequisite must have started before this task can be completed.",
            )

    latest = db.scalar(
        select(OperationalTaskCompletionReport)
        .where(
            OperationalTaskCompletionReport.company_id == company_id,
            OperationalTaskCompletionReport.task_id == task_id,
        )
        .order_by(OperationalTaskCompletionReport.report_number.desc())
        .limit(1)
        .with_for_update()
    )
    if latest is not None and latest.status in {"pending_verification", "verified", "not_required"}:
        raise HTTPException(
            status_code=409,
            detail="The latest completion report must be returned before another report can be submitted.",
        )

    now = datetime.now(timezone.utc)
    actual_completion_at = payload.actual_completion_at or now
    if actual_completion_at > now:
        raise HTTPException(status_code=422, detail="Actual completion time cannot be in the future.")
    if task.actual_start_at is not None and actual_completion_at < task.actual_start_at:
        raise HTTPException(status_code=422, detail="Actual completion cannot precede the task's actual start.")

    # Check both the claimed work-completion instant and server acceptance time.
    # A backdated client timestamp must not bypass a restriction that is active
    # when the completion report is submitted.
    for restriction_check_at in (actual_completion_at, now):
        _require_no_completion_safety_restriction(
            db, company_id, project_id, task.responsible_employee_id, restriction_check_at
        )
        if payload.reported_by_employee_id != task.responsible_employee_id:
            _require_no_completion_safety_restriction(
                db, company_id, project_id, payload.reported_by_employee_id, restriction_check_at
            )

    report_number = (latest.report_number + 1) if latest is not None else 1
    report_status = "pending_verification" if task.verification_required else "not_required"
    report = OperationalTaskCompletionReport(
        company_id=company_id,
        project_id=project_id,
        task_id=task_id,
        report_number=report_number,
        actual_completion_at=actual_completion_at,
        reported_at=now,
        reported_by_user_id=auth.user.id,
        reported_by_employee_id=payload.reported_by_employee_id,
        work_performed=payload.work_performed,
        outstanding_items=payload.outstanding_items,
        completion_comments=payload.completion_comments,
        evidence_summary=payload.evidence_summary,
        verification_required=task.verification_required,
        status=report_status,
    )
    db.add(report)
    task.completed_at = actual_completion_at
    previous_status = _record_status(
        db,
        task,
        auth,
        "completed",
        f"Completion report {report_number} submitted.",
        now,
    )
    try:
        db.flush()
        record_task_sync_event(
            db, task=task, actor_user_id=auth.user.id,
            operation_type="update", changed_fields={"completed_at", "status"},
        )
        _audit(
            db, auth, request, company_id,
            "operational_task_completion_report", report.id,
            "operational_task.completion_report_submitted",
            {
                "task_id": str(task_id),
                "report_number": report_number,
                "verification_required": task.verification_required,
                "actual_completion_at": actual_completion_at.isoformat(),
                "previous_task_status": previous_status,
            },
        )
        db.commit()
        db.refresh(report)
        return serialize_task_read_record(
            db, auth, company_id, project_id,
            report, OperationalTaskCompletionReportRead,
        )
    except Exception:
        db.rollback()
        raise


@router.post(
    "/completion-reports/{report_id}/decision",
    response_model=OperationalTaskCompletionReportRead,
)
def decide_task_completion_report(
    company_id: UUID,
    project_id: UUID,
    task_id: UUID,
    report_id: UUID,
    payload: OperationalTaskCompletionDecision,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "tasks.verify")
    task = _get_task(db, company_id, project_id, task_id, lock=True)
    report = db.scalar(
        select(OperationalTaskCompletionReport).where(
            OperationalTaskCompletionReport.id == report_id,
            OperationalTaskCompletionReport.company_id == company_id,
            OperationalTaskCompletionReport.project_id == project_id,
            OperationalTaskCompletionReport.task_id == task_id,
        ).with_for_update()
    )
    if report is None:
        raise HTTPException(status_code=404, detail="Task completion report not found.")
    if not report.verification_required or report.status != "pending_verification":
        raise HTTPException(
            status_code=409,
            detail="This completion report is not awaiting independent verification.",
        )
    if report.reported_by_user_id == auth.user.id:
        raise HTTPException(
            status_code=409,
            detail="The user who submitted a completion report cannot independently verify that report.",
        )
    if task.status != "completed":
        raise HTTPException(status_code=409, detail="The task is not awaiting completion verification.")

    latest_report_id = db.scalar(
        select(OperationalTaskCompletionReport.id).where(
            OperationalTaskCompletionReport.company_id == company_id,
            OperationalTaskCompletionReport.task_id == task_id,
        ).order_by(OperationalTaskCompletionReport.report_number.desc()).limit(1)
    )
    if latest_report_id != report.id:
        raise HTTPException(
            status_code=409,
            detail="Only the latest completion report can receive a verification decision.",
        )

    now = datetime.now(timezone.utc)
    report.decision_by_user_id = auth.user.id
    report.decision_at = now
    report.decision_reason = payload.reason

    if payload.decision == "verify":
        report.status = "verified"
        task.verified_at = now
        task.verified_by_user_id = auth.user.id
        new_task_status = "verified"
    else:
        report.status = "returned"
        task.completed_at = None
        task.verified_at = None
        task.verified_by_user_id = None
        new_task_status = "in_progress"

    previous_status = _record_status(
        db,
        task,
        auth,
        new_task_status,
        f"Completion report {report.report_number} {payload.decision}ed: {payload.reason}",
        now,
    )
    try:
        db.flush()
        record_task_sync_event(
            db, task=task, actor_user_id=auth.user.id,
            operation_type="update",
            changed_fields={"status", "completed_at", "verified_at"},
        )
        _audit(
            db, auth, request, company_id,
            "operational_task_completion_report", report.id,
            "operational_task.completion_verification_decided",
            {
                "task_id": str(task_id),
                "report_number": report.report_number,
                "decision": payload.decision,
                "reason": payload.reason,
                "previous_task_status": previous_status,
                "new_task_status": new_task_status,
            },
        )
        db.commit()
        db.refresh(report)
        return serialize_task_read_record(
            db, auth, company_id, project_id,
            report, OperationalTaskCompletionReportRead,
        )
    except Exception:
        db.rollback()
        raise
