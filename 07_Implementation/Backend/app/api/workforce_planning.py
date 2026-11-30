from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.authorization import get_authorized_project_ids
from app.database import get_db
from app.models import (
    AuthorisationDefinition,
    CompetencyDefinition,
    OperationalTask,
    OperationalTaskWorkforceRequirement,
    Position,
    Project,
    ProjectLocation,
    Site,
)
from app.schemas.workforce_planning import (
    WorkforceDemandEntry,
    WorkforceDemandProjectSummary,
    WorkforceDemandReportRead,
)
from app.security import CurrentAuth, get_current_auth


router = APIRouter(
    prefix="/companies/{company_id}/workforce/demand",
    tags=["Workforce Planning"],
)

_CLOSED_TASK_STATUSES = ("completed", "verified", "cancelled")
_CLOSED_PROJECT_STATUSES = ("completed", "abandoned")


@router.get("", response_model=WorkforceDemandReportRead)
def get_workforce_demand_report(
    company_id: UUID,
    period_start: date = Query(...),
    period_end: date = Query(...),
    project_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Return a read-only consolidation of current DM-020 task requirements.

    Headcount totals are sums of task requirement lines, not unique people or
    peak concurrent staffing. Requirements with no effective dates are kept in
    a separate unscheduled section rather than being assigned to the query
    period by assumption.
    """

    if period_end < period_start:
        raise HTTPException(
            status_code=422,
            detail="The planning period end date cannot precede its start date.",
        )
    if (period_end - period_start).days > 366:
        raise HTTPException(
            status_code=422,
            detail="The workforce demand report period cannot exceed 367 calendar days.",
        )

    authorised_project_ids = get_authorized_project_ids(
        db, auth, company_id, "workforce_demand.read"
    )

    if project_id is not None:
        project_exists = db.scalar(
            select(Project.id).where(
                Project.id == project_id,
                Project.company_id == company_id,
            )
        )
        if project_exists is None or (
            authorised_project_ids is not None
            and project_id not in authorised_project_ids
        ):
            raise HTTPException(status_code=404, detail="Project not found.")
        project_filter_ids = [project_id]
    else:
        project_filter_ids = authorised_project_ids

    statement = (
        select(
            OperationalTaskWorkforceRequirement,
            OperationalTask,
            Project,
            Position,
            CompetencyDefinition,
            AuthorisationDefinition,
            ProjectLocation,
            Site,
        )
        .join(
            OperationalTask,
            and_(
                OperationalTask.id == OperationalTaskWorkforceRequirement.task_id,
                OperationalTask.company_id == OperationalTaskWorkforceRequirement.company_id,
                OperationalTask.project_id == OperationalTaskWorkforceRequirement.project_id,
            ),
        )
        .join(
            Project,
            and_(
                Project.id == OperationalTask.project_id,
                Project.company_id == OperationalTask.company_id,
            ),
        )
        .outerjoin(
            Position,
            and_(
                Position.id == OperationalTaskWorkforceRequirement.required_position_id,
                Position.company_id == OperationalTaskWorkforceRequirement.company_id,
            ),
        )
        .outerjoin(
            CompetencyDefinition,
            and_(
                CompetencyDefinition.id == OperationalTaskWorkforceRequirement.competency_definition_id,
                CompetencyDefinition.company_id == OperationalTaskWorkforceRequirement.company_id,
            ),
        )
        .outerjoin(
            AuthorisationDefinition,
            and_(
                AuthorisationDefinition.id == OperationalTaskWorkforceRequirement.authorisation_definition_id,
                AuthorisationDefinition.company_id == OperationalTaskWorkforceRequirement.company_id,
            ),
        )
        .outerjoin(
            ProjectLocation,
            and_(
                ProjectLocation.id == OperationalTask.project_location_id,
                ProjectLocation.company_id == OperationalTask.company_id,
            ),
        )
        .outerjoin(
            Site,
            and_(
                Site.id == ProjectLocation.site_id,
                Site.company_id == ProjectLocation.company_id,
            ),
        )
        .where(
            OperationalTaskWorkforceRequirement.company_id == company_id,
            OperationalTaskWorkforceRequirement.is_current.is_(True),
            OperationalTask.status.notin_(_CLOSED_TASK_STATUSES),
            Project.is_active.is_(True),
            Project.status.notin_(_CLOSED_PROJECT_STATUSES),
        )
        .order_by(
            Project.code,
            OperationalTask.task_code,
            OperationalTaskWorkforceRequirement.requirement_code,
            OperationalTaskWorkforceRequirement.version_number,
        )
    )

    if project_filter_ids is not None:
        if not project_filter_ids:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to view workforce demand in any project.",
            )
        statement = statement.where(Project.id.in_(project_filter_ids))

    rows = db.execute(statement).all()

    project_summaries: dict[UUID, dict] = {}

    for (
        requirement,
        task,
        project,
        position,
        competency,
        authorisation,
        location,
        site,
    ) in rows:
        effective_start = (
            requirement.required_start_date
            if requirement.required_start_date is not None
            else task.planned_start_date
        )
        effective_end = (
            requirement.required_end_date
            if requirement.required_end_date is not None
            else task.target_completion_date
        )

        if effective_start is None and effective_end is None:
            date_status = "unscheduled"
        else:
            if effective_start is not None and effective_start > period_end:
                continue
            if effective_end is not None and effective_end < period_start:
                continue
            date_status = (
                "dated"
                if effective_start is not None and effective_end is not None
                else "partially_dated"
            )

        estimated_person_hours = (
            requirement.estimated_hours_per_person * requirement.required_headcount
            if requirement.estimated_hours_per_person is not None
            else None
        )

        entry = WorkforceDemandEntry(
            source_requirement_id=requirement.id,
            requirement_code=requirement.requirement_code,
            version_number=requirement.version_number,
            project_id=project.id,
            project_code=project.code,
            project_name=project.name,
            project_status=project.status,
            task_id=task.id,
            task_code=task.task_code,
            task_title=task.title,
            task_status=task.status,
            project_location_id=location.id if location else None,
            project_location_name=location.name if location else None,
            site_id=site.id if site else None,
            site_code=site.code if site else None,
            site_name=site.name if site else None,
            effective_start_date=effective_start,
            effective_end_date=effective_end,
            start_date_source=(
                "requirement"
                if requirement.required_start_date is not None
                else "task_plan"
                if task.planned_start_date is not None
                else "unspecified"
            ),
            end_date_source=(
                "requirement"
                if requirement.required_end_date is not None
                else "task_plan"
                if task.target_completion_date is not None
                else "unspecified"
            ),
            date_status=date_status,
            required_headcount=requirement.required_headcount,
            required_position_id=position.id if position else None,
            required_position_code=position.code if position else None,
            required_position_name=position.name if position else None,
            competency_definition_id=competency.id if competency else None,
            competency_code=competency.code if competency else None,
            competency_name=competency.name if competency else None,
            required_competency_level=requirement.required_competency_level,
            authorisation_definition_id=authorisation.id if authorisation else None,
            authorisation_code=authorisation.code if authorisation else None,
            authorisation_name=authorisation.name if authorisation else None,
            required_authorisation_level=requirement.required_authorisation_level,
            minimum_experience_months=requirement.minimum_experience_months,
            supervision_required=requirement.supervision_required,
            estimated_hours_per_person=requirement.estimated_hours_per_person,
            estimated_person_hours=estimated_person_hours,
        )

        summary = project_summaries.setdefault(
            project.id,
            {
                "project_id": project.id,
                "project_code": project.code,
                "project_name": project.name,
                "project_status": project.status,
                "dated_requirement_count": 0,
                "dated_required_headcount_total": 0,
                "dated_estimated_person_hours_total": Decimal("0"),
                "dated_requirements_without_hours_estimate": 0,
                "unscheduled_requirement_count": 0,
                "unscheduled_required_headcount_total": 0,
                "requirements": [],
                "unscheduled_requirements": [],
            },
        )

        if date_status == "unscheduled":
            summary["unscheduled_requirement_count"] += 1
            summary["unscheduled_required_headcount_total"] += requirement.required_headcount
            summary["unscheduled_requirements"].append(entry)
            continue

        summary["dated_requirement_count"] += 1
        summary["dated_required_headcount_total"] += requirement.required_headcount
        summary["requirements"].append(entry)

        if estimated_person_hours is None:
            summary["dated_requirements_without_hours_estimate"] += 1
        else:
            summary["dated_estimated_person_hours_total"] += estimated_person_hours

    projects = [
        WorkforceDemandProjectSummary(**summary)
        for summary in sorted(
            project_summaries.values(),
            key=lambda item: item["project_code"],
        )
    ]

    return WorkforceDemandReportRead(
        company_id=company_id,
        period_start=period_start,
        period_end=period_end,
        generated_at=datetime.now(timezone.utc),
        project_count=len(projects),
        dated_requirement_count=sum(item.dated_requirement_count for item in projects),
        dated_required_headcount_total=sum(
            item.dated_required_headcount_total for item in projects
        ),
        dated_estimated_person_hours_total=sum(
            (item.dated_estimated_person_hours_total for item in projects),
            Decimal("0"),
        ),
        dated_requirements_without_hours_estimate=sum(
            item.dated_requirements_without_hours_estimate for item in projects
        ),
        unscheduled_requirement_count=sum(
            item.unscheduled_requirement_count for item in projects
        ),
        unscheduled_required_headcount_total=sum(
            item.unscheduled_required_headcount_total for item in projects
        ),
        projects=projects,
    )
