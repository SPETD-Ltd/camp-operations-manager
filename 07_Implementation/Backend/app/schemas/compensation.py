import uuid
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PayrollSettingsUpdate(BaseModel):
    currency_code: str = Field(min_length=3, max_length=3)
    rain_day_hourly_rate: Decimal = Field(ge=0, max_digits=12, decimal_places=2)

    @model_validator(mode="after")
    def validate_currency(self):
        self.currency_code = self.currency_code.upper()
        if not self.currency_code.isascii() or not self.currency_code.isalpha():
            raise ValueError("Currency must be a three-letter code.")
        return self


class PayrollSettingsRead(BaseModel):
    company_id: uuid.UUID
    currency_code: str
    rain_day_hourly_rate: Decimal


class PayRateCreate(BaseModel):
    pay_type: Literal["hourly", "fixed"]
    pay_period: Literal["weekly", "fortnightly", "monthly"] | None = None
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    effective_from: date
    effective_to: date | None = None

    @model_validator(mode="after")
    def validate_period(self):
        if self.pay_type == "hourly" and self.pay_period is not None:
            raise ValueError("Hourly rates cannot have a pay period.")
        if self.pay_type == "fixed" and self.pay_period is None:
            raise ValueError("Fixed rates require a pay period.")
        if self.effective_to and self.effective_to < self.effective_from:
            raise ValueError("End date cannot be before start date.")
        return self


class PayRateEnd(BaseModel):
    effective_to: date


class PositionPayRateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    position_id: uuid.UUID
    pay_type: str
    pay_period: str | None
    amount: Decimal
    effective_from: date
    effective_to: date | None


class EmployeePayRateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    company_id: uuid.UUID
    employee_id: uuid.UUID
    position_id: uuid.UUID
    pay_type: str
    pay_period: str | None
    amount: Decimal
    effective_from: date
    effective_to: date | None
