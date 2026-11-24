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
from app.schemas.employee import EmployeeCreate, EmployeeRead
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
                "first_name": employee.first_name,
                "last_name": employee.last_name,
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
    ).order_by(Employee.last_name, Employee.first_name)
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
