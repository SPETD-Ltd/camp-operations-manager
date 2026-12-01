from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    Company,
    CompanyPayrollSettings,
    Employee,
    EmployeePayRate,
    Position,
    PositionPayRate,
)
from app.schemas.compensation import (
    EmployeePayRateRead,
    PayRateCreate,
    PayRateEnd,
    PayrollSettingsRead,
    PayrollSettingsUpdate,
    PositionPayRateRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.request_context import get_client_ip


router = APIRouter(tags=["Payroll and Compensation"])


def _audit(db, auth, request, company_id, action, entity_type, entity_id, details):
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


def _get_position(db, company_id, position_id, lock=False, require_active=True):
    statement = select(Position).where(
        Position.id == position_id,
        Position.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()
    position = db.scalar(statement)
    if position is None:
        raise HTTPException(404, "Position not found in this company.")
    if require_active and not position.is_active:
        raise HTTPException(409, "Inactive positions cannot receive new pay rates.")
    return position


def _get_employee(db, employee_id, lock=False, require_active=True):
    statement = select(Employee).where(Employee.id == employee_id)
    if lock:
        statement = statement.with_for_update()
    employee = db.scalar(statement)
    if employee is None:
        raise HTTPException(404, "Employee not found.")
    if require_active and not employee.is_active:
        raise HTTPException(409, "Inactive employees cannot receive new pay rates.")
    return employee


def _check_overlap(db, model, filters, start, end, exclude_id=None):
    conditions = [
        *filters,
        or_(model.effective_to.is_(None), model.effective_to >= start),
    ]
    if end is not None:
        conditions.append(model.effective_from <= end)
    statement = select(model.id).where(*conditions)
    if exclude_id is not None:
        statement = statement.where(model.id != exclude_id)
    if db.scalar(statement.limit(1)) is not None:
        raise HTTPException(
            409,
            "The effective dates overlap an existing rate. Close the existing rate first.",
        )


def _rate_values(payload):
    return payload.model_dump()


def _require_payroll_settings(db, company_id):
    settings = db.get(CompanyPayrollSettings, company_id)
    if settings is None:
        raise HTTPException(
            409,
            "Company payroll settings must be configured before pay rates can be used.",
        )
    return settings


def _company_has_monetary_history(db, company_id):
    if db.scalar(
        select(PositionPayRate.id)
        .where(PositionPayRate.company_id == company_id)
        .limit(1)
    ) is not None:
        return True
    if db.scalar(
        select(EmployeePayRate.id)
        .where(EmployeePayRate.company_id == company_id)
        .limit(1)
    ) is not None:
        return True
    return db.scalar(
        select(AttendanceWorkEntry.id)
        .where(
            AttendanceWorkEntry.company_id == company_id,
            AttendanceWorkEntry.rain_hours > 0,
        )
        .limit(1)
    ) is not None


@router.get(
    "/companies/{company_id}/payroll-settings",
    response_model=PayrollSettingsRead,
)
def get_payroll_settings(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "payroll.read")
    settings = db.get(CompanyPayrollSettings, company_id)
    if settings is None:
        raise HTTPException(
            409,
            "Payroll settings have not been configured for this company.",
        )
    return settings


@router.put(
    "/companies/{company_id}/payroll-settings",
    response_model=PayrollSettingsRead,
)
def update_payroll_settings(
    company_id: UUID,
    payload: PayrollSettingsUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "payroll.manage")

    company = db.scalar(
        select(Company).where(Company.id == company_id).with_for_update()
    )
    if company is None:
        raise HTTPException(404, "Company not found.")

    settings = db.get(CompanyPayrollSettings, company_id)
    created = settings is None
    if created:
        settings = CompanyPayrollSettings(company_id=company_id)
        db.add(settings)
    elif (
        settings.currency_code != payload.currency_code
        and _company_has_monetary_history(db, company_id)
    ):
        raise HTTPException(
            409,
            "Company currency cannot be changed after pay rates or rain-hour records exist; a controlled conversion is required.",
        )

    before = None if created else {
        "currency_code": settings.currency_code,
        "rain_day_hourly_rate": str(settings.rain_day_hourly_rate),
    }
    settings.currency_code = payload.currency_code
    settings.rain_day_hourly_rate = payload.rain_day_hourly_rate
    after = {
        "currency_code": settings.currency_code,
        "rain_day_hourly_rate": str(settings.rain_day_hourly_rate),
    }

    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "payroll_settings.created" if created else "payroll_settings.updated",
            "company_payroll_settings", company_id,
            {"before": before, "after": after},
        )
        db.commit()
        db.refresh(settings)
        return settings
    except Exception:
        db.rollback()
        raise


@router.get(
    "/companies/{company_id}/pay-rates/positions/{position_id}",
    response_model=list[PositionPayRateRead],
)
def list_position_pay_rates(
    company_id: UUID,
    position_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "payroll.read")
    _require_payroll_settings(db, company_id)
    position = db.scalar(
        select(Position).where(
            Position.id == position_id,
            Position.company_id == company_id,
        )
    )
    if position is None:
        raise HTTPException(404, "Position not found in this company.")
    return db.scalars(
        select(PositionPayRate)
        .where(
            PositionPayRate.company_id == company_id,
            PositionPayRate.position_id == position_id,
        )
        .order_by(PositionPayRate.effective_from.desc(), PositionPayRate.id)
        .offset(offset)
        .limit(limit)
    ).all()


@router.post(
    "/companies/{company_id}/pay-rates/positions/{position_id}",
    response_model=PositionPayRateRead,
    status_code=status.HTTP_201_CREATED,
)
def create_position_pay_rate(
    company_id: UUID,
    position_id: UUID,
    payload: PayRateCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "payroll.manage")
    _require_payroll_settings(db, company_id)
    _get_position(db, company_id, position_id, lock=True)

    _check_overlap(
        db, PositionPayRate,
        [
            PositionPayRate.company_id == company_id,
            PositionPayRate.position_id == position_id,
        ],
        payload.effective_from, payload.effective_to,
    )

    rate = PositionPayRate(
        company_id=company_id,
        position_id=position_id,
        **_rate_values(payload),
    )
    db.add(rate)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "position_pay_rate.created", "position_pay_rate", rate.id,
            {
                "position_id": str(position_id),
                "pay_type": rate.pay_type,
                "pay_period": rate.pay_period,
                "amount": str(rate.amount),
                "effective_from": rate.effective_from.isoformat(),
                "effective_to": rate.effective_to.isoformat() if rate.effective_to else None,
            },
        )
        db.commit()
        db.refresh(rate)
        return rate
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A conflicting position pay rate already exists.")
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/pay-rates/positions/{position_id}/{rate_id}/end",
    response_model=PositionPayRateRead,
)
def end_position_pay_rate(
    company_id: UUID,
    position_id: UUID,
    rate_id: UUID,
    payload: PayRateEnd,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "payroll.manage")
    _require_payroll_settings(db, company_id)
    _get_position(db, company_id, position_id, lock=True, require_active=False)
    rate = db.scalar(
        select(PositionPayRate)
        .where(
            PositionPayRate.id == rate_id,
            PositionPayRate.company_id == company_id,
            PositionPayRate.position_id == position_id,
        )
        .with_for_update()
    )
    if rate is None:
        raise HTTPException(404, "Position pay rate not found.")
    if rate.effective_to is not None:
        raise HTTPException(409, "This pay rate has already ended.")
    if payload.effective_to < rate.effective_from:
        raise HTTPException(422, "End date cannot be before start date.")

    rate.effective_to = payload.effective_to
    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "position_pay_rate.ended", "position_pay_rate", rate.id,
            {"effective_to": rate.effective_to.isoformat()},
        )
        db.commit()
        db.refresh(rate)
        return rate
    except Exception:
        db.rollback()
        raise


@router.get(
    "/employees/{employee_id}/pay-rates",
    response_model=list[EmployeePayRateRead],
)
def list_employee_pay_rates(
    employee_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(404, "Employee not found.")
    require_company_permission(db, auth, employee.company_id, "payroll.read")
    _require_payroll_settings(db, employee.company_id)
    return db.scalars(
        select(EmployeePayRate)
        .where(
            EmployeePayRate.employee_id == employee_id,
            EmployeePayRate.company_id == employee.company_id,
        )
        .order_by(
            EmployeePayRate.position_id,
            EmployeePayRate.effective_from.desc(),
            EmployeePayRate.id,
        )
        .offset(offset)
        .limit(limit)
    ).all()


@router.post(
    "/employees/{employee_id}/pay-rates/{position_id}",
    response_model=EmployeePayRateRead,
    status_code=status.HTTP_201_CREATED,
)
def create_employee_pay_rate(
    employee_id: UUID,
    position_id: UUID,
    payload: PayRateCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id, lock=True)
    require_company_permission(db, auth, employee.company_id, "payroll.manage")
    _require_payroll_settings(db, employee.company_id)
    _get_position(db, employee.company_id, position_id)

    _check_overlap(
        db, EmployeePayRate,
        [
            EmployeePayRate.company_id == employee.company_id,
            EmployeePayRate.employee_id == employee_id,
            EmployeePayRate.position_id == position_id,
        ],
        payload.effective_from, payload.effective_to,
    )

    rate = EmployeePayRate(
        company_id=employee.company_id,
        employee_id=employee_id,
        position_id=position_id,
        **_rate_values(payload),
    )
    db.add(rate)
    try:
        db.flush()
        _audit(
            db, auth, request, employee.company_id,
            "employee_pay_rate.created", "employee_pay_rate", rate.id,
            {
                "employee_id": str(employee_id),
                "position_id": str(position_id),
                "pay_type": rate.pay_type,
                "pay_period": rate.pay_period,
                "amount": str(rate.amount),
                "effective_from": rate.effective_from.isoformat(),
                "effective_to": rate.effective_to.isoformat() if rate.effective_to else None,
            },
        )
        db.commit()
        db.refresh(rate)
        return rate
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A conflicting employee pay rate already exists.")
    except Exception:
        db.rollback()
        raise


@router.post(
    "/employees/{employee_id}/pay-rates/{position_id}/{rate_id}/end",
    response_model=EmployeePayRateRead,
)
def end_employee_pay_rate(
    employee_id: UUID,
    position_id: UUID,
    rate_id: UUID,
    payload: PayRateEnd,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id, lock=True, require_active=False)
    require_company_permission(db, auth, employee.company_id, "payroll.manage")
    _require_payroll_settings(db, employee.company_id)
    rate = db.scalar(
        select(EmployeePayRate)
        .where(
            EmployeePayRate.id == rate_id,
            EmployeePayRate.company_id == employee.company_id,
            EmployeePayRate.employee_id == employee_id,
            EmployeePayRate.position_id == position_id,
        )
        .with_for_update()
    )
    if rate is None:
        raise HTTPException(404, "Employee pay rate not found.")
    if rate.effective_to is not None:
        raise HTTPException(409, "This pay rate has already ended.")
    if payload.effective_to < rate.effective_from:
        raise HTTPException(422, "End date cannot be before start date.")

    rate.effective_to = payload.effective_to
    try:
        db.flush()
        _audit(
            db, auth, request, employee.company_id,
            "employee_pay_rate.ended", "employee_pay_rate", rate.id,
            {"effective_to": rate.effective_to.isoformat()},
        )
        db.commit()
        db.refresh(rate)
        return rate
    except Exception:
        db.rollback()
        raise
