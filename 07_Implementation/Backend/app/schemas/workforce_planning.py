from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


DateSource = Literal["requirement", "task_plan", "unspecified"]
DateStatus = Literal["dated", "partially_dated", "unscheduled"]


class WorkforceDemandEntry(BaseModel):
    source_requirement_id: UUID
    requirement_code: str
    version_number: int

    project_id: UUID
    project_code: str
    project_name: str
    project_status: str

    task_id: UUID
    task_code: str
    task_title: str
    task_status: str

    project_location_id: UUID | None
    project_location_name: str | None
    site_id: UUID | None
    site_code: str | None
    site_name: str | None

    effective_start_date: date | None
    effective_end_date: date | None
    start_date_source: DateSource
    end_date_source: DateSource
    date_status: DateStatus

    required_headcount: int
    required_position_id: UUID | None
    required_position_code: str | None
    required_position_name: str | None

    competency_definition_id: UUID | None
    competency_code: str | None
    competency_name: str | None
    required_competency_level: str | None

    authorisation_definition_id: UUID | None
    authorisation_code: str | None
    authorisation_name: str | None
    required_authorisation_level: str | None

    minimum_experience_months: int | None
    supervision_required: bool
    estimated_hours_per_person: Decimal | None
    estimated_person_hours: Decimal | None


class WorkforceDemandProjectSummary(BaseModel):
    project_id: UUID
    project_code: str
    project_name: str
    project_status: str

    dated_requirement_count: int
    dated_required_headcount_total: int = Field(
        description=(
            "Sum of headcount across dated task requirement lines. "
            "This is not a count of distinct employees or peak concurrent staffing."
        )
    )
    dated_estimated_person_hours_total: Decimal
    dated_requirements_without_hours_estimate: int

    unscheduled_requirement_count: int
    unscheduled_required_headcount_total: int

    requirements: list[WorkforceDemandEntry]
    unscheduled_requirements: list[WorkforceDemandEntry]


class WorkforceDemandReportRead(BaseModel):
    company_id: UUID
    period_start: date
    period_end: date
    generated_at: datetime

    project_count: int
    dated_requirement_count: int
    dated_required_headcount_total: int = Field(
        description=(
            "Sum of headcount across dated task requirement lines. "
            "This is not a count of distinct employees or peak concurrent staffing."
        )
    )
    dated_estimated_person_hours_total: Decimal
    dated_requirements_without_hours_estimate: int

    unscheduled_requirement_count: int
    unscheduled_required_headcount_total: int

    projects: list[WorkforceDemandProjectSummary]
