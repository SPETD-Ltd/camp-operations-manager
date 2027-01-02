"""Date-aware employment eligibility shared by employee-bound workflows.

An Employee row is a permanent identity. EmploymentPeriod is the authority for
when that identity is eligible to perform or be assigned work. Historical
activity remains valid inside a closed period.
"""

from datetime import date

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Employee, EmploymentPeriod


def _has_any_employment_period(db: Session, employee: Employee) -> bool:
    return db.scalar(
        select(EmploymentPeriod.id)
        .where(
            EmploymentPeriod.company_id == employee.company_id,
            EmploymentPeriod.employee_id == employee.id,
        )
        .limit(1)
    ) is not None


def employment_period_covering_date(
    db: Session, employee: Employee, effective_date: date
) -> EmploymentPeriod | None:
    """Return the single period covering an inclusive effective date, if any."""
    return db.scalar(
        select(EmploymentPeriod)
        .where(
            EmploymentPeriod.company_id == employee.company_id,
            EmploymentPeriod.employee_id == employee.id,
            EmploymentPeriod.start_date <= effective_date,
            or_(
                EmploymentPeriod.end_date.is_(None),
                EmploymentPeriod.end_date >= effective_date,
            ),
        )
        .order_by(EmploymentPeriod.start_date.desc(), EmploymentPeriod.id)
        .limit(1)
    )


def employee_is_employed_on(
    db: Session, employee: Employee, effective_date: date
) -> bool:
    """Check employment on a date without rejecting valid historical corrections.

    Older installations may contain active employee identities created before
    employment periods existed. For those explicitly marked rows only, preserve
    current and historical compatibility, but never infer a future commencement
    date. A newly created identity has no legacy marker and is not eligible
    until a dated employment period exists.
    """
    if employment_period_covering_date(db, employee, effective_date) is not None:
        return True
    if _has_any_employment_period(db, employee):
        return False
    return (
        employee.employment_legacy_compatibility
        and employee.is_active
        and effective_date <= date.today()
    )


def employee_is_employed_for_interval(
    db: Session,
    employee: Employee,
    start_date: date,
    end_date: date | None = None,
) -> bool:
    """Require an entire inclusive assignment interval to fit one employment period."""
    period = employment_period_covering_date(db, employee, start_date)
    if period is not None:
        if end_date is None:
            return period.end_date is None
        return period.end_date is None or end_date <= period.end_date

    if _has_any_employment_period(db, employee):
        return False

    # Legacy unperioded employees may retain an assignment that starts on or
    # before today while their active flag remains true. Never infer a future
    # commencement date for an unperioded identity.
    return (
        employee.employment_legacy_compatibility
        and employee.is_active
        and start_date <= date.today()
    )


def require_employee_employment_on(
    db: Session,
    employee: Employee,
    effective_date: date,
    *,
    detail: str = "The employee is not employed on the effective date.",
) -> None:
    if not employee_is_employed_on(db, employee, effective_date):
        raise HTTPException(status_code=409, detail=detail)


def require_employee_employment_interval(
    db: Session,
    employee: Employee,
    start_date: date,
    end_date: date | None = None,
    *,
    detail: str = "The assignment dates fall outside the employee's recorded employment period.",
) -> None:
    if not employee_is_employed_for_interval(db, employee, start_date, end_date):
        raise HTTPException(status_code=409, detail=detail)
