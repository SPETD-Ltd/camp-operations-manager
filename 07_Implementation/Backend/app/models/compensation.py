import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class CompanyPayrollSettings(TimestampMixin, Base):
    __tablename__ = "company_payroll_settings"
    __table_args__ = (
        CheckConstraint(
            "length(currency_code) = 3",
            name="ck_payroll_settings_currency_length",
        ),
        CheckConstraint(
            "rain_day_hourly_rate >= 0",
            name="ck_payroll_settings_rain_rate_nonnegative",
        ),
    )

    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), primary_key=True
    )
    currency_code: Mapped[str] = mapped_column(
        String(3), nullable=False, default="SBD", server_default="SBD"
    )
    rain_day_hourly_rate: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False,
        default=Decimal("7.50"), server_default="7.50",
    )


class PositionPayRate(TimestampMixin, Base):
    __tablename__ = "position_pay_rates"
    __table_args__ = (
        ForeignKeyConstraint(
            ["position_id", "company_id"],
            ["positions.id", "positions.company_id"],
            name="fk_position_pay_rate_position_company",
        ),
        CheckConstraint(
            "amount > 0",
            name="ck_position_pay_rate_positive_amount",
        ),
        CheckConstraint(
            "pay_type IN ('hourly', 'fixed')",
            name="ck_position_pay_rate_pay_type",
        ),
        CheckConstraint(
            "(pay_type = 'hourly' AND pay_period IS NULL) OR "
            "(pay_type = 'fixed' AND pay_period IN "
            "('weekly', 'fortnightly', 'monthly'))",
            name="ck_position_pay_rate_period",
        ),
        CheckConstraint(
            "effective_to IS NULL OR effective_to >= effective_from",
            name="ck_position_pay_rate_valid_dates",
        ),
        Index(
            "ix_position_pay_rate_lookup",
            "company_id", "position_id", "effective_from",
        ),
        Index(
            "uq_position_pay_rate_open_ended",
            "company_id", "position_id",
            unique=True,
            postgresql_where=text("effective_to IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    position_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    pay_type: Mapped[str] = mapped_column(String(20), nullable=False)
    pay_period: Mapped[str | None] = mapped_column(String(20))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date)


class EmployeePayRate(TimestampMixin, Base):
    __tablename__ = "employee_pay_rates"
    __table_args__ = (
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_employee_pay_rate_employee_company",
        ),
        ForeignKeyConstraint(
            ["position_id", "company_id"],
            ["positions.id", "positions.company_id"],
            name="fk_employee_pay_rate_position_company",
        ),
        CheckConstraint(
            "amount > 0",
            name="ck_employee_pay_rate_positive_amount",
        ),
        CheckConstraint(
            "pay_type IN ('hourly', 'fixed')",
            name="ck_employee_pay_rate_pay_type",
        ),
        CheckConstraint(
            "(pay_type = 'hourly' AND pay_period IS NULL) OR "
            "(pay_type = 'fixed' AND pay_period IN "
            "('weekly', 'fortnightly', 'monthly'))",
            name="ck_employee_pay_rate_period",
        ),
        CheckConstraint(
            "effective_to IS NULL OR effective_to >= effective_from",
            name="ck_employee_pay_rate_valid_dates",
        ),
        Index(
            "ix_employee_pay_rate_lookup",
            "company_id", "employee_id", "position_id", "effective_from",
        ),
        Index(
            "uq_employee_pay_rate_open_ended",
            "company_id", "employee_id", "position_id",
            unique=True,
            postgresql_where=text("effective_to IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    position_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    pay_type: Mapped[str] = mapped_column(String(20), nullable=False)
    pay_period: Mapped[str | None] = mapped_column(String(20))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date)
