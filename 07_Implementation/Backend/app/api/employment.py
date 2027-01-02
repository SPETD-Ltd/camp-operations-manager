from datetime import date, datetime, time, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    AttendanceRecord,
    AttendanceWorkEntry,
    Employee,
    EmploymentAssignment,
    EmploymentPeriod,
    EmploymentStatusEvent,
    OvertimeRecord,
    MachineryOperatorAssignment,
    MachineryRepairAssignment,
    OperationalTask,
    OperationalTaskContributor,
    OperationalPlan,
    OperationalPlanRevision,
    OperationalWorkStage,
    OperationalActivity,
    OperationalMilestone,
    InventoryToolAsset,
    MachineryDefect,
    MachineryRepairLabourEntry,
    EmployeeOperationalAuthorisation,
    EmployeeAuthorisationEvent,
    ProjectTeamAppointment,
    SafetyHazard,
    SafetyIncident,
    SafetyIncidentAction,
    TrainingProgram,
    TrainingSession,
    TrainingParticipation,
    SupervisedWorkRecord,
    Site,
    Department,
    Project,
    Position,
)
from app.request_context import get_client_ip
from app.schemas.employment import (
    EmploymentStatusChangeRead,
    EmploymentStatusClose,
    EmploymentRehireCreate,
    EmploymentHistoryRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.sync_events import (
    record_employee_sync_event,
    record_employment_assignment_sync_event,
    record_employment_period_sync_event,
    record_employment_status_event_sync_event,
)

router = APIRouter(prefix="/employees", tags=["Employment Lifecycle"])


@router.get(
    "/{employee_id}/employment-history",
    response_model=EmploymentHistoryRead,
)
def list_employment_history(
    employee_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Return a bounded, reason-free employment history for authorised HR readers."""
    employee = db.scalar(
        select(Employee).where(Employee.id == employee_id)
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found.")

    # Employment history is company-wide HR information. Ordinary employee
    # profile visibility does not grant access to separation/rehire history.
    require_company_permission(
        db, auth, employee.company_id, "employment.history.read"
    )

    periods = db.scalars(
        select(EmploymentPeriod)
        .where(
            EmploymentPeriod.company_id == employee.company_id,
            EmploymentPeriod.employee_id == employee.id,
        )
        .order_by(
            EmploymentPeriod.start_date.desc(),
            EmploymentPeriod.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    ).all()
    events = db.scalars(
        select(EmploymentStatusEvent)
        .where(
            EmploymentStatusEvent.company_id == employee.company_id,
            EmploymentStatusEvent.employee_id == employee.id,
        )
        .order_by(
            EmploymentStatusEvent.effective_date.desc(),
            EmploymentStatusEvent.created_at.desc(),
            EmploymentStatusEvent.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    ).all()

    return {
        "employee_id": employee.id,
        "periods": periods,
        "events": events,
    }


def _latest_assignment_work_date(db: Session, assignment: EmploymentAssignment):
    attendance_date = db.scalar(
        select(func.max(AttendanceRecord.work_date))
        .join(
            AttendanceWorkEntry,
            AttendanceWorkEntry.attendance_id == AttendanceRecord.id,
        )
        .where(
            AttendanceWorkEntry.company_id == assignment.company_id,
            AttendanceWorkEntry.employee_id == assignment.employee_id,
            AttendanceWorkEntry.assignment_id == assignment.id,
        )
    )
    overtime_date = db.scalar(
        select(func.max(OvertimeRecord.work_date)).where(
            OvertimeRecord.company_id == assignment.company_id,
            OvertimeRecord.employee_id == assignment.employee_id,
            OvertimeRecord.assignment_id == assignment.id,
        )
    )
    dates = [value for value in (attendance_date, overtime_date) if value is not None]
    return max(dates) if dates else None


def _audit(
    db: Session,
    *,
    auth: CurrentAuth,
    request: Request,
    company_id: UUID,
    entity_type: str,
    entity_id: UUID,
    action: str,
    details: dict,
):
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


@router.post(
    "/{employee_id}/employment-periods/close",
    response_model=EmploymentStatusChangeRead,
)
def close_employment_period(
    employee_id: UUID,
    payload: EmploymentStatusClose,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    # Employment termination changes company-wide legal/employment status and
    # therefore requires explicit company-wide HR authority.
    employee = db.scalar(
        select(Employee)
        .where(Employee.id == employee_id)
        .with_for_update()
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found.")

    require_company_permission(
        db, auth, employee.company_id, "employment.manage"
    )
    require_company_permission(
        db, auth, employee.company_id, "assignments.manage"
    )

    today = date.today()
    if payload.effective_date > today:
        raise HTTPException(
            status_code=422,
            detail="A future employment end date cannot be applied immediately.",
        )

    employment_end_exclusive = datetime.combine(
        payload.effective_date + timedelta(days=1),
        time.min,
        tzinfo=timezone.utc,
    )

    period = db.scalar(
        select(EmploymentPeriod)
        .where(
            EmploymentPeriod.company_id == employee.company_id,
            EmploymentPeriod.employee_id == employee.id,
            EmploymentPeriod.status == "active",
        )
        .with_for_update()
    )
    if period is None:
        raise HTTPException(
            status_code=409,
            detail="The employee has no active employment period to close.",
        )
    if payload.effective_date < period.start_date:
        raise HTTPException(
            status_code=422,
            detail="Employment cannot end before its commencement date.",
        )

    assignments = db.scalars(
        select(EmploymentAssignment)
        .where(
            EmploymentAssignment.company_id == employee.company_id,
            EmploymentAssignment.employee_id == employee.id,
        )
        .order_by(EmploymentAssignment.start_date, EmploymentAssignment.id)
        .with_for_update()
    ).all()

    # Refuse to silently rewrite future or already-recorded assignment history.
    for assignment in assignments:
        if assignment.start_date > payload.effective_date:
            raise HTTPException(
                status_code=409,
                detail=(
                    "A future-dated assignment exists. Resolve that assignment "
                    "before closing employment."
                ),
            )
        if (
            assignment.end_date is not None
            and assignment.end_date > payload.effective_date
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "An assignment already extends beyond the proposed "
                    "employment end date. Resolve the assignment history first."
                ),
            )
        if assignment.end_date is None:
            latest_work_date = _latest_assignment_work_date(db, assignment)
            if (
                latest_work_date is not None
                and latest_work_date > payload.effective_date
            ):
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Employment cannot end before the latest recorded "
                        f"work date ({latest_work_date.isoformat()})."
                    ),
                )

    # Machinery operator appointments are a separate, time-ranged safety record.
    # Do not deactivate an employee while an appointment remains open or extends
    # beyond the employment end date; require its recorded end time first.
    operator_assignments = db.scalars(
        select(MachineryOperatorAssignment)
        .where(
            MachineryOperatorAssignment.company_id == employee.company_id,
            MachineryOperatorAssignment.employee_id == employee.id,
        )
        .order_by(
            MachineryOperatorAssignment.start_at,
            MachineryOperatorAssignment.id,
        )
        .with_for_update()
    ).all()
    for operator_assignment in operator_assignments:
        if (
            operator_assignment.start_at.date() > payload.effective_date
            or operator_assignment.end_at is None
            or operator_assignment.end_at.date() > payload.effective_date
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "A machinery operator assignment is open or extends beyond "
                    "the proposed employment end date. Record its end time "
                    "before closing employment."
                ),
            )

    repair_assignments = db.scalars(
        select(MachineryRepairAssignment)
        .where(
            MachineryRepairAssignment.company_id == employee.company_id,
            MachineryRepairAssignment.employee_id == employee.id,
        )
        .order_by(
            MachineryRepairAssignment.assigned_at,
            MachineryRepairAssignment.id,
        )
        .with_for_update()
    ).all()
    for repair_assignment in repair_assignments:
        if (
            repair_assignment.assigned_at.date() > payload.effective_date
            or repair_assignment.unassigned_at is None
            or repair_assignment.unassigned_at.date() > payload.effective_date
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "A machinery repair assignment is open or extends beyond "
                    "the proposed employment end date. Record its end time "
                    "before closing employment."
                ),
            )

    project_appointments = db.scalars(
        select(ProjectTeamAppointment)
        .where(
            ProjectTeamAppointment.company_id == employee.company_id,
            ProjectTeamAppointment.employee_id == employee.id,
        )
        .order_by(ProjectTeamAppointment.start_date, ProjectTeamAppointment.id)
        .with_for_update()
    ).all()
    for appointment in project_appointments:
        if (
            appointment.start_date > payload.effective_date
            or appointment.end_date is None
            or appointment.end_date > payload.effective_date
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "A project-team appointment is open or extends beyond the "
                    "proposed employment end date. End or reassign the appointment first."
                ),
            )

    active_task = db.scalar(
        select(OperationalTask.id)
        .where(
            OperationalTask.company_id == employee.company_id,
            OperationalTask.responsible_employee_id == employee.id,
            OperationalTask.status.not_in(("completed", "verified", "cancelled")),
        )
        .order_by(OperationalTask.id)
        .limit(1)
    )
    if active_task is not None:
        raise HTTPException(
            status_code=409,
            detail=(
                "The employee remains accountable for an open operational task. "
                "Reassign or cancel the task before closing employment."
            ),
        )

    task_contributors = db.scalars(
        select(OperationalTaskContributor)
        .where(
            OperationalTaskContributor.company_id == employee.company_id,
            OperationalTaskContributor.employee_id == employee.id,
        )
        .order_by(OperationalTaskContributor.added_at, OperationalTaskContributor.id)
        .with_for_update()
    ).all()
    for contributor in task_contributors:
        if (
            contributor.added_at.date() > payload.effective_date
            or contributor.ended_at is None
            or contributor.ended_at.date() > payload.effective_date
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "A task-contributor record is open or extends beyond the "
                    "proposed employment end date. End the contributor record first."
                ),
            )

    latest_live_revisions = (
        select(
            OperationalPlanRevision.id.label("revision_id"),
            func.row_number().over(
                partition_by=OperationalPlanRevision.plan_id,
                order_by=OperationalPlanRevision.revision_number.desc(),
            ).label("revision_rank"),
        )
        .join(
            OperationalPlan,
            (OperationalPlan.id == OperationalPlanRevision.plan_id)
            & (OperationalPlan.company_id == OperationalPlanRevision.company_id)
            & (OperationalPlan.project_id == OperationalPlanRevision.project_id),
        )
        .where(
            OperationalPlan.company_id == employee.company_id,
            OperationalPlan.is_active.is_(True),
            OperationalPlanRevision.status.in_(("draft", "proposed", "approved")),
        )
        .subquery()
    )
    current_approved_revision_ids = select(
        latest_live_revisions.c.revision_id
    ).where(latest_live_revisions.c.revision_rank == 1)
    for work_model in (
        OperationalWorkStage,
        OperationalActivity,
        OperationalMilestone,
    ):
        assigned_work = db.scalar(
            select(work_model.id)
            .where(
                work_model.company_id == employee.company_id,
                work_model.responsible_employee_id == employee.id,
                work_model.plan_revision_id.in_(current_approved_revision_ids),
            )
            .order_by(work_model.id)
            .limit(1)
        )
        if assigned_work is not None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "The employee remains responsible for work in the current "
                    "operational plan revision. Reassign the responsibility "
                    "before closing employment."
                ),
            )

    assigned_hazard = db.scalar(
        select(SafetyHazard.id)
        .where(
            SafetyHazard.company_id == employee.company_id,
            SafetyHazard.assigned_to_employee_id == employee.id,
            SafetyHazard.status.not_in(("resolved", "closed")),
        )
        .order_by(SafetyHazard.id)
        .limit(1)
    )
    if assigned_hazard is not None:
        raise HTTPException(
            status_code=409,
            detail=(
                "The employee remains assigned to an unresolved safety hazard. "
                "Reassign or resolve the hazard before closing employment."
            ),
        )

    assigned_machinery_defect = db.scalar(
        select(MachineryDefect.id)
        .where(
            MachineryDefect.company_id == employee.company_id,
            MachineryDefect.assigned_to_employee_id == employee.id,
            MachineryDefect.status.not_in(("resolved", "closed")),
        )
        .order_by(MachineryDefect.id)
        .limit(1)
    )
    if assigned_machinery_defect is not None:
        raise HTTPException(
            status_code=409,
            detail=(
                "The employee remains assigned to an unresolved machinery defect. "
                "Reassign or resolve the defect before closing employment."
            ),
        )

    future_repair_labour = db.scalars(
        select(MachineryRepairLabourEntry)
        .where(
            MachineryRepairLabourEntry.company_id == employee.company_id,
            MachineryRepairLabourEntry.employee_id == employee.id,
            MachineryRepairLabourEntry.worked_at
            >= employment_end_exclusive - timedelta(days=1),
        )
        .order_by(MachineryRepairLabourEntry.worked_at, MachineryRepairLabourEntry.id)
    ).all()
    if any(
        entry.worked_at + timedelta(minutes=entry.minutes_spent)
        > employment_end_exclusive
        for entry in future_repair_labour
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "A machinery repair labour entry extends beyond the proposed "
                "employment end date. Resolve the work-date discrepancy before closing employment."
            ),
        )

    outstanding_tool_asset = db.scalar(
        select(InventoryToolAsset.id)
        .where(
            InventoryToolAsset.company_id == employee.company_id,
            InventoryToolAsset.current_custodian_employee_id == employee.id,
            InventoryToolAsset.status.in_(("issued", "missing")),
        )
        .order_by(InventoryToolAsset.id)
        .limit(1)
    )
    if outstanding_tool_asset is not None:
        raise HTTPException(
            status_code=409,
            detail=(
                "The employee remains the recorded custodian of an issued or "
                "missing company tool. Complete the tool return or custody "
                "handover/investigation before closing employment."
            ),
        )

    active_training_program = db.scalar(
        select(TrainingProgram.id)
        .where(
            TrainingProgram.company_id == employee.company_id,
            TrainingProgram.responsible_employee_id == employee.id,
            TrainingProgram.status.not_in(("completed", "cancelled")),
        )
        .order_by(TrainingProgram.id)
        .limit(1)
    )
    if active_training_program is not None:
        raise HTTPException(
            status_code=409,
            detail=(
                "The employee remains responsible for an active training programme. "
                "Reassign the programme before closing employment."
            ),
        )

    active_training_participation = db.scalar(
        select(TrainingParticipation.id)
        .join(
            TrainingProgram,
            (TrainingProgram.id == TrainingParticipation.programme_id)
            & (TrainingProgram.company_id == TrainingParticipation.company_id),
        )
        .where(
            TrainingParticipation.company_id == employee.company_id,
            TrainingParticipation.employee_id == employee.id,
            TrainingParticipation.participation_status == "enrolled",
            TrainingProgram.status.not_in(("completed", "cancelled")),
        )
        .order_by(TrainingParticipation.id)
        .limit(1)
    )
    if active_training_participation is not None:
        raise HTTPException(
            status_code=409,
            detail=(
                "The employee remains enrolled in an active training programme. "
                "Complete or withdraw the participation before closing employment."
            ),
        )

    future_training_session = db.scalar(
        select(TrainingSession.id)
        .join(
            TrainingProgram,
            (TrainingProgram.id == TrainingSession.programme_id)
            & (TrainingProgram.company_id == TrainingSession.company_id),
        )
        .where(
            TrainingSession.company_id == employee.company_id,
            TrainingSession.trainer_employee_id == employee.id,
            TrainingSession.ends_at > employment_end_exclusive,
            TrainingProgram.status.not_in(("completed", "cancelled")),
        )
        .order_by(TrainingSession.ends_at, TrainingSession.id)
        .limit(1)
    )
    if future_training_session is not None:
        raise HTTPException(
            status_code=409,
            detail=(
                "The employee is scheduled as trainer for a session after the "
                "proposed employment end date. Reassign the trainer first."
            ),
        )

    future_supervised_work = db.scalar(
        select(SupervisedWorkRecord.id)
        .where(
            SupervisedWorkRecord.company_id == employee.company_id,
            (
                (SupervisedWorkRecord.trainee_employee_id == employee.id)
                | (SupervisedWorkRecord.supervisor_employee_id == employee.id)
            ),
            SupervisedWorkRecord.ends_at > employment_end_exclusive,
        )
        .order_by(SupervisedWorkRecord.ends_at, SupervisedWorkRecord.id)
        .limit(1)
    )
    if future_supervised_work is not None:
        raise HTTPException(
            status_code=409,
            detail=(
                "A supervised-work record extends beyond the proposed employment "
                "end date. Resolve the work-date discrepancy before closing employment."
            ),
        )

    assigned_incident = db.scalar(
        select(SafetyIncident.id)
        .where(
            SafetyIncident.company_id == employee.company_id,
            SafetyIncident.assigned_to_employee_id == employee.id,
            SafetyIncident.status.not_in(("resolved", "closed")),
        )
        .order_by(SafetyIncident.id)
        .limit(1)
    )
    if assigned_incident is not None:
        raise HTTPException(
            status_code=409,
            detail=(
                "The employee remains assigned to an unresolved safety incident. "
                "Reassign or resolve the incident before closing employment."
            ),
        )

    assigned_corrective_action = db.scalar(
        select(SafetyIncidentAction.id)
        .where(
            SafetyIncidentAction.company_id == employee.company_id,
            SafetyIncidentAction.assigned_to_employee_id == employee.id,
            SafetyIncidentAction.status.in_(("open", "in_progress")),
        )
        .order_by(SafetyIncidentAction.id)
        .limit(1)
    )
    if assigned_corrective_action is not None:
        raise HTTPException(
            status_code=409,
            detail=(
                "The employee remains assigned to an open safety corrective action. "
                "Reassign or complete/cancel the action before closing employment."
            ),
        )

    now = datetime.now(timezone.utc)
    active_authorisations = db.scalars(
        select(EmployeeOperationalAuthorisation)
        .where(
            EmployeeOperationalAuthorisation.company_id == employee.company_id,
            EmployeeOperationalAuthorisation.employee_id == employee.id,
            EmployeeOperationalAuthorisation.status == "active",
            or_(
                EmployeeOperationalAuthorisation.expiry_date.is_(None),
                EmployeeOperationalAuthorisation.expiry_date >= payload.effective_date,
            ),
        )
        .order_by(EmployeeOperationalAuthorisation.id)
        .with_for_update()
    ).all()
    for authorisation in active_authorisations:
        authorisation.status = "suspended"
        db.add(
            EmployeeAuthorisationEvent(
                company_id=employee.company_id,
                authorisation_id=authorisation.id,
                employee_id=employee.id,
                event_type="suspended",
                event_at=now,
                effective_date=payload.effective_date,
                reason=(
                    "Automatically suspended because employment ended on "
                    f"{payload.effective_date.isoformat()}. Explicit management "
                    "revalidation is required before restoration."
                ),
                actor_user_id=auth.user.id,
            )
        )

    event_type = payload.status
    period.end_date = payload.effective_date
    period.status = payload.status
    period.status_changed_at = now
    period.status_changed_by_user_id = auth.user.id
    period.status_reason = payload.reason
    employee.is_active = False

    try:
        db.flush()
        record_employment_period_sync_event(
            db, period=period, actor_user_id=auth.user.id,
            operation_type="update",
            changed_fields={"end_date", "status", "status_changed_at", "updated_at"},
        )

        closed_assignment_ids = []
        for assignment in assignments:
            if assignment.end_date is not None:
                continue
            assignment.end_date = payload.effective_date
            db.flush()
            closed_assignment_ids.append(str(assignment.id))
            record_employment_assignment_sync_event(
                db,
                assignment=assignment,
                actor_user_id=auth.user.id,
                operation_type="update",
                changed_fields={"end_date"},
            )
            _audit(
                db,
                auth=auth,
                request=request,
                company_id=employee.company_id,
                entity_type="employment_assignment",
                entity_id=assignment.id,
                action="assignment.ended",
                details={
                    "end_date": payload.effective_date.isoformat(),
                    "reason": "employment_period_closed",
                    "employment_period_id": str(period.id),
                },
            )

        event = EmploymentStatusEvent(
            company_id=employee.company_id,
            employee_id=employee.id,
            employment_period_id=period.id,
            event_type=event_type,
            from_status="active",
            to_status=payload.status,
            effective_date=payload.effective_date,
            actor_user_id=auth.user.id,
            reason=payload.reason,
        )
        db.add(event)
        db.flush()
        record_employment_status_event_sync_event(
            db, event=event, actor_user_id=auth.user.id
        )

        record_employee_sync_event(
            db,
            employee=employee,
            actor_user_id=auth.user.id,
            operation_type="update",
            changed_fields={"is_active"},
        )
        _audit(
            db,
            auth=auth,
            request=request,
            company_id=employee.company_id,
            entity_type="employment_period",
            entity_id=period.id,
            action=f"employment.{payload.status}",
            details={
                "employee_id": str(employee.id),
                "effective_date": payload.effective_date.isoformat(),
                "event_id": str(event.id),
                "reason": payload.reason,
                "closed_assignment_ids": closed_assignment_ids,
                "suspended_authorisation_ids": [
                    str(authorisation.id) for authorisation in active_authorisations
                ],
            },
        )

        db.commit()
        db.refresh(employee)
        db.refresh(period)
        db.refresh(event)
        return {
            "employee": employee,
            "employment_period": period,
            "event": event,
        }
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The employment status change conflicts with existing records.",
        )
    except Exception:
        db.rollback()
        raise



@router.post(
    "/{employee_id}/rehire",
    response_model=EmploymentStatusChangeRead,
    status_code=status.HTTP_201_CREATED,
)
def rehire_employee(
    employee_id: UUID,
    payload: EmploymentRehireCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = db.scalar(
        select(Employee)
        .where(Employee.id == employee_id)
        .with_for_update()
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found.")

    require_company_permission(
        db, auth, employee.company_id, "employment.manage"
    )
    require_company_permission(
        db, auth, employee.company_id, "assignments.manage"
    )

    if employee.is_active:
        raise HTTPException(
            status_code=409,
            detail="An active employee cannot be rehired.",
        )

    periods = db.scalars(
        select(EmploymentPeriod)
        .where(
            EmploymentPeriod.company_id == employee.company_id,
            EmploymentPeriod.employee_id == employee.id,
        )
        .order_by(EmploymentPeriod.start_date.desc(), EmploymentPeriod.id)
        .with_for_update()
    ).all()
    if not periods:
        raise HTTPException(
            status_code=409,
            detail=(
                "This employee has no previous employment period. "
                "Use the initial onboarding workflow."
            ),
        )

    previous_period = periods[0]
    if previous_period.status != "resigned":
        raise HTTPException(
            status_code=409,
            detail="Only an employee who previously resigned may be rehired.",
        )
    if (
        previous_period.end_date is None
        or payload.start_date <= previous_period.end_date
    ):
        raise HTTPException(
            status_code=422,
            detail=(
                "Rehire must start after the previous employment period has ended."
            ),
        )

    reference_models = (
        ("site_id", Site, "Site"),
        ("department_id", Department, "Department"),
        ("project_id", Project, "Project"),
        ("position_id", Position, "Position"),
    )
    for field, model, label in reference_models:
        item_id = getattr(payload, field)
        if item_id is None:
            continue
        item = db.scalar(
            select(model).where(
                model.id == item_id,
                model.company_id == employee.company_id,
            )
        )
        if item is None:
            raise HTTPException(
                status_code=404,
                detail=f"{label} not found in this company.",
            )
        if not item.is_active:
            raise HTTPException(
                status_code=409,
                detail=f"Inactive {label.lower()} cannot be assigned.",
            )

    overlapping_assignment = db.scalar(
        select(EmploymentAssignment.id)
        .where(
            EmploymentAssignment.company_id == employee.company_id,
            EmploymentAssignment.employee_id == employee.id,
            (
                EmploymentAssignment.end_date.is_(None)
                | (EmploymentAssignment.end_date >= payload.start_date)
            ),
        )
        .limit(1)
    )
    if overlapping_assignment is not None:
        raise HTTPException(
            status_code=409,
            detail=(
                "An existing employment assignment overlaps the proposed "
                "rehire date. Resolve the assignment history first."
            ),
        )

    period = EmploymentPeriod(
        company_id=employee.company_id,
        employee_id=employee.id,
        start_date=payload.start_date,
    )
    assignment = EmploymentAssignment(
        company_id=employee.company_id,
        employee_id=employee.id,
        site_id=payload.site_id,
        department_id=payload.department_id,
        project_id=payload.project_id,
        position_id=payload.position_id,
        start_date=payload.start_date,
        notes=payload.notes,
    )
    employee.is_active = True
    db.add_all([period, assignment])

    try:
        db.flush()
        record_employment_period_sync_event(
            db, period=period, actor_user_id=auth.user.id, operation_type="create"
        )
        event = EmploymentStatusEvent(
            company_id=employee.company_id,
            employee_id=employee.id,
            employment_period_id=period.id,
            event_type="rehired",
            from_status=None,
            to_status="active",
            effective_date=payload.start_date,
            actor_user_id=auth.user.id,
            reason=None,
        )
        db.add(event)
        db.flush()
        record_employment_status_event_sync_event(
            db, event=event, actor_user_id=auth.user.id
        )

        record_employee_sync_event(
            db,
            employee=employee,
            actor_user_id=auth.user.id,
            operation_type="update",
            changed_fields={"is_active"},
        )
        record_employment_assignment_sync_event(
            db,
            assignment=assignment,
            actor_user_id=auth.user.id,
            operation_type="create",
        )

        _audit(
            db,
            auth=auth,
            request=request,
            company_id=employee.company_id,
            entity_type="employment_period",
            entity_id=period.id,
            action="employment.rehired",
            details={
                "employee_id": str(employee.id),
                "previous_employment_period_id": str(previous_period.id),
                "start_date": payload.start_date.isoformat(),
                "event_id": str(event.id),
            },
        )
        _audit(
            db,
            auth=auth,
            request=request,
            company_id=employee.company_id,
            entity_type="employment_assignment",
            entity_id=assignment.id,
            action="assignment.created",
            details={
                "site_id": str(assignment.site_id),
                "department_id": (
                    str(assignment.department_id)
                    if assignment.department_id else None
                ),
                "project_id": (
                    str(assignment.project_id)
                    if assignment.project_id else None
                ),
                "position_id": str(assignment.position_id),
                "start_date": assignment.start_date.isoformat(),
                "end_date": None,
                "employment_period_id": str(period.id),
            },
        )

        db.commit()
        db.refresh(employee)
        db.refresh(period)
        db.refresh(event)
        return {
            "employee": employee,
            "employment_period": period,
            "event": event,
        }
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The rehire conflicts with existing employment records.",
        )
    except Exception:
        db.rollback()
        raise
