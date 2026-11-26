from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.compensation import EmployeePayRate, PositionPayRate


class PayRateNotFoundError(LookupError):
    """No applicable employee or position rate exists for the work date."""


@dataclass(frozen=True)
class ResolvedPayRate:
    rate_id: UUID
    source: str
    pay_type: str
    pay_period: str | None
    amount: Decimal
    effective_from: date
    effective_to: date | None


def resolve_pay_rate(
    db: Session,
    *,
    company_id: UUID,
    employee_id: UUID,
    position_id: UUID,
    work_date: date,
) -> ResolvedPayRate:
    """Resolve the employee-position override first, then the position rate."""

    applicable = (
        EmployeePayRate.effective_from <= work_date,
        (EmployeePayRate.effective_to.is_(None)
         | (EmployeePayRate.effective_to >= work_date)),
    )

    employee_rate = db.execute(
        select(EmployeePayRate).where(
            EmployeePayRate.company_id == company_id,
            EmployeePayRate.employee_id == employee_id,
            EmployeePayRate.position_id == position_id,
            *applicable,
        )
    ).scalar_one_or_none()

    if employee_rate is not None:
        return ResolvedPayRate(
            rate_id=employee_rate.id,
            source="employee_override",
            pay_type=employee_rate.pay_type,
            pay_period=employee_rate.pay_period,
            amount=Decimal(str(employee_rate.amount)),
            effective_from=employee_rate.effective_from,
            effective_to=employee_rate.effective_to,
        )

    position_rate = db.execute(
        select(PositionPayRate).where(
            PositionPayRate.company_id == company_id,
            PositionPayRate.position_id == position_id,
            PositionPayRate.effective_from <= work_date,
            (
                PositionPayRate.effective_to.is_(None)
                | (PositionPayRate.effective_to >= work_date)
            ),
        )
    ).scalar_one_or_none()

    if position_rate is None:
        raise PayRateNotFoundError(
            "No applicable pay rate exists for this employee, "
            "position and work date."
        )

    return ResolvedPayRate(
        rate_id=position_rate.id,
        source="position_default",
        pay_type=position_rate.pay_type,
        pay_period=position_rate.pay_period,
        amount=Decimal(str(position_rate.amount)),
        effective_from=position_rate.effective_from,
        effective_to=position_rate.effective_to,
    )
