from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_employee_company_permission, require_scoped_permission
from app.database import get_db
from app.models import (
    Employee,
    EmploymentAssignment,
    AttendanceRecord,
    AttendanceWorkEntry,
    OvertimeRecord,
    Site,
    Department,
    Project,
    Position,
)
from app.schemas.assignment import (
    AssignmentCreate,
    AssignmentUpdate,
    AssignmentEnd,
    AssignmentRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.employment_eligibility import require_employee_employment_interval
from app.services.sync_events import (
    record_employee_scope_refresh_event,
    record_employment_assignment_sync_event,
)
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/employees/{employee_id}/assignments",
    tags=["Employment Assignments"],
)


def _get_employee(
    db: Session, employee_id: UUID, *, lock: bool = False
) -> Employee:
    statement = select(Employee).where(Employee.id == employee_id)
    if lock:
        statement = statement.with_for_update()
    employee = db.scalar(statement)
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found.")
    return employee


def _require_assignment_permission(db, auth, assignment, permission):
    require_scoped_permission(
        db, auth, assignment.company_id, permission,
        site_id=assignment.site_id,
        department_id=assignment.department_id,
        project_id=assignment.project_id,
    )


def _require_proposed_assignment_permission(db, auth, employee, values, permission):
    require_scoped_permission(
        db, auth, employee.company_id, permission,
        site_id=values.get("site_id"),
        department_id=values.get("department_id"),
        project_id=values.get("project_id"),
    )


def _get_assignment(db, employee_id, assignment_id, lock=False):
    statement = select(EmploymentAssignment).where(
        EmploymentAssignment.id == assignment_id,
        EmploymentAssignment.employee_id == employee_id,
    )
    if lock:
        statement = statement.with_for_update()
    assignment = db.scalar(statement)
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    return assignment



def _assignment_usage(db, assignment):
    """Return whether an assignment has history and its latest work date."""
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
    dates = [value for value in (attendance_date, overtime_date)
             if value is not None]
    return bool(dates), max(dates) if dates else None


def _validate_reference(db, model, item_id, company_id, label):
    item = db.scalar(
        select(model).where(
            model.id == item_id,
            model.company_id == company_id,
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
    return item


def _validate_references(db, company_id, values):
    references = (
        ("site_id", Site, "Site"),
        ("department_id", Department, "Department"),
        ("project_id", Project, "Project"),
        ("position_id", Position, "Position"),
    )
    for field, model, label in references:
        item_id = values.get(field)
        if item_id is not None:
            _validate_reference(db, model, item_id, company_id, label)


def _audit(db, auth, request, assignment, action, details):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=assignment.company_id,
        action=action,
        entity_type="employment_assignment",
        entity_id=assignment.id,
        details=details,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.post(
    "",
    response_model=AssignmentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_assignment(
    employee_id: UUID,
    payload: AssignmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id, lock=True)
    values = payload.model_dump()
    _require_proposed_assignment_permission(
        db, auth, employee, values, "assignments.manage"
    )

    if not employee.is_active:
        raise HTTPException(
            status_code=409,
            detail="An inactive employee cannot receive a new assignment.",
        )

    require_employee_employment_interval(
        db,
        employee,
        values["start_date"],
        values.get("end_date"),
        detail="The assignment dates must fall within the employee's recorded employment period.",
    )
    _validate_references(db, employee.company_id, values)

    assignment = EmploymentAssignment(
        company_id=employee.company_id,
        employee_id=employee.id,
        **values,
    )
    db.add(assignment)

    try:
        db.flush()
        record_employment_assignment_sync_event(
            db,
            assignment=assignment,
            actor_user_id=auth.user.id,
            operation_type="create",
        )
        record_employee_scope_refresh_event(
            db,
            employee=employee,
            actor_user_id=auth.user.id,
        )
        _audit(
            db, auth, request, assignment, "assignment.created",
            {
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
                "end_date": (
                    assignment.end_date.isoformat()
                    if assignment.end_date else None
                ),
            },
        )
        db.commit()
        db.refresh(assignment)
        return assignment
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The assignment references invalid or incompatible records.",
        )
    except Exception:
        db.rollback()
        raise


@router.get("", response_model=list[AssignmentRead])
def list_assignments(
    employee_id: UUID,
    include_future: bool = True,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id)
    require_employee_company_permission(
        db, auth, employee.company_id, "assignments.read"
    )
    statement = select(EmploymentAssignment).where(
        EmploymentAssignment.employee_id == employee.id,
        EmploymentAssignment.company_id == employee.company_id,
    )
    if not include_future:
        from sqlalchemy import func, or_

        statement = statement.where(
            EmploymentAssignment.start_date <= func.current_date(),
            or_(
                EmploymentAssignment.end_date.is_(None),
                EmploymentAssignment.end_date >= func.current_date(),
            ),
        )

    candidates = db.scalars(
        statement.order_by(
            EmploymentAssignment.start_date.desc(),
            EmploymentAssignment.id,
        )
    ).all()
    authorised = []
    for assignment in candidates:
        try:
            _require_assignment_permission(
                db, auth, assignment, "assignments.read"
            )
        except HTTPException as exc:
            if exc.status_code != 403:
                raise
            continue
        authorised.append(assignment)
    return authorised[offset:offset + limit]


@router.get("/{assignment_id}", response_model=AssignmentRead)
def get_assignment(
    employee_id: UUID,
    assignment_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id)
    assignment = _get_assignment(db, employee_id, assignment_id)
    _require_assignment_permission(db, auth, assignment, "assignments.read")
    return assignment


@router.patch("/{assignment_id}", response_model=AssignmentRead)
def update_assignment(
    employee_id: UUID,
    assignment_id: UUID,
    payload: AssignmentUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id, lock=True)
    assignment = _get_assignment(db, employee_id, assignment_id, lock=True)
    _require_assignment_permission(db, auth, assignment, "assignments.manage")

    if assignment.end_date is not None:
        raise HTTPException(
            status_code=409,
            detail="A completed assignment cannot be edited.",
        )

    changes = payload.model_dump(exclude_unset=True)

    for field in ("site_id", "position_id", "start_date"):
        if field in changes and changes[field] is None:
            changes.pop(field)

    reference_fields = {
        "site_id", "department_id", "project_id", "position_id"
    }
    proposed_references = {
        key: value for key, value in changes.items()
        if key in reference_fields
    }
    _validate_references(db, employee.company_id, proposed_references)
    proposed_scope = {
        "site_id": changes.get("site_id", assignment.site_id),
        "department_id": changes.get("department_id", assignment.department_id),
        "project_id": changes.get("project_id", assignment.project_id),
    }
    _require_proposed_assignment_permission(
        db, auth, employee, proposed_scope, "assignments.manage"
    )

    changed = {
        key: value for key, value in changes.items()
        if getattr(assignment, key) != value
    }
    if not changed:
        return assignment

    require_employee_employment_interval(
        db,
        employee,
        changes.get("start_date", assignment.start_date),
        assignment.end_date,
        detail="The updated assignment must remain within the employee's recorded employment period.",
    )

    defining_fields = {
        "site_id", "department_id", "project_id", "position_id", "start_date"
    }
    scope_fields = {"site_id", "department_id", "project_id", "start_date"}
    if defining_fields.intersection(changed):
        has_history, _ = _assignment_usage(db, assignment)
        if has_history:
            raise HTTPException(
                status_code=409,
                detail=(
                    "An assignment referenced by attendance or overtime history "
                    "cannot have its site, department, project, position, or "
                    "start date changed. End it and create a replacement assignment."
                ),
            )

    for key, value in changed.items():
        setattr(assignment, key, value)

    try:
        db.flush()
        record_employment_assignment_sync_event(
            db,
            assignment=assignment,
            actor_user_id=auth.user.id,
            operation_type="update",
            changed_fields=changed.keys(),
        )
        if scope_fields.intersection(changed):
            record_employee_scope_refresh_event(
                db,
                employee=employee,
                actor_user_id=auth.user.id,
            )
        _audit(
            db, auth, request, assignment, "assignment.updated",
            {"changed_fields": sorted(changed)},
        )
        db.commit()
        db.refresh(assignment)
        return assignment
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The assignment references invalid or incompatible records.",
        )
    except Exception:
        db.rollback()
        raise


@router.post("/{assignment_id}/end", response_model=AssignmentRead)
def end_assignment(
    employee_id: UUID,
    assignment_id: UUID,
    payload: AssignmentEnd,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id, lock=True)
    assignment = _get_assignment(db, employee_id, assignment_id, lock=True)
    _require_assignment_permission(db, auth, assignment, "assignments.manage")

    if assignment.end_date is not None:
        raise HTTPException(
            status_code=409,
            detail="This assignment has already ended.",
        )
    if payload.end_date < assignment.start_date:
        raise HTTPException(
            status_code=422,
            detail="End date cannot be before the assignment start date.",
        )

    require_employee_employment_interval(
        db,
        employee,
        assignment.start_date,
        payload.end_date,
        detail="The assignment end date must fall within the employee's recorded employment period.",
    )

    has_history, latest_work_date = _assignment_usage(db, assignment)
    if has_history and payload.end_date < latest_work_date:
        raise HTTPException(
            status_code=409,
            detail=(
                "Assignment cannot end before its latest recorded work date "
                f"({latest_work_date.isoformat()})."
            ),
        )

    assignment.end_date = payload.end_date

    try:
        db.flush()
        record_employment_assignment_sync_event(
            db,
            assignment=assignment,
            actor_user_id=auth.user.id,
            operation_type="update",
            changed_fields={"end_date"},
        )
        record_employee_scope_refresh_event(
            db,
            employee=employee,
            actor_user_id=auth.user.id,
        )
        _audit(
            db, auth, request, assignment, "assignment.ended",
            {"end_date": payload.end_date.isoformat()},
        )
        db.commit()
        db.refresh(assignment)
        return assignment
    except Exception:
        db.rollback()
        raise
