from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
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
)
from app.request_context import get_client_ip
from app.schemas.employment import (
    EmploymentStatusChangeRead,
    EmploymentStatusClose,
)
from app.schemas.employee import EmployeeRead
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.sync_events import (
    record_employee_scope_refresh_event,
    record_employee_sync_event,
    record_employment_assignment_sync_event,
)

router = APIRouter(prefix="/employees", tags=["Employment Lifecycle"])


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

    now = datetime.now(timezone.utc)
    event_type = payload.status
    period.end_date = payload.effective_date
    period.status = payload.status
    period.status_changed_at = now
    period.status_changed_by_user_id = auth.user.id
    period.status_reason = payload.reason
    employee.is_active = False

    try:
        db.flush()

        for assignment in assignments:
            if assignment.end_date is not None:
                continue
            assignment.end_date = payload.effective_date
            db.flush()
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

        record_employee_sync_event(
            db,
            employee=employee,
            actor_user_id=auth.user.id,
            operation_type="update",
            changed_fields={"is_active"},
        )
        record_employee_scope_refresh_event(
            db,
            employee=employee,
            actor_user_id=auth.user.id,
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
                "closed_assignment_ids": [
                    str(item.id) for item in assignments
                    if item.end_date == payload.effective_date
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
