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
from app.models import Employee
from app.schemas.employee import EmployeeCreate, EmployeeRead, EmployeeUpdate
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event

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
    # Creation remains company-wide until the creation workflow also
    # creates and validates an employment assignment.
    require_company_permission(
        db, auth, data.company_id, "employees.create"
    )

    employee = Employee(**data.model_dump())
    db.add(employee)

    try:
        db.flush()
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
            ip_address=request.client.host if request.client else None,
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
    statement = statement.order_by(Employee.last_name, Employee.first_name)
    statement = statement.offset(offset).limit(limit)

    return db.scalars(statement).unique().all()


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
        ip_address=request.client.host if request.client else None,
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

    employee.is_active = active
    action = "employee.reactivated" if active else "employee.deactivated"
    try:
        db.flush()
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
