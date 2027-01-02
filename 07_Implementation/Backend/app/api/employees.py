from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import (
    get_authorized_employee_statement,
    require_company_permission,
    require_employee_company_permission,
    require_employee_permission,
)
from app.database import get_db
from app.models import (
    Employee, EmploymentAssignment, EmploymentPeriod, EmploymentStatusEvent,
    Site, Department, Project, Position,
)
from app.schemas.employee import EmployeeCreate, EmployeeRead, EmployeeUpdate
from app.schemas.onboarding import EmployeeOnboardCreate, EmployeeOnboardRead
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.sync_events import (
    record_employee_sync_event,
    record_employment_period_sync_event,
    record_employment_status_event_sync_event,
)
from app.request_context import get_client_ip

router = APIRouter(prefix="/employees", tags=["Employees"])


@router.post(
    "",
    response_model=EmployeeRead,
    status_code=status.HTTP_201_CREATED,
)
def create_employee(
    data: EmployeeCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    # This creates a permanent employee identity only. The employee is not
    # considered hired until the onboarding workflow creates an employment period.
    require_company_permission(
        db, auth, data.company_id, "employees.create"
    )

    # A standalone employee record is an identity, not proof of a hire.
    # Only onboarding creates the dated employment period that makes the
    # employee eligible for operational work.
    employee = Employee(**data.model_dump(), is_active=False)
    db.add(employee)

    try:
        db.flush()
        record_employee_sync_event(
            db,
            employee=employee,
            actor_user_id=auth.user.id,
            operation_type="create",
        )
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=employee.company_id,
            action="employee.created",
            entity_type="employee",
            entity_id=employee.id,
            details={
                "employee_number": employee.employee_number,
            },
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(employee)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An employee with this number already exists in this company.",
        )
    except Exception:
        db.rollback()
        raise

    return employee


@router.get("", response_model=list[EmployeeRead])
def list_employees(
    company_id: UUID | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    if company_id is not None:
        require_employee_company_permission(
            db, auth, company_id, "employees.read"
        )

    statement = get_authorized_employee_statement(
        auth,
        "employees.read",
        company_id,
    )
    if is_active is not None:
        statement = statement.where(Employee.is_active.is_(is_active))
    statement = statement.order_by(Employee.last_name, Employee.first_name, Employee.id)
    statement = statement.offset(offset).limit(limit)

    return db.scalars(statement).unique().all()


def _validate_onboarding_references(db, company_id, payload):
    references = (
        ("site_id", Site, "Site"),
        ("department_id", Department, "Department"),
        ("project_id", Project, "Project"),
        ("position_id", Position, "Position"),
    )
    for field, model, label in references:
        item_id = getattr(payload, field)
        if item_id is None:
            continue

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


@router.post(
    "/onboard",
    response_model=EmployeeOnboardRead,
    status_code=status.HTTP_201_CREATED,
)
def onboard_employee(
    data: EmployeeOnboardCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(
        db, auth, data.company_id, "employees.create"
    )
    require_company_permission(
        db, auth, data.company_id, "assignments.manage"
    )

    _validate_onboarding_references(db, data.company_id, data)

    employee_fields = {
        "company_id", "employee_number", "first_name", "middle_name",
        "last_name", "preferred_name",
    }
    employee = Employee(
        **data.model_dump(include=employee_fields)
    )
    db.add(employee)

    try:
        db.flush()

        period = EmploymentPeriod(
            company_id=employee.company_id,
            employee_id=employee.id,
            start_date=data.start_date,
        )
        db.add(period)
        db.flush()
        record_employment_period_sync_event(
            db, period=period, actor_user_id=auth.user.id, operation_type="create"
        )

        assignment = EmploymentAssignment(
            company_id=employee.company_id,
            employee_id=employee.id,
            site_id=data.site_id,
            department_id=data.department_id,
            project_id=data.project_id,
            position_id=data.position_id,
            start_date=data.start_date,
            notes=data.notes,
        )
        db.add(assignment)
        db.flush()

        event = EmploymentStatusEvent(
            company_id=employee.company_id,
            employee_id=employee.id,
            employment_period_id=period.id,
            event_type="commenced",
            from_status=None,
            to_status="active",
            effective_date=data.start_date,
            actor_user_id=auth.user.id,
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
            operation_type="create",
        )

        audit_details = {
            "employee_number": employee.employee_number,
        }
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=employee.company_id,
            action="employee.created",
            entity_type="employee",
            entity_id=employee.id,
            details=audit_details,
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=employee.company_id,
            action="employment.commenced",
            entity_type="employment_period",
            entity_id=period.id,
            details={
                "employee_id": str(employee.id),
                "start_date": data.start_date.isoformat(),
                "event_id": str(event.id),
            },
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=employee.company_id,
            action="assignment.created",
            entity_type="employment_assignment",
            entity_id=assignment.id,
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
            },
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )

        db.commit()
        db.refresh(employee)
        db.refresh(assignment)
        return {"employee": employee, "assignment": assignment}

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=(
                "The employee number already exists, or the onboarding "
                "records conflict with existing data."
            ),
        )
    except Exception:
        db.rollback()
        raise


@router.get("/{employee_id}", response_model=EmployeeRead)
def get_employee(
    employee_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    return require_employee_permission(
        db,
        auth,
        employee_id,
        "employees.read",
    )


def _employee_for_management(db: Session, employee_id: UUID) -> Employee:
    employee = db.scalar(
        select(Employee).where(Employee.id == employee_id).with_for_update()
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found.")
    return employee


def _employee_audit(db, auth, request, employee, action, details):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=employee.company_id,
        action=action,
        entity_type="employee",
        entity_id=employee.id,
        details=details,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.patch("/{employee_id}", response_model=EmployeeRead)
def update_employee(
    employee_id: UUID,
    data: EmployeeUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _employee_for_management(db, employee_id)
    require_company_permission(db, auth, employee.company_id, "employees.update")

    changes = data.model_dump(exclude_unset=True)
    changed = [
        field for field, value in changes.items()
        if getattr(employee, field) != value
    ]
    if not changed:
        return employee

    for field in changed:
        setattr(employee, field, changes[field])

    try:
        db.flush()
        record_employee_sync_event(
            db,
            employee=employee,
            actor_user_id=auth.user.id,
            operation_type="update",
            changed_fields=changed,
        )
        _employee_audit(
            db, auth, request, employee, "employee.updated",
            {"changed_fields": sorted(changed)},
        )
        db.commit()
        db.refresh(employee)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An employee with this number already exists in this company.",
        )
    except Exception:
        db.rollback()
        raise
    return employee


def _set_employee_active(employee_id, active, permission_code, request, db, auth):
    employee = _employee_for_management(db, employee_id)
    require_company_permission(
        db, auth, employee.company_id, permission_code
    )
    if employee.is_active == active:
        return employee

    has_employment_history = db.scalar(
        select(EmploymentPeriod.id)
        .where(
            EmploymentPeriod.company_id == employee.company_id,
            EmploymentPeriod.employee_id == employee.id,
        )
        .limit(1)
    ) is not None

    if not active and has_employment_history:
        raise HTTPException(
            status_code=409,
            detail=(
                "An employee with employment history must be separated through "
                "the employment lifecycle workflow."
            ),
        )
    if active and has_employment_history:
        raise HTTPException(
            status_code=409,
            detail=(
                "An employee with employment history must be rehired through "
                "the employment lifecycle workflow."
            ),
        )

    employee.is_active = active
    action = "employee.reactivated" if active else "employee.deactivated"
    try:
        db.flush()
        record_employee_sync_event(
            db,
            employee=employee,
            actor_user_id=auth.user.id,
            operation_type="update",
            changed_fields={"is_active"},
        )
        _employee_audit(
            db, auth, request, employee, action, {"is_active": active}
        )
        db.commit()
        db.refresh(employee)
    except Exception:
        db.rollback()
        raise
    return employee


@router.post("/{employee_id}/deactivate", response_model=EmployeeRead)
def deactivate_employee(
    employee_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    return _set_employee_active(employee_id, False, "employees.deactivate", request, db, auth)


@router.post("/{employee_id}/reactivate", response_model=EmployeeRead)
def reactivate_employee(
    employee_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    return _set_employee_active(employee_id, True, "employees.activate", request, db, auth)
