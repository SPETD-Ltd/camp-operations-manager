from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    AuthorisationDefinition,
    Employee,
    Department,
    EmployeeOperationalAuthorisation,
    MachineryType,
    MachineryTypeAuthorisationRequirement,
    MachineryAsset,
    Project,
    ProjectLocation,
    SafetyIncident,
    SafetyIncidentAction,
    SafetyIncidentActionVerification,
    SafetyIncidentActionAssignmentEvent,
    SafetyIncidentActionDueDateRevision,
    SafetyIncidentActionProgressUpdate,
    SafetyIncidentEvent,
    SafetyIncidentFinding,
    SafetyIncidentFindingReview,
    SafetyIncidentFindingSupersession,
    SafetyIncidentInvestigationConclusion,
    SafetyIncidentClosureReview,
    SafetyHazard,
    SafetyHazardAssignmentEvent,
    SafetyHazardRiskAssessmentEvent,
    AuditLog,
    SafetyStopWorkAction,
    SafetyStopWorkTarget,
    SafetyOperationalRestriction,
    SafetyRestrictionTarget,
)
from app.schemas.safety_incident import (
    SafetyIncidentActionCreate,
    SafetyIncidentActionRead,
    SafetyIncidentActionTransition,
    SafetyIncidentActionVerificationCreate,
    SafetyIncidentActionAssignmentCreate,
    SafetyIncidentActionAssignmentRead,
    SafetyIncidentActionDueDateRevisionCreate,
    SafetyIncidentActionDueDateRevisionRead,
    SafetyIncidentActionProgressCreate,
    SafetyIncidentActionProgressRead,
    SafetyIncidentActionVerificationRead,
    SafetyIncidentAssignment,
    SafetyIncidentCreate,
    SafetyIncidentEventRead,
    SafetyIncidentFindingCreate,
    SafetyIncidentFindingRead,
    SafetyIncidentFindingReviewCreate,
    SafetyIncidentFindingReviewRead,
    SafetyIncidentFindingSupersessionCreate,
    SafetyIncidentFindingSupersessionRead,
    SafetyIncidentInvestigationConclusionCreate,
    SafetyIncidentClosureReviewCreate,
    SafetyIncidentInvestigationConclusionRead,
    SafetyIncidentClosureReviewRead,
    SafetyIncidentEmergencyContactNotificationCreate,
    SafetyIncidentEmergencyActionCreate,
    SafetyIncidentEvacuationActivationCreate,
    SafetyIncidentRead,
    SafetyIncidentTransition,
    SafetyHazardCreate,
    SafetyHazardRead,
    SafetyHazardAssignmentChange,
    SafetyHazardAssignmentRead,
    SafetyHazardRiskAssessmentCreate,
    SafetyHazardRiskAssessmentRead,
    SafetyHazardTransition,
    SafetyHazardStatusChange,
    SafetyHazardStatusHistoryRead,
    SafetyStopWorkActionCreate,
    SafetyStopWorkActionRead,
    SafetyStopWorkResumeCreate,
    SafetyOperationalRestrictionCreate,
    SafetyOperationalRestrictionRead,
    SafetyRestrictionManagementApprovalCreate,
    SafetyRestrictionClearCreate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.safety_event_time import require_safety_event_time_not_future
from app.services.employment_eligibility import (
    require_employee_employment_interval,
    require_employee_employment_on,
)
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/incidents",
    tags=["Safety Incidents"],
)


def _incident_or_404(db: Session, company_id: UUID, incident_id: UUID) -> SafetyIncident:
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    return incident


def _require_company_reference(db: Session, model, record_id: UUID | None, company_id: UUID, label: str) -> None:
    if record_id is None:
        return
    found = db.scalar(
        select(model.id).where(
            model.id == record_id,
            model.company_id == company_id,
        )
    )
    if found is None:
        raise HTTPException(status_code=404, detail=f"{label} not found in this company.")


def _audit(db: Session, auth: CurrentAuth, request: Request, company_id: UUID, incident: SafetyIncident) -> None:
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.created",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "severity": incident.severity,
            "status": incident.status,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.get("", response_model=list[SafetyIncidentRead])
def list_safety_incidents(
    company_id: UUID,
    incident_status: str | None = Query(default=None, alias="status", pattern="^(reported|acknowledged|under_investigation|action_assigned|monitoring|resolved|closed)$"),
    severity: str | None = Query(default=None, pattern="^(critical|high|moderate|low)$"),
    machinery_asset_id: UUID | None = None,
    category: str | None = Query(default=None, min_length=1, max_length=60),
    reported_by_employee_id: UUID | None = None,
    assigned_to_employee_id: UUID | None = None,
    search_term: str | None = Query(default=None, alias="search", min_length=2, max_length=100),
    occurred_from: datetime | None = Query(default=None),
    occurred_to: datetime | None = Query(default=None),
    reported_from: datetime | None = Query(default=None),
    reported_to: datetime | None = Query(default=None),
    sort_by: str = Query(default="occurred_at", pattern="^(occurred_at|reported_at|severity|status|category|incident_code)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    response: Response = None,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    for label, value in (
        ("occurred_from", occurred_from), ("occurred_to", occurred_to),
        ("reported_from", reported_from), ("reported_to", reported_to),
    ):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise HTTPException(status_code=422, detail=f"{label} must include a timezone.")
    if occurred_from is not None and occurred_to is not None and occurred_from > occurred_to:
        raise HTTPException(status_code=422, detail="Occurrence date range is invalid.")
    if reported_from is not None and reported_to is not None and reported_from > reported_to:
        raise HTTPException(status_code=422, detail="Report date range is invalid.")
    statement = select(SafetyIncident).where(SafetyIncident.company_id == company_id)
    if occurred_from is not None:
        statement = statement.where(SafetyIncident.occurred_at >= occurred_from)
    if occurred_to is not None:
        statement = statement.where(SafetyIncident.occurred_at <= occurred_to)
    if reported_from is not None:
        statement = statement.where(SafetyIncident.reported_at >= reported_from)
    if reported_to is not None:
        statement = statement.where(SafetyIncident.reported_at <= reported_to)
    if incident_status is not None:
        statement = statement.where(SafetyIncident.status == incident_status)
    if severity is not None:
        statement = statement.where(SafetyIncident.severity == severity)
    if machinery_asset_id is not None:
        statement = statement.where(SafetyIncident.machinery_asset_id == machinery_asset_id)
    if category is not None:
        statement = statement.where(SafetyIncident.category == category.strip())
    if reported_by_employee_id is not None:
        statement = statement.where(SafetyIncident.reported_by_employee_id == reported_by_employee_id)
    if assigned_to_employee_id is not None:
        statement = statement.where(SafetyIncident.assigned_to_employee_id == assigned_to_employee_id)
    if search_term is not None:
        normalized_search = search_term.strip()
        if len(normalized_search) < 2:
            raise HTTPException(status_code=422, detail="search must contain at least 2 non-whitespace characters.")
        escaped_search = normalized_search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped_search}%"
        statement = statement.where(or_(
            SafetyIncident.incident_code.ilike(pattern, escape="\\"),
            SafetyIncident.description.ilike(pattern, escape="\\"),
        ))
    total_count = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery())) or 0
    response.headers["X-Total-Count"] = str(total_count)
    response.headers["X-Page-Limit"] = str(limit)
    response.headers["X-Page-Offset"] = str(offset)
    sort_columns = {
        "occurred_at": SafetyIncident.occurred_at,
        "reported_at": SafetyIncident.reported_at,
        "severity": SafetyIncident.severity,
        "status": SafetyIncident.status,
        "category": SafetyIncident.category,
        "incident_code": SafetyIncident.incident_code,
    }
    sort_column = sort_columns[sort_by]
    sort_expression = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    return db.scalars(
        statement.order_by(sort_expression, SafetyIncident.id.asc())
        .offset(offset)
        .limit(limit)
    ).all()


@router.post("", response_model=SafetyIncidentRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident(
    company_id: UUID,
    payload: SafetyIncidentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.reported_at, label="Incident report timestamp"
    )
    require_safety_event_time_not_future(
        payload.occurred_at, label="Incident occurrence timestamp"
    )
    employee_ids = {payload.reported_by_employee_id}
    if payload.assigned_to_employee_id is not None:
        employee_ids.add(payload.assigned_to_employee_id)
    locked_employees = db.scalars(
        select(Employee)
        .where(Employee.company_id == company_id, Employee.id.in_(employee_ids))
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    employees_by_id = {employee.id: employee for employee in locked_employees}
    reporter = employees_by_id.get(payload.reported_by_employee_id)
    if reporter is None:
        raise HTTPException(status_code=404, detail="Reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.reported_at.date(),
        detail="The reporting employee must be employed on the recorded report date.",
    )
    if payload.assigned_to_employee_id is not None:
        assignee = employees_by_id.get(payload.assigned_to_employee_id)
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.reported_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    _require_company_reference(db, MachineryAsset, payload.machinery_asset_id, company_id, "Machinery asset")
    _require_company_reference(db, Project, payload.project_id, company_id, "Project")
    _require_company_reference(db, ProjectLocation, payload.project_location_id, company_id, "Project location")

    incident = SafetyIncident(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        status="reported",
        **payload.model_dump(),
    )
    db.add(incident)
    try:
        db.flush()
        db.add(SafetyIncidentEvent(
            company_id=company_id,
            incident_id=incident.id,
            event_type="reported",
            event_at=incident.reported_at,
            recorded_by_user_id=auth.user.id,
            new_status="reported",
            details="Initial incident report recorded.",
        ))
        _audit(db, auth, request, company_id, incident)
        db.commit()
        db.refresh(incident)
        return incident
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An incident with this code already exists.")
    except Exception:
        db.rollback()
        raise


@router.get("/corrective-actions/overdue", response_model=list[SafetyIncidentActionRead])
def list_overdue_safety_corrective_actions(
    company_id: UUID,
    as_of: datetime | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    if as_of is not None and (as_of.tzinfo is None or as_of.utcoffset() is None):
        raise HTTPException(status_code=422, detail="The overdue assessment timestamp must include a timezone.")
    cutoff = as_of or datetime.now(timezone.utc)
    statement = (
        select(SafetyIncidentAction)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < cutoff,
            SafetyIncident.status.not_in({"resolved", "closed"}),
        )
        .order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
        .offset(offset)
        .limit(limit)
    )
    return db.scalars(statement).all()


@router.get("/dashboard/summary")
def get_safety_incident_dashboard_summary(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    known_statuses = (
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring", "resolved", "closed",
    )
    grouped_counts = db.execute(
        select(SafetyIncident.status, func.count(SafetyIncident.id))
        .where(SafetyIncident.company_id == company_id)
        .group_by(SafetyIncident.status)
    ).all()
    status_counts = {incident_status: 0 for incident_status in known_statuses}
    for incident_status, count in grouped_counts:
        status_counts[incident_status] = count

    unresolved_statuses = {
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring",
    }
    unresolved_count = sum(status_counts[value] for value in unresolved_statuses)
    assessment_at = datetime.now(timezone.utc)
    category_window_start = assessment_at - timedelta(days=30)
    category_rows = db.execute(
        select(SafetyIncident.category, func.count(SafetyIncident.id))
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(SafetyIncident.category)
        .order_by(func.count(SafetyIncident.id).desc(), SafetyIncident.category.asc())
    ).all()
    location_rows = db.execute(
        select(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
            func.count(SafetyIncident.id),
        )
        .outerjoin(
            ProjectLocation,
            (ProjectLocation.id == SafetyIncident.project_location_id)
            & (ProjectLocation.company_id == SafetyIncident.company_id),
        )
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
        )
        .order_by(func.count(SafetyIncident.id).desc(), ProjectLocation.name.asc().nulls_last())
    ).all()
    incident_location_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, _, _, count in location_rows),
        "by_location": [
            {
                "location_id": str(location_id) if location_id else None,
                "location_code": code,
                "location_name": name or "Location not recorded",
                "count": count,
            }
            for location_id, code, name, count in location_rows
        ],
    }
    incident_category_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, count in category_rows),
        "by_category": [
            {"category": category, "count": count}
            for category, count in category_rows
        ],
    }
    unresolved_reported_at = db.scalars(
        select(SafetyIncident.reported_at).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    aging_counts = {
        "under_1_day": 0,
        "1_to_7_days": 0,
        "7_to_30_days": 0,
        "30_days_or_more": 0,
    }
    oldest_unresolved_age_days = None
    for reported_at in unresolved_reported_at:
        age_seconds = max(0, (assessment_at - reported_at).total_seconds())
        age_days = int(age_seconds // 86400)
        oldest_unresolved_age_days = max(oldest_unresolved_age_days or 0, age_days)
        if age_seconds < 86400:
            aging_counts["under_1_day"] += 1
        elif age_seconds < 7 * 86400:
            aging_counts["1_to_7_days"] += 1
        elif age_seconds < 30 * 86400:
            aging_counts["7_to_30_days"] += 1
        else:
            aging_counts["30_days_or_more"] += 1
    critical_unresolved_count = db.scalar(
        select(func.count(SafetyIncident.id)).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.severity == "critical",
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    action_rows = db.execute(
        select(SafetyIncidentAction.status, SafetyIncidentAction.due_at, SafetyIncidentAction.assigned_to_employee_id)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    active_hazard_statuses = {"reported", "acknowledged", "immediate_action", "under_assessment", "action_assigned", "monitoring"}
    active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    critical_active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.severity == "critical",
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    active_stop_work_actions = db.scalar(
        select(func.count(SafetyStopWorkAction.id)).where(
            SafetyStopWorkAction.company_id == company_id,
            SafetyStopWorkAction.status.in_({"active", "review_pending"}),
        )
    ) or 0
    active_restrictions = db.scalar(
        select(func.count(SafetyOperationalRestriction.id)).where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
        )
    ) or 0

    high_risk_unresolved_matters = {
        "incidents": db.scalar(
            select(func.count(SafetyIncident.id)).where(
                SafetyIncident.company_id == company_id,
                SafetyIncident.severity.in_({"critical", "high"}),
                SafetyIncident.status.in_(unresolved_statuses),
            )
        ) or 0,
        "hazards": db.scalar(
            select(func.count(SafetyHazard.id)).where(
                SafetyHazard.company_id == company_id,
                SafetyHazard.severity.in_({"critical", "high"}),
                SafetyHazard.status.in_(active_hazard_statuses),
            )
        ) or 0,
        "operational_restrictions": db.scalar(
            select(func.count(SafetyOperationalRestriction.id)).where(
                SafetyOperationalRestriction.company_id == company_id,
                SafetyOperationalRestriction.severity.in_({"critical", "high"}),
                SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
            )
        ) or 0,
    }

    machinery_authorisation_definition_ids = select(
        MachineryTypeAuthorisationRequirement.authorisation_definition_id
    ).join(
        MachineryType,
        (MachineryType.id == MachineryTypeAuthorisationRequirement.machinery_type_id)
        & (MachineryType.company_id == MachineryTypeAuthorisationRequirement.company_id),
    ).where(
        MachineryTypeAuthorisationRequirement.company_id == company_id,
        MachineryTypeAuthorisationRequirement.is_required.is_(True),
        MachineryType.requires_operator_authorisation.is_(True),
        MachineryType.is_active.is_(True),
    )
    suspended_machinery_authorisation_rows = db.execute(
        select(
            AuthorisationDefinition.code,
            AuthorisationDefinition.name,
            func.count(EmployeeOperationalAuthorisation.id),
        )
        .join(
            EmployeeOperationalAuthorisation,
            (EmployeeOperationalAuthorisation.authorisation_definition_id == AuthorisationDefinition.id)
            & (EmployeeOperationalAuthorisation.company_id == AuthorisationDefinition.company_id),
        )
        .where(
            AuthorisationDefinition.company_id == company_id,
            AuthorisationDefinition.scope_type == "equipment_type",
            AuthorisationDefinition.id.in_(machinery_authorisation_definition_ids),
            EmployeeOperationalAuthorisation.status == "suspended",
            EmployeeOperationalAuthorisation.effective_start_date <= assessment_at.date(),
            or_(
                EmployeeOperationalAuthorisation.expiry_date.is_(None),
                EmployeeOperationalAuthorisation.expiry_date >= assessment_at.date(),
            ),
        )
        .group_by(AuthorisationDefinition.code, AuthorisationDefinition.name)
        .order_by(
            func.count(EmployeeOperationalAuthorisation.id).desc(),
            AuthorisationDefinition.code.asc(),
        )
    ).all()
    suspended_machinery_authorisations = {
        "total": sum(count for _, _, count in suspended_machinery_authorisation_rows),
        "by_authorisation": [
            {
                "authorisation_code": code,
                "authorisation_name": name,
                "count": count,
            }
            for code, name, count in suspended_machinery_authorisation_rows
        ],
    }

    overdue_high_risk_incident_actions = db.scalar(
        select(func.count(SafetyIncidentAction.id))
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < assessment_at,
            SafetyIncident.severity.in_({"high", "critical"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    corrective_action_counts = {
        "outstanding": len(action_rows),
        "open": 0,
        "in_progress": 0,
        "overdue": 0,
        "due_within_7_days": 0,
        "unassigned": 0,
    }
    due_soon_cutoff = assessment_at + timedelta(days=7)
    for action_status, due_at, assigned_to_employee_id in action_rows:
        corrective_action_counts[action_status] += 1
        if due_at < assessment_at:
            corrective_action_counts["overdue"] += 1
        elif due_at <= due_soon_cutoff:
            corrective_action_counts["due_within_7_days"] += 1
        if assigned_to_employee_id is None:
            corrective_action_counts["unassigned"] += 1

    return {
        "total_incidents": sum(status_counts.values()),
        "unresolved_incidents": unresolved_count,
        "critical_unresolved_incidents": critical_unresolved_count,
        "new_reports": status_counts["reported"],
        "acknowledged_incidents": status_counts["acknowledged"],
        "actions_in_progress": status_counts["under_investigation"] + status_counts["action_assigned"],
        "monitoring_incidents": status_counts["monitoring"],
        "resolved_incidents": status_counts["resolved"] + status_counts["closed"],
        "unresolved_aging": aging_counts,
        "oldest_unresolved_age_days": oldest_unresolved_age_days,
        "active_hazards": active_hazards,
        "critical_active_hazards": critical_active_hazards,
        "active_stop_work_actions": active_stop_work_actions,
        "active_operational_restrictions": active_restrictions,
        "high_risk_unresolved_matters": high_risk_unresolved_matters,
        "suspended_machinery_authorisations": suspended_machinery_authorisations,
        "incident_category_trends": incident_category_trends,
        "incident_location_trends": incident_location_trends,
        "corrective_actions": corrective_action_counts,
        "overdue_high_risk_incident_actions": overdue_high_risk_incident_actions,
        "status_counts": status_counts,
    }


@router.get("/{incident_id}", response_model=SafetyIncidentRead)
def get_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return _incident_or_404(db, company_id, incident_id)


@router.post("/{incident_id}/assignment", response_model=SafetyIncidentRead)
def assign_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentAssignment,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Incident assignment timestamp"
    )
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Resolved or closed incidents cannot be reassigned.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at)
        .where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        )
        .order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc())
        .limit(1)
    )
    if payload.event_at < max(incident.reported_at, latest_event_at or incident.reported_at):
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    previous_assignee_id = incident.assigned_to_employee_id
    if previous_assignee_id == payload.assigned_to_employee_id:
        raise HTTPException(status_code=409, detail="The incident is already assigned to this employee.")
    incident.assigned_to_employee_id = payload.assigned_to_employee_id
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type="assignment_changed",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_assigned_to_employee_id=previous_assignee_id,
        new_assigned_to_employee_id=payload.assigned_to_employee_id,
        details=payload.details,
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.assignment_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_assigned_to_employee_id": str(previous_assignee_id) if previous_assignee_id else None,
            "new_assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise



@router.post("/{incident_id}/evacuation-activations", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_evacuation_activation(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEvacuationActivationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Evacuation activation timestamp"
    )
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.event_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Evacuation event cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Evacuation event must not precede the latest incident timeline event.")
    details = "; ".join([
        f"Travel classification: {payload.travel_classification}",
        f"Request/activation status: {payload.activation_status}",
        f"Provider or arrangement: {payload.provider_or_arrangement or 'Not recorded'}",
        f"Service reference: {payload.service_reference or 'Not recorded'}",
        f"Activation confirmation reference: {payload.activation_confirmation_reference or 'Not recorded'}",
        f"Cost treatment: {payload.cost_treatment}",
        f"Cost reference: {payload.cost_reference or 'Not recorded'}",
        f"Details: {payload.details}",
    ])
    event = SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="emergency_evacuation_recorded", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id, details=details,
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_evacuation_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"travel_classification": payload.travel_classification, "activation_status": payload.activation_status, "cost_treatment": payload.cost_treatment, "event_at": payload.event_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/evacuation-activations", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_evacuation_activations(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_evacuation_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-actions", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.action_at, label="Emergency action timestamp"
    )
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.action_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Emergency action cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.action_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Emergency action must not precede the latest incident timeline event.")
    detail_parts = [
        f"Action type: {payload.action_type}",
        f"Action taken: {payload.action_taken}",
        f"People affected summary: {payload.people_affected_summary or 'Not recorded'}",
        f"People accounted for: {payload.people_accounted_for_status}",
        f"Responsible management contact: {payload.management_contact or 'Not recorded'}",
        f"Evacuation/assistance/transport arrangements actually undertaken: {payload.arrangement_details or 'Not recorded'}",
        f"Evidence reference: {payload.evidence_reference or 'Not recorded'}",
        f"Follow-up: {payload.follow_up or 'Not recorded'}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_action_recorded",
        event_at=payload.action_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_action_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"action_type": payload.action_type, "people_accounted_for_status": payload.people_accounted_for_status, "action_at": payload.action_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-actions", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_action_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-contact-notifications", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_contact_notification(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyContactNotificationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.notified_at, label="Emergency contact notification timestamp"
    )
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.notified_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Contact notification cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.notified_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Contact notification must not precede the latest incident timeline event.")
    detail_parts = [
        f"Emergency contact notified: {payload.contact_name}",
        f"Organisation: {payload.organisation or 'Not recorded'}",
        f"Contact reference: {payload.contact_reference or 'Not recorded'}",
        f"Method: {payload.method}",
        f"Outcome: {payload.outcome}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_contact_notified",
        event_at=payload.notified_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_contact_notified",
        entity_type="safety_incident", entity_id=incident_id,
        details={"contact_name": payload.contact_name, "method": payload.method, "outcome": payload.outcome, "notified_at": payload.notified_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-contact-notifications", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_contact_notifications(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_contact_notified",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.get("/{incident_id}/events", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_events(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)
    ).all()



_ALLOWED_TRANSITIONS = {
    "reported": {"acknowledged"},
    "acknowledged": {"under_investigation"},
    "under_investigation": {"action_assigned", "monitoring"},
    "action_assigned": {"under_investigation", "monitoring"},
    "monitoring": {"under_investigation", "resolved"},
    "resolved": {"closed"},
    "closed": {"under_investigation"},
}


@router.post("/{incident_id}/transitions", response_model=SafetyIncidentRead)
def transition_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Incident transition timestamp"
    )
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")

    previous_status = incident.status
    if payload.new_status not in _ALLOWED_TRANSITIONS[previous_status]:
        raise HTTPException(
            status_code=409,
            detail=f"Transition from {previous_status} to {payload.new_status} is not permitted.",
        )
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Transition event cannot precede the incident report.")
    if previous_status != "closed" and payload.reopening_reason is not None:
        raise HTTPException(status_code=422, detail="A reopening reason may only be supplied when reopening a closed incident.")
    if previous_status == "closed":
        if not payload.reopening_reason:
            raise HTTPException(status_code=422, detail="A specific reopening reason is required.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Reopening timestamp cannot precede the latest incident timeline event.")

    if payload.new_status == "resolved":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        conclusion_query = select(SafetyIncidentInvestigationConclusion.id).where(
            SafetyIncidentInvestigationConclusion.company_id == company_id,
            SafetyIncidentInvestigationConclusion.incident_id == incident_id,
        )
        if latest_reopening_at is not None:
            conclusion_query = conclusion_query.where(SafetyIncidentInvestigationConclusion.recorded_at > latest_reopening_at)
        conclusion_id = db.scalar(conclusion_query.order_by(
            SafetyIncidentInvestigationConclusion.recorded_at.desc(),
            SafetyIncidentInvestigationConclusion.id.desc(),
        ).limit(1))
        if conclusion_id is None:
            raise HTTPException(status_code=409, detail="A formal investigation conclusion must be recorded before the incident can be resolved.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Resolution timestamp cannot precede the latest incident timeline event.")
        actions = db.scalars(select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.id)).all()
        for action in actions:
            if action.status != "completed":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} must be completed before the incident can be resolved.")
            latest_verification = db.scalar(select(SafetyIncidentActionVerification).where(
                SafetyIncidentActionVerification.company_id == company_id,
                SafetyIncidentActionVerification.incident_id == incident_id,
                SafetyIncidentActionVerification.action_id == action.id,
            ).order_by(SafetyIncidentActionVerification.verified_at.desc(), SafetyIncidentActionVerification.id.desc()).limit(1))
            if latest_verification is None or latest_verification.outcome != "effective":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} requires a latest independent effectiveness verification with outcome effective before the incident can be resolved.")
        incident.resolved_at = payload.event_at
        incident.resolution_notes = payload.resolution_notes
        event_type = "resolved"
    elif payload.new_status == "closed":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        closure_review = db.scalar(select(SafetyIncidentClosureReview.id).where(
            SafetyIncidentClosureReview.company_id == company_id,
            SafetyIncidentClosureReview.incident_id == incident_id,
            *([SafetyIncidentClosureReview.reviewed_at > latest_reopening_at] if latest_reopening_at is not None else []),
        ).order_by(SafetyIncidentClosureReview.reviewed_at.desc(), SafetyIncidentClosureReview.id.desc()).limit(1))
        if closure_review is None:
            raise HTTPException(status_code=409, detail="A formal closure review must be recorded before the incident can be closed.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Closure timestamp cannot precede the latest incident timeline event.")
        event_type = "closed"
    elif previous_status == "closed":
        event_type = "reopened"
    elif payload.new_status == "acknowledged":
        event_type = "acknowledged"
    elif payload.new_status == "under_investigation":
        event_type = "investigation_started"
    else:
        event_type = "status_changed"

    incident.status = payload.new_status
    if previous_status == "closed":
        incident.resolved_at = None
        incident.resolution_notes = None
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_status=previous_status,
        new_status=payload.new_status,
        details=(f"{payload.details} Reopening reason: {payload.reopening_reason}" if previous_status == "closed" else payload.details),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.status_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_status": previous_status,
            "new_status": payload.new_status,
            "reopening_reason": payload.reopening_reason if previous_status == "closed" else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions", response_model=SafetyIncidentActionRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Corrective-action creation timestamp"
    )
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be added to a resolved or closed incident.")
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the incident report.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), payload.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the latest incident timeline event.")
    action = SafetyIncidentAction(
        company_id=company_id,
        incident_id=incident_id,
        title=payload.title,
        description=payload.description,
        assigned_to_employee_id=payload.assigned_to_employee_id,
        due_at=payload.due_at,
        status="open",
        created_by_user_id=auth.user.id,
    )
    db.add(action)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="corrective_action_created",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_created",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions", response_model=list[SafetyIncidentActionRead])
def list_safety_incident_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
    ).all()



@router.post("/{incident_id}/actions/{action_id}/progress", response_model=SafetyIncidentActionProgressRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionProgressCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.progress_at, label="Corrective-action progress timestamp"
    )
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"} or action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Progress can only be recorded for an open action on an unresolved incident.")
    reporter = db.scalar(select(Employee).where(
        Employee.id == payload.reported_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if reporter is None:
        raise HTTPException(status_code=404, detail="Progress-reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.progress_at.date(),
        detail="The progress reporter must be employed on the recorded progress date.",
    )
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.progress_at < action.created_at or (latest_event_at is not None and payload.progress_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Progress timestamp cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionProgressUpdate(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        progress_at=payload.progress_at, progress_summary=payload.progress_summary,
        blockers=payload.blockers, next_steps=payload.next_steps,
        reported_by_employee_id=payload.reported_by_employee_id,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_progress_recorded", event_at=payload.progress_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.progress_summary} (corrective action {action_id}; progress update {record.id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_progress_recorded",
        entity_type="safety_incident_action_progress_update", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "reported_by_employee_id": str(payload.reported_by_employee_id), "has_blockers": bool(payload.blockers)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/progress", response_model=list[SafetyIncidentActionProgressRead])
def list_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionProgressUpdate).where(
        SafetyIncidentActionProgressUpdate.company_id == company_id,
        SafetyIncidentActionProgressUpdate.incident_id == incident_id,
        SafetyIncidentActionProgressUpdate.action_id == action_id,
    ).order_by(SafetyIncidentActionProgressUpdate.progress_at, SafetyIncidentActionProgressUpdate.id)).all()


_ACTION_TRANSITIONS = {
    "open": {"in_progress", "completed", "cancelled"},
    "in_progress": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


@router.post("/{incident_id}/actions/{action_id}/transitions", response_model=SafetyIncidentActionRead)
def transition_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    action_id: UUID,
    payload: SafetyIncidentActionTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Corrective-action transition timestamp"
    )
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.id == action_id,
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).with_for_update()
    )
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    previous_status = action.status
    if payload.new_status not in _ACTION_TRANSITIONS[previous_status]:
        raise HTTPException(status_code=409, detail=f"Corrective action transition from {previous_status} to {payload.new_status} is not permitted.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if payload.event_at < action.created_at or (latest_event_at is not None and payload.event_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede its creation or the latest incident timeline event.")
    action.status = payload.new_status
    if payload.new_status == "cancelled":
        action.cancellation_reason = payload.cancellation_reason
    if payload.new_status == "completed":
        completing_employee = db.scalar(select(Employee).where(
            Employee.id == payload.completed_by_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if completing_employee is None:
            raise HTTPException(status_code=404, detail="Completing employee not found in this company.")
        require_employee_employment_on(
            db, completing_employee, payload.event_at.date(),
            detail="The completing employee must be employed on the recorded completion date.",
        )
        action.completed_at = payload.event_at
        action.completed_by_employee_id = completing_employee.id
        action.completion_notes = payload.completion_notes
        event_type = "corrective_action_completed"
    else:
        event_type = "corrective_action_status_changed"
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title}; {previous_status} -> {payload.new_status})" + (f" Completed by employee: {payload.completed_by_employee_id}" if payload.new_status == "completed" else "") + (f" Cancellation reason: {payload.cancellation_reason}" if payload.new_status == "cancelled" else ""),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_status_changed",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "previous_status": previous_status, "new_status": payload.new_status, "completed_by_employee_id": str(payload.completed_by_employee_id) if payload.new_status == "completed" else None, "cancellation_reason": payload.cancellation_reason if payload.new_status == "cancelled" else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions/{action_id}/assignments", response_model=SafetyIncidentActionAssignmentRead, status_code=status.HTTP_201_CREATED)
def reassign_safety_incident_action(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionAssignmentCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Corrective-action assignment timestamp"
    )
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be reassigned on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can be reassigned.")
    if payload.event_at < action.created_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede corrective action creation.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.new_employee_id is not None:
        employee = db.scalar(select(Employee).where(
            Employee.id == payload.new_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if employee is None:
            raise HTTPException(status_code=404, detail="Assignee not found in this company.")
        require_employee_employment_interval(
            db, employee, payload.event_at.date(), action.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    previous_employee_id = action.assigned_to_employee_id
    if previous_employee_id == payload.new_employee_id:
        raise HTTPException(status_code=409, detail="Corrective action is already assigned to that employee.")
    record = SafetyIncidentActionAssignmentEvent(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_employee_id=previous_employee_id, new_employee_id=payload.new_employee_id,
        event_at=payload.event_at, details=payload.details, recorded_by_user_id=auth.user.id,
    )
    action.assigned_to_employee_id = payload.new_employee_id
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_assignment_changed", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action_id}; assigned employee {previous_employee_id} -> {payload.new_employee_id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_reassigned",
        entity_type="safety_incident_action", entity_id=action_id,
        details={"incident_id": str(incident_id), "previous_employee_id": str(previous_employee_id) if previous_employee_id else None, "new_employee_id": str(payload.new_employee_id) if payload.new_employee_id else None},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/assignments", response_model=list[SafetyIncidentActionAssignmentRead])
def list_safety_incident_action_assignments(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionAssignmentEvent).where(
        SafetyIncidentActionAssignmentEvent.company_id == company_id,
        SafetyIncidentActionAssignmentEvent.incident_id == incident_id,
        SafetyIncidentActionAssignmentEvent.action_id == action_id,
    ).order_by(SafetyIncidentActionAssignmentEvent.event_at, SafetyIncidentActionAssignmentEvent.id)).all()



@router.post("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=SafetyIncidentActionDueDateRevisionRead, status_code=status.HTTP_201_CREATED)
def revise_safety_incident_action_due_date(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionDueDateRevisionCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.revised_at, label="Corrective-action due-date revision timestamp"
    )
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Due dates cannot be revised on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can have their due date revised.")
    if payload.new_due_at == action.due_at:
        raise HTTPException(status_code=409, detail="The revised due date must differ from the current due date.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.revised_at < action.created_at or (latest_event_at is not None and payload.revised_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Due-date revision cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionDueDateRevision(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_due_at=action.due_at, new_due_at=payload.new_due_at,
        revised_at=payload.revised_at, reason=payload.reason,
        recorded_by_user_id=auth.user.id,
    )
    action.due_at = payload.new_due_at
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_due_date_changed", event_at=payload.revised_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.reason} (corrective action {action_id}; due date {record.previous_due_at.isoformat()} -> {record.new_due_at.isoformat()})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_due_date_revised",
        entity_type="safety_incident_action_due_date_revision", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "previous_due_at": record.previous_due_at.isoformat(), "new_due_at": record.new_due_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=list[SafetyIncidentActionDueDateRevisionRead])
def list_safety_incident_action_due_date_revisions(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionDueDateRevision).where(
        SafetyIncidentActionDueDateRevision.company_id == company_id,
        SafetyIncidentActionDueDateRevision.incident_id == incident_id,
        SafetyIncidentActionDueDateRevision.action_id == action_id,
    ).order_by(SafetyIncidentActionDueDateRevision.revised_at, SafetyIncidentActionDueDateRevision.id)).all()



@router.post("/{incident_id}/actions/{action_id}/verifications", response_model=SafetyIncidentActionVerificationRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_verification(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionVerificationCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    AuthorisationDefinition,
    Employee,
    Department,
    EmployeeOperationalAuthorisation,
    MachineryType,
    MachineryTypeAuthorisationRequirement,
    MachineryAsset,
    Project,
    ProjectLocation,
    SafetyIncident,
    SafetyIncidentAction,
    SafetyIncidentActionVerification,
    SafetyIncidentActionAssignmentEvent,
    SafetyIncidentActionDueDateRevision,
    SafetyIncidentActionProgressUpdate,
    SafetyIncidentEvent,
    SafetyIncidentFinding,
    SafetyIncidentFindingReview,
    SafetyIncidentFindingSupersession,
    SafetyIncidentInvestigationConclusion,
    SafetyIncidentClosureReview,
    SafetyHazard,
    SafetyHazardAssignmentEvent,
    SafetyHazardRiskAssessmentEvent,
    AuditLog,
    SafetyStopWorkAction,
    SafetyStopWorkTarget,
    SafetyOperationalRestriction,
    SafetyRestrictionTarget,
)
from app.schemas.safety_incident import (
    SafetyIncidentActionCreate,
    SafetyIncidentActionRead,
    SafetyIncidentActionTransition,
    SafetyIncidentActionVerificationCreate,
    SafetyIncidentActionAssignmentCreate,
    SafetyIncidentActionAssignmentRead,
    SafetyIncidentActionDueDateRevisionCreate,
    SafetyIncidentActionDueDateRevisionRead,
    SafetyIncidentActionProgressCreate,
    SafetyIncidentActionProgressRead,
    SafetyIncidentActionVerificationRead,
    SafetyIncidentAssignment,
    SafetyIncidentCreate,
    SafetyIncidentEventRead,
    SafetyIncidentFindingCreate,
    SafetyIncidentFindingRead,
    SafetyIncidentFindingReviewCreate,
    SafetyIncidentFindingReviewRead,
    SafetyIncidentFindingSupersessionCreate,
    SafetyIncidentFindingSupersessionRead,
    SafetyIncidentInvestigationConclusionCreate,
    SafetyIncidentClosureReviewCreate,
    SafetyIncidentInvestigationConclusionRead,
    SafetyIncidentClosureReviewRead,
    SafetyIncidentEmergencyContactNotificationCreate,
    SafetyIncidentEmergencyActionCreate,
    SafetyIncidentEvacuationActivationCreate,
    SafetyIncidentRead,
    SafetyIncidentTransition,
    SafetyHazardCreate,
    SafetyHazardRead,
    SafetyHazardAssignmentChange,
    SafetyHazardAssignmentRead,
    SafetyHazardRiskAssessmentCreate,
    SafetyHazardRiskAssessmentRead,
    SafetyHazardTransition,
    SafetyHazardStatusChange,
    SafetyHazardStatusHistoryRead,
    SafetyStopWorkActionCreate,
    SafetyStopWorkActionRead,
    SafetyStopWorkResumeCreate,
    SafetyOperationalRestrictionCreate,
    SafetyOperationalRestrictionRead,
    SafetyRestrictionManagementApprovalCreate,
    SafetyRestrictionClearCreate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.safety_event_time import require_safety_event_time_not_future
from app.services.employment_eligibility import (
    require_employee_employment_interval,
    require_employee_employment_on,
)
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/incidents",
    tags=["Safety Incidents"],
)


def _incident_or_404(db: Session, company_id: UUID, incident_id: UUID) -> SafetyIncident:
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    return incident


def _require_company_reference(db: Session, model, record_id: UUID | None, company_id: UUID, label: str) -> None:
    if record_id is None:
        return
    found = db.scalar(
        select(model.id).where(
            model.id == record_id,
            model.company_id == company_id,
        )
    )
    if found is None:
        raise HTTPException(status_code=404, detail=f"{label} not found in this company.")


def _audit(db: Session, auth: CurrentAuth, request: Request, company_id: UUID, incident: SafetyIncident) -> None:
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.created",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "severity": incident.severity,
            "status": incident.status,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.get("", response_model=list[SafetyIncidentRead])
def list_safety_incidents(
    company_id: UUID,
    incident_status: str | None = Query(default=None, alias="status", pattern="^(reported|acknowledged|under_investigation|action_assigned|monitoring|resolved|closed)$"),
    severity: str | None = Query(default=None, pattern="^(critical|high|moderate|low)$"),
    machinery_asset_id: UUID | None = None,
    category: str | None = Query(default=None, min_length=1, max_length=60),
    reported_by_employee_id: UUID | None = None,
    assigned_to_employee_id: UUID | None = None,
    search_term: str | None = Query(default=None, alias="search", min_length=2, max_length=100),
    occurred_from: datetime | None = Query(default=None),
    occurred_to: datetime | None = Query(default=None),
    reported_from: datetime | None = Query(default=None),
    reported_to: datetime | None = Query(default=None),
    sort_by: str = Query(default="occurred_at", pattern="^(occurred_at|reported_at|severity|status|category|incident_code)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    response: Response = None,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    for label, value in (
        ("occurred_from", occurred_from), ("occurred_to", occurred_to),
        ("reported_from", reported_from), ("reported_to", reported_to),
    ):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise HTTPException(status_code=422, detail=f"{label} must include a timezone.")
    if occurred_from is not None and occurred_to is not None and occurred_from > occurred_to:
        raise HTTPException(status_code=422, detail="Occurrence date range is invalid.")
    if reported_from is not None and reported_to is not None and reported_from > reported_to:
        raise HTTPException(status_code=422, detail="Report date range is invalid.")
    statement = select(SafetyIncident).where(SafetyIncident.company_id == company_id)
    if occurred_from is not None:
        statement = statement.where(SafetyIncident.occurred_at >= occurred_from)
    if occurred_to is not None:
        statement = statement.where(SafetyIncident.occurred_at <= occurred_to)
    if reported_from is not None:
        statement = statement.where(SafetyIncident.reported_at >= reported_from)
    if reported_to is not None:
        statement = statement.where(SafetyIncident.reported_at <= reported_to)
    if incident_status is not None:
        statement = statement.where(SafetyIncident.status == incident_status)
    if severity is not None:
        statement = statement.where(SafetyIncident.severity == severity)
    if machinery_asset_id is not None:
        statement = statement.where(SafetyIncident.machinery_asset_id == machinery_asset_id)
    if category is not None:
        statement = statement.where(SafetyIncident.category == category.strip())
    if reported_by_employee_id is not None:
        statement = statement.where(SafetyIncident.reported_by_employee_id == reported_by_employee_id)
    if assigned_to_employee_id is not None:
        statement = statement.where(SafetyIncident.assigned_to_employee_id == assigned_to_employee_id)
    if search_term is not None:
        normalized_search = search_term.strip()
        if len(normalized_search) < 2:
            raise HTTPException(status_code=422, detail="search must contain at least 2 non-whitespace characters.")
        escaped_search = normalized_search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped_search}%"
        statement = statement.where(or_(
            SafetyIncident.incident_code.ilike(pattern, escape="\\"),
            SafetyIncident.description.ilike(pattern, escape="\\"),
        ))
    total_count = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery())) or 0
    response.headers["X-Total-Count"] = str(total_count)
    response.headers["X-Page-Limit"] = str(limit)
    response.headers["X-Page-Offset"] = str(offset)
    sort_columns = {
        "occurred_at": SafetyIncident.occurred_at,
        "reported_at": SafetyIncident.reported_at,
        "severity": SafetyIncident.severity,
        "status": SafetyIncident.status,
        "category": SafetyIncident.category,
        "incident_code": SafetyIncident.incident_code,
    }
    sort_column = sort_columns[sort_by]
    sort_expression = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    return db.scalars(
        statement.order_by(sort_expression, SafetyIncident.id.asc())
        .offset(offset)
        .limit(limit)
    ).all()


@router.post("", response_model=SafetyIncidentRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident(
    company_id: UUID,
    payload: SafetyIncidentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    employee_ids = {payload.reported_by_employee_id}
    if payload.assigned_to_employee_id is not None:
        employee_ids.add(payload.assigned_to_employee_id)
    locked_employees = db.scalars(
        select(Employee)
        .where(Employee.company_id == company_id, Employee.id.in_(employee_ids))
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    employees_by_id = {employee.id: employee for employee in locked_employees}
    reporter = employees_by_id.get(payload.reported_by_employee_id)
    if reporter is None:
        raise HTTPException(status_code=404, detail="Reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.reported_at.date(),
        detail="The reporting employee must be employed on the recorded report date.",
    )
    if payload.assigned_to_employee_id is not None:
        assignee = employees_by_id.get(payload.assigned_to_employee_id)
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.reported_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    _require_company_reference(db, MachineryAsset, payload.machinery_asset_id, company_id, "Machinery asset")
    _require_company_reference(db, Project, payload.project_id, company_id, "Project")
    _require_company_reference(db, ProjectLocation, payload.project_location_id, company_id, "Project location")

    incident = SafetyIncident(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        status="reported",
        **payload.model_dump(),
    )
    db.add(incident)
    try:
        db.flush()
        db.add(SafetyIncidentEvent(
            company_id=company_id,
            incident_id=incident.id,
            event_type="reported",
            event_at=incident.reported_at,
            recorded_by_user_id=auth.user.id,
            new_status="reported",
            details="Initial incident report recorded.",
        ))
        _audit(db, auth, request, company_id, incident)
        db.commit()
        db.refresh(incident)
        return incident
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An incident with this code already exists.")
    except Exception:
        db.rollback()
        raise


@router.get("/corrective-actions/overdue", response_model=list[SafetyIncidentActionRead])
def list_overdue_safety_corrective_actions(
    company_id: UUID,
    as_of: datetime | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    if as_of is not None and (as_of.tzinfo is None or as_of.utcoffset() is None):
        raise HTTPException(status_code=422, detail="The overdue assessment timestamp must include a timezone.")
    cutoff = as_of or datetime.now(timezone.utc)
    statement = (
        select(SafetyIncidentAction)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < cutoff,
            SafetyIncident.status.not_in({"resolved", "closed"}),
        )
        .order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
        .offset(offset)
        .limit(limit)
    )
    return db.scalars(statement).all()


@router.get("/dashboard/summary")
def get_safety_incident_dashboard_summary(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    known_statuses = (
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring", "resolved", "closed",
    )
    grouped_counts = db.execute(
        select(SafetyIncident.status, func.count(SafetyIncident.id))
        .where(SafetyIncident.company_id == company_id)
        .group_by(SafetyIncident.status)
    ).all()
    status_counts = {incident_status: 0 for incident_status in known_statuses}
    for incident_status, count in grouped_counts:
        status_counts[incident_status] = count

    unresolved_statuses = {
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring",
    }
    unresolved_count = sum(status_counts[value] for value in unresolved_statuses)
    assessment_at = datetime.now(timezone.utc)
    category_window_start = assessment_at - timedelta(days=30)
    category_rows = db.execute(
        select(SafetyIncident.category, func.count(SafetyIncident.id))
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(SafetyIncident.category)
        .order_by(func.count(SafetyIncident.id).desc(), SafetyIncident.category.asc())
    ).all()
    location_rows = db.execute(
        select(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
            func.count(SafetyIncident.id),
        )
        .outerjoin(
            ProjectLocation,
            (ProjectLocation.id == SafetyIncident.project_location_id)
            & (ProjectLocation.company_id == SafetyIncident.company_id),
        )
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
        )
        .order_by(func.count(SafetyIncident.id).desc(), ProjectLocation.name.asc().nulls_last())
    ).all()
    incident_location_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, _, _, count in location_rows),
        "by_location": [
            {
                "location_id": str(location_id) if location_id else None,
                "location_code": code,
                "location_name": name or "Location not recorded",
                "count": count,
            }
            for location_id, code, name, count in location_rows
        ],
    }
    incident_category_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, count in category_rows),
        "by_category": [
            {"category": category, "count": count}
            for category, count in category_rows
        ],
    }
    unresolved_reported_at = db.scalars(
        select(SafetyIncident.reported_at).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    aging_counts = {
        "under_1_day": 0,
        "1_to_7_days": 0,
        "7_to_30_days": 0,
        "30_days_or_more": 0,
    }
    oldest_unresolved_age_days = None
    for reported_at in unresolved_reported_at:
        age_seconds = max(0, (assessment_at - reported_at).total_seconds())
        age_days = int(age_seconds // 86400)
        oldest_unresolved_age_days = max(oldest_unresolved_age_days or 0, age_days)
        if age_seconds < 86400:
            aging_counts["under_1_day"] += 1
        elif age_seconds < 7 * 86400:
            aging_counts["1_to_7_days"] += 1
        elif age_seconds < 30 * 86400:
            aging_counts["7_to_30_days"] += 1
        else:
            aging_counts["30_days_or_more"] += 1
    critical_unresolved_count = db.scalar(
        select(func.count(SafetyIncident.id)).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.severity == "critical",
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    action_rows = db.execute(
        select(SafetyIncidentAction.status, SafetyIncidentAction.due_at, SafetyIncidentAction.assigned_to_employee_id)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    active_hazard_statuses = {"reported", "acknowledged", "immediate_action", "under_assessment", "action_assigned", "monitoring"}
    active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    critical_active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.severity == "critical",
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    active_stop_work_actions = db.scalar(
        select(func.count(SafetyStopWorkAction.id)).where(
            SafetyStopWorkAction.company_id == company_id,
            SafetyStopWorkAction.status.in_({"active", "review_pending"}),
        )
    ) or 0
    active_restrictions = db.scalar(
        select(func.count(SafetyOperationalRestriction.id)).where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
        )
    ) or 0

    high_risk_unresolved_matters = {
        "incidents": db.scalar(
            select(func.count(SafetyIncident.id)).where(
                SafetyIncident.company_id == company_id,
                SafetyIncident.severity.in_({"critical", "high"}),
                SafetyIncident.status.in_(unresolved_statuses),
            )
        ) or 0,
        "hazards": db.scalar(
            select(func.count(SafetyHazard.id)).where(
                SafetyHazard.company_id == company_id,
                SafetyHazard.severity.in_({"critical", "high"}),
                SafetyHazard.status.in_(active_hazard_statuses),
            )
        ) or 0,
        "operational_restrictions": db.scalar(
            select(func.count(SafetyOperationalRestriction.id)).where(
                SafetyOperationalRestriction.company_id == company_id,
                SafetyOperationalRestriction.severity.in_({"critical", "high"}),
                SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
            )
        ) or 0,
    }

    machinery_authorisation_definition_ids = select(
        MachineryTypeAuthorisationRequirement.authorisation_definition_id
    ).join(
        MachineryType,
        (MachineryType.id == MachineryTypeAuthorisationRequirement.machinery_type_id)
        & (MachineryType.company_id == MachineryTypeAuthorisationRequirement.company_id),
    ).where(
        MachineryTypeAuthorisationRequirement.company_id == company_id,
        MachineryTypeAuthorisationRequirement.is_required.is_(True),
        MachineryType.requires_operator_authorisation.is_(True),
        MachineryType.is_active.is_(True),
    )
    suspended_machinery_authorisation_rows = db.execute(
        select(
            AuthorisationDefinition.code,
            AuthorisationDefinition.name,
            func.count(EmployeeOperationalAuthorisation.id),
        )
        .join(
            EmployeeOperationalAuthorisation,
            (EmployeeOperationalAuthorisation.authorisation_definition_id == AuthorisationDefinition.id)
            & (EmployeeOperationalAuthorisation.company_id == AuthorisationDefinition.company_id),
        )
        .where(
            AuthorisationDefinition.company_id == company_id,
            AuthorisationDefinition.scope_type == "equipment_type",
            AuthorisationDefinition.id.in_(machinery_authorisation_definition_ids),
            EmployeeOperationalAuthorisation.status == "suspended",
            EmployeeOperationalAuthorisation.effective_start_date <= assessment_at.date(),
            or_(
                EmployeeOperationalAuthorisation.expiry_date.is_(None),
                EmployeeOperationalAuthorisation.expiry_date >= assessment_at.date(),
            ),
        )
        .group_by(AuthorisationDefinition.code, AuthorisationDefinition.name)
        .order_by(
            func.count(EmployeeOperationalAuthorisation.id).desc(),
            AuthorisationDefinition.code.asc(),
        )
    ).all()
    suspended_machinery_authorisations = {
        "total": sum(count for _, _, count in suspended_machinery_authorisation_rows),
        "by_authorisation": [
            {
                "authorisation_code": code,
                "authorisation_name": name,
                "count": count,
            }
            for code, name, count in suspended_machinery_authorisation_rows
        ],
    }

    overdue_high_risk_incident_actions = db.scalar(
        select(func.count(SafetyIncidentAction.id))
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < assessment_at,
            SafetyIncident.severity.in_({"high", "critical"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    corrective_action_counts = {
        "outstanding": len(action_rows),
        "open": 0,
        "in_progress": 0,
        "overdue": 0,
        "due_within_7_days": 0,
        "unassigned": 0,
    }
    due_soon_cutoff = assessment_at + timedelta(days=7)
    for action_status, due_at, assigned_to_employee_id in action_rows:
        corrective_action_counts[action_status] += 1
        if due_at < assessment_at:
            corrective_action_counts["overdue"] += 1
        elif due_at <= due_soon_cutoff:
            corrective_action_counts["due_within_7_days"] += 1
        if assigned_to_employee_id is None:
            corrective_action_counts["unassigned"] += 1

    return {
        "total_incidents": sum(status_counts.values()),
        "unresolved_incidents": unresolved_count,
        "critical_unresolved_incidents": critical_unresolved_count,
        "new_reports": status_counts["reported"],
        "acknowledged_incidents": status_counts["acknowledged"],
        "actions_in_progress": status_counts["under_investigation"] + status_counts["action_assigned"],
        "monitoring_incidents": status_counts["monitoring"],
        "resolved_incidents": status_counts["resolved"] + status_counts["closed"],
        "unresolved_aging": aging_counts,
        "oldest_unresolved_age_days": oldest_unresolved_age_days,
        "active_hazards": active_hazards,
        "critical_active_hazards": critical_active_hazards,
        "active_stop_work_actions": active_stop_work_actions,
        "active_operational_restrictions": active_restrictions,
        "high_risk_unresolved_matters": high_risk_unresolved_matters,
        "suspended_machinery_authorisations": suspended_machinery_authorisations,
        "incident_category_trends": incident_category_trends,
        "incident_location_trends": incident_location_trends,
        "corrective_actions": corrective_action_counts,
        "overdue_high_risk_incident_actions": overdue_high_risk_incident_actions,
        "status_counts": status_counts,
    }


@router.get("/{incident_id}", response_model=SafetyIncidentRead)
def get_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return _incident_or_404(db, company_id, incident_id)


@router.post("/{incident_id}/assignment", response_model=SafetyIncidentRead)
def assign_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentAssignment,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Resolved or closed incidents cannot be reassigned.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at)
        .where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        )
        .order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc())
        .limit(1)
    )
    if payload.event_at < max(incident.reported_at, latest_event_at or incident.reported_at):
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    previous_assignee_id = incident.assigned_to_employee_id
    if previous_assignee_id == payload.assigned_to_employee_id:
        raise HTTPException(status_code=409, detail="The incident is already assigned to this employee.")
    incident.assigned_to_employee_id = payload.assigned_to_employee_id
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type="assignment_changed",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_assigned_to_employee_id=previous_assignee_id,
        new_assigned_to_employee_id=payload.assigned_to_employee_id,
        details=payload.details,
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.assignment_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_assigned_to_employee_id": str(previous_assignee_id) if previous_assignee_id else None,
            "new_assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise



@router.post("/{incident_id}/evacuation-activations", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_evacuation_activation(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEvacuationActivationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.event_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Evacuation event cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Evacuation event must not precede the latest incident timeline event.")
    details = "; ".join([
        f"Travel classification: {payload.travel_classification}",
        f"Request/activation status: {payload.activation_status}",
        f"Provider or arrangement: {payload.provider_or_arrangement or 'Not recorded'}",
        f"Service reference: {payload.service_reference or 'Not recorded'}",
        f"Activation confirmation reference: {payload.activation_confirmation_reference or 'Not recorded'}",
        f"Cost treatment: {payload.cost_treatment}",
        f"Cost reference: {payload.cost_reference or 'Not recorded'}",
        f"Details: {payload.details}",
    ])
    event = SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="emergency_evacuation_recorded", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id, details=details,
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_evacuation_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"travel_classification": payload.travel_classification, "activation_status": payload.activation_status, "cost_treatment": payload.cost_treatment, "event_at": payload.event_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/evacuation-activations", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_evacuation_activations(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_evacuation_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-actions", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.action_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Emergency action cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.action_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Emergency action must not precede the latest incident timeline event.")
    detail_parts = [
        f"Action type: {payload.action_type}",
        f"Action taken: {payload.action_taken}",
        f"People affected summary: {payload.people_affected_summary or 'Not recorded'}",
        f"People accounted for: {payload.people_accounted_for_status}",
        f"Responsible management contact: {payload.management_contact or 'Not recorded'}",
        f"Evacuation/assistance/transport arrangements actually undertaken: {payload.arrangement_details or 'Not recorded'}",
        f"Evidence reference: {payload.evidence_reference or 'Not recorded'}",
        f"Follow-up: {payload.follow_up or 'Not recorded'}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_action_recorded",
        event_at=payload.action_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_action_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"action_type": payload.action_type, "people_accounted_for_status": payload.people_accounted_for_status, "action_at": payload.action_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-actions", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_action_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-contact-notifications", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_contact_notification(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyContactNotificationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.notified_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Contact notification cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.notified_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Contact notification must not precede the latest incident timeline event.")
    detail_parts = [
        f"Emergency contact notified: {payload.contact_name}",
        f"Organisation: {payload.organisation or 'Not recorded'}",
        f"Contact reference: {payload.contact_reference or 'Not recorded'}",
        f"Method: {payload.method}",
        f"Outcome: {payload.outcome}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_contact_notified",
        event_at=payload.notified_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_contact_notified",
        entity_type="safety_incident", entity_id=incident_id,
        details={"contact_name": payload.contact_name, "method": payload.method, "outcome": payload.outcome, "notified_at": payload.notified_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-contact-notifications", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_contact_notifications(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_contact_notified",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.get("/{incident_id}/events", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_events(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)
    ).all()



_ALLOWED_TRANSITIONS = {
    "reported": {"acknowledged"},
    "acknowledged": {"under_investigation"},
    "under_investigation": {"action_assigned", "monitoring"},
    "action_assigned": {"under_investigation", "monitoring"},
    "monitoring": {"under_investigation", "resolved"},
    "resolved": {"closed"},
    "closed": {"under_investigation"},
}


@router.post("/{incident_id}/transitions", response_model=SafetyIncidentRead)
def transition_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")

    previous_status = incident.status
    if payload.new_status not in _ALLOWED_TRANSITIONS[previous_status]:
        raise HTTPException(
            status_code=409,
            detail=f"Transition from {previous_status} to {payload.new_status} is not permitted.",
        )
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Transition event cannot precede the incident report.")
    if previous_status != "closed" and payload.reopening_reason is not None:
        raise HTTPException(status_code=422, detail="A reopening reason may only be supplied when reopening a closed incident.")
    if previous_status == "closed":
        if not payload.reopening_reason:
            raise HTTPException(status_code=422, detail="A specific reopening reason is required.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Reopening timestamp cannot precede the latest incident timeline event.")

    if payload.new_status == "resolved":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        conclusion_query = select(SafetyIncidentInvestigationConclusion.id).where(
            SafetyIncidentInvestigationConclusion.company_id == company_id,
            SafetyIncidentInvestigationConclusion.incident_id == incident_id,
        )
        if latest_reopening_at is not None:
            conclusion_query = conclusion_query.where(SafetyIncidentInvestigationConclusion.recorded_at > latest_reopening_at)
        conclusion_id = db.scalar(conclusion_query.order_by(
            SafetyIncidentInvestigationConclusion.recorded_at.desc(),
            SafetyIncidentInvestigationConclusion.id.desc(),
        ).limit(1))
        if conclusion_id is None:
            raise HTTPException(status_code=409, detail="A formal investigation conclusion must be recorded before the incident can be resolved.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Resolution timestamp cannot precede the latest incident timeline event.")
        actions = db.scalars(select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.id)).all()
        for action in actions:
            if action.status != "completed":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} must be completed before the incident can be resolved.")
            latest_verification = db.scalar(select(SafetyIncidentActionVerification).where(
                SafetyIncidentActionVerification.company_id == company_id,
                SafetyIncidentActionVerification.incident_id == incident_id,
                SafetyIncidentActionVerification.action_id == action.id,
            ).order_by(SafetyIncidentActionVerification.verified_at.desc(), SafetyIncidentActionVerification.id.desc()).limit(1))
            if latest_verification is None or latest_verification.outcome != "effective":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} requires a latest independent effectiveness verification with outcome effective before the incident can be resolved.")
        incident.resolved_at = payload.event_at
        incident.resolution_notes = payload.resolution_notes
        event_type = "resolved"
    elif payload.new_status == "closed":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        closure_review = db.scalar(select(SafetyIncidentClosureReview.id).where(
            SafetyIncidentClosureReview.company_id == company_id,
            SafetyIncidentClosureReview.incident_id == incident_id,
            *([SafetyIncidentClosureReview.reviewed_at > latest_reopening_at] if latest_reopening_at is not None else []),
        ).order_by(SafetyIncidentClosureReview.reviewed_at.desc(), SafetyIncidentClosureReview.id.desc()).limit(1))
        if closure_review is None:
            raise HTTPException(status_code=409, detail="A formal closure review must be recorded before the incident can be closed.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Closure timestamp cannot precede the latest incident timeline event.")
        event_type = "closed"
    elif previous_status == "closed":
        event_type = "reopened"
    elif payload.new_status == "acknowledged":
        event_type = "acknowledged"
    elif payload.new_status == "under_investigation":
        event_type = "investigation_started"
    else:
        event_type = "status_changed"

    incident.status = payload.new_status
    if previous_status == "closed":
        incident.resolved_at = None
        incident.resolution_notes = None
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_status=previous_status,
        new_status=payload.new_status,
        details=(f"{payload.details} Reopening reason: {payload.reopening_reason}" if previous_status == "closed" else payload.details),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.status_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_status": previous_status,
            "new_status": payload.new_status,
            "reopening_reason": payload.reopening_reason if previous_status == "closed" else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions", response_model=SafetyIncidentActionRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be added to a resolved or closed incident.")
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the incident report.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), payload.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the latest incident timeline event.")
    action = SafetyIncidentAction(
        company_id=company_id,
        incident_id=incident_id,
        title=payload.title,
        description=payload.description,
        assigned_to_employee_id=payload.assigned_to_employee_id,
        due_at=payload.due_at,
        status="open",
        created_by_user_id=auth.user.id,
    )
    db.add(action)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="corrective_action_created",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_created",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions", response_model=list[SafetyIncidentActionRead])
def list_safety_incident_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
    ).all()



@router.post("/{incident_id}/actions/{action_id}/progress", response_model=SafetyIncidentActionProgressRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionProgressCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"} or action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Progress can only be recorded for an open action on an unresolved incident.")
    reporter = db.scalar(select(Employee).where(
        Employee.id == payload.reported_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if reporter is None:
        raise HTTPException(status_code=404, detail="Progress-reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.progress_at.date(),
        detail="The progress reporter must be employed on the recorded progress date.",
    )
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.progress_at < action.created_at or (latest_event_at is not None and payload.progress_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Progress timestamp cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionProgressUpdate(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        progress_at=payload.progress_at, progress_summary=payload.progress_summary,
        blockers=payload.blockers, next_steps=payload.next_steps,
        reported_by_employee_id=payload.reported_by_employee_id,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_progress_recorded", event_at=payload.progress_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.progress_summary} (corrective action {action_id}; progress update {record.id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_progress_recorded",
        entity_type="safety_incident_action_progress_update", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "reported_by_employee_id": str(payload.reported_by_employee_id), "has_blockers": bool(payload.blockers)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/progress", response_model=list[SafetyIncidentActionProgressRead])
def list_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionProgressUpdate).where(
        SafetyIncidentActionProgressUpdate.company_id == company_id,
        SafetyIncidentActionProgressUpdate.incident_id == incident_id,
        SafetyIncidentActionProgressUpdate.action_id == action_id,
    ).order_by(SafetyIncidentActionProgressUpdate.progress_at, SafetyIncidentActionProgressUpdate.id)).all()


_ACTION_TRANSITIONS = {
    "open": {"in_progress", "completed", "cancelled"},
    "in_progress": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


@router.post("/{incident_id}/actions/{action_id}/transitions", response_model=SafetyIncidentActionRead)
def transition_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    action_id: UUID,
    payload: SafetyIncidentActionTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.id == action_id,
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).with_for_update()
    )
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    previous_status = action.status
    if payload.new_status not in _ACTION_TRANSITIONS[previous_status]:
        raise HTTPException(status_code=409, detail=f"Corrective action transition from {previous_status} to {payload.new_status} is not permitted.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if payload.event_at < action.created_at or (latest_event_at is not None and payload.event_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede its creation or the latest incident timeline event.")
    action.status = payload.new_status
    if payload.new_status == "cancelled":
        action.cancellation_reason = payload.cancellation_reason
    if payload.new_status == "completed":
        completing_employee = db.scalar(select(Employee).where(
            Employee.id == payload.completed_by_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if completing_employee is None:
            raise HTTPException(status_code=404, detail="Completing employee not found in this company.")
        require_employee_employment_on(
            db, completing_employee, payload.event_at.date(),
            detail="The completing employee must be employed on the recorded completion date.",
        )
        action.completed_at = payload.event_at
        action.completed_by_employee_id = completing_employee.id
        action.completion_notes = payload.completion_notes
        event_type = "corrective_action_completed"
    else:
        event_type = "corrective_action_status_changed"
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title}; {previous_status} -> {payload.new_status})" + (f" Completed by employee: {payload.completed_by_employee_id}" if payload.new_status == "completed" else "") + (f" Cancellation reason: {payload.cancellation_reason}" if payload.new_status == "cancelled" else ""),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_status_changed",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "previous_status": previous_status, "new_status": payload.new_status, "completed_by_employee_id": str(payload.completed_by_employee_id) if payload.new_status == "completed" else None, "cancellation_reason": payload.cancellation_reason if payload.new_status == "cancelled" else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions/{action_id}/assignments", response_model=SafetyIncidentActionAssignmentRead, status_code=status.HTTP_201_CREATED)
def reassign_safety_incident_action(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionAssignmentCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be reassigned on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can be reassigned.")
    if payload.event_at < action.created_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede corrective action creation.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.new_employee_id is not None:
        employee = db.scalar(select(Employee).where(
            Employee.id == payload.new_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if employee is None:
            raise HTTPException(status_code=404, detail="Assignee not found in this company.")
        require_employee_employment_interval(
            db, employee, payload.event_at.date(), action.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    previous_employee_id = action.assigned_to_employee_id
    if previous_employee_id == payload.new_employee_id:
        raise HTTPException(status_code=409, detail="Corrective action is already assigned to that employee.")
    record = SafetyIncidentActionAssignmentEvent(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_employee_id=previous_employee_id, new_employee_id=payload.new_employee_id,
        event_at=payload.event_at, details=payload.details, recorded_by_user_id=auth.user.id,
    )
    action.assigned_to_employee_id = payload.new_employee_id
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_assignment_changed", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action_id}; assigned employee {previous_employee_id} -> {payload.new_employee_id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_reassigned",
        entity_type="safety_incident_action", entity_id=action_id,
        details={"incident_id": str(incident_id), "previous_employee_id": str(previous_employee_id) if previous_employee_id else None, "new_employee_id": str(payload.new_employee_id) if payload.new_employee_id else None},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/assignments", response_model=list[SafetyIncidentActionAssignmentRead])
def list_safety_incident_action_assignments(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionAssignmentEvent).where(
        SafetyIncidentActionAssignmentEvent.company_id == company_id,
        SafetyIncidentActionAssignmentEvent.incident_id == incident_id,
        SafetyIncidentActionAssignmentEvent.action_id == action_id,
    ).order_by(SafetyIncidentActionAssignmentEvent.event_at, SafetyIncidentActionAssignmentEvent.id)).all()



@router.post("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=SafetyIncidentActionDueDateRevisionRead, status_code=status.HTTP_201_CREATED)
def revise_safety_incident_action_due_date(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionDueDateRevisionCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Due dates cannot be revised on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can have their due date revised.")
    if payload.new_due_at == action.due_at:
        raise HTTPException(status_code=409, detail="The revised due date must differ from the current due date.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.revised_at < action.created_at or (latest_event_at is not None and payload.revised_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Due-date revision cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionDueDateRevision(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_due_at=action.due_at, new_due_at=payload.new_due_at,
        revised_at=payload.revised_at, reason=payload.reason,
        recorded_by_user_id=auth.user.id,
    )
    action.due_at = payload.new_due_at
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_due_date_changed", event_at=payload.revised_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.reason} (corrective action {action_id}; due date {record.previous_due_at.isoformat()} -> {record.new_due_at.isoformat()})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_due_date_revised",
        entity_type="safety_incident_action_due_date_revision", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "previous_due_at": record.previous_due_at.isoformat(), "new_due_at": record.new_due_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=list[SafetyIncidentActionDueDateRevisionRead])
def list_safety_incident_action_due_date_revisions(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionDueDateRevision).where(
        SafetyIncidentActionDueDateRevision.company_id == company_id,
        SafetyIncidentActionDueDateRevision.incident_id == incident_id,
        SafetyIncidentActionDueDateRevision.action_id == action_id,
    ).order_by(SafetyIncidentActionDueDateRevision.revised_at, SafetyIncidentActionDueDateRevision.id)).all()



@router.post("/{incident_id}/actions/{action_id}/verifications", response_model=SafetyIncidentActionVerificationRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_verification(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionVerificationCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.verified_at, label="Corrective-action verification timestamp"
    )
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if action.status != "completed" or action.completed_at is None:
        raise HTTPException(status_code=409, detail="Corrective action effectiveness can only be verified after completion.")
    if payload.verified_at <= action.completed_at:
        raise HTTPException(status_code=422, detail="Effectiveness verification must occur after action completion.")
    verifier = db.scalar(select(Employee).where(
        Employee.id == payload.verified_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if verifier is None:
        raise HTTPException(status_code=404, detail="Verification employee not found in this company.")
    require_employee_employment_on(
        db, verifier, payload.verified_at.date(),
        detail="The verifier must be employed on the recorded verification date.",
    )
    if action.assigned_to_employee_id == payload.verified_by_employee_id:
        raise HTTPException(status_code=409, detail="The corrective action assignee cannot independently verify its effectiveness.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.verified_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Verification cannot precede the latest incident timeline event.")
    record = SafetyIncidentActionVerification(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        outcome=payload.outcome, notes=payload.notes, verified_at=payload.verified_at,
        verified_by_employee_id=payload.verified_by_employee_id,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_verification_recorded", event_at=payload.verified_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action_id}; effectiveness: {payload.outcome}; verification {record.id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_effectiveness_verified",
        entity_type="safety_incident_action_verification", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "outcome": payload.outcome, "verified_by_employee_id": str(payload.verified_by_employee_id)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/verifications", response_model=list[SafetyIncidentActionVerificationRead])
def list_safety_incident_action_verifications(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionVerification).where(
        SafetyIncidentActionVerification.company_id == company_id,
        SafetyIncidentActionVerification.incident_id == incident_id,
        SafetyIncidentActionVerification.action_id == action_id,
    ).order_by(SafetyIncidentActionVerification.verified_at, SafetyIncidentActionVerification.id)).all()


@router.post("/{incident_id}/findings", response_model=SafetyIncidentFindingRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_finding(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentFindingCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Investigation finding timestamp"
    )
    if payload.observed_at is not None:
        require_safety_event_time_not_future(
            payload.observed_at, label="Investigation observation timestamp"
        )
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status not in {"under_investigation", "action_assigned", "monitoring"}:
        raise HTTPException(status_code=409, detail="Investigation findings can only be recorded while the incident is under investigation or monitoring.")
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Finding event cannot precede the incident report.")
    if payload.observed_at is not None and payload.observed_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Finding observation cannot precede the incident occurrence.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Finding event cannot precede the latest incident timeline event.")
    finding = SafetyIncidentFinding(
        company_id=company_id,
        incident_id=incident_id,
        finding_type=payload.finding_type,
        statement=payload.statement,
        source_person=payload.source_person,
        observed_at=payload.observed_at,
        recorded_by_user_id=auth.user.id,
    )
    db.add(finding)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="finding_recorded",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (finding {finding.id}: {payload.finding_type})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.investigation_finding_recorded",
        entity_type="safety_incident_finding",
        entity_id=finding.id,
        details={"incident_id": str(incident_id), "finding_type": payload.finding_type},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(finding)
        return finding
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/findings", response_model=list[SafetyIncidentFindingRead])
def list_safety_incident_findings(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentFinding).where(
            SafetyIncidentFinding.company_id == company_id,
            SafetyIncidentFinding.incident_id == incident_id,
        ).order_by(SafetyIncidentFinding.recorded_at, SafetyIncidentFinding.id)
    ).all()



@router.post("/{incident_id}/findings/{finding_id}/reviews", response_model=SafetyIncidentFindingReviewRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_finding_review(
    company_id: UUID,
    incident_id: UUID,
    finding_id: UUID,
    payload: SafetyIncidentFindingReviewCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    AuthorisationDefinition,
    Employee,
    Department,
    EmployeeOperationalAuthorisation,
    MachineryType,
    MachineryTypeAuthorisationRequirement,
    MachineryAsset,
    Project,
    ProjectLocation,
    SafetyIncident,
    SafetyIncidentAction,
    SafetyIncidentActionVerification,
    SafetyIncidentActionAssignmentEvent,
    SafetyIncidentActionDueDateRevision,
    SafetyIncidentActionProgressUpdate,
    SafetyIncidentEvent,
    SafetyIncidentFinding,
    SafetyIncidentFindingReview,
    SafetyIncidentFindingSupersession,
    SafetyIncidentInvestigationConclusion,
    SafetyIncidentClosureReview,
    SafetyHazard,
    SafetyHazardAssignmentEvent,
    SafetyHazardRiskAssessmentEvent,
    AuditLog,
    SafetyStopWorkAction,
    SafetyStopWorkTarget,
    SafetyOperationalRestriction,
    SafetyRestrictionTarget,
)
from app.schemas.safety_incident import (
    SafetyIncidentActionCreate,
    SafetyIncidentActionRead,
    SafetyIncidentActionTransition,
    SafetyIncidentActionVerificationCreate,
    SafetyIncidentActionAssignmentCreate,
    SafetyIncidentActionAssignmentRead,
    SafetyIncidentActionDueDateRevisionCreate,
    SafetyIncidentActionDueDateRevisionRead,
    SafetyIncidentActionProgressCreate,
    SafetyIncidentActionProgressRead,
    SafetyIncidentActionVerificationRead,
    SafetyIncidentAssignment,
    SafetyIncidentCreate,
    SafetyIncidentEventRead,
    SafetyIncidentFindingCreate,
    SafetyIncidentFindingRead,
    SafetyIncidentFindingReviewCreate,
    SafetyIncidentFindingReviewRead,
    SafetyIncidentFindingSupersessionCreate,
    SafetyIncidentFindingSupersessionRead,
    SafetyIncidentInvestigationConclusionCreate,
    SafetyIncidentClosureReviewCreate,
    SafetyIncidentInvestigationConclusionRead,
    SafetyIncidentClosureReviewRead,
    SafetyIncidentEmergencyContactNotificationCreate,
    SafetyIncidentEmergencyActionCreate,
    SafetyIncidentEvacuationActivationCreate,
    SafetyIncidentRead,
    SafetyIncidentTransition,
    SafetyHazardCreate,
    SafetyHazardRead,
    SafetyHazardAssignmentChange,
    SafetyHazardAssignmentRead,
    SafetyHazardRiskAssessmentCreate,
    SafetyHazardRiskAssessmentRead,
    SafetyHazardTransition,
    SafetyHazardStatusChange,
    SafetyHazardStatusHistoryRead,
    SafetyStopWorkActionCreate,
    SafetyStopWorkActionRead,
    SafetyStopWorkResumeCreate,
    SafetyOperationalRestrictionCreate,
    SafetyOperationalRestrictionRead,
    SafetyRestrictionManagementApprovalCreate,
    SafetyRestrictionClearCreate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.safety_event_time import require_safety_event_time_not_future
from app.services.employment_eligibility import (
    require_employee_employment_interval,
    require_employee_employment_on,
)
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/incidents",
    tags=["Safety Incidents"],
)


def _incident_or_404(db: Session, company_id: UUID, incident_id: UUID) -> SafetyIncident:
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    return incident


def _require_company_reference(db: Session, model, record_id: UUID | None, company_id: UUID, label: str) -> None:
    if record_id is None:
        return
    found = db.scalar(
        select(model.id).where(
            model.id == record_id,
            model.company_id == company_id,
        )
    )
    if found is None:
        raise HTTPException(status_code=404, detail=f"{label} not found in this company.")


def _audit(db: Session, auth: CurrentAuth, request: Request, company_id: UUID, incident: SafetyIncident) -> None:
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.created",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "severity": incident.severity,
            "status": incident.status,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.get("", response_model=list[SafetyIncidentRead])
def list_safety_incidents(
    company_id: UUID,
    incident_status: str | None = Query(default=None, alias="status", pattern="^(reported|acknowledged|under_investigation|action_assigned|monitoring|resolved|closed)$"),
    severity: str | None = Query(default=None, pattern="^(critical|high|moderate|low)$"),
    machinery_asset_id: UUID | None = None,
    category: str | None = Query(default=None, min_length=1, max_length=60),
    reported_by_employee_id: UUID | None = None,
    assigned_to_employee_id: UUID | None = None,
    search_term: str | None = Query(default=None, alias="search", min_length=2, max_length=100),
    occurred_from: datetime | None = Query(default=None),
    occurred_to: datetime | None = Query(default=None),
    reported_from: datetime | None = Query(default=None),
    reported_to: datetime | None = Query(default=None),
    sort_by: str = Query(default="occurred_at", pattern="^(occurred_at|reported_at|severity|status|category|incident_code)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    response: Response = None,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    for label, value in (
        ("occurred_from", occurred_from), ("occurred_to", occurred_to),
        ("reported_from", reported_from), ("reported_to", reported_to),
    ):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise HTTPException(status_code=422, detail=f"{label} must include a timezone.")
    if occurred_from is not None and occurred_to is not None and occurred_from > occurred_to:
        raise HTTPException(status_code=422, detail="Occurrence date range is invalid.")
    if reported_from is not None and reported_to is not None and reported_from > reported_to:
        raise HTTPException(status_code=422, detail="Report date range is invalid.")
    statement = select(SafetyIncident).where(SafetyIncident.company_id == company_id)
    if occurred_from is not None:
        statement = statement.where(SafetyIncident.occurred_at >= occurred_from)
    if occurred_to is not None:
        statement = statement.where(SafetyIncident.occurred_at <= occurred_to)
    if reported_from is not None:
        statement = statement.where(SafetyIncident.reported_at >= reported_from)
    if reported_to is not None:
        statement = statement.where(SafetyIncident.reported_at <= reported_to)
    if incident_status is not None:
        statement = statement.where(SafetyIncident.status == incident_status)
    if severity is not None:
        statement = statement.where(SafetyIncident.severity == severity)
    if machinery_asset_id is not None:
        statement = statement.where(SafetyIncident.machinery_asset_id == machinery_asset_id)
    if category is not None:
        statement = statement.where(SafetyIncident.category == category.strip())
    if reported_by_employee_id is not None:
        statement = statement.where(SafetyIncident.reported_by_employee_id == reported_by_employee_id)
    if assigned_to_employee_id is not None:
        statement = statement.where(SafetyIncident.assigned_to_employee_id == assigned_to_employee_id)
    if search_term is not None:
        normalized_search = search_term.strip()
        if len(normalized_search) < 2:
            raise HTTPException(status_code=422, detail="search must contain at least 2 non-whitespace characters.")
        escaped_search = normalized_search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped_search}%"
        statement = statement.where(or_(
            SafetyIncident.incident_code.ilike(pattern, escape="\\"),
            SafetyIncident.description.ilike(pattern, escape="\\"),
        ))
    total_count = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery())) or 0
    response.headers["X-Total-Count"] = str(total_count)
    response.headers["X-Page-Limit"] = str(limit)
    response.headers["X-Page-Offset"] = str(offset)
    sort_columns = {
        "occurred_at": SafetyIncident.occurred_at,
        "reported_at": SafetyIncident.reported_at,
        "severity": SafetyIncident.severity,
        "status": SafetyIncident.status,
        "category": SafetyIncident.category,
        "incident_code": SafetyIncident.incident_code,
    }
    sort_column = sort_columns[sort_by]
    sort_expression = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    return db.scalars(
        statement.order_by(sort_expression, SafetyIncident.id.asc())
        .offset(offset)
        .limit(limit)
    ).all()


@router.post("", response_model=SafetyIncidentRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident(
    company_id: UUID,
    payload: SafetyIncidentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    employee_ids = {payload.reported_by_employee_id}
    if payload.assigned_to_employee_id is not None:
        employee_ids.add(payload.assigned_to_employee_id)
    locked_employees = db.scalars(
        select(Employee)
        .where(Employee.company_id == company_id, Employee.id.in_(employee_ids))
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    employees_by_id = {employee.id: employee for employee in locked_employees}
    reporter = employees_by_id.get(payload.reported_by_employee_id)
    if reporter is None:
        raise HTTPException(status_code=404, detail="Reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.reported_at.date(),
        detail="The reporting employee must be employed on the recorded report date.",
    )
    if payload.assigned_to_employee_id is not None:
        assignee = employees_by_id.get(payload.assigned_to_employee_id)
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.reported_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    _require_company_reference(db, MachineryAsset, payload.machinery_asset_id, company_id, "Machinery asset")
    _require_company_reference(db, Project, payload.project_id, company_id, "Project")
    _require_company_reference(db, ProjectLocation, payload.project_location_id, company_id, "Project location")

    incident = SafetyIncident(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        status="reported",
        **payload.model_dump(),
    )
    db.add(incident)
    try:
        db.flush()
        db.add(SafetyIncidentEvent(
            company_id=company_id,
            incident_id=incident.id,
            event_type="reported",
            event_at=incident.reported_at,
            recorded_by_user_id=auth.user.id,
            new_status="reported",
            details="Initial incident report recorded.",
        ))
        _audit(db, auth, request, company_id, incident)
        db.commit()
        db.refresh(incident)
        return incident
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An incident with this code already exists.")
    except Exception:
        db.rollback()
        raise


@router.get("/corrective-actions/overdue", response_model=list[SafetyIncidentActionRead])
def list_overdue_safety_corrective_actions(
    company_id: UUID,
    as_of: datetime | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    if as_of is not None and (as_of.tzinfo is None or as_of.utcoffset() is None):
        raise HTTPException(status_code=422, detail="The overdue assessment timestamp must include a timezone.")
    cutoff = as_of or datetime.now(timezone.utc)
    statement = (
        select(SafetyIncidentAction)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < cutoff,
            SafetyIncident.status.not_in({"resolved", "closed"}),
        )
        .order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
        .offset(offset)
        .limit(limit)
    )
    return db.scalars(statement).all()


@router.get("/dashboard/summary")
def get_safety_incident_dashboard_summary(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    known_statuses = (
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring", "resolved", "closed",
    )
    grouped_counts = db.execute(
        select(SafetyIncident.status, func.count(SafetyIncident.id))
        .where(SafetyIncident.company_id == company_id)
        .group_by(SafetyIncident.status)
    ).all()
    status_counts = {incident_status: 0 for incident_status in known_statuses}
    for incident_status, count in grouped_counts:
        status_counts[incident_status] = count

    unresolved_statuses = {
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring",
    }
    unresolved_count = sum(status_counts[value] for value in unresolved_statuses)
    assessment_at = datetime.now(timezone.utc)
    category_window_start = assessment_at - timedelta(days=30)
    category_rows = db.execute(
        select(SafetyIncident.category, func.count(SafetyIncident.id))
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(SafetyIncident.category)
        .order_by(func.count(SafetyIncident.id).desc(), SafetyIncident.category.asc())
    ).all()
    location_rows = db.execute(
        select(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
            func.count(SafetyIncident.id),
        )
        .outerjoin(
            ProjectLocation,
            (ProjectLocation.id == SafetyIncident.project_location_id)
            & (ProjectLocation.company_id == SafetyIncident.company_id),
        )
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
        )
        .order_by(func.count(SafetyIncident.id).desc(), ProjectLocation.name.asc().nulls_last())
    ).all()
    incident_location_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, _, _, count in location_rows),
        "by_location": [
            {
                "location_id": str(location_id) if location_id else None,
                "location_code": code,
                "location_name": name or "Location not recorded",
                "count": count,
            }
            for location_id, code, name, count in location_rows
        ],
    }
    incident_category_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, count in category_rows),
        "by_category": [
            {"category": category, "count": count}
            for category, count in category_rows
        ],
    }
    unresolved_reported_at = db.scalars(
        select(SafetyIncident.reported_at).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    aging_counts = {
        "under_1_day": 0,
        "1_to_7_days": 0,
        "7_to_30_days": 0,
        "30_days_or_more": 0,
    }
    oldest_unresolved_age_days = None
    for reported_at in unresolved_reported_at:
        age_seconds = max(0, (assessment_at - reported_at).total_seconds())
        age_days = int(age_seconds // 86400)
        oldest_unresolved_age_days = max(oldest_unresolved_age_days or 0, age_days)
        if age_seconds < 86400:
            aging_counts["under_1_day"] += 1
        elif age_seconds < 7 * 86400:
            aging_counts["1_to_7_days"] += 1
        elif age_seconds < 30 * 86400:
            aging_counts["7_to_30_days"] += 1
        else:
            aging_counts["30_days_or_more"] += 1
    critical_unresolved_count = db.scalar(
        select(func.count(SafetyIncident.id)).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.severity == "critical",
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    action_rows = db.execute(
        select(SafetyIncidentAction.status, SafetyIncidentAction.due_at, SafetyIncidentAction.assigned_to_employee_id)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    active_hazard_statuses = {"reported", "acknowledged", "immediate_action", "under_assessment", "action_assigned", "monitoring"}
    active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    critical_active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.severity == "critical",
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    active_stop_work_actions = db.scalar(
        select(func.count(SafetyStopWorkAction.id)).where(
            SafetyStopWorkAction.company_id == company_id,
            SafetyStopWorkAction.status.in_({"active", "review_pending"}),
        )
    ) or 0
    active_restrictions = db.scalar(
        select(func.count(SafetyOperationalRestriction.id)).where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
        )
    ) or 0

    high_risk_unresolved_matters = {
        "incidents": db.scalar(
            select(func.count(SafetyIncident.id)).where(
                SafetyIncident.company_id == company_id,
                SafetyIncident.severity.in_({"critical", "high"}),
                SafetyIncident.status.in_(unresolved_statuses),
            )
        ) or 0,
        "hazards": db.scalar(
            select(func.count(SafetyHazard.id)).where(
                SafetyHazard.company_id == company_id,
                SafetyHazard.severity.in_({"critical", "high"}),
                SafetyHazard.status.in_(active_hazard_statuses),
            )
        ) or 0,
        "operational_restrictions": db.scalar(
            select(func.count(SafetyOperationalRestriction.id)).where(
                SafetyOperationalRestriction.company_id == company_id,
                SafetyOperationalRestriction.severity.in_({"critical", "high"}),
                SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
            )
        ) or 0,
    }

    machinery_authorisation_definition_ids = select(
        MachineryTypeAuthorisationRequirement.authorisation_definition_id
    ).join(
        MachineryType,
        (MachineryType.id == MachineryTypeAuthorisationRequirement.machinery_type_id)
        & (MachineryType.company_id == MachineryTypeAuthorisationRequirement.company_id),
    ).where(
        MachineryTypeAuthorisationRequirement.company_id == company_id,
        MachineryTypeAuthorisationRequirement.is_required.is_(True),
        MachineryType.requires_operator_authorisation.is_(True),
        MachineryType.is_active.is_(True),
    )
    suspended_machinery_authorisation_rows = db.execute(
        select(
            AuthorisationDefinition.code,
            AuthorisationDefinition.name,
            func.count(EmployeeOperationalAuthorisation.id),
        )
        .join(
            EmployeeOperationalAuthorisation,
            (EmployeeOperationalAuthorisation.authorisation_definition_id == AuthorisationDefinition.id)
            & (EmployeeOperationalAuthorisation.company_id == AuthorisationDefinition.company_id),
        )
        .where(
            AuthorisationDefinition.company_id == company_id,
            AuthorisationDefinition.scope_type == "equipment_type",
            AuthorisationDefinition.id.in_(machinery_authorisation_definition_ids),
            EmployeeOperationalAuthorisation.status == "suspended",
            EmployeeOperationalAuthorisation.effective_start_date <= assessment_at.date(),
            or_(
                EmployeeOperationalAuthorisation.expiry_date.is_(None),
                EmployeeOperationalAuthorisation.expiry_date >= assessment_at.date(),
            ),
        )
        .group_by(AuthorisationDefinition.code, AuthorisationDefinition.name)
        .order_by(
            func.count(EmployeeOperationalAuthorisation.id).desc(),
            AuthorisationDefinition.code.asc(),
        )
    ).all()
    suspended_machinery_authorisations = {
        "total": sum(count for _, _, count in suspended_machinery_authorisation_rows),
        "by_authorisation": [
            {
                "authorisation_code": code,
                "authorisation_name": name,
                "count": count,
            }
            for code, name, count in suspended_machinery_authorisation_rows
        ],
    }

    overdue_high_risk_incident_actions = db.scalar(
        select(func.count(SafetyIncidentAction.id))
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < assessment_at,
            SafetyIncident.severity.in_({"high", "critical"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    corrective_action_counts = {
        "outstanding": len(action_rows),
        "open": 0,
        "in_progress": 0,
        "overdue": 0,
        "due_within_7_days": 0,
        "unassigned": 0,
    }
    due_soon_cutoff = assessment_at + timedelta(days=7)
    for action_status, due_at, assigned_to_employee_id in action_rows:
        corrective_action_counts[action_status] += 1
        if due_at < assessment_at:
            corrective_action_counts["overdue"] += 1
        elif due_at <= due_soon_cutoff:
            corrective_action_counts["due_within_7_days"] += 1
        if assigned_to_employee_id is None:
            corrective_action_counts["unassigned"] += 1

    return {
        "total_incidents": sum(status_counts.values()),
        "unresolved_incidents": unresolved_count,
        "critical_unresolved_incidents": critical_unresolved_count,
        "new_reports": status_counts["reported"],
        "acknowledged_incidents": status_counts["acknowledged"],
        "actions_in_progress": status_counts["under_investigation"] + status_counts["action_assigned"],
        "monitoring_incidents": status_counts["monitoring"],
        "resolved_incidents": status_counts["resolved"] + status_counts["closed"],
        "unresolved_aging": aging_counts,
        "oldest_unresolved_age_days": oldest_unresolved_age_days,
        "active_hazards": active_hazards,
        "critical_active_hazards": critical_active_hazards,
        "active_stop_work_actions": active_stop_work_actions,
        "active_operational_restrictions": active_restrictions,
        "high_risk_unresolved_matters": high_risk_unresolved_matters,
        "suspended_machinery_authorisations": suspended_machinery_authorisations,
        "incident_category_trends": incident_category_trends,
        "incident_location_trends": incident_location_trends,
        "corrective_actions": corrective_action_counts,
        "overdue_high_risk_incident_actions": overdue_high_risk_incident_actions,
        "status_counts": status_counts,
    }


@router.get("/{incident_id}", response_model=SafetyIncidentRead)
def get_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return _incident_or_404(db, company_id, incident_id)


@router.post("/{incident_id}/assignment", response_model=SafetyIncidentRead)
def assign_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentAssignment,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Resolved or closed incidents cannot be reassigned.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at)
        .where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        )
        .order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc())
        .limit(1)
    )
    if payload.event_at < max(incident.reported_at, latest_event_at or incident.reported_at):
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    previous_assignee_id = incident.assigned_to_employee_id
    if previous_assignee_id == payload.assigned_to_employee_id:
        raise HTTPException(status_code=409, detail="The incident is already assigned to this employee.")
    incident.assigned_to_employee_id = payload.assigned_to_employee_id
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type="assignment_changed",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_assigned_to_employee_id=previous_assignee_id,
        new_assigned_to_employee_id=payload.assigned_to_employee_id,
        details=payload.details,
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.assignment_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_assigned_to_employee_id": str(previous_assignee_id) if previous_assignee_id else None,
            "new_assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise



@router.post("/{incident_id}/evacuation-activations", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_evacuation_activation(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEvacuationActivationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.event_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Evacuation event cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Evacuation event must not precede the latest incident timeline event.")
    details = "; ".join([
        f"Travel classification: {payload.travel_classification}",
        f"Request/activation status: {payload.activation_status}",
        f"Provider or arrangement: {payload.provider_or_arrangement or 'Not recorded'}",
        f"Service reference: {payload.service_reference or 'Not recorded'}",
        f"Activation confirmation reference: {payload.activation_confirmation_reference or 'Not recorded'}",
        f"Cost treatment: {payload.cost_treatment}",
        f"Cost reference: {payload.cost_reference or 'Not recorded'}",
        f"Details: {payload.details}",
    ])
    event = SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="emergency_evacuation_recorded", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id, details=details,
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_evacuation_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"travel_classification": payload.travel_classification, "activation_status": payload.activation_status, "cost_treatment": payload.cost_treatment, "event_at": payload.event_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/evacuation-activations", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_evacuation_activations(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_evacuation_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-actions", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.action_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Emergency action cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.action_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Emergency action must not precede the latest incident timeline event.")
    detail_parts = [
        f"Action type: {payload.action_type}",
        f"Action taken: {payload.action_taken}",
        f"People affected summary: {payload.people_affected_summary or 'Not recorded'}",
        f"People accounted for: {payload.people_accounted_for_status}",
        f"Responsible management contact: {payload.management_contact or 'Not recorded'}",
        f"Evacuation/assistance/transport arrangements actually undertaken: {payload.arrangement_details or 'Not recorded'}",
        f"Evidence reference: {payload.evidence_reference or 'Not recorded'}",
        f"Follow-up: {payload.follow_up or 'Not recorded'}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_action_recorded",
        event_at=payload.action_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_action_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"action_type": payload.action_type, "people_accounted_for_status": payload.people_accounted_for_status, "action_at": payload.action_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-actions", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_action_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-contact-notifications", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_contact_notification(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyContactNotificationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.notified_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Contact notification cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.notified_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Contact notification must not precede the latest incident timeline event.")
    detail_parts = [
        f"Emergency contact notified: {payload.contact_name}",
        f"Organisation: {payload.organisation or 'Not recorded'}",
        f"Contact reference: {payload.contact_reference or 'Not recorded'}",
        f"Method: {payload.method}",
        f"Outcome: {payload.outcome}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_contact_notified",
        event_at=payload.notified_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_contact_notified",
        entity_type="safety_incident", entity_id=incident_id,
        details={"contact_name": payload.contact_name, "method": payload.method, "outcome": payload.outcome, "notified_at": payload.notified_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-contact-notifications", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_contact_notifications(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_contact_notified",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.get("/{incident_id}/events", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_events(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)
    ).all()



_ALLOWED_TRANSITIONS = {
    "reported": {"acknowledged"},
    "acknowledged": {"under_investigation"},
    "under_investigation": {"action_assigned", "monitoring"},
    "action_assigned": {"under_investigation", "monitoring"},
    "monitoring": {"under_investigation", "resolved"},
    "resolved": {"closed"},
    "closed": {"under_investigation"},
}


@router.post("/{incident_id}/transitions", response_model=SafetyIncidentRead)
def transition_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")

    previous_status = incident.status
    if payload.new_status not in _ALLOWED_TRANSITIONS[previous_status]:
        raise HTTPException(
            status_code=409,
            detail=f"Transition from {previous_status} to {payload.new_status} is not permitted.",
        )
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Transition event cannot precede the incident report.")
    if previous_status != "closed" and payload.reopening_reason is not None:
        raise HTTPException(status_code=422, detail="A reopening reason may only be supplied when reopening a closed incident.")
    if previous_status == "closed":
        if not payload.reopening_reason:
            raise HTTPException(status_code=422, detail="A specific reopening reason is required.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Reopening timestamp cannot precede the latest incident timeline event.")

    if payload.new_status == "resolved":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        conclusion_query = select(SafetyIncidentInvestigationConclusion.id).where(
            SafetyIncidentInvestigationConclusion.company_id == company_id,
            SafetyIncidentInvestigationConclusion.incident_id == incident_id,
        )
        if latest_reopening_at is not None:
            conclusion_query = conclusion_query.where(SafetyIncidentInvestigationConclusion.recorded_at > latest_reopening_at)
        conclusion_id = db.scalar(conclusion_query.order_by(
            SafetyIncidentInvestigationConclusion.recorded_at.desc(),
            SafetyIncidentInvestigationConclusion.id.desc(),
        ).limit(1))
        if conclusion_id is None:
            raise HTTPException(status_code=409, detail="A formal investigation conclusion must be recorded before the incident can be resolved.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Resolution timestamp cannot precede the latest incident timeline event.")
        actions = db.scalars(select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.id)).all()
        for action in actions:
            if action.status != "completed":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} must be completed before the incident can be resolved.")
            latest_verification = db.scalar(select(SafetyIncidentActionVerification).where(
                SafetyIncidentActionVerification.company_id == company_id,
                SafetyIncidentActionVerification.incident_id == incident_id,
                SafetyIncidentActionVerification.action_id == action.id,
            ).order_by(SafetyIncidentActionVerification.verified_at.desc(), SafetyIncidentActionVerification.id.desc()).limit(1))
            if latest_verification is None or latest_verification.outcome != "effective":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} requires a latest independent effectiveness verification with outcome effective before the incident can be resolved.")
        incident.resolved_at = payload.event_at
        incident.resolution_notes = payload.resolution_notes
        event_type = "resolved"
    elif payload.new_status == "closed":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        closure_review = db.scalar(select(SafetyIncidentClosureReview.id).where(
            SafetyIncidentClosureReview.company_id == company_id,
            SafetyIncidentClosureReview.incident_id == incident_id,
            *([SafetyIncidentClosureReview.reviewed_at > latest_reopening_at] if latest_reopening_at is not None else []),
        ).order_by(SafetyIncidentClosureReview.reviewed_at.desc(), SafetyIncidentClosureReview.id.desc()).limit(1))
        if closure_review is None:
            raise HTTPException(status_code=409, detail="A formal closure review must be recorded before the incident can be closed.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Closure timestamp cannot precede the latest incident timeline event.")
        event_type = "closed"
    elif previous_status == "closed":
        event_type = "reopened"
    elif payload.new_status == "acknowledged":
        event_type = "acknowledged"
    elif payload.new_status == "under_investigation":
        event_type = "investigation_started"
    else:
        event_type = "status_changed"

    incident.status = payload.new_status
    if previous_status == "closed":
        incident.resolved_at = None
        incident.resolution_notes = None
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_status=previous_status,
        new_status=payload.new_status,
        details=(f"{payload.details} Reopening reason: {payload.reopening_reason}" if previous_status == "closed" else payload.details),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.status_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_status": previous_status,
            "new_status": payload.new_status,
            "reopening_reason": payload.reopening_reason if previous_status == "closed" else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions", response_model=SafetyIncidentActionRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be added to a resolved or closed incident.")
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the incident report.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), payload.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the latest incident timeline event.")
    action = SafetyIncidentAction(
        company_id=company_id,
        incident_id=incident_id,
        title=payload.title,
        description=payload.description,
        assigned_to_employee_id=payload.assigned_to_employee_id,
        due_at=payload.due_at,
        status="open",
        created_by_user_id=auth.user.id,
    )
    db.add(action)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="corrective_action_created",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_created",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions", response_model=list[SafetyIncidentActionRead])
def list_safety_incident_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
    ).all()



@router.post("/{incident_id}/actions/{action_id}/progress", response_model=SafetyIncidentActionProgressRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionProgressCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"} or action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Progress can only be recorded for an open action on an unresolved incident.")
    reporter = db.scalar(select(Employee).where(
        Employee.id == payload.reported_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if reporter is None:
        raise HTTPException(status_code=404, detail="Progress-reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.progress_at.date(),
        detail="The progress reporter must be employed on the recorded progress date.",
    )
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.progress_at < action.created_at or (latest_event_at is not None and payload.progress_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Progress timestamp cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionProgressUpdate(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        progress_at=payload.progress_at, progress_summary=payload.progress_summary,
        blockers=payload.blockers, next_steps=payload.next_steps,
        reported_by_employee_id=payload.reported_by_employee_id,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_progress_recorded", event_at=payload.progress_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.progress_summary} (corrective action {action_id}; progress update {record.id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_progress_recorded",
        entity_type="safety_incident_action_progress_update", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "reported_by_employee_id": str(payload.reported_by_employee_id), "has_blockers": bool(payload.blockers)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/progress", response_model=list[SafetyIncidentActionProgressRead])
def list_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionProgressUpdate).where(
        SafetyIncidentActionProgressUpdate.company_id == company_id,
        SafetyIncidentActionProgressUpdate.incident_id == incident_id,
        SafetyIncidentActionProgressUpdate.action_id == action_id,
    ).order_by(SafetyIncidentActionProgressUpdate.progress_at, SafetyIncidentActionProgressUpdate.id)).all()


_ACTION_TRANSITIONS = {
    "open": {"in_progress", "completed", "cancelled"},
    "in_progress": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


@router.post("/{incident_id}/actions/{action_id}/transitions", response_model=SafetyIncidentActionRead)
def transition_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    action_id: UUID,
    payload: SafetyIncidentActionTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.id == action_id,
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).with_for_update()
    )
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    previous_status = action.status
    if payload.new_status not in _ACTION_TRANSITIONS[previous_status]:
        raise HTTPException(status_code=409, detail=f"Corrective action transition from {previous_status} to {payload.new_status} is not permitted.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if payload.event_at < action.created_at or (latest_event_at is not None and payload.event_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede its creation or the latest incident timeline event.")
    action.status = payload.new_status
    if payload.new_status == "cancelled":
        action.cancellation_reason = payload.cancellation_reason
    if payload.new_status == "completed":
        completing_employee = db.scalar(select(Employee).where(
            Employee.id == payload.completed_by_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if completing_employee is None:
            raise HTTPException(status_code=404, detail="Completing employee not found in this company.")
        require_employee_employment_on(
            db, completing_employee, payload.event_at.date(),
            detail="The completing employee must be employed on the recorded completion date.",
        )
        action.completed_at = payload.event_at
        action.completed_by_employee_id = completing_employee.id
        action.completion_notes = payload.completion_notes
        event_type = "corrective_action_completed"
    else:
        event_type = "corrective_action_status_changed"
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title}; {previous_status} -> {payload.new_status})" + (f" Completed by employee: {payload.completed_by_employee_id}" if payload.new_status == "completed" else "") + (f" Cancellation reason: {payload.cancellation_reason}" if payload.new_status == "cancelled" else ""),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_status_changed",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "previous_status": previous_status, "new_status": payload.new_status, "completed_by_employee_id": str(payload.completed_by_employee_id) if payload.new_status == "completed" else None, "cancellation_reason": payload.cancellation_reason if payload.new_status == "cancelled" else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions/{action_id}/assignments", response_model=SafetyIncidentActionAssignmentRead, status_code=status.HTTP_201_CREATED)
def reassign_safety_incident_action(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionAssignmentCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be reassigned on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can be reassigned.")
    if payload.event_at < action.created_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede corrective action creation.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.new_employee_id is not None:
        employee = db.scalar(select(Employee).where(
            Employee.id == payload.new_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if employee is None:
            raise HTTPException(status_code=404, detail="Assignee not found in this company.")
        require_employee_employment_interval(
            db, employee, payload.event_at.date(), action.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    previous_employee_id = action.assigned_to_employee_id
    if previous_employee_id == payload.new_employee_id:
        raise HTTPException(status_code=409, detail="Corrective action is already assigned to that employee.")
    record = SafetyIncidentActionAssignmentEvent(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_employee_id=previous_employee_id, new_employee_id=payload.new_employee_id,
        event_at=payload.event_at, details=payload.details, recorded_by_user_id=auth.user.id,
    )
    action.assigned_to_employee_id = payload.new_employee_id
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_assignment_changed", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action_id}; assigned employee {previous_employee_id} -> {payload.new_employee_id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_reassigned",
        entity_type="safety_incident_action", entity_id=action_id,
        details={"incident_id": str(incident_id), "previous_employee_id": str(previous_employee_id) if previous_employee_id else None, "new_employee_id": str(payload.new_employee_id) if payload.new_employee_id else None},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/assignments", response_model=list[SafetyIncidentActionAssignmentRead])
def list_safety_incident_action_assignments(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionAssignmentEvent).where(
        SafetyIncidentActionAssignmentEvent.company_id == company_id,
        SafetyIncidentActionAssignmentEvent.incident_id == incident_id,
        SafetyIncidentActionAssignmentEvent.action_id == action_id,
    ).order_by(SafetyIncidentActionAssignmentEvent.event_at, SafetyIncidentActionAssignmentEvent.id)).all()



@router.post("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=SafetyIncidentActionDueDateRevisionRead, status_code=status.HTTP_201_CREATED)
def revise_safety_incident_action_due_date(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionDueDateRevisionCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Due dates cannot be revised on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can have their due date revised.")
    if payload.new_due_at == action.due_at:
        raise HTTPException(status_code=409, detail="The revised due date must differ from the current due date.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.revised_at < action.created_at or (latest_event_at is not None and payload.revised_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Due-date revision cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionDueDateRevision(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_due_at=action.due_at, new_due_at=payload.new_due_at,
        revised_at=payload.revised_at, reason=payload.reason,
        recorded_by_user_id=auth.user.id,
    )
    action.due_at = payload.new_due_at
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_due_date_changed", event_at=payload.revised_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.reason} (corrective action {action_id}; due date {record.previous_due_at.isoformat()} -> {record.new_due_at.isoformat()})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_due_date_revised",
        entity_type="safety_incident_action_due_date_revision", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "previous_due_at": record.previous_due_at.isoformat(), "new_due_at": record.new_due_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=list[SafetyIncidentActionDueDateRevisionRead])
def list_safety_incident_action_due_date_revisions(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionDueDateRevision).where(
        SafetyIncidentActionDueDateRevision.company_id == company_id,
        SafetyIncidentActionDueDateRevision.incident_id == incident_id,
        SafetyIncidentActionDueDateRevision.action_id == action_id,
    ).order_by(SafetyIncidentActionDueDateRevision.revised_at, SafetyIncidentActionDueDateRevision.id)).all()



@router.post("/{incident_id}/actions/{action_id}/verifications", response_model=SafetyIncidentActionVerificationRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_verification(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionVerificationCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    AuthorisationDefinition,
    Employee,
    Department,
    EmployeeOperationalAuthorisation,
    MachineryType,
    MachineryTypeAuthorisationRequirement,
    MachineryAsset,
    Project,
    ProjectLocation,
    SafetyIncident,
    SafetyIncidentAction,
    SafetyIncidentActionVerification,
    SafetyIncidentActionAssignmentEvent,
    SafetyIncidentActionDueDateRevision,
    SafetyIncidentActionProgressUpdate,
    SafetyIncidentEvent,
    SafetyIncidentFinding,
    SafetyIncidentFindingReview,
    SafetyIncidentFindingSupersession,
    SafetyIncidentInvestigationConclusion,
    SafetyIncidentClosureReview,
    SafetyHazard,
    SafetyHazardAssignmentEvent,
    SafetyHazardRiskAssessmentEvent,
    AuditLog,
    SafetyStopWorkAction,
    SafetyStopWorkTarget,
    SafetyOperationalRestriction,
    SafetyRestrictionTarget,
)
from app.schemas.safety_incident import (
    SafetyIncidentActionCreate,
    SafetyIncidentActionRead,
    SafetyIncidentActionTransition,
    SafetyIncidentActionVerificationCreate,
    SafetyIncidentActionAssignmentCreate,
    SafetyIncidentActionAssignmentRead,
    SafetyIncidentActionDueDateRevisionCreate,
    SafetyIncidentActionDueDateRevisionRead,
    SafetyIncidentActionProgressCreate,
    SafetyIncidentActionProgressRead,
    SafetyIncidentActionVerificationRead,
    SafetyIncidentAssignment,
    SafetyIncidentCreate,
    SafetyIncidentEventRead,
    SafetyIncidentFindingCreate,
    SafetyIncidentFindingRead,
    SafetyIncidentFindingReviewCreate,
    SafetyIncidentFindingReviewRead,
    SafetyIncidentFindingSupersessionCreate,
    SafetyIncidentFindingSupersessionRead,
    SafetyIncidentInvestigationConclusionCreate,
    SafetyIncidentClosureReviewCreate,
    SafetyIncidentInvestigationConclusionRead,
    SafetyIncidentClosureReviewRead,
    SafetyIncidentEmergencyContactNotificationCreate,
    SafetyIncidentEmergencyActionCreate,
    SafetyIncidentEvacuationActivationCreate,
    SafetyIncidentRead,
    SafetyIncidentTransition,
    SafetyHazardCreate,
    SafetyHazardRead,
    SafetyHazardAssignmentChange,
    SafetyHazardAssignmentRead,
    SafetyHazardRiskAssessmentCreate,
    SafetyHazardRiskAssessmentRead,
    SafetyHazardTransition,
    SafetyHazardStatusChange,
    SafetyHazardStatusHistoryRead,
    SafetyStopWorkActionCreate,
    SafetyStopWorkActionRead,
    SafetyStopWorkResumeCreate,
    SafetyOperationalRestrictionCreate,
    SafetyOperationalRestrictionRead,
    SafetyRestrictionManagementApprovalCreate,
    SafetyRestrictionClearCreate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.safety_event_time import require_safety_event_time_not_future
from app.services.employment_eligibility import (
    require_employee_employment_interval,
    require_employee_employment_on,
)
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/incidents",
    tags=["Safety Incidents"],
)


def _incident_or_404(db: Session, company_id: UUID, incident_id: UUID) -> SafetyIncident:
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    return incident


def _require_company_reference(db: Session, model, record_id: UUID | None, company_id: UUID, label: str) -> None:
    if record_id is None:
        return
    found = db.scalar(
        select(model.id).where(
            model.id == record_id,
            model.company_id == company_id,
        )
    )
    if found is None:
        raise HTTPException(status_code=404, detail=f"{label} not found in this company.")


def _audit(db: Session, auth: CurrentAuth, request: Request, company_id: UUID, incident: SafetyIncident) -> None:
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.created",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "severity": incident.severity,
            "status": incident.status,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.get("", response_model=list[SafetyIncidentRead])
def list_safety_incidents(
    company_id: UUID,
    incident_status: str | None = Query(default=None, alias="status", pattern="^(reported|acknowledged|under_investigation|action_assigned|monitoring|resolved|closed)$"),
    severity: str | None = Query(default=None, pattern="^(critical|high|moderate|low)$"),
    machinery_asset_id: UUID | None = None,
    category: str | None = Query(default=None, min_length=1, max_length=60),
    reported_by_employee_id: UUID | None = None,
    assigned_to_employee_id: UUID | None = None,
    search_term: str | None = Query(default=None, alias="search", min_length=2, max_length=100),
    occurred_from: datetime | None = Query(default=None),
    occurred_to: datetime | None = Query(default=None),
    reported_from: datetime | None = Query(default=None),
    reported_to: datetime | None = Query(default=None),
    sort_by: str = Query(default="occurred_at", pattern="^(occurred_at|reported_at|severity|status|category|incident_code)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    response: Response = None,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    for label, value in (
        ("occurred_from", occurred_from), ("occurred_to", occurred_to),
        ("reported_from", reported_from), ("reported_to", reported_to),
    ):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise HTTPException(status_code=422, detail=f"{label} must include a timezone.")
    if occurred_from is not None and occurred_to is not None and occurred_from > occurred_to:
        raise HTTPException(status_code=422, detail="Occurrence date range is invalid.")
    if reported_from is not None and reported_to is not None and reported_from > reported_to:
        raise HTTPException(status_code=422, detail="Report date range is invalid.")
    statement = select(SafetyIncident).where(SafetyIncident.company_id == company_id)
    if occurred_from is not None:
        statement = statement.where(SafetyIncident.occurred_at >= occurred_from)
    if occurred_to is not None:
        statement = statement.where(SafetyIncident.occurred_at <= occurred_to)
    if reported_from is not None:
        statement = statement.where(SafetyIncident.reported_at >= reported_from)
    if reported_to is not None:
        statement = statement.where(SafetyIncident.reported_at <= reported_to)
    if incident_status is not None:
        statement = statement.where(SafetyIncident.status == incident_status)
    if severity is not None:
        statement = statement.where(SafetyIncident.severity == severity)
    if machinery_asset_id is not None:
        statement = statement.where(SafetyIncident.machinery_asset_id == machinery_asset_id)
    if category is not None:
        statement = statement.where(SafetyIncident.category == category.strip())
    if reported_by_employee_id is not None:
        statement = statement.where(SafetyIncident.reported_by_employee_id == reported_by_employee_id)
    if assigned_to_employee_id is not None:
        statement = statement.where(SafetyIncident.assigned_to_employee_id == assigned_to_employee_id)
    if search_term is not None:
        normalized_search = search_term.strip()
        if len(normalized_search) < 2:
            raise HTTPException(status_code=422, detail="search must contain at least 2 non-whitespace characters.")
        escaped_search = normalized_search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped_search}%"
        statement = statement.where(or_(
            SafetyIncident.incident_code.ilike(pattern, escape="\\"),
            SafetyIncident.description.ilike(pattern, escape="\\"),
        ))
    total_count = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery())) or 0
    response.headers["X-Total-Count"] = str(total_count)
    response.headers["X-Page-Limit"] = str(limit)
    response.headers["X-Page-Offset"] = str(offset)
    sort_columns = {
        "occurred_at": SafetyIncident.occurred_at,
        "reported_at": SafetyIncident.reported_at,
        "severity": SafetyIncident.severity,
        "status": SafetyIncident.status,
        "category": SafetyIncident.category,
        "incident_code": SafetyIncident.incident_code,
    }
    sort_column = sort_columns[sort_by]
    sort_expression = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    return db.scalars(
        statement.order_by(sort_expression, SafetyIncident.id.asc())
        .offset(offset)
        .limit(limit)
    ).all()


@router.post("", response_model=SafetyIncidentRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident(
    company_id: UUID,
    payload: SafetyIncidentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    employee_ids = {payload.reported_by_employee_id}
    if payload.assigned_to_employee_id is not None:
        employee_ids.add(payload.assigned_to_employee_id)
    locked_employees = db.scalars(
        select(Employee)
        .where(Employee.company_id == company_id, Employee.id.in_(employee_ids))
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    employees_by_id = {employee.id: employee for employee in locked_employees}
    reporter = employees_by_id.get(payload.reported_by_employee_id)
    if reporter is None:
        raise HTTPException(status_code=404, detail="Reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.reported_at.date(),
        detail="The reporting employee must be employed on the recorded report date.",
    )
    if payload.assigned_to_employee_id is not None:
        assignee = employees_by_id.get(payload.assigned_to_employee_id)
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.reported_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    _require_company_reference(db, MachineryAsset, payload.machinery_asset_id, company_id, "Machinery asset")
    _require_company_reference(db, Project, payload.project_id, company_id, "Project")
    _require_company_reference(db, ProjectLocation, payload.project_location_id, company_id, "Project location")

    incident = SafetyIncident(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        status="reported",
        **payload.model_dump(),
    )
    db.add(incident)
    try:
        db.flush()
        db.add(SafetyIncidentEvent(
            company_id=company_id,
            incident_id=incident.id,
            event_type="reported",
            event_at=incident.reported_at,
            recorded_by_user_id=auth.user.id,
            new_status="reported",
            details="Initial incident report recorded.",
        ))
        _audit(db, auth, request, company_id, incident)
        db.commit()
        db.refresh(incident)
        return incident
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An incident with this code already exists.")
    except Exception:
        db.rollback()
        raise


@router.get("/corrective-actions/overdue", response_model=list[SafetyIncidentActionRead])
def list_overdue_safety_corrective_actions(
    company_id: UUID,
    as_of: datetime | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    if as_of is not None and (as_of.tzinfo is None or as_of.utcoffset() is None):
        raise HTTPException(status_code=422, detail="The overdue assessment timestamp must include a timezone.")
    cutoff = as_of or datetime.now(timezone.utc)
    statement = (
        select(SafetyIncidentAction)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < cutoff,
            SafetyIncident.status.not_in({"resolved", "closed"}),
        )
        .order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
        .offset(offset)
        .limit(limit)
    )
    return db.scalars(statement).all()


@router.get("/dashboard/summary")
def get_safety_incident_dashboard_summary(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    known_statuses = (
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring", "resolved", "closed",
    )
    grouped_counts = db.execute(
        select(SafetyIncident.status, func.count(SafetyIncident.id))
        .where(SafetyIncident.company_id == company_id)
        .group_by(SafetyIncident.status)
    ).all()
    status_counts = {incident_status: 0 for incident_status in known_statuses}
    for incident_status, count in grouped_counts:
        status_counts[incident_status] = count

    unresolved_statuses = {
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring",
    }
    unresolved_count = sum(status_counts[value] for value in unresolved_statuses)
    assessment_at = datetime.now(timezone.utc)
    category_window_start = assessment_at - timedelta(days=30)
    category_rows = db.execute(
        select(SafetyIncident.category, func.count(SafetyIncident.id))
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(SafetyIncident.category)
        .order_by(func.count(SafetyIncident.id).desc(), SafetyIncident.category.asc())
    ).all()
    location_rows = db.execute(
        select(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
            func.count(SafetyIncident.id),
        )
        .outerjoin(
            ProjectLocation,
            (ProjectLocation.id == SafetyIncident.project_location_id)
            & (ProjectLocation.company_id == SafetyIncident.company_id),
        )
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
        )
        .order_by(func.count(SafetyIncident.id).desc(), ProjectLocation.name.asc().nulls_last())
    ).all()
    incident_location_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, _, _, count in location_rows),
        "by_location": [
            {
                "location_id": str(location_id) if location_id else None,
                "location_code": code,
                "location_name": name or "Location not recorded",
                "count": count,
            }
            for location_id, code, name, count in location_rows
        ],
    }
    incident_category_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, count in category_rows),
        "by_category": [
            {"category": category, "count": count}
            for category, count in category_rows
        ],
    }
    unresolved_reported_at = db.scalars(
        select(SafetyIncident.reported_at).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    aging_counts = {
        "under_1_day": 0,
        "1_to_7_days": 0,
        "7_to_30_days": 0,
        "30_days_or_more": 0,
    }
    oldest_unresolved_age_days = None
    for reported_at in unresolved_reported_at:
        age_seconds = max(0, (assessment_at - reported_at).total_seconds())
        age_days = int(age_seconds // 86400)
        oldest_unresolved_age_days = max(oldest_unresolved_age_days or 0, age_days)
        if age_seconds < 86400:
            aging_counts["under_1_day"] += 1
        elif age_seconds < 7 * 86400:
            aging_counts["1_to_7_days"] += 1
        elif age_seconds < 30 * 86400:
            aging_counts["7_to_30_days"] += 1
        else:
            aging_counts["30_days_or_more"] += 1
    critical_unresolved_count = db.scalar(
        select(func.count(SafetyIncident.id)).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.severity == "critical",
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    action_rows = db.execute(
        select(SafetyIncidentAction.status, SafetyIncidentAction.due_at, SafetyIncidentAction.assigned_to_employee_id)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    active_hazard_statuses = {"reported", "acknowledged", "immediate_action", "under_assessment", "action_assigned", "monitoring"}
    active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    critical_active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.severity == "critical",
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    active_stop_work_actions = db.scalar(
        select(func.count(SafetyStopWorkAction.id)).where(
            SafetyStopWorkAction.company_id == company_id,
            SafetyStopWorkAction.status.in_({"active", "review_pending"}),
        )
    ) or 0
    active_restrictions = db.scalar(
        select(func.count(SafetyOperationalRestriction.id)).where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
        )
    ) or 0

    high_risk_unresolved_matters = {
        "incidents": db.scalar(
            select(func.count(SafetyIncident.id)).where(
                SafetyIncident.company_id == company_id,
                SafetyIncident.severity.in_({"critical", "high"}),
                SafetyIncident.status.in_(unresolved_statuses),
            )
        ) or 0,
        "hazards": db.scalar(
            select(func.count(SafetyHazard.id)).where(
                SafetyHazard.company_id == company_id,
                SafetyHazard.severity.in_({"critical", "high"}),
                SafetyHazard.status.in_(active_hazard_statuses),
            )
        ) or 0,
        "operational_restrictions": db.scalar(
            select(func.count(SafetyOperationalRestriction.id)).where(
                SafetyOperationalRestriction.company_id == company_id,
                SafetyOperationalRestriction.severity.in_({"critical", "high"}),
                SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
            )
        ) or 0,
    }

    machinery_authorisation_definition_ids = select(
        MachineryTypeAuthorisationRequirement.authorisation_definition_id
    ).join(
        MachineryType,
        (MachineryType.id == MachineryTypeAuthorisationRequirement.machinery_type_id)
        & (MachineryType.company_id == MachineryTypeAuthorisationRequirement.company_id),
    ).where(
        MachineryTypeAuthorisationRequirement.company_id == company_id,
        MachineryTypeAuthorisationRequirement.is_required.is_(True),
        MachineryType.requires_operator_authorisation.is_(True),
        MachineryType.is_active.is_(True),
    )
    suspended_machinery_authorisation_rows = db.execute(
        select(
            AuthorisationDefinition.code,
            AuthorisationDefinition.name,
            func.count(EmployeeOperationalAuthorisation.id),
        )
        .join(
            EmployeeOperationalAuthorisation,
            (EmployeeOperationalAuthorisation.authorisation_definition_id == AuthorisationDefinition.id)
            & (EmployeeOperationalAuthorisation.company_id == AuthorisationDefinition.company_id),
        )
        .where(
            AuthorisationDefinition.company_id == company_id,
            AuthorisationDefinition.scope_type == "equipment_type",
            AuthorisationDefinition.id.in_(machinery_authorisation_definition_ids),
            EmployeeOperationalAuthorisation.status == "suspended",
            EmployeeOperationalAuthorisation.effective_start_date <= assessment_at.date(),
            or_(
                EmployeeOperationalAuthorisation.expiry_date.is_(None),
                EmployeeOperationalAuthorisation.expiry_date >= assessment_at.date(),
            ),
        )
        .group_by(AuthorisationDefinition.code, AuthorisationDefinition.name)
        .order_by(
            func.count(EmployeeOperationalAuthorisation.id).desc(),
            AuthorisationDefinition.code.asc(),
        )
    ).all()
    suspended_machinery_authorisations = {
        "total": sum(count for _, _, count in suspended_machinery_authorisation_rows),
        "by_authorisation": [
            {
                "authorisation_code": code,
                "authorisation_name": name,
                "count": count,
            }
            for code, name, count in suspended_machinery_authorisation_rows
        ],
    }

    overdue_high_risk_incident_actions = db.scalar(
        select(func.count(SafetyIncidentAction.id))
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < assessment_at,
            SafetyIncident.severity.in_({"high", "critical"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    corrective_action_counts = {
        "outstanding": len(action_rows),
        "open": 0,
        "in_progress": 0,
        "overdue": 0,
        "due_within_7_days": 0,
        "unassigned": 0,
    }
    due_soon_cutoff = assessment_at + timedelta(days=7)
    for action_status, due_at, assigned_to_employee_id in action_rows:
        corrective_action_counts[action_status] += 1
        if due_at < assessment_at:
            corrective_action_counts["overdue"] += 1
        elif due_at <= due_soon_cutoff:
            corrective_action_counts["due_within_7_days"] += 1
        if assigned_to_employee_id is None:
            corrective_action_counts["unassigned"] += 1

    return {
        "total_incidents": sum(status_counts.values()),
        "unresolved_incidents": unresolved_count,
        "critical_unresolved_incidents": critical_unresolved_count,
        "new_reports": status_counts["reported"],
        "acknowledged_incidents": status_counts["acknowledged"],
        "actions_in_progress": status_counts["under_investigation"] + status_counts["action_assigned"],
        "monitoring_incidents": status_counts["monitoring"],
        "resolved_incidents": status_counts["resolved"] + status_counts["closed"],
        "unresolved_aging": aging_counts,
        "oldest_unresolved_age_days": oldest_unresolved_age_days,
        "active_hazards": active_hazards,
        "critical_active_hazards": critical_active_hazards,
        "active_stop_work_actions": active_stop_work_actions,
        "active_operational_restrictions": active_restrictions,
        "high_risk_unresolved_matters": high_risk_unresolved_matters,
        "suspended_machinery_authorisations": suspended_machinery_authorisations,
        "incident_category_trends": incident_category_trends,
        "incident_location_trends": incident_location_trends,
        "corrective_actions": corrective_action_counts,
        "overdue_high_risk_incident_actions": overdue_high_risk_incident_actions,
        "status_counts": status_counts,
    }


@router.get("/{incident_id}", response_model=SafetyIncidentRead)
def get_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return _incident_or_404(db, company_id, incident_id)


@router.post("/{incident_id}/assignment", response_model=SafetyIncidentRead)
def assign_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentAssignment,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Resolved or closed incidents cannot be reassigned.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at)
        .where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        )
        .order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc())
        .limit(1)
    )
    if payload.event_at < max(incident.reported_at, latest_event_at or incident.reported_at):
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    previous_assignee_id = incident.assigned_to_employee_id
    if previous_assignee_id == payload.assigned_to_employee_id:
        raise HTTPException(status_code=409, detail="The incident is already assigned to this employee.")
    incident.assigned_to_employee_id = payload.assigned_to_employee_id
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type="assignment_changed",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_assigned_to_employee_id=previous_assignee_id,
        new_assigned_to_employee_id=payload.assigned_to_employee_id,
        details=payload.details,
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.assignment_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_assigned_to_employee_id": str(previous_assignee_id) if previous_assignee_id else None,
            "new_assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise



@router.post("/{incident_id}/evacuation-activations", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_evacuation_activation(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEvacuationActivationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.event_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Evacuation event cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Evacuation event must not precede the latest incident timeline event.")
    details = "; ".join([
        f"Travel classification: {payload.travel_classification}",
        f"Request/activation status: {payload.activation_status}",
        f"Provider or arrangement: {payload.provider_or_arrangement or 'Not recorded'}",
        f"Service reference: {payload.service_reference or 'Not recorded'}",
        f"Activation confirmation reference: {payload.activation_confirmation_reference or 'Not recorded'}",
        f"Cost treatment: {payload.cost_treatment}",
        f"Cost reference: {payload.cost_reference or 'Not recorded'}",
        f"Details: {payload.details}",
    ])
    event = SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="emergency_evacuation_recorded", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id, details=details,
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_evacuation_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"travel_classification": payload.travel_classification, "activation_status": payload.activation_status, "cost_treatment": payload.cost_treatment, "event_at": payload.event_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/evacuation-activations", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_evacuation_activations(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_evacuation_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-actions", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.action_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Emergency action cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.action_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Emergency action must not precede the latest incident timeline event.")
    detail_parts = [
        f"Action type: {payload.action_type}",
        f"Action taken: {payload.action_taken}",
        f"People affected summary: {payload.people_affected_summary or 'Not recorded'}",
        f"People accounted for: {payload.people_accounted_for_status}",
        f"Responsible management contact: {payload.management_contact or 'Not recorded'}",
        f"Evacuation/assistance/transport arrangements actually undertaken: {payload.arrangement_details or 'Not recorded'}",
        f"Evidence reference: {payload.evidence_reference or 'Not recorded'}",
        f"Follow-up: {payload.follow_up or 'Not recorded'}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_action_recorded",
        event_at=payload.action_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_action_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"action_type": payload.action_type, "people_accounted_for_status": payload.people_accounted_for_status, "action_at": payload.action_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-actions", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_action_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-contact-notifications", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_contact_notification(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyContactNotificationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.notified_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Contact notification cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.notified_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Contact notification must not precede the latest incident timeline event.")
    detail_parts = [
        f"Emergency contact notified: {payload.contact_name}",
        f"Organisation: {payload.organisation or 'Not recorded'}",
        f"Contact reference: {payload.contact_reference or 'Not recorded'}",
        f"Method: {payload.method}",
        f"Outcome: {payload.outcome}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_contact_notified",
        event_at=payload.notified_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_contact_notified",
        entity_type="safety_incident", entity_id=incident_id,
        details={"contact_name": payload.contact_name, "method": payload.method, "outcome": payload.outcome, "notified_at": payload.notified_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-contact-notifications", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_contact_notifications(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_contact_notified",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.get("/{incident_id}/events", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_events(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)
    ).all()



_ALLOWED_TRANSITIONS = {
    "reported": {"acknowledged"},
    "acknowledged": {"under_investigation"},
    "under_investigation": {"action_assigned", "monitoring"},
    "action_assigned": {"under_investigation", "monitoring"},
    "monitoring": {"under_investigation", "resolved"},
    "resolved": {"closed"},
    "closed": {"under_investigation"},
}


@router.post("/{incident_id}/transitions", response_model=SafetyIncidentRead)
def transition_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")

    previous_status = incident.status
    if payload.new_status not in _ALLOWED_TRANSITIONS[previous_status]:
        raise HTTPException(
            status_code=409,
            detail=f"Transition from {previous_status} to {payload.new_status} is not permitted.",
        )
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Transition event cannot precede the incident report.")
    if previous_status != "closed" and payload.reopening_reason is not None:
        raise HTTPException(status_code=422, detail="A reopening reason may only be supplied when reopening a closed incident.")
    if previous_status == "closed":
        if not payload.reopening_reason:
            raise HTTPException(status_code=422, detail="A specific reopening reason is required.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Reopening timestamp cannot precede the latest incident timeline event.")

    if payload.new_status == "resolved":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        conclusion_query = select(SafetyIncidentInvestigationConclusion.id).where(
            SafetyIncidentInvestigationConclusion.company_id == company_id,
            SafetyIncidentInvestigationConclusion.incident_id == incident_id,
        )
        if latest_reopening_at is not None:
            conclusion_query = conclusion_query.where(SafetyIncidentInvestigationConclusion.recorded_at > latest_reopening_at)
        conclusion_id = db.scalar(conclusion_query.order_by(
            SafetyIncidentInvestigationConclusion.recorded_at.desc(),
            SafetyIncidentInvestigationConclusion.id.desc(),
        ).limit(1))
        if conclusion_id is None:
            raise HTTPException(status_code=409, detail="A formal investigation conclusion must be recorded before the incident can be resolved.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Resolution timestamp cannot precede the latest incident timeline event.")
        actions = db.scalars(select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.id)).all()
        for action in actions:
            if action.status != "completed":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} must be completed before the incident can be resolved.")
            latest_verification = db.scalar(select(SafetyIncidentActionVerification).where(
                SafetyIncidentActionVerification.company_id == company_id,
                SafetyIncidentActionVerification.incident_id == incident_id,
                SafetyIncidentActionVerification.action_id == action.id,
            ).order_by(SafetyIncidentActionVerification.verified_at.desc(), SafetyIncidentActionVerification.id.desc()).limit(1))
            if latest_verification is None or latest_verification.outcome != "effective":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} requires a latest independent effectiveness verification with outcome effective before the incident can be resolved.")
        incident.resolved_at = payload.event_at
        incident.resolution_notes = payload.resolution_notes
        event_type = "resolved"
    elif payload.new_status == "closed":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        closure_review = db.scalar(select(SafetyIncidentClosureReview.id).where(
            SafetyIncidentClosureReview.company_id == company_id,
            SafetyIncidentClosureReview.incident_id == incident_id,
            *([SafetyIncidentClosureReview.reviewed_at > latest_reopening_at] if latest_reopening_at is not None else []),
        ).order_by(SafetyIncidentClosureReview.reviewed_at.desc(), SafetyIncidentClosureReview.id.desc()).limit(1))
        if closure_review is None:
            raise HTTPException(status_code=409, detail="A formal closure review must be recorded before the incident can be closed.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Closure timestamp cannot precede the latest incident timeline event.")
        event_type = "closed"
    elif previous_status == "closed":
        event_type = "reopened"
    elif payload.new_status == "acknowledged":
        event_type = "acknowledged"
    elif payload.new_status == "under_investigation":
        event_type = "investigation_started"
    else:
        event_type = "status_changed"

    incident.status = payload.new_status
    if previous_status == "closed":
        incident.resolved_at = None
        incident.resolution_notes = None
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_status=previous_status,
        new_status=payload.new_status,
        details=(f"{payload.details} Reopening reason: {payload.reopening_reason}" if previous_status == "closed" else payload.details),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.status_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_status": previous_status,
            "new_status": payload.new_status,
            "reopening_reason": payload.reopening_reason if previous_status == "closed" else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions", response_model=SafetyIncidentActionRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be added to a resolved or closed incident.")
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the incident report.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), payload.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the latest incident timeline event.")
    action = SafetyIncidentAction(
        company_id=company_id,
        incident_id=incident_id,
        title=payload.title,
        description=payload.description,
        assigned_to_employee_id=payload.assigned_to_employee_id,
        due_at=payload.due_at,
        status="open",
        created_by_user_id=auth.user.id,
    )
    db.add(action)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="corrective_action_created",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_created",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions", response_model=list[SafetyIncidentActionRead])
def list_safety_incident_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
    ).all()



@router.post("/{incident_id}/actions/{action_id}/progress", response_model=SafetyIncidentActionProgressRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionProgressCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"} or action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Progress can only be recorded for an open action on an unresolved incident.")
    reporter = db.scalar(select(Employee).where(
        Employee.id == payload.reported_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if reporter is None:
        raise HTTPException(status_code=404, detail="Progress-reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.progress_at.date(),
        detail="The progress reporter must be employed on the recorded progress date.",
    )
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.progress_at < action.created_at or (latest_event_at is not None and payload.progress_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Progress timestamp cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionProgressUpdate(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        progress_at=payload.progress_at, progress_summary=payload.progress_summary,
        blockers=payload.blockers, next_steps=payload.next_steps,
        reported_by_employee_id=payload.reported_by_employee_id,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_progress_recorded", event_at=payload.progress_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.progress_summary} (corrective action {action_id}; progress update {record.id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_progress_recorded",
        entity_type="safety_incident_action_progress_update", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "reported_by_employee_id": str(payload.reported_by_employee_id), "has_blockers": bool(payload.blockers)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/progress", response_model=list[SafetyIncidentActionProgressRead])
def list_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionProgressUpdate).where(
        SafetyIncidentActionProgressUpdate.company_id == company_id,
        SafetyIncidentActionProgressUpdate.incident_id == incident_id,
        SafetyIncidentActionProgressUpdate.action_id == action_id,
    ).order_by(SafetyIncidentActionProgressUpdate.progress_at, SafetyIncidentActionProgressUpdate.id)).all()


_ACTION_TRANSITIONS = {
    "open": {"in_progress", "completed", "cancelled"},
    "in_progress": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


@router.post("/{incident_id}/actions/{action_id}/transitions", response_model=SafetyIncidentActionRead)
def transition_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    action_id: UUID,
    payload: SafetyIncidentActionTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.id == action_id,
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).with_for_update()
    )
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    previous_status = action.status
    if payload.new_status not in _ACTION_TRANSITIONS[previous_status]:
        raise HTTPException(status_code=409, detail=f"Corrective action transition from {previous_status} to {payload.new_status} is not permitted.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if payload.event_at < action.created_at or (latest_event_at is not None and payload.event_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede its creation or the latest incident timeline event.")
    action.status = payload.new_status
    if payload.new_status == "cancelled":
        action.cancellation_reason = payload.cancellation_reason
    if payload.new_status == "completed":
        completing_employee = db.scalar(select(Employee).where(
            Employee.id == payload.completed_by_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if completing_employee is None:
            raise HTTPException(status_code=404, detail="Completing employee not found in this company.")
        require_employee_employment_on(
            db, completing_employee, payload.event_at.date(),
            detail="The completing employee must be employed on the recorded completion date.",
        )
        action.completed_at = payload.event_at
        action.completed_by_employee_id = completing_employee.id
        action.completion_notes = payload.completion_notes
        event_type = "corrective_action_completed"
    else:
        event_type = "corrective_action_status_changed"
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title}; {previous_status} -> {payload.new_status})" + (f" Completed by employee: {payload.completed_by_employee_id}" if payload.new_status == "completed" else "") + (f" Cancellation reason: {payload.cancellation_reason}" if payload.new_status == "cancelled" else ""),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_status_changed",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "previous_status": previous_status, "new_status": payload.new_status, "completed_by_employee_id": str(payload.completed_by_employee_id) if payload.new_status == "completed" else None, "cancellation_reason": payload.cancellation_reason if payload.new_status == "cancelled" else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions/{action_id}/assignments", response_model=SafetyIncidentActionAssignmentRead, status_code=status.HTTP_201_CREATED)
def reassign_safety_incident_action(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionAssignmentCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be reassigned on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can be reassigned.")
    if payload.event_at < action.created_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede corrective action creation.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.new_employee_id is not None:
        employee = db.scalar(select(Employee).where(
            Employee.id == payload.new_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if employee is None:
            raise HTTPException(status_code=404, detail="Assignee not found in this company.")
        require_employee_employment_interval(
            db, employee, payload.event_at.date(), action.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    previous_employee_id = action.assigned_to_employee_id
    if previous_employee_id == payload.new_employee_id:
        raise HTTPException(status_code=409, detail="Corrective action is already assigned to that employee.")
    record = SafetyIncidentActionAssignmentEvent(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_employee_id=previous_employee_id, new_employee_id=payload.new_employee_id,
        event_at=payload.event_at, details=payload.details, recorded_by_user_id=auth.user.id,
    )
    action.assigned_to_employee_id = payload.new_employee_id
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_assignment_changed", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action_id}; assigned employee {previous_employee_id} -> {payload.new_employee_id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_reassigned",
        entity_type="safety_incident_action", entity_id=action_id,
        details={"incident_id": str(incident_id), "previous_employee_id": str(previous_employee_id) if previous_employee_id else None, "new_employee_id": str(payload.new_employee_id) if payload.new_employee_id else None},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/assignments", response_model=list[SafetyIncidentActionAssignmentRead])
def list_safety_incident_action_assignments(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionAssignmentEvent).where(
        SafetyIncidentActionAssignmentEvent.company_id == company_id,
        SafetyIncidentActionAssignmentEvent.incident_id == incident_id,
        SafetyIncidentActionAssignmentEvent.action_id == action_id,
    ).order_by(SafetyIncidentActionAssignmentEvent.event_at, SafetyIncidentActionAssignmentEvent.id)).all()



@router.post("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=SafetyIncidentActionDueDateRevisionRead, status_code=status.HTTP_201_CREATED)
def revise_safety_incident_action_due_date(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionDueDateRevisionCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Due dates cannot be revised on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can have their due date revised.")
    if payload.new_due_at == action.due_at:
        raise HTTPException(status_code=409, detail="The revised due date must differ from the current due date.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.revised_at < action.created_at or (latest_event_at is not None and payload.revised_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Due-date revision cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionDueDateRevision(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_due_at=action.due_at, new_due_at=payload.new_due_at,
        revised_at=payload.revised_at, reason=payload.reason,
        recorded_by_user_id=auth.user.id,
    )
    action.due_at = payload.new_due_at
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_due_date_changed", event_at=payload.revised_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.reason} (corrective action {action_id}; due date {record.previous_due_at.isoformat()} -> {record.new_due_at.isoformat()})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_due_date_revised",
        entity_type="safety_incident_action_due_date_revision", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "previous_due_at": record.previous_due_at.isoformat(), "new_due_at": record.new_due_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=list[SafetyIncidentActionDueDateRevisionRead])
def list_safety_incident_action_due_date_revisions(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionDueDateRevision).where(
        SafetyIncidentActionDueDateRevision.company_id == company_id,
        SafetyIncidentActionDueDateRevision.incident_id == incident_id,
        SafetyIncidentActionDueDateRevision.action_id == action_id,
    ).order_by(SafetyIncidentActionDueDateRevision.revised_at, SafetyIncidentActionDueDateRevision.id)).all()



@router.post("/{incident_id}/actions/{action_id}/verifications", response_model=SafetyIncidentActionVerificationRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_verification(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionVerificationCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.verified_at, label="Corrective-action verification timestamp"
    )
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if action.status != "completed" or action.completed_at is None:
        raise HTTPException(status_code=409, detail="Corrective action effectiveness can only be verified after completion.")
    if payload.verified_at <= action.completed_at:
        raise HTTPException(status_code=422, detail="Effectiveness verification must occur after action completion.")
    verifier = db.scalar(select(Employee).where(
        Employee.id == payload.verified_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if verifier is None:
        raise HTTPException(status_code=404, detail="Verification employee not found in this company.")
    require_employee_employment_on(
        db, verifier, payload.verified_at.date(),
        detail="The verifier must be employed on the recorded verification date.",
    )
    if action.assigned_to_employee_id == payload.verified_by_employee_id:
        raise HTTPException(status_code=409, detail="The corrective action assignee cannot independently verify its effectiveness.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.verified_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Verification cannot precede the latest incident timeline event.")
    record = SafetyIncidentActionVerification(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        outcome=payload.outcome, notes=payload.notes, verified_at=payload.verified_at,
        verified_by_employee_id=payload.verified_by_employee_id,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_verification_recorded", event_at=payload.verified_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action_id}; effectiveness: {payload.outcome}; verification {record.id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_effectiveness_verified",
        entity_type="safety_incident_action_verification", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "outcome": payload.outcome, "verified_by_employee_id": str(payload.verified_by_employee_id)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/verifications", response_model=list[SafetyIncidentActionVerificationRead])
def list_safety_incident_action_verifications(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionVerification).where(
        SafetyIncidentActionVerification.company_id == company_id,
        SafetyIncidentActionVerification.incident_id == incident_id,
        SafetyIncidentActionVerification.action_id == action_id,
    ).order_by(SafetyIncidentActionVerification.verified_at, SafetyIncidentActionVerification.id)).all()


@router.post("/{incident_id}/findings", response_model=SafetyIncidentFindingRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_finding(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentFindingCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status not in {"under_investigation", "action_assigned", "monitoring"}:
        raise HTTPException(status_code=409, detail="Investigation findings can only be recorded while the incident is under investigation or monitoring.")
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Finding event cannot precede the incident report.")
    if payload.observed_at is not None and payload.observed_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Finding observation cannot precede the incident occurrence.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Finding event cannot precede the latest incident timeline event.")
    finding = SafetyIncidentFinding(
        company_id=company_id,
        incident_id=incident_id,
        finding_type=payload.finding_type,
        statement=payload.statement,
        source_person=payload.source_person,
        observed_at=payload.observed_at,
        recorded_by_user_id=auth.user.id,
    )
    db.add(finding)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="finding_recorded",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (finding {finding.id}: {payload.finding_type})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.investigation_finding_recorded",
        entity_type="safety_incident_finding",
        entity_id=finding.id,
        details={"incident_id": str(incident_id), "finding_type": payload.finding_type},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(finding)
        return finding
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/findings", response_model=list[SafetyIncidentFindingRead])
def list_safety_incident_findings(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentFinding).where(
            SafetyIncidentFinding.company_id == company_id,
            SafetyIncidentFinding.incident_id == incident_id,
        ).order_by(SafetyIncidentFinding.recorded_at, SafetyIncidentFinding.id)
    ).all()



@router.post("/{incident_id}/findings/{finding_id}/reviews", response_model=SafetyIncidentFindingReviewRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_finding_review(
    company_id: UUID,
    incident_id: UUID,
    finding_id: UUID,
    payload: SafetyIncidentFindingReviewCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Investigation finding review timestamp"
    )
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status not in {"under_investigation", "action_assigned", "monitoring"}:
        raise HTTPException(status_code=409, detail="Finding reviews can only be recorded while the incident is under investigation or monitoring.")
    finding = db.scalar(
        select(SafetyIncidentFinding).where(
            SafetyIncidentFinding.id == finding_id,
            SafetyIncidentFinding.company_id == company_id,
            SafetyIncidentFinding.incident_id == incident_id,
        )
    )
    if finding is None:
        raise HTTPException(status_code=404, detail="Investigation finding not found.")
    if payload.event_at < finding.recorded_at:
        raise HTTPException(status_code=422, detail="Finding review cannot precede the original finding.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Finding review cannot precede the latest incident timeline event.")
    review = SafetyIncidentFindingReview(
        company_id=company_id,
        incident_id=incident_id,
        finding_id=finding_id,
        review_outcome=payload.review_outcome,
        review_notes=payload.review_notes,
        reviewed_by_user_id=auth.user.id,
    )
    db.add(review)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="finding_review_recorded",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (finding {finding_id}; review {review.id}: {payload.review_outcome})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.investigation_finding_reviewed",
        entity_type="safety_incident_finding_review",
        entity_id=review.id,
        details={"incident_id": str(incident_id), "finding_id": str(finding_id), "review_outcome": payload.review_outcome},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(review)
        return review
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/findings/{finding_id}/reviews", response_model=list[SafetyIncidentFindingReviewRead])
def list_safety_incident_finding_reviews(
    company_id: UUID,
    incident_id: UUID,
    finding_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    finding = db.scalar(
        select(SafetyIncidentFinding.id).where(
            SafetyIncidentFinding.id == finding_id,
            SafetyIncidentFinding.company_id == company_id,
            SafetyIncidentFinding.incident_id == incident_id,
        )
    )
    if finding is None:
        raise HTTPException(status_code=404, detail="Investigation finding not found.")
    return db.scalars(
        select(SafetyIncidentFindingReview).where(
            SafetyIncidentFindingReview.company_id == company_id,
            SafetyIncidentFindingReview.incident_id == incident_id,
            SafetyIncidentFindingReview.finding_id == finding_id,
        ).order_by(SafetyIncidentFindingReview.reviewed_at, SafetyIncidentFindingReview.id)
    ).all()


@router.post("/{incident_id}/findings/{finding_id}/supersessions", response_model=SafetyIncidentFindingSupersessionRead, status_code=status.HTTP_201_CREATED)
def supersede_safety_incident_finding(
    company_id: UUID, incident_id: UUID, finding_id: UUID,
    payload: SafetyIncidentFindingSupersessionCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Investigation finding supersession timestamp"
    )
    incident = db.scalar(select(SafetyIncident).where(SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status not in {"under_investigation", "action_assigned", "monitoring"}:
        raise HTTPException(status_code=409, detail="Findings can only be superseded while an investigation is active.")
    findings = db.scalars(select(SafetyIncidentFinding).where(
        SafetyIncidentFinding.id.in_([finding_id, payload.replacement_finding_id]),
        SafetyIncidentFinding.company_id == company_id,
        SafetyIncidentFinding.incident_id == incident_id,
    )).all()
    by_id = {item.id: item for item in findings}
    original = by_id.get(finding_id)
    replacement = by_id.get(payload.replacement_finding_id)
    if original is None or replacement is None:
        raise HTTPException(status_code=404, detail="Both findings must belong to this incident and company.")
    if finding_id == payload.replacement_finding_id:
        raise HTTPException(status_code=422, detail="A finding cannot supersede itself.")
    existing = db.scalar(select(SafetyIncidentFindingSupersession.id).where(SafetyIncidentFindingSupersession.superseded_finding_id == finding_id))
    if existing is not None:
        raise HTTPException(status_code=409, detail="This finding has already been superseded.")
    if payload.event_at < max(original.recorded_at, replacement.recorded_at):
        raise HTTPException(status_code=422, detail="Supersession cannot precede either finding.")
    latest = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id, SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest is not None and payload.event_at < latest:
        raise HTTPException(status_code=422, detail="Supersession cannot precede the latest incident timeline event.")
    record = SafetyIncidentFindingSupersession(
        company_id=company_id, incident_id=incident_id, superseded_finding_id=finding_id,
        replacement_finding_id=payload.replacement_finding_id, reason=payload.reason,
        superseded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(company_id=company_id, incident_id=incident_id,
        event_type="finding_superseded", event_at=payload.event_at, recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (finding {finding_id} superseded by {payload.replacement_finding_id}; record {record.id})"))
    record_audit_event(db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.investigation_finding_superseded", entity_type="safety_incident_finding_supersession",
        entity_id=record.id, details={"incident_id": str(incident_id), "superseded_finding_id": str(finding_id), "replacement_finding_id": str(payload.replacement_finding_id)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None)
    try:
        db.commit(); db.refresh(record); return record
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="This finding has already been superseded or the replacement is already linked.")
    except Exception:
        db.rollback(); raise


@router.get("/{incident_id}/finding-supersessions", response_model=list[SafetyIncidentFindingSupersessionRead])
def list_safety_incident_finding_supersessions(
    company_id: UUID, incident_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentFindingSupersession).where(
        SafetyIncidentFindingSupersession.company_id == company_id,
        SafetyIncidentFindingSupersession.incident_id == incident_id,
    ).order_by(SafetyIncidentFindingSupersession.superseded_at, SafetyIncidentFindingSupersession.id)).all()


@router.post("/{incident_id}/investigation-conclusion", response_model=SafetyIncidentInvestigationConclusionRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_investigation_conclusion(
    company_id: UUID, incident_id: UUID, payload: SafetyIncidentInvestigationConclusionCreate,
    request: Request, db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Investigation conclusion timestamp"
    )
    incident = db.scalar(select(SafetyIncident).where(SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status not in {"under_investigation", "action_assigned", "monitoring"}:
        raise HTTPException(status_code=409, detail="An investigation conclusion can only be recorded while the investigation is active.")
    latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "reopened",
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    existing_query = select(SafetyIncidentInvestigationConclusion.id).where(
        SafetyIncidentInvestigationConclusion.company_id == company_id,
        SafetyIncidentInvestigationConclusion.incident_id == incident_id,
    )
    if latest_reopening_at is not None:
        existing_query = existing_query.where(SafetyIncidentInvestigationConclusion.recorded_at > latest_reopening_at)
    existing = db.scalar(existing_query.limit(1))
    if existing is not None:
        raise HTTPException(status_code=409, detail="An investigation conclusion has already been recorded for the current investigation cycle.")
    latest = db.scalar(select(SafetyIncidentEvent.event_at).where(SafetyIncidentEvent.company_id == company_id, SafetyIncidentEvent.incident_id == incident_id).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest is not None and payload.event_at < latest:
        raise HTTPException(status_code=422, detail="Conclusion timestamp cannot precede the latest incident timeline event.")
    if latest_reopening_at is not None and payload.event_at <= latest_reopening_at:
        raise HTTPException(status_code=422, detail="A new investigation conclusion must follow the reopening event.")
    record = SafetyIncidentInvestigationConclusion(company_id=company_id, incident_id=incident_id,
        conclusion_type=payload.conclusion_type, summary=payload.summary, basis=payload.basis,
        limitations=payload.limitations, recorded_at=payload.event_at, recorded_by_user_id=auth.user.id)
    db.add(record); db.flush()
    db.add(SafetyIncidentEvent(company_id=company_id, incident_id=incident_id, event_type="investigation_concluded",
        event_at=payload.event_at, recorded_by_user_id=auth.user.id,
        details=f"Investigation conclusion recorded ({payload.conclusion_type}); conclusion record {record.id}."))
    record_audit_event(db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.investigation_concluded", entity_type="safety_incident_investigation_conclusion",
        entity_id=record.id, details={"incident_id": str(incident_id), "conclusion_type": payload.conclusion_type},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None)
    try:
        db.commit(); db.refresh(record); return record
    except IntegrityError:
        db.rollback(); raise HTTPException(status_code=409, detail="An investigation conclusion already exists for this incident.")
    except Exception:
        db.rollback(); raise


@router.get("/{incident_id}/investigation-conclusion", response_model=SafetyIncidentInvestigationConclusionRead)
def get_safety_incident_investigation_conclusion(
    company_id: UUID, incident_id: UUID, db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    record = db.scalar(select(SafetyIncidentInvestigationConclusion).where(SafetyIncidentInvestigationConclusion.company_id == company_id, SafetyIncidentInvestigationConclusion.incident_id == incident_id).order_by(SafetyIncidentInvestigationConclusion.recorded_at.desc(), SafetyIncidentInvestigationConclusion.id.desc()).limit(1))
    if record is None:
        raise HTTPException(status_code=404, detail="Investigation conclusion not found.")
    return record


@router.post("/{incident_id}/closure-review", response_model=SafetyIncidentClosureReviewRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_closure_review(
    company_id: UUID, incident_id: UUID, payload: SafetyIncidentClosureReviewCreate,
    request: Request, db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    AuthorisationDefinition,
    Employee,
    Department,
    EmployeeOperationalAuthorisation,
    MachineryType,
    MachineryTypeAuthorisationRequirement,
    MachineryAsset,
    Project,
    ProjectLocation,
    SafetyIncident,
    SafetyIncidentAction,
    SafetyIncidentActionVerification,
    SafetyIncidentActionAssignmentEvent,
    SafetyIncidentActionDueDateRevision,
    SafetyIncidentActionProgressUpdate,
    SafetyIncidentEvent,
    SafetyIncidentFinding,
    SafetyIncidentFindingReview,
    SafetyIncidentFindingSupersession,
    SafetyIncidentInvestigationConclusion,
    SafetyIncidentClosureReview,
    SafetyHazard,
    SafetyHazardAssignmentEvent,
    SafetyHazardRiskAssessmentEvent,
    AuditLog,
    SafetyStopWorkAction,
    SafetyStopWorkTarget,
    SafetyOperationalRestriction,
    SafetyRestrictionTarget,
)
from app.schemas.safety_incident import (
    SafetyIncidentActionCreate,
    SafetyIncidentActionRead,
    SafetyIncidentActionTransition,
    SafetyIncidentActionVerificationCreate,
    SafetyIncidentActionAssignmentCreate,
    SafetyIncidentActionAssignmentRead,
    SafetyIncidentActionDueDateRevisionCreate,
    SafetyIncidentActionDueDateRevisionRead,
    SafetyIncidentActionProgressCreate,
    SafetyIncidentActionProgressRead,
    SafetyIncidentActionVerificationRead,
    SafetyIncidentAssignment,
    SafetyIncidentCreate,
    SafetyIncidentEventRead,
    SafetyIncidentFindingCreate,
    SafetyIncidentFindingRead,
    SafetyIncidentFindingReviewCreate,
    SafetyIncidentFindingReviewRead,
    SafetyIncidentFindingSupersessionCreate,
    SafetyIncidentFindingSupersessionRead,
    SafetyIncidentInvestigationConclusionCreate,
    SafetyIncidentClosureReviewCreate,
    SafetyIncidentInvestigationConclusionRead,
    SafetyIncidentClosureReviewRead,
    SafetyIncidentEmergencyContactNotificationCreate,
    SafetyIncidentEmergencyActionCreate,
    SafetyIncidentEvacuationActivationCreate,
    SafetyIncidentRead,
    SafetyIncidentTransition,
    SafetyHazardCreate,
    SafetyHazardRead,
    SafetyHazardAssignmentChange,
    SafetyHazardAssignmentRead,
    SafetyHazardRiskAssessmentCreate,
    SafetyHazardRiskAssessmentRead,
    SafetyHazardTransition,
    SafetyHazardStatusChange,
    SafetyHazardStatusHistoryRead,
    SafetyStopWorkActionCreate,
    SafetyStopWorkActionRead,
    SafetyStopWorkResumeCreate,
    SafetyOperationalRestrictionCreate,
    SafetyOperationalRestrictionRead,
    SafetyRestrictionManagementApprovalCreate,
    SafetyRestrictionClearCreate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.safety_event_time import require_safety_event_time_not_future
from app.services.employment_eligibility import (
    require_employee_employment_interval,
    require_employee_employment_on,
)
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/incidents",
    tags=["Safety Incidents"],
)


def _incident_or_404(db: Session, company_id: UUID, incident_id: UUID) -> SafetyIncident:
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    return incident


def _require_company_reference(db: Session, model, record_id: UUID | None, company_id: UUID, label: str) -> None:
    if record_id is None:
        return
    found = db.scalar(
        select(model.id).where(
            model.id == record_id,
            model.company_id == company_id,
        )
    )
    if found is None:
        raise HTTPException(status_code=404, detail=f"{label} not found in this company.")


def _audit(db: Session, auth: CurrentAuth, request: Request, company_id: UUID, incident: SafetyIncident) -> None:
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.created",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "severity": incident.severity,
            "status": incident.status,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.get("", response_model=list[SafetyIncidentRead])
def list_safety_incidents(
    company_id: UUID,
    incident_status: str | None = Query(default=None, alias="status", pattern="^(reported|acknowledged|under_investigation|action_assigned|monitoring|resolved|closed)$"),
    severity: str | None = Query(default=None, pattern="^(critical|high|moderate|low)$"),
    machinery_asset_id: UUID | None = None,
    category: str | None = Query(default=None, min_length=1, max_length=60),
    reported_by_employee_id: UUID | None = None,
    assigned_to_employee_id: UUID | None = None,
    search_term: str | None = Query(default=None, alias="search", min_length=2, max_length=100),
    occurred_from: datetime | None = Query(default=None),
    occurred_to: datetime | None = Query(default=None),
    reported_from: datetime | None = Query(default=None),
    reported_to: datetime | None = Query(default=None),
    sort_by: str = Query(default="occurred_at", pattern="^(occurred_at|reported_at|severity|status|category|incident_code)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    response: Response = None,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    for label, value in (
        ("occurred_from", occurred_from), ("occurred_to", occurred_to),
        ("reported_from", reported_from), ("reported_to", reported_to),
    ):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise HTTPException(status_code=422, detail=f"{label} must include a timezone.")
    if occurred_from is not None and occurred_to is not None and occurred_from > occurred_to:
        raise HTTPException(status_code=422, detail="Occurrence date range is invalid.")
    if reported_from is not None and reported_to is not None and reported_from > reported_to:
        raise HTTPException(status_code=422, detail="Report date range is invalid.")
    statement = select(SafetyIncident).where(SafetyIncident.company_id == company_id)
    if occurred_from is not None:
        statement = statement.where(SafetyIncident.occurred_at >= occurred_from)
    if occurred_to is not None:
        statement = statement.where(SafetyIncident.occurred_at <= occurred_to)
    if reported_from is not None:
        statement = statement.where(SafetyIncident.reported_at >= reported_from)
    if reported_to is not None:
        statement = statement.where(SafetyIncident.reported_at <= reported_to)
    if incident_status is not None:
        statement = statement.where(SafetyIncident.status == incident_status)
    if severity is not None:
        statement = statement.where(SafetyIncident.severity == severity)
    if machinery_asset_id is not None:
        statement = statement.where(SafetyIncident.machinery_asset_id == machinery_asset_id)
    if category is not None:
        statement = statement.where(SafetyIncident.category == category.strip())
    if reported_by_employee_id is not None:
        statement = statement.where(SafetyIncident.reported_by_employee_id == reported_by_employee_id)
    if assigned_to_employee_id is not None:
        statement = statement.where(SafetyIncident.assigned_to_employee_id == assigned_to_employee_id)
    if search_term is not None:
        normalized_search = search_term.strip()
        if len(normalized_search) < 2:
            raise HTTPException(status_code=422, detail="search must contain at least 2 non-whitespace characters.")
        escaped_search = normalized_search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped_search}%"
        statement = statement.where(or_(
            SafetyIncident.incident_code.ilike(pattern, escape="\\"),
            SafetyIncident.description.ilike(pattern, escape="\\"),
        ))
    total_count = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery())) or 0
    response.headers["X-Total-Count"] = str(total_count)
    response.headers["X-Page-Limit"] = str(limit)
    response.headers["X-Page-Offset"] = str(offset)
    sort_columns = {
        "occurred_at": SafetyIncident.occurred_at,
        "reported_at": SafetyIncident.reported_at,
        "severity": SafetyIncident.severity,
        "status": SafetyIncident.status,
        "category": SafetyIncident.category,
        "incident_code": SafetyIncident.incident_code,
    }
    sort_column = sort_columns[sort_by]
    sort_expression = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    return db.scalars(
        statement.order_by(sort_expression, SafetyIncident.id.asc())
        .offset(offset)
        .limit(limit)
    ).all()


@router.post("", response_model=SafetyIncidentRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident(
    company_id: UUID,
    payload: SafetyIncidentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    employee_ids = {payload.reported_by_employee_id}
    if payload.assigned_to_employee_id is not None:
        employee_ids.add(payload.assigned_to_employee_id)
    locked_employees = db.scalars(
        select(Employee)
        .where(Employee.company_id == company_id, Employee.id.in_(employee_ids))
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    employees_by_id = {employee.id: employee for employee in locked_employees}
    reporter = employees_by_id.get(payload.reported_by_employee_id)
    if reporter is None:
        raise HTTPException(status_code=404, detail="Reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.reported_at.date(),
        detail="The reporting employee must be employed on the recorded report date.",
    )
    if payload.assigned_to_employee_id is not None:
        assignee = employees_by_id.get(payload.assigned_to_employee_id)
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.reported_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    _require_company_reference(db, MachineryAsset, payload.machinery_asset_id, company_id, "Machinery asset")
    _require_company_reference(db, Project, payload.project_id, company_id, "Project")
    _require_company_reference(db, ProjectLocation, payload.project_location_id, company_id, "Project location")

    incident = SafetyIncident(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        status="reported",
        **payload.model_dump(),
    )
    db.add(incident)
    try:
        db.flush()
        db.add(SafetyIncidentEvent(
            company_id=company_id,
            incident_id=incident.id,
            event_type="reported",
            event_at=incident.reported_at,
            recorded_by_user_id=auth.user.id,
            new_status="reported",
            details="Initial incident report recorded.",
        ))
        _audit(db, auth, request, company_id, incident)
        db.commit()
        db.refresh(incident)
        return incident
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An incident with this code already exists.")
    except Exception:
        db.rollback()
        raise


@router.get("/corrective-actions/overdue", response_model=list[SafetyIncidentActionRead])
def list_overdue_safety_corrective_actions(
    company_id: UUID,
    as_of: datetime | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    if as_of is not None and (as_of.tzinfo is None or as_of.utcoffset() is None):
        raise HTTPException(status_code=422, detail="The overdue assessment timestamp must include a timezone.")
    cutoff = as_of or datetime.now(timezone.utc)
    statement = (
        select(SafetyIncidentAction)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < cutoff,
            SafetyIncident.status.not_in({"resolved", "closed"}),
        )
        .order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
        .offset(offset)
        .limit(limit)
    )
    return db.scalars(statement).all()


@router.get("/dashboard/summary")
def get_safety_incident_dashboard_summary(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    known_statuses = (
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring", "resolved", "closed",
    )
    grouped_counts = db.execute(
        select(SafetyIncident.status, func.count(SafetyIncident.id))
        .where(SafetyIncident.company_id == company_id)
        .group_by(SafetyIncident.status)
    ).all()
    status_counts = {incident_status: 0 for incident_status in known_statuses}
    for incident_status, count in grouped_counts:
        status_counts[incident_status] = count

    unresolved_statuses = {
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring",
    }
    unresolved_count = sum(status_counts[value] for value in unresolved_statuses)
    assessment_at = datetime.now(timezone.utc)
    category_window_start = assessment_at - timedelta(days=30)
    category_rows = db.execute(
        select(SafetyIncident.category, func.count(SafetyIncident.id))
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(SafetyIncident.category)
        .order_by(func.count(SafetyIncident.id).desc(), SafetyIncident.category.asc())
    ).all()
    location_rows = db.execute(
        select(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
            func.count(SafetyIncident.id),
        )
        .outerjoin(
            ProjectLocation,
            (ProjectLocation.id == SafetyIncident.project_location_id)
            & (ProjectLocation.company_id == SafetyIncident.company_id),
        )
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
        )
        .order_by(func.count(SafetyIncident.id).desc(), ProjectLocation.name.asc().nulls_last())
    ).all()
    incident_location_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, _, _, count in location_rows),
        "by_location": [
            {
                "location_id": str(location_id) if location_id else None,
                "location_code": code,
                "location_name": name or "Location not recorded",
                "count": count,
            }
            for location_id, code, name, count in location_rows
        ],
    }
    incident_category_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, count in category_rows),
        "by_category": [
            {"category": category, "count": count}
            for category, count in category_rows
        ],
    }
    unresolved_reported_at = db.scalars(
        select(SafetyIncident.reported_at).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    aging_counts = {
        "under_1_day": 0,
        "1_to_7_days": 0,
        "7_to_30_days": 0,
        "30_days_or_more": 0,
    }
    oldest_unresolved_age_days = None
    for reported_at in unresolved_reported_at:
        age_seconds = max(0, (assessment_at - reported_at).total_seconds())
        age_days = int(age_seconds // 86400)
        oldest_unresolved_age_days = max(oldest_unresolved_age_days or 0, age_days)
        if age_seconds < 86400:
            aging_counts["under_1_day"] += 1
        elif age_seconds < 7 * 86400:
            aging_counts["1_to_7_days"] += 1
        elif age_seconds < 30 * 86400:
            aging_counts["7_to_30_days"] += 1
        else:
            aging_counts["30_days_or_more"] += 1
    critical_unresolved_count = db.scalar(
        select(func.count(SafetyIncident.id)).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.severity == "critical",
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    action_rows = db.execute(
        select(SafetyIncidentAction.status, SafetyIncidentAction.due_at, SafetyIncidentAction.assigned_to_employee_id)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    active_hazard_statuses = {"reported", "acknowledged", "immediate_action", "under_assessment", "action_assigned", "monitoring"}
    active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    critical_active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.severity == "critical",
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    active_stop_work_actions = db.scalar(
        select(func.count(SafetyStopWorkAction.id)).where(
            SafetyStopWorkAction.company_id == company_id,
            SafetyStopWorkAction.status.in_({"active", "review_pending"}),
        )
    ) or 0
    active_restrictions = db.scalar(
        select(func.count(SafetyOperationalRestriction.id)).where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
        )
    ) or 0

    high_risk_unresolved_matters = {
        "incidents": db.scalar(
            select(func.count(SafetyIncident.id)).where(
                SafetyIncident.company_id == company_id,
                SafetyIncident.severity.in_({"critical", "high"}),
                SafetyIncident.status.in_(unresolved_statuses),
            )
        ) or 0,
        "hazards": db.scalar(
            select(func.count(SafetyHazard.id)).where(
                SafetyHazard.company_id == company_id,
                SafetyHazard.severity.in_({"critical", "high"}),
                SafetyHazard.status.in_(active_hazard_statuses),
            )
        ) or 0,
        "operational_restrictions": db.scalar(
            select(func.count(SafetyOperationalRestriction.id)).where(
                SafetyOperationalRestriction.company_id == company_id,
                SafetyOperationalRestriction.severity.in_({"critical", "high"}),
                SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
            )
        ) or 0,
    }

    machinery_authorisation_definition_ids = select(
        MachineryTypeAuthorisationRequirement.authorisation_definition_id
    ).join(
        MachineryType,
        (MachineryType.id == MachineryTypeAuthorisationRequirement.machinery_type_id)
        & (MachineryType.company_id == MachineryTypeAuthorisationRequirement.company_id),
    ).where(
        MachineryTypeAuthorisationRequirement.company_id == company_id,
        MachineryTypeAuthorisationRequirement.is_required.is_(True),
        MachineryType.requires_operator_authorisation.is_(True),
        MachineryType.is_active.is_(True),
    )
    suspended_machinery_authorisation_rows = db.execute(
        select(
            AuthorisationDefinition.code,
            AuthorisationDefinition.name,
            func.count(EmployeeOperationalAuthorisation.id),
        )
        .join(
            EmployeeOperationalAuthorisation,
            (EmployeeOperationalAuthorisation.authorisation_definition_id == AuthorisationDefinition.id)
            & (EmployeeOperationalAuthorisation.company_id == AuthorisationDefinition.company_id),
        )
        .where(
            AuthorisationDefinition.company_id == company_id,
            AuthorisationDefinition.scope_type == "equipment_type",
            AuthorisationDefinition.id.in_(machinery_authorisation_definition_ids),
            EmployeeOperationalAuthorisation.status == "suspended",
            EmployeeOperationalAuthorisation.effective_start_date <= assessment_at.date(),
            or_(
                EmployeeOperationalAuthorisation.expiry_date.is_(None),
                EmployeeOperationalAuthorisation.expiry_date >= assessment_at.date(),
            ),
        )
        .group_by(AuthorisationDefinition.code, AuthorisationDefinition.name)
        .order_by(
            func.count(EmployeeOperationalAuthorisation.id).desc(),
            AuthorisationDefinition.code.asc(),
        )
    ).all()
    suspended_machinery_authorisations = {
        "total": sum(count for _, _, count in suspended_machinery_authorisation_rows),
        "by_authorisation": [
            {
                "authorisation_code": code,
                "authorisation_name": name,
                "count": count,
            }
            for code, name, count in suspended_machinery_authorisation_rows
        ],
    }

    overdue_high_risk_incident_actions = db.scalar(
        select(func.count(SafetyIncidentAction.id))
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < assessment_at,
            SafetyIncident.severity.in_({"high", "critical"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    corrective_action_counts = {
        "outstanding": len(action_rows),
        "open": 0,
        "in_progress": 0,
        "overdue": 0,
        "due_within_7_days": 0,
        "unassigned": 0,
    }
    due_soon_cutoff = assessment_at + timedelta(days=7)
    for action_status, due_at, assigned_to_employee_id in action_rows:
        corrective_action_counts[action_status] += 1
        if due_at < assessment_at:
            corrective_action_counts["overdue"] += 1
        elif due_at <= due_soon_cutoff:
            corrective_action_counts["due_within_7_days"] += 1
        if assigned_to_employee_id is None:
            corrective_action_counts["unassigned"] += 1

    return {
        "total_incidents": sum(status_counts.values()),
        "unresolved_incidents": unresolved_count,
        "critical_unresolved_incidents": critical_unresolved_count,
        "new_reports": status_counts["reported"],
        "acknowledged_incidents": status_counts["acknowledged"],
        "actions_in_progress": status_counts["under_investigation"] + status_counts["action_assigned"],
        "monitoring_incidents": status_counts["monitoring"],
        "resolved_incidents": status_counts["resolved"] + status_counts["closed"],
        "unresolved_aging": aging_counts,
        "oldest_unresolved_age_days": oldest_unresolved_age_days,
        "active_hazards": active_hazards,
        "critical_active_hazards": critical_active_hazards,
        "active_stop_work_actions": active_stop_work_actions,
        "active_operational_restrictions": active_restrictions,
        "high_risk_unresolved_matters": high_risk_unresolved_matters,
        "suspended_machinery_authorisations": suspended_machinery_authorisations,
        "incident_category_trends": incident_category_trends,
        "incident_location_trends": incident_location_trends,
        "corrective_actions": corrective_action_counts,
        "overdue_high_risk_incident_actions": overdue_high_risk_incident_actions,
        "status_counts": status_counts,
    }


@router.get("/{incident_id}", response_model=SafetyIncidentRead)
def get_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return _incident_or_404(db, company_id, incident_id)


@router.post("/{incident_id}/assignment", response_model=SafetyIncidentRead)
def assign_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentAssignment,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Resolved or closed incidents cannot be reassigned.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at)
        .where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        )
        .order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc())
        .limit(1)
    )
    if payload.event_at < max(incident.reported_at, latest_event_at or incident.reported_at):
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    previous_assignee_id = incident.assigned_to_employee_id
    if previous_assignee_id == payload.assigned_to_employee_id:
        raise HTTPException(status_code=409, detail="The incident is already assigned to this employee.")
    incident.assigned_to_employee_id = payload.assigned_to_employee_id
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type="assignment_changed",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_assigned_to_employee_id=previous_assignee_id,
        new_assigned_to_employee_id=payload.assigned_to_employee_id,
        details=payload.details,
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.assignment_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_assigned_to_employee_id": str(previous_assignee_id) if previous_assignee_id else None,
            "new_assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise



@router.post("/{incident_id}/evacuation-activations", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_evacuation_activation(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEvacuationActivationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.event_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Evacuation event cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Evacuation event must not precede the latest incident timeline event.")
    details = "; ".join([
        f"Travel classification: {payload.travel_classification}",
        f"Request/activation status: {payload.activation_status}",
        f"Provider or arrangement: {payload.provider_or_arrangement or 'Not recorded'}",
        f"Service reference: {payload.service_reference or 'Not recorded'}",
        f"Activation confirmation reference: {payload.activation_confirmation_reference or 'Not recorded'}",
        f"Cost treatment: {payload.cost_treatment}",
        f"Cost reference: {payload.cost_reference or 'Not recorded'}",
        f"Details: {payload.details}",
    ])
    event = SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="emergency_evacuation_recorded", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id, details=details,
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_evacuation_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"travel_classification": payload.travel_classification, "activation_status": payload.activation_status, "cost_treatment": payload.cost_treatment, "event_at": payload.event_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/evacuation-activations", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_evacuation_activations(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_evacuation_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-actions", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.action_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Emergency action cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.action_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Emergency action must not precede the latest incident timeline event.")
    detail_parts = [
        f"Action type: {payload.action_type}",
        f"Action taken: {payload.action_taken}",
        f"People affected summary: {payload.people_affected_summary or 'Not recorded'}",
        f"People accounted for: {payload.people_accounted_for_status}",
        f"Responsible management contact: {payload.management_contact or 'Not recorded'}",
        f"Evacuation/assistance/transport arrangements actually undertaken: {payload.arrangement_details or 'Not recorded'}",
        f"Evidence reference: {payload.evidence_reference or 'Not recorded'}",
        f"Follow-up: {payload.follow_up or 'Not recorded'}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_action_recorded",
        event_at=payload.action_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_action_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"action_type": payload.action_type, "people_accounted_for_status": payload.people_accounted_for_status, "action_at": payload.action_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-actions", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_action_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-contact-notifications", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_contact_notification(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyContactNotificationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.notified_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Contact notification cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.notified_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Contact notification must not precede the latest incident timeline event.")
    detail_parts = [
        f"Emergency contact notified: {payload.contact_name}",
        f"Organisation: {payload.organisation or 'Not recorded'}",
        f"Contact reference: {payload.contact_reference or 'Not recorded'}",
        f"Method: {payload.method}",
        f"Outcome: {payload.outcome}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_contact_notified",
        event_at=payload.notified_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_contact_notified",
        entity_type="safety_incident", entity_id=incident_id,
        details={"contact_name": payload.contact_name, "method": payload.method, "outcome": payload.outcome, "notified_at": payload.notified_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-contact-notifications", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_contact_notifications(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_contact_notified",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.get("/{incident_id}/events", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_events(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)
    ).all()



_ALLOWED_TRANSITIONS = {
    "reported": {"acknowledged"},
    "acknowledged": {"under_investigation"},
    "under_investigation": {"action_assigned", "monitoring"},
    "action_assigned": {"under_investigation", "monitoring"},
    "monitoring": {"under_investigation", "resolved"},
    "resolved": {"closed"},
    "closed": {"under_investigation"},
}


@router.post("/{incident_id}/transitions", response_model=SafetyIncidentRead)
def transition_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")

    previous_status = incident.status
    if payload.new_status not in _ALLOWED_TRANSITIONS[previous_status]:
        raise HTTPException(
            status_code=409,
            detail=f"Transition from {previous_status} to {payload.new_status} is not permitted.",
        )
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Transition event cannot precede the incident report.")
    if previous_status != "closed" and payload.reopening_reason is not None:
        raise HTTPException(status_code=422, detail="A reopening reason may only be supplied when reopening a closed incident.")
    if previous_status == "closed":
        if not payload.reopening_reason:
            raise HTTPException(status_code=422, detail="A specific reopening reason is required.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Reopening timestamp cannot precede the latest incident timeline event.")

    if payload.new_status == "resolved":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        conclusion_query = select(SafetyIncidentInvestigationConclusion.id).where(
            SafetyIncidentInvestigationConclusion.company_id == company_id,
            SafetyIncidentInvestigationConclusion.incident_id == incident_id,
        )
        if latest_reopening_at is not None:
            conclusion_query = conclusion_query.where(SafetyIncidentInvestigationConclusion.recorded_at > latest_reopening_at)
        conclusion_id = db.scalar(conclusion_query.order_by(
            SafetyIncidentInvestigationConclusion.recorded_at.desc(),
            SafetyIncidentInvestigationConclusion.id.desc(),
        ).limit(1))
        if conclusion_id is None:
            raise HTTPException(status_code=409, detail="A formal investigation conclusion must be recorded before the incident can be resolved.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Resolution timestamp cannot precede the latest incident timeline event.")
        actions = db.scalars(select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.id)).all()
        for action in actions:
            if action.status != "completed":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} must be completed before the incident can be resolved.")
            latest_verification = db.scalar(select(SafetyIncidentActionVerification).where(
                SafetyIncidentActionVerification.company_id == company_id,
                SafetyIncidentActionVerification.incident_id == incident_id,
                SafetyIncidentActionVerification.action_id == action.id,
            ).order_by(SafetyIncidentActionVerification.verified_at.desc(), SafetyIncidentActionVerification.id.desc()).limit(1))
            if latest_verification is None or latest_verification.outcome != "effective":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} requires a latest independent effectiveness verification with outcome effective before the incident can be resolved.")
        incident.resolved_at = payload.event_at
        incident.resolution_notes = payload.resolution_notes
        event_type = "resolved"
    elif payload.new_status == "closed":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        closure_review = db.scalar(select(SafetyIncidentClosureReview.id).where(
            SafetyIncidentClosureReview.company_id == company_id,
            SafetyIncidentClosureReview.incident_id == incident_id,
            *([SafetyIncidentClosureReview.reviewed_at > latest_reopening_at] if latest_reopening_at is not None else []),
        ).order_by(SafetyIncidentClosureReview.reviewed_at.desc(), SafetyIncidentClosureReview.id.desc()).limit(1))
        if closure_review is None:
            raise HTTPException(status_code=409, detail="A formal closure review must be recorded before the incident can be closed.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Closure timestamp cannot precede the latest incident timeline event.")
        event_type = "closed"
    elif previous_status == "closed":
        event_type = "reopened"
    elif payload.new_status == "acknowledged":
        event_type = "acknowledged"
    elif payload.new_status == "under_investigation":
        event_type = "investigation_started"
    else:
        event_type = "status_changed"

    incident.status = payload.new_status
    if previous_status == "closed":
        incident.resolved_at = None
        incident.resolution_notes = None
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_status=previous_status,
        new_status=payload.new_status,
        details=(f"{payload.details} Reopening reason: {payload.reopening_reason}" if previous_status == "closed" else payload.details),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.status_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_status": previous_status,
            "new_status": payload.new_status,
            "reopening_reason": payload.reopening_reason if previous_status == "closed" else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions", response_model=SafetyIncidentActionRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be added to a resolved or closed incident.")
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the incident report.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), payload.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the latest incident timeline event.")
    action = SafetyIncidentAction(
        company_id=company_id,
        incident_id=incident_id,
        title=payload.title,
        description=payload.description,
        assigned_to_employee_id=payload.assigned_to_employee_id,
        due_at=payload.due_at,
        status="open",
        created_by_user_id=auth.user.id,
    )
    db.add(action)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="corrective_action_created",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_created",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions", response_model=list[SafetyIncidentActionRead])
def list_safety_incident_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
    ).all()



@router.post("/{incident_id}/actions/{action_id}/progress", response_model=SafetyIncidentActionProgressRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionProgressCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"} or action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Progress can only be recorded for an open action on an unresolved incident.")
    reporter = db.scalar(select(Employee).where(
        Employee.id == payload.reported_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if reporter is None:
        raise HTTPException(status_code=404, detail="Progress-reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.progress_at.date(),
        detail="The progress reporter must be employed on the recorded progress date.",
    )
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.progress_at < action.created_at or (latest_event_at is not None and payload.progress_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Progress timestamp cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionProgressUpdate(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        progress_at=payload.progress_at, progress_summary=payload.progress_summary,
        blockers=payload.blockers, next_steps=payload.next_steps,
        reported_by_employee_id=payload.reported_by_employee_id,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_progress_recorded", event_at=payload.progress_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.progress_summary} (corrective action {action_id}; progress update {record.id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_progress_recorded",
        entity_type="safety_incident_action_progress_update", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "reported_by_employee_id": str(payload.reported_by_employee_id), "has_blockers": bool(payload.blockers)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/progress", response_model=list[SafetyIncidentActionProgressRead])
def list_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionProgressUpdate).where(
        SafetyIncidentActionProgressUpdate.company_id == company_id,
        SafetyIncidentActionProgressUpdate.incident_id == incident_id,
        SafetyIncidentActionProgressUpdate.action_id == action_id,
    ).order_by(SafetyIncidentActionProgressUpdate.progress_at, SafetyIncidentActionProgressUpdate.id)).all()


_ACTION_TRANSITIONS = {
    "open": {"in_progress", "completed", "cancelled"},
    "in_progress": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


@router.post("/{incident_id}/actions/{action_id}/transitions", response_model=SafetyIncidentActionRead)
def transition_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    action_id: UUID,
    payload: SafetyIncidentActionTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.id == action_id,
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).with_for_update()
    )
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    previous_status = action.status
    if payload.new_status not in _ACTION_TRANSITIONS[previous_status]:
        raise HTTPException(status_code=409, detail=f"Corrective action transition from {previous_status} to {payload.new_status} is not permitted.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if payload.event_at < action.created_at or (latest_event_at is not None and payload.event_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede its creation or the latest incident timeline event.")
    action.status = payload.new_status
    if payload.new_status == "cancelled":
        action.cancellation_reason = payload.cancellation_reason
    if payload.new_status == "completed":
        completing_employee = db.scalar(select(Employee).where(
            Employee.id == payload.completed_by_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if completing_employee is None:
            raise HTTPException(status_code=404, detail="Completing employee not found in this company.")
        require_employee_employment_on(
            db, completing_employee, payload.event_at.date(),
            detail="The completing employee must be employed on the recorded completion date.",
        )
        action.completed_at = payload.event_at
        action.completed_by_employee_id = completing_employee.id
        action.completion_notes = payload.completion_notes
        event_type = "corrective_action_completed"
    else:
        event_type = "corrective_action_status_changed"
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title}; {previous_status} -> {payload.new_status})" + (f" Completed by employee: {payload.completed_by_employee_id}" if payload.new_status == "completed" else "") + (f" Cancellation reason: {payload.cancellation_reason}" if payload.new_status == "cancelled" else ""),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_status_changed",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "previous_status": previous_status, "new_status": payload.new_status, "completed_by_employee_id": str(payload.completed_by_employee_id) if payload.new_status == "completed" else None, "cancellation_reason": payload.cancellation_reason if payload.new_status == "cancelled" else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions/{action_id}/assignments", response_model=SafetyIncidentActionAssignmentRead, status_code=status.HTTP_201_CREATED)
def reassign_safety_incident_action(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionAssignmentCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be reassigned on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can be reassigned.")
    if payload.event_at < action.created_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede corrective action creation.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.new_employee_id is not None:
        employee = db.scalar(select(Employee).where(
            Employee.id == payload.new_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if employee is None:
            raise HTTPException(status_code=404, detail="Assignee not found in this company.")
        require_employee_employment_interval(
            db, employee, payload.event_at.date(), action.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    previous_employee_id = action.assigned_to_employee_id
    if previous_employee_id == payload.new_employee_id:
        raise HTTPException(status_code=409, detail="Corrective action is already assigned to that employee.")
    record = SafetyIncidentActionAssignmentEvent(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_employee_id=previous_employee_id, new_employee_id=payload.new_employee_id,
        event_at=payload.event_at, details=payload.details, recorded_by_user_id=auth.user.id,
    )
    action.assigned_to_employee_id = payload.new_employee_id
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_assignment_changed", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action_id}; assigned employee {previous_employee_id} -> {payload.new_employee_id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_reassigned",
        entity_type="safety_incident_action", entity_id=action_id,
        details={"incident_id": str(incident_id), "previous_employee_id": str(previous_employee_id) if previous_employee_id else None, "new_employee_id": str(payload.new_employee_id) if payload.new_employee_id else None},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/assignments", response_model=list[SafetyIncidentActionAssignmentRead])
def list_safety_incident_action_assignments(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionAssignmentEvent).where(
        SafetyIncidentActionAssignmentEvent.company_id == company_id,
        SafetyIncidentActionAssignmentEvent.incident_id == incident_id,
        SafetyIncidentActionAssignmentEvent.action_id == action_id,
    ).order_by(SafetyIncidentActionAssignmentEvent.event_at, SafetyIncidentActionAssignmentEvent.id)).all()



@router.post("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=SafetyIncidentActionDueDateRevisionRead, status_code=status.HTTP_201_CREATED)
def revise_safety_incident_action_due_date(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionDueDateRevisionCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Due dates cannot be revised on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can have their due date revised.")
    if payload.new_due_at == action.due_at:
        raise HTTPException(status_code=409, detail="The revised due date must differ from the current due date.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.revised_at < action.created_at or (latest_event_at is not None and payload.revised_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Due-date revision cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionDueDateRevision(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_due_at=action.due_at, new_due_at=payload.new_due_at,
        revised_at=payload.revised_at, reason=payload.reason,
        recorded_by_user_id=auth.user.id,
    )
    action.due_at = payload.new_due_at
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_due_date_changed", event_at=payload.revised_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.reason} (corrective action {action_id}; due date {record.previous_due_at.isoformat()} -> {record.new_due_at.isoformat()})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_due_date_revised",
        entity_type="safety_incident_action_due_date_revision", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "previous_due_at": record.previous_due_at.isoformat(), "new_due_at": record.new_due_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=list[SafetyIncidentActionDueDateRevisionRead])
def list_safety_incident_action_due_date_revisions(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionDueDateRevision).where(
        SafetyIncidentActionDueDateRevision.company_id == company_id,
        SafetyIncidentActionDueDateRevision.incident_id == incident_id,
        SafetyIncidentActionDueDateRevision.action_id == action_id,
    ).order_by(SafetyIncidentActionDueDateRevision.revised_at, SafetyIncidentActionDueDateRevision.id)).all()



@router.post("/{incident_id}/actions/{action_id}/verifications", response_model=SafetyIncidentActionVerificationRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_verification(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionVerificationCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    AuthorisationDefinition,
    Employee,
    Department,
    EmployeeOperationalAuthorisation,
    MachineryType,
    MachineryTypeAuthorisationRequirement,
    MachineryAsset,
    Project,
    ProjectLocation,
    SafetyIncident,
    SafetyIncidentAction,
    SafetyIncidentActionVerification,
    SafetyIncidentActionAssignmentEvent,
    SafetyIncidentActionDueDateRevision,
    SafetyIncidentActionProgressUpdate,
    SafetyIncidentEvent,
    SafetyIncidentFinding,
    SafetyIncidentFindingReview,
    SafetyIncidentFindingSupersession,
    SafetyIncidentInvestigationConclusion,
    SafetyIncidentClosureReview,
    SafetyHazard,
    SafetyHazardAssignmentEvent,
    SafetyHazardRiskAssessmentEvent,
    AuditLog,
    SafetyStopWorkAction,
    SafetyStopWorkTarget,
    SafetyOperationalRestriction,
    SafetyRestrictionTarget,
)
from app.schemas.safety_incident import (
    SafetyIncidentActionCreate,
    SafetyIncidentActionRead,
    SafetyIncidentActionTransition,
    SafetyIncidentActionVerificationCreate,
    SafetyIncidentActionAssignmentCreate,
    SafetyIncidentActionAssignmentRead,
    SafetyIncidentActionDueDateRevisionCreate,
    SafetyIncidentActionDueDateRevisionRead,
    SafetyIncidentActionProgressCreate,
    SafetyIncidentActionProgressRead,
    SafetyIncidentActionVerificationRead,
    SafetyIncidentAssignment,
    SafetyIncidentCreate,
    SafetyIncidentEventRead,
    SafetyIncidentFindingCreate,
    SafetyIncidentFindingRead,
    SafetyIncidentFindingReviewCreate,
    SafetyIncidentFindingReviewRead,
    SafetyIncidentFindingSupersessionCreate,
    SafetyIncidentFindingSupersessionRead,
    SafetyIncidentInvestigationConclusionCreate,
    SafetyIncidentClosureReviewCreate,
    SafetyIncidentInvestigationConclusionRead,
    SafetyIncidentClosureReviewRead,
    SafetyIncidentEmergencyContactNotificationCreate,
    SafetyIncidentEmergencyActionCreate,
    SafetyIncidentEvacuationActivationCreate,
    SafetyIncidentRead,
    SafetyIncidentTransition,
    SafetyHazardCreate,
    SafetyHazardRead,
    SafetyHazardAssignmentChange,
    SafetyHazardAssignmentRead,
    SafetyHazardRiskAssessmentCreate,
    SafetyHazardRiskAssessmentRead,
    SafetyHazardTransition,
    SafetyHazardStatusChange,
    SafetyHazardStatusHistoryRead,
    SafetyStopWorkActionCreate,
    SafetyStopWorkActionRead,
    SafetyStopWorkResumeCreate,
    SafetyOperationalRestrictionCreate,
    SafetyOperationalRestrictionRead,
    SafetyRestrictionManagementApprovalCreate,
    SafetyRestrictionClearCreate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.safety_event_time import require_safety_event_time_not_future
from app.services.employment_eligibility import (
    require_employee_employment_interval,
    require_employee_employment_on,
)
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/incidents",
    tags=["Safety Incidents"],
)


def _incident_or_404(db: Session, company_id: UUID, incident_id: UUID) -> SafetyIncident:
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    return incident


def _require_company_reference(db: Session, model, record_id: UUID | None, company_id: UUID, label: str) -> None:
    if record_id is None:
        return
    found = db.scalar(
        select(model.id).where(
            model.id == record_id,
            model.company_id == company_id,
        )
    )
    if found is None:
        raise HTTPException(status_code=404, detail=f"{label} not found in this company.")


def _audit(db: Session, auth: CurrentAuth, request: Request, company_id: UUID, incident: SafetyIncident) -> None:
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.created",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "severity": incident.severity,
            "status": incident.status,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.get("", response_model=list[SafetyIncidentRead])
def list_safety_incidents(
    company_id: UUID,
    incident_status: str | None = Query(default=None, alias="status", pattern="^(reported|acknowledged|under_investigation|action_assigned|monitoring|resolved|closed)$"),
    severity: str | None = Query(default=None, pattern="^(critical|high|moderate|low)$"),
    machinery_asset_id: UUID | None = None,
    category: str | None = Query(default=None, min_length=1, max_length=60),
    reported_by_employee_id: UUID | None = None,
    assigned_to_employee_id: UUID | None = None,
    search_term: str | None = Query(default=None, alias="search", min_length=2, max_length=100),
    occurred_from: datetime | None = Query(default=None),
    occurred_to: datetime | None = Query(default=None),
    reported_from: datetime | None = Query(default=None),
    reported_to: datetime | None = Query(default=None),
    sort_by: str = Query(default="occurred_at", pattern="^(occurred_at|reported_at|severity|status|category|incident_code)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    response: Response = None,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    for label, value in (
        ("occurred_from", occurred_from), ("occurred_to", occurred_to),
        ("reported_from", reported_from), ("reported_to", reported_to),
    ):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise HTTPException(status_code=422, detail=f"{label} must include a timezone.")
    if occurred_from is not None and occurred_to is not None and occurred_from > occurred_to:
        raise HTTPException(status_code=422, detail="Occurrence date range is invalid.")
    if reported_from is not None and reported_to is not None and reported_from > reported_to:
        raise HTTPException(status_code=422, detail="Report date range is invalid.")
    statement = select(SafetyIncident).where(SafetyIncident.company_id == company_id)
    if occurred_from is not None:
        statement = statement.where(SafetyIncident.occurred_at >= occurred_from)
    if occurred_to is not None:
        statement = statement.where(SafetyIncident.occurred_at <= occurred_to)
    if reported_from is not None:
        statement = statement.where(SafetyIncident.reported_at >= reported_from)
    if reported_to is not None:
        statement = statement.where(SafetyIncident.reported_at <= reported_to)
    if incident_status is not None:
        statement = statement.where(SafetyIncident.status == incident_status)
    if severity is not None:
        statement = statement.where(SafetyIncident.severity == severity)
    if machinery_asset_id is not None:
        statement = statement.where(SafetyIncident.machinery_asset_id == machinery_asset_id)
    if category is not None:
        statement = statement.where(SafetyIncident.category == category.strip())
    if reported_by_employee_id is not None:
        statement = statement.where(SafetyIncident.reported_by_employee_id == reported_by_employee_id)
    if assigned_to_employee_id is not None:
        statement = statement.where(SafetyIncident.assigned_to_employee_id == assigned_to_employee_id)
    if search_term is not None:
        normalized_search = search_term.strip()
        if len(normalized_search) < 2:
            raise HTTPException(status_code=422, detail="search must contain at least 2 non-whitespace characters.")
        escaped_search = normalized_search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped_search}%"
        statement = statement.where(or_(
            SafetyIncident.incident_code.ilike(pattern, escape="\\"),
            SafetyIncident.description.ilike(pattern, escape="\\"),
        ))
    total_count = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery())) or 0
    response.headers["X-Total-Count"] = str(total_count)
    response.headers["X-Page-Limit"] = str(limit)
    response.headers["X-Page-Offset"] = str(offset)
    sort_columns = {
        "occurred_at": SafetyIncident.occurred_at,
        "reported_at": SafetyIncident.reported_at,
        "severity": SafetyIncident.severity,
        "status": SafetyIncident.status,
        "category": SafetyIncident.category,
        "incident_code": SafetyIncident.incident_code,
    }
    sort_column = sort_columns[sort_by]
    sort_expression = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    return db.scalars(
        statement.order_by(sort_expression, SafetyIncident.id.asc())
        .offset(offset)
        .limit(limit)
    ).all()


@router.post("", response_model=SafetyIncidentRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident(
    company_id: UUID,
    payload: SafetyIncidentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    employee_ids = {payload.reported_by_employee_id}
    if payload.assigned_to_employee_id is not None:
        employee_ids.add(payload.assigned_to_employee_id)
    locked_employees = db.scalars(
        select(Employee)
        .where(Employee.company_id == company_id, Employee.id.in_(employee_ids))
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    employees_by_id = {employee.id: employee for employee in locked_employees}
    reporter = employees_by_id.get(payload.reported_by_employee_id)
    if reporter is None:
        raise HTTPException(status_code=404, detail="Reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.reported_at.date(),
        detail="The reporting employee must be employed on the recorded report date.",
    )
    if payload.assigned_to_employee_id is not None:
        assignee = employees_by_id.get(payload.assigned_to_employee_id)
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.reported_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    _require_company_reference(db, MachineryAsset, payload.machinery_asset_id, company_id, "Machinery asset")
    _require_company_reference(db, Project, payload.project_id, company_id, "Project")
    _require_company_reference(db, ProjectLocation, payload.project_location_id, company_id, "Project location")

    incident = SafetyIncident(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        status="reported",
        **payload.model_dump(),
    )
    db.add(incident)
    try:
        db.flush()
        db.add(SafetyIncidentEvent(
            company_id=company_id,
            incident_id=incident.id,
            event_type="reported",
            event_at=incident.reported_at,
            recorded_by_user_id=auth.user.id,
            new_status="reported",
            details="Initial incident report recorded.",
        ))
        _audit(db, auth, request, company_id, incident)
        db.commit()
        db.refresh(incident)
        return incident
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An incident with this code already exists.")
    except Exception:
        db.rollback()
        raise


@router.get("/corrective-actions/overdue", response_model=list[SafetyIncidentActionRead])
def list_overdue_safety_corrective_actions(
    company_id: UUID,
    as_of: datetime | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    if as_of is not None and (as_of.tzinfo is None or as_of.utcoffset() is None):
        raise HTTPException(status_code=422, detail="The overdue assessment timestamp must include a timezone.")
    cutoff = as_of or datetime.now(timezone.utc)
    statement = (
        select(SafetyIncidentAction)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < cutoff,
            SafetyIncident.status.not_in({"resolved", "closed"}),
        )
        .order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
        .offset(offset)
        .limit(limit)
    )
    return db.scalars(statement).all()


@router.get("/dashboard/summary")
def get_safety_incident_dashboard_summary(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    known_statuses = (
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring", "resolved", "closed",
    )
    grouped_counts = db.execute(
        select(SafetyIncident.status, func.count(SafetyIncident.id))
        .where(SafetyIncident.company_id == company_id)
        .group_by(SafetyIncident.status)
    ).all()
    status_counts = {incident_status: 0 for incident_status in known_statuses}
    for incident_status, count in grouped_counts:
        status_counts[incident_status] = count

    unresolved_statuses = {
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring",
    }
    unresolved_count = sum(status_counts[value] for value in unresolved_statuses)
    assessment_at = datetime.now(timezone.utc)
    category_window_start = assessment_at - timedelta(days=30)
    category_rows = db.execute(
        select(SafetyIncident.category, func.count(SafetyIncident.id))
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(SafetyIncident.category)
        .order_by(func.count(SafetyIncident.id).desc(), SafetyIncident.category.asc())
    ).all()
    location_rows = db.execute(
        select(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
            func.count(SafetyIncident.id),
        )
        .outerjoin(
            ProjectLocation,
            (ProjectLocation.id == SafetyIncident.project_location_id)
            & (ProjectLocation.company_id == SafetyIncident.company_id),
        )
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
        )
        .order_by(func.count(SafetyIncident.id).desc(), ProjectLocation.name.asc().nulls_last())
    ).all()
    incident_location_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, _, _, count in location_rows),
        "by_location": [
            {
                "location_id": str(location_id) if location_id else None,
                "location_code": code,
                "location_name": name or "Location not recorded",
                "count": count,
            }
            for location_id, code, name, count in location_rows
        ],
    }
    incident_category_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, count in category_rows),
        "by_category": [
            {"category": category, "count": count}
            for category, count in category_rows
        ],
    }
    unresolved_reported_at = db.scalars(
        select(SafetyIncident.reported_at).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    aging_counts = {
        "under_1_day": 0,
        "1_to_7_days": 0,
        "7_to_30_days": 0,
        "30_days_or_more": 0,
    }
    oldest_unresolved_age_days = None
    for reported_at in unresolved_reported_at:
        age_seconds = max(0, (assessment_at - reported_at).total_seconds())
        age_days = int(age_seconds // 86400)
        oldest_unresolved_age_days = max(oldest_unresolved_age_days or 0, age_days)
        if age_seconds < 86400:
            aging_counts["under_1_day"] += 1
        elif age_seconds < 7 * 86400:
            aging_counts["1_to_7_days"] += 1
        elif age_seconds < 30 * 86400:
            aging_counts["7_to_30_days"] += 1
        else:
            aging_counts["30_days_or_more"] += 1
    critical_unresolved_count = db.scalar(
        select(func.count(SafetyIncident.id)).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.severity == "critical",
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    action_rows = db.execute(
        select(SafetyIncidentAction.status, SafetyIncidentAction.due_at, SafetyIncidentAction.assigned_to_employee_id)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    active_hazard_statuses = {"reported", "acknowledged", "immediate_action", "under_assessment", "action_assigned", "monitoring"}
    active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    critical_active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.severity == "critical",
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    active_stop_work_actions = db.scalar(
        select(func.count(SafetyStopWorkAction.id)).where(
            SafetyStopWorkAction.company_id == company_id,
            SafetyStopWorkAction.status.in_({"active", "review_pending"}),
        )
    ) or 0
    active_restrictions = db.scalar(
        select(func.count(SafetyOperationalRestriction.id)).where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
        )
    ) or 0

    high_risk_unresolved_matters = {
        "incidents": db.scalar(
            select(func.count(SafetyIncident.id)).where(
                SafetyIncident.company_id == company_id,
                SafetyIncident.severity.in_({"critical", "high"}),
                SafetyIncident.status.in_(unresolved_statuses),
            )
        ) or 0,
        "hazards": db.scalar(
            select(func.count(SafetyHazard.id)).where(
                SafetyHazard.company_id == company_id,
                SafetyHazard.severity.in_({"critical", "high"}),
                SafetyHazard.status.in_(active_hazard_statuses),
            )
        ) or 0,
        "operational_restrictions": db.scalar(
            select(func.count(SafetyOperationalRestriction.id)).where(
                SafetyOperationalRestriction.company_id == company_id,
                SafetyOperationalRestriction.severity.in_({"critical", "high"}),
                SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
            )
        ) or 0,
    }

    machinery_authorisation_definition_ids = select(
        MachineryTypeAuthorisationRequirement.authorisation_definition_id
    ).join(
        MachineryType,
        (MachineryType.id == MachineryTypeAuthorisationRequirement.machinery_type_id)
        & (MachineryType.company_id == MachineryTypeAuthorisationRequirement.company_id),
    ).where(
        MachineryTypeAuthorisationRequirement.company_id == company_id,
        MachineryTypeAuthorisationRequirement.is_required.is_(True),
        MachineryType.requires_operator_authorisation.is_(True),
        MachineryType.is_active.is_(True),
    )
    suspended_machinery_authorisation_rows = db.execute(
        select(
            AuthorisationDefinition.code,
            AuthorisationDefinition.name,
            func.count(EmployeeOperationalAuthorisation.id),
        )
        .join(
            EmployeeOperationalAuthorisation,
            (EmployeeOperationalAuthorisation.authorisation_definition_id == AuthorisationDefinition.id)
            & (EmployeeOperationalAuthorisation.company_id == AuthorisationDefinition.company_id),
        )
        .where(
            AuthorisationDefinition.company_id == company_id,
            AuthorisationDefinition.scope_type == "equipment_type",
            AuthorisationDefinition.id.in_(machinery_authorisation_definition_ids),
            EmployeeOperationalAuthorisation.status == "suspended",
            EmployeeOperationalAuthorisation.effective_start_date <= assessment_at.date(),
            or_(
                EmployeeOperationalAuthorisation.expiry_date.is_(None),
                EmployeeOperationalAuthorisation.expiry_date >= assessment_at.date(),
            ),
        )
        .group_by(AuthorisationDefinition.code, AuthorisationDefinition.name)
        .order_by(
            func.count(EmployeeOperationalAuthorisation.id).desc(),
            AuthorisationDefinition.code.asc(),
        )
    ).all()
    suspended_machinery_authorisations = {
        "total": sum(count for _, _, count in suspended_machinery_authorisation_rows),
        "by_authorisation": [
            {
                "authorisation_code": code,
                "authorisation_name": name,
                "count": count,
            }
            for code, name, count in suspended_machinery_authorisation_rows
        ],
    }

    overdue_high_risk_incident_actions = db.scalar(
        select(func.count(SafetyIncidentAction.id))
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < assessment_at,
            SafetyIncident.severity.in_({"high", "critical"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    corrective_action_counts = {
        "outstanding": len(action_rows),
        "open": 0,
        "in_progress": 0,
        "overdue": 0,
        "due_within_7_days": 0,
        "unassigned": 0,
    }
    due_soon_cutoff = assessment_at + timedelta(days=7)
    for action_status, due_at, assigned_to_employee_id in action_rows:
        corrective_action_counts[action_status] += 1
        if due_at < assessment_at:
            corrective_action_counts["overdue"] += 1
        elif due_at <= due_soon_cutoff:
            corrective_action_counts["due_within_7_days"] += 1
        if assigned_to_employee_id is None:
            corrective_action_counts["unassigned"] += 1

    return {
        "total_incidents": sum(status_counts.values()),
        "unresolved_incidents": unresolved_count,
        "critical_unresolved_incidents": critical_unresolved_count,
        "new_reports": status_counts["reported"],
        "acknowledged_incidents": status_counts["acknowledged"],
        "actions_in_progress": status_counts["under_investigation"] + status_counts["action_assigned"],
        "monitoring_incidents": status_counts["monitoring"],
        "resolved_incidents": status_counts["resolved"] + status_counts["closed"],
        "unresolved_aging": aging_counts,
        "oldest_unresolved_age_days": oldest_unresolved_age_days,
        "active_hazards": active_hazards,
        "critical_active_hazards": critical_active_hazards,
        "active_stop_work_actions": active_stop_work_actions,
        "active_operational_restrictions": active_restrictions,
        "high_risk_unresolved_matters": high_risk_unresolved_matters,
        "suspended_machinery_authorisations": suspended_machinery_authorisations,
        "incident_category_trends": incident_category_trends,
        "incident_location_trends": incident_location_trends,
        "corrective_actions": corrective_action_counts,
        "overdue_high_risk_incident_actions": overdue_high_risk_incident_actions,
        "status_counts": status_counts,
    }


@router.get("/{incident_id}", response_model=SafetyIncidentRead)
def get_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return _incident_or_404(db, company_id, incident_id)


@router.post("/{incident_id}/assignment", response_model=SafetyIncidentRead)
def assign_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentAssignment,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Resolved or closed incidents cannot be reassigned.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at)
        .where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        )
        .order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc())
        .limit(1)
    )
    if payload.event_at < max(incident.reported_at, latest_event_at or incident.reported_at):
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    previous_assignee_id = incident.assigned_to_employee_id
    if previous_assignee_id == payload.assigned_to_employee_id:
        raise HTTPException(status_code=409, detail="The incident is already assigned to this employee.")
    incident.assigned_to_employee_id = payload.assigned_to_employee_id
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type="assignment_changed",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_assigned_to_employee_id=previous_assignee_id,
        new_assigned_to_employee_id=payload.assigned_to_employee_id,
        details=payload.details,
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.assignment_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_assigned_to_employee_id": str(previous_assignee_id) if previous_assignee_id else None,
            "new_assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise



@router.post("/{incident_id}/evacuation-activations", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_evacuation_activation(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEvacuationActivationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.event_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Evacuation event cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Evacuation event must not precede the latest incident timeline event.")
    details = "; ".join([
        f"Travel classification: {payload.travel_classification}",
        f"Request/activation status: {payload.activation_status}",
        f"Provider or arrangement: {payload.provider_or_arrangement or 'Not recorded'}",
        f"Service reference: {payload.service_reference or 'Not recorded'}",
        f"Activation confirmation reference: {payload.activation_confirmation_reference or 'Not recorded'}",
        f"Cost treatment: {payload.cost_treatment}",
        f"Cost reference: {payload.cost_reference or 'Not recorded'}",
        f"Details: {payload.details}",
    ])
    event = SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="emergency_evacuation_recorded", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id, details=details,
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_evacuation_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"travel_classification": payload.travel_classification, "activation_status": payload.activation_status, "cost_treatment": payload.cost_treatment, "event_at": payload.event_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/evacuation-activations", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_evacuation_activations(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_evacuation_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-actions", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.action_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Emergency action cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.action_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Emergency action must not precede the latest incident timeline event.")
    detail_parts = [
        f"Action type: {payload.action_type}",
        f"Action taken: {payload.action_taken}",
        f"People affected summary: {payload.people_affected_summary or 'Not recorded'}",
        f"People accounted for: {payload.people_accounted_for_status}",
        f"Responsible management contact: {payload.management_contact or 'Not recorded'}",
        f"Evacuation/assistance/transport arrangements actually undertaken: {payload.arrangement_details or 'Not recorded'}",
        f"Evidence reference: {payload.evidence_reference or 'Not recorded'}",
        f"Follow-up: {payload.follow_up or 'Not recorded'}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_action_recorded",
        event_at=payload.action_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_action_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"action_type": payload.action_type, "people_accounted_for_status": payload.people_accounted_for_status, "action_at": payload.action_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-actions", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_action_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-contact-notifications", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_contact_notification(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyContactNotificationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.notified_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Contact notification cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.notified_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Contact notification must not precede the latest incident timeline event.")
    detail_parts = [
        f"Emergency contact notified: {payload.contact_name}",
        f"Organisation: {payload.organisation or 'Not recorded'}",
        f"Contact reference: {payload.contact_reference or 'Not recorded'}",
        f"Method: {payload.method}",
        f"Outcome: {payload.outcome}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_contact_notified",
        event_at=payload.notified_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_contact_notified",
        entity_type="safety_incident", entity_id=incident_id,
        details={"contact_name": payload.contact_name, "method": payload.method, "outcome": payload.outcome, "notified_at": payload.notified_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-contact-notifications", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_contact_notifications(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_contact_notified",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.get("/{incident_id}/events", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_events(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)
    ).all()



_ALLOWED_TRANSITIONS = {
    "reported": {"acknowledged"},
    "acknowledged": {"under_investigation"},
    "under_investigation": {"action_assigned", "monitoring"},
    "action_assigned": {"under_investigation", "monitoring"},
    "monitoring": {"under_investigation", "resolved"},
    "resolved": {"closed"},
    "closed": {"under_investigation"},
}


@router.post("/{incident_id}/transitions", response_model=SafetyIncidentRead)
def transition_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")

    previous_status = incident.status
    if payload.new_status not in _ALLOWED_TRANSITIONS[previous_status]:
        raise HTTPException(
            status_code=409,
            detail=f"Transition from {previous_status} to {payload.new_status} is not permitted.",
        )
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Transition event cannot precede the incident report.")
    if previous_status != "closed" and payload.reopening_reason is not None:
        raise HTTPException(status_code=422, detail="A reopening reason may only be supplied when reopening a closed incident.")
    if previous_status == "closed":
        if not payload.reopening_reason:
            raise HTTPException(status_code=422, detail="A specific reopening reason is required.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Reopening timestamp cannot precede the latest incident timeline event.")

    if payload.new_status == "resolved":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        conclusion_query = select(SafetyIncidentInvestigationConclusion.id).where(
            SafetyIncidentInvestigationConclusion.company_id == company_id,
            SafetyIncidentInvestigationConclusion.incident_id == incident_id,
        )
        if latest_reopening_at is not None:
            conclusion_query = conclusion_query.where(SafetyIncidentInvestigationConclusion.recorded_at > latest_reopening_at)
        conclusion_id = db.scalar(conclusion_query.order_by(
            SafetyIncidentInvestigationConclusion.recorded_at.desc(),
            SafetyIncidentInvestigationConclusion.id.desc(),
        ).limit(1))
        if conclusion_id is None:
            raise HTTPException(status_code=409, detail="A formal investigation conclusion must be recorded before the incident can be resolved.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Resolution timestamp cannot precede the latest incident timeline event.")
        actions = db.scalars(select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.id)).all()
        for action in actions:
            if action.status != "completed":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} must be completed before the incident can be resolved.")
            latest_verification = db.scalar(select(SafetyIncidentActionVerification).where(
                SafetyIncidentActionVerification.company_id == company_id,
                SafetyIncidentActionVerification.incident_id == incident_id,
                SafetyIncidentActionVerification.action_id == action.id,
            ).order_by(SafetyIncidentActionVerification.verified_at.desc(), SafetyIncidentActionVerification.id.desc()).limit(1))
            if latest_verification is None or latest_verification.outcome != "effective":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} requires a latest independent effectiveness verification with outcome effective before the incident can be resolved.")
        incident.resolved_at = payload.event_at
        incident.resolution_notes = payload.resolution_notes
        event_type = "resolved"
    elif payload.new_status == "closed":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        closure_review = db.scalar(select(SafetyIncidentClosureReview.id).where(
            SafetyIncidentClosureReview.company_id == company_id,
            SafetyIncidentClosureReview.incident_id == incident_id,
            *([SafetyIncidentClosureReview.reviewed_at > latest_reopening_at] if latest_reopening_at is not None else []),
        ).order_by(SafetyIncidentClosureReview.reviewed_at.desc(), SafetyIncidentClosureReview.id.desc()).limit(1))
        if closure_review is None:
            raise HTTPException(status_code=409, detail="A formal closure review must be recorded before the incident can be closed.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Closure timestamp cannot precede the latest incident timeline event.")
        event_type = "closed"
    elif previous_status == "closed":
        event_type = "reopened"
    elif payload.new_status == "acknowledged":
        event_type = "acknowledged"
    elif payload.new_status == "under_investigation":
        event_type = "investigation_started"
    else:
        event_type = "status_changed"

    incident.status = payload.new_status
    if previous_status == "closed":
        incident.resolved_at = None
        incident.resolution_notes = None
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_status=previous_status,
        new_status=payload.new_status,
        details=(f"{payload.details} Reopening reason: {payload.reopening_reason}" if previous_status == "closed" else payload.details),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.status_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_status": previous_status,
            "new_status": payload.new_status,
            "reopening_reason": payload.reopening_reason if previous_status == "closed" else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions", response_model=SafetyIncidentActionRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be added to a resolved or closed incident.")
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the incident report.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), payload.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the latest incident timeline event.")
    action = SafetyIncidentAction(
        company_id=company_id,
        incident_id=incident_id,
        title=payload.title,
        description=payload.description,
        assigned_to_employee_id=payload.assigned_to_employee_id,
        due_at=payload.due_at,
        status="open",
        created_by_user_id=auth.user.id,
    )
    db.add(action)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="corrective_action_created",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_created",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions", response_model=list[SafetyIncidentActionRead])
def list_safety_incident_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
    ).all()



@router.post("/{incident_id}/actions/{action_id}/progress", response_model=SafetyIncidentActionProgressRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionProgressCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"} or action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Progress can only be recorded for an open action on an unresolved incident.")
    reporter = db.scalar(select(Employee).where(
        Employee.id == payload.reported_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if reporter is None:
        raise HTTPException(status_code=404, detail="Progress-reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.progress_at.date(),
        detail="The progress reporter must be employed on the recorded progress date.",
    )
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.progress_at < action.created_at or (latest_event_at is not None and payload.progress_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Progress timestamp cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionProgressUpdate(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        progress_at=payload.progress_at, progress_summary=payload.progress_summary,
        blockers=payload.blockers, next_steps=payload.next_steps,
        reported_by_employee_id=payload.reported_by_employee_id,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_progress_recorded", event_at=payload.progress_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.progress_summary} (corrective action {action_id}; progress update {record.id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_progress_recorded",
        entity_type="safety_incident_action_progress_update", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "reported_by_employee_id": str(payload.reported_by_employee_id), "has_blockers": bool(payload.blockers)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/progress", response_model=list[SafetyIncidentActionProgressRead])
def list_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionProgressUpdate).where(
        SafetyIncidentActionProgressUpdate.company_id == company_id,
        SafetyIncidentActionProgressUpdate.incident_id == incident_id,
        SafetyIncidentActionProgressUpdate.action_id == action_id,
    ).order_by(SafetyIncidentActionProgressUpdate.progress_at, SafetyIncidentActionProgressUpdate.id)).all()


_ACTION_TRANSITIONS = {
    "open": {"in_progress", "completed", "cancelled"},
    "in_progress": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


@router.post("/{incident_id}/actions/{action_id}/transitions", response_model=SafetyIncidentActionRead)
def transition_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    action_id: UUID,
    payload: SafetyIncidentActionTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.id == action_id,
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).with_for_update()
    )
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    previous_status = action.status
    if payload.new_status not in _ACTION_TRANSITIONS[previous_status]:
        raise HTTPException(status_code=409, detail=f"Corrective action transition from {previous_status} to {payload.new_status} is not permitted.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if payload.event_at < action.created_at or (latest_event_at is not None and payload.event_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede its creation or the latest incident timeline event.")
    action.status = payload.new_status
    if payload.new_status == "cancelled":
        action.cancellation_reason = payload.cancellation_reason
    if payload.new_status == "completed":
        completing_employee = db.scalar(select(Employee).where(
            Employee.id == payload.completed_by_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if completing_employee is None:
            raise HTTPException(status_code=404, detail="Completing employee not found in this company.")
        require_employee_employment_on(
            db, completing_employee, payload.event_at.date(),
            detail="The completing employee must be employed on the recorded completion date.",
        )
        action.completed_at = payload.event_at
        action.completed_by_employee_id = completing_employee.id
        action.completion_notes = payload.completion_notes
        event_type = "corrective_action_completed"
    else:
        event_type = "corrective_action_status_changed"
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title}; {previous_status} -> {payload.new_status})" + (f" Completed by employee: {payload.completed_by_employee_id}" if payload.new_status == "completed" else "") + (f" Cancellation reason: {payload.cancellation_reason}" if payload.new_status == "cancelled" else ""),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_status_changed",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "previous_status": previous_status, "new_status": payload.new_status, "completed_by_employee_id": str(payload.completed_by_employee_id) if payload.new_status == "completed" else None, "cancellation_reason": payload.cancellation_reason if payload.new_status == "cancelled" else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions/{action_id}/assignments", response_model=SafetyIncidentActionAssignmentRead, status_code=status.HTTP_201_CREATED)
def reassign_safety_incident_action(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionAssignmentCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be reassigned on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can be reassigned.")
    if payload.event_at < action.created_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede corrective action creation.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.new_employee_id is not None:
        employee = db.scalar(select(Employee).where(
            Employee.id == payload.new_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if employee is None:
            raise HTTPException(status_code=404, detail="Assignee not found in this company.")
        require_employee_employment_interval(
            db, employee, payload.event_at.date(), action.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    previous_employee_id = action.assigned_to_employee_id
    if previous_employee_id == payload.new_employee_id:
        raise HTTPException(status_code=409, detail="Corrective action is already assigned to that employee.")
    record = SafetyIncidentActionAssignmentEvent(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_employee_id=previous_employee_id, new_employee_id=payload.new_employee_id,
        event_at=payload.event_at, details=payload.details, recorded_by_user_id=auth.user.id,
    )
    action.assigned_to_employee_id = payload.new_employee_id
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_assignment_changed", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action_id}; assigned employee {previous_employee_id} -> {payload.new_employee_id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_reassigned",
        entity_type="safety_incident_action", entity_id=action_id,
        details={"incident_id": str(incident_id), "previous_employee_id": str(previous_employee_id) if previous_employee_id else None, "new_employee_id": str(payload.new_employee_id) if payload.new_employee_id else None},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/assignments", response_model=list[SafetyIncidentActionAssignmentRead])
def list_safety_incident_action_assignments(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionAssignmentEvent).where(
        SafetyIncidentActionAssignmentEvent.company_id == company_id,
        SafetyIncidentActionAssignmentEvent.incident_id == incident_id,
        SafetyIncidentActionAssignmentEvent.action_id == action_id,
    ).order_by(SafetyIncidentActionAssignmentEvent.event_at, SafetyIncidentActionAssignmentEvent.id)).all()



@router.post("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=SafetyIncidentActionDueDateRevisionRead, status_code=status.HTTP_201_CREATED)
def revise_safety_incident_action_due_date(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionDueDateRevisionCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Due dates cannot be revised on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can have their due date revised.")
    if payload.new_due_at == action.due_at:
        raise HTTPException(status_code=409, detail="The revised due date must differ from the current due date.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.revised_at < action.created_at or (latest_event_at is not None and payload.revised_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Due-date revision cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionDueDateRevision(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_due_at=action.due_at, new_due_at=payload.new_due_at,
        revised_at=payload.revised_at, reason=payload.reason,
        recorded_by_user_id=auth.user.id,
    )
    action.due_at = payload.new_due_at
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_due_date_changed", event_at=payload.revised_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.reason} (corrective action {action_id}; due date {record.previous_due_at.isoformat()} -> {record.new_due_at.isoformat()})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_due_date_revised",
        entity_type="safety_incident_action_due_date_revision", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "previous_due_at": record.previous_due_at.isoformat(), "new_due_at": record.new_due_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=list[SafetyIncidentActionDueDateRevisionRead])
def list_safety_incident_action_due_date_revisions(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionDueDateRevision).where(
        SafetyIncidentActionDueDateRevision.company_id == company_id,
        SafetyIncidentActionDueDateRevision.incident_id == incident_id,
        SafetyIncidentActionDueDateRevision.action_id == action_id,
    ).order_by(SafetyIncidentActionDueDateRevision.revised_at, SafetyIncidentActionDueDateRevision.id)).all()



@router.post("/{incident_id}/actions/{action_id}/verifications", response_model=SafetyIncidentActionVerificationRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_verification(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionVerificationCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.verified_at, label="Corrective-action verification timestamp"
    )
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if action.status != "completed" or action.completed_at is None:
        raise HTTPException(status_code=409, detail="Corrective action effectiveness can only be verified after completion.")
    if payload.verified_at <= action.completed_at:
        raise HTTPException(status_code=422, detail="Effectiveness verification must occur after action completion.")
    verifier = db.scalar(select(Employee).where(
        Employee.id == payload.verified_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if verifier is None:
        raise HTTPException(status_code=404, detail="Verification employee not found in this company.")
    require_employee_employment_on(
        db, verifier, payload.verified_at.date(),
        detail="The verifier must be employed on the recorded verification date.",
    )
    if action.assigned_to_employee_id == payload.verified_by_employee_id:
        raise HTTPException(status_code=409, detail="The corrective action assignee cannot independently verify its effectiveness.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.verified_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Verification cannot precede the latest incident timeline event.")
    record = SafetyIncidentActionVerification(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        outcome=payload.outcome, notes=payload.notes, verified_at=payload.verified_at,
        verified_by_employee_id=payload.verified_by_employee_id,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_verification_recorded", event_at=payload.verified_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action_id}; effectiveness: {payload.outcome}; verification {record.id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_effectiveness_verified",
        entity_type="safety_incident_action_verification", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "outcome": payload.outcome, "verified_by_employee_id": str(payload.verified_by_employee_id)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/verifications", response_model=list[SafetyIncidentActionVerificationRead])
def list_safety_incident_action_verifications(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionVerification).where(
        SafetyIncidentActionVerification.company_id == company_id,
        SafetyIncidentActionVerification.incident_id == incident_id,
        SafetyIncidentActionVerification.action_id == action_id,
    ).order_by(SafetyIncidentActionVerification.verified_at, SafetyIncidentActionVerification.id)).all()


@router.post("/{incident_id}/findings", response_model=SafetyIncidentFindingRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_finding(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentFindingCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status not in {"under_investigation", "action_assigned", "monitoring"}:
        raise HTTPException(status_code=409, detail="Investigation findings can only be recorded while the incident is under investigation or monitoring.")
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Finding event cannot precede the incident report.")
    if payload.observed_at is not None and payload.observed_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Finding observation cannot precede the incident occurrence.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Finding event cannot precede the latest incident timeline event.")
    finding = SafetyIncidentFinding(
        company_id=company_id,
        incident_id=incident_id,
        finding_type=payload.finding_type,
        statement=payload.statement,
        source_person=payload.source_person,
        observed_at=payload.observed_at,
        recorded_by_user_id=auth.user.id,
    )
    db.add(finding)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="finding_recorded",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (finding {finding.id}: {payload.finding_type})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.investigation_finding_recorded",
        entity_type="safety_incident_finding",
        entity_id=finding.id,
        details={"incident_id": str(incident_id), "finding_type": payload.finding_type},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(finding)
        return finding
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/findings", response_model=list[SafetyIncidentFindingRead])
def list_safety_incident_findings(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentFinding).where(
            SafetyIncidentFinding.company_id == company_id,
            SafetyIncidentFinding.incident_id == incident_id,
        ).order_by(SafetyIncidentFinding.recorded_at, SafetyIncidentFinding.id)
    ).all()



@router.post("/{incident_id}/findings/{finding_id}/reviews", response_model=SafetyIncidentFindingReviewRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_finding_review(
    company_id: UUID,
    incident_id: UUID,
    finding_id: UUID,
    payload: SafetyIncidentFindingReviewCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    AuthorisationDefinition,
    Employee,
    Department,
    EmployeeOperationalAuthorisation,
    MachineryType,
    MachineryTypeAuthorisationRequirement,
    MachineryAsset,
    Project,
    ProjectLocation,
    SafetyIncident,
    SafetyIncidentAction,
    SafetyIncidentActionVerification,
    SafetyIncidentActionAssignmentEvent,
    SafetyIncidentActionDueDateRevision,
    SafetyIncidentActionProgressUpdate,
    SafetyIncidentEvent,
    SafetyIncidentFinding,
    SafetyIncidentFindingReview,
    SafetyIncidentFindingSupersession,
    SafetyIncidentInvestigationConclusion,
    SafetyIncidentClosureReview,
    SafetyHazard,
    SafetyHazardAssignmentEvent,
    SafetyHazardRiskAssessmentEvent,
    AuditLog,
    SafetyStopWorkAction,
    SafetyStopWorkTarget,
    SafetyOperationalRestriction,
    SafetyRestrictionTarget,
)
from app.schemas.safety_incident import (
    SafetyIncidentActionCreate,
    SafetyIncidentActionRead,
    SafetyIncidentActionTransition,
    SafetyIncidentActionVerificationCreate,
    SafetyIncidentActionAssignmentCreate,
    SafetyIncidentActionAssignmentRead,
    SafetyIncidentActionDueDateRevisionCreate,
    SafetyIncidentActionDueDateRevisionRead,
    SafetyIncidentActionProgressCreate,
    SafetyIncidentActionProgressRead,
    SafetyIncidentActionVerificationRead,
    SafetyIncidentAssignment,
    SafetyIncidentCreate,
    SafetyIncidentEventRead,
    SafetyIncidentFindingCreate,
    SafetyIncidentFindingRead,
    SafetyIncidentFindingReviewCreate,
    SafetyIncidentFindingReviewRead,
    SafetyIncidentFindingSupersessionCreate,
    SafetyIncidentFindingSupersessionRead,
    SafetyIncidentInvestigationConclusionCreate,
    SafetyIncidentClosureReviewCreate,
    SafetyIncidentInvestigationConclusionRead,
    SafetyIncidentClosureReviewRead,
    SafetyIncidentEmergencyContactNotificationCreate,
    SafetyIncidentEmergencyActionCreate,
    SafetyIncidentEvacuationActivationCreate,
    SafetyIncidentRead,
    SafetyIncidentTransition,
    SafetyHazardCreate,
    SafetyHazardRead,
    SafetyHazardAssignmentChange,
    SafetyHazardAssignmentRead,
    SafetyHazardRiskAssessmentCreate,
    SafetyHazardRiskAssessmentRead,
    SafetyHazardTransition,
    SafetyHazardStatusChange,
    SafetyHazardStatusHistoryRead,
    SafetyStopWorkActionCreate,
    SafetyStopWorkActionRead,
    SafetyStopWorkResumeCreate,
    SafetyOperationalRestrictionCreate,
    SafetyOperationalRestrictionRead,
    SafetyRestrictionManagementApprovalCreate,
    SafetyRestrictionClearCreate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.safety_event_time import require_safety_event_time_not_future
from app.services.employment_eligibility import (
    require_employee_employment_interval,
    require_employee_employment_on,
)
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/incidents",
    tags=["Safety Incidents"],
)


def _incident_or_404(db: Session, company_id: UUID, incident_id: UUID) -> SafetyIncident:
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    return incident


def _require_company_reference(db: Session, model, record_id: UUID | None, company_id: UUID, label: str) -> None:
    if record_id is None:
        return
    found = db.scalar(
        select(model.id).where(
            model.id == record_id,
            model.company_id == company_id,
        )
    )
    if found is None:
        raise HTTPException(status_code=404, detail=f"{label} not found in this company.")


def _audit(db: Session, auth: CurrentAuth, request: Request, company_id: UUID, incident: SafetyIncident) -> None:
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.created",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "severity": incident.severity,
            "status": incident.status,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.get("", response_model=list[SafetyIncidentRead])
def list_safety_incidents(
    company_id: UUID,
    incident_status: str | None = Query(default=None, alias="status", pattern="^(reported|acknowledged|under_investigation|action_assigned|monitoring|resolved|closed)$"),
    severity: str | None = Query(default=None, pattern="^(critical|high|moderate|low)$"),
    machinery_asset_id: UUID | None = None,
    category: str | None = Query(default=None, min_length=1, max_length=60),
    reported_by_employee_id: UUID | None = None,
    assigned_to_employee_id: UUID | None = None,
    search_term: str | None = Query(default=None, alias="search", min_length=2, max_length=100),
    occurred_from: datetime | None = Query(default=None),
    occurred_to: datetime | None = Query(default=None),
    reported_from: datetime | None = Query(default=None),
    reported_to: datetime | None = Query(default=None),
    sort_by: str = Query(default="occurred_at", pattern="^(occurred_at|reported_at|severity|status|category|incident_code)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    response: Response = None,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    for label, value in (
        ("occurred_from", occurred_from), ("occurred_to", occurred_to),
        ("reported_from", reported_from), ("reported_to", reported_to),
    ):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise HTTPException(status_code=422, detail=f"{label} must include a timezone.")
    if occurred_from is not None and occurred_to is not None and occurred_from > occurred_to:
        raise HTTPException(status_code=422, detail="Occurrence date range is invalid.")
    if reported_from is not None and reported_to is not None and reported_from > reported_to:
        raise HTTPException(status_code=422, detail="Report date range is invalid.")
    statement = select(SafetyIncident).where(SafetyIncident.company_id == company_id)
    if occurred_from is not None:
        statement = statement.where(SafetyIncident.occurred_at >= occurred_from)
    if occurred_to is not None:
        statement = statement.where(SafetyIncident.occurred_at <= occurred_to)
    if reported_from is not None:
        statement = statement.where(SafetyIncident.reported_at >= reported_from)
    if reported_to is not None:
        statement = statement.where(SafetyIncident.reported_at <= reported_to)
    if incident_status is not None:
        statement = statement.where(SafetyIncident.status == incident_status)
    if severity is not None:
        statement = statement.where(SafetyIncident.severity == severity)
    if machinery_asset_id is not None:
        statement = statement.where(SafetyIncident.machinery_asset_id == machinery_asset_id)
    if category is not None:
        statement = statement.where(SafetyIncident.category == category.strip())
    if reported_by_employee_id is not None:
        statement = statement.where(SafetyIncident.reported_by_employee_id == reported_by_employee_id)
    if assigned_to_employee_id is not None:
        statement = statement.where(SafetyIncident.assigned_to_employee_id == assigned_to_employee_id)
    if search_term is not None:
        normalized_search = search_term.strip()
        if len(normalized_search) < 2:
            raise HTTPException(status_code=422, detail="search must contain at least 2 non-whitespace characters.")
        escaped_search = normalized_search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped_search}%"
        statement = statement.where(or_(
            SafetyIncident.incident_code.ilike(pattern, escape="\\"),
            SafetyIncident.description.ilike(pattern, escape="\\"),
        ))
    total_count = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery())) or 0
    response.headers["X-Total-Count"] = str(total_count)
    response.headers["X-Page-Limit"] = str(limit)
    response.headers["X-Page-Offset"] = str(offset)
    sort_columns = {
        "occurred_at": SafetyIncident.occurred_at,
        "reported_at": SafetyIncident.reported_at,
        "severity": SafetyIncident.severity,
        "status": SafetyIncident.status,
        "category": SafetyIncident.category,
        "incident_code": SafetyIncident.incident_code,
    }
    sort_column = sort_columns[sort_by]
    sort_expression = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    return db.scalars(
        statement.order_by(sort_expression, SafetyIncident.id.asc())
        .offset(offset)
        .limit(limit)
    ).all()


@router.post("", response_model=SafetyIncidentRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident(
    company_id: UUID,
    payload: SafetyIncidentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    employee_ids = {payload.reported_by_employee_id}
    if payload.assigned_to_employee_id is not None:
        employee_ids.add(payload.assigned_to_employee_id)
    locked_employees = db.scalars(
        select(Employee)
        .where(Employee.company_id == company_id, Employee.id.in_(employee_ids))
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    employees_by_id = {employee.id: employee for employee in locked_employees}
    reporter = employees_by_id.get(payload.reported_by_employee_id)
    if reporter is None:
        raise HTTPException(status_code=404, detail="Reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.reported_at.date(),
        detail="The reporting employee must be employed on the recorded report date.",
    )
    if payload.assigned_to_employee_id is not None:
        assignee = employees_by_id.get(payload.assigned_to_employee_id)
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.reported_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    _require_company_reference(db, MachineryAsset, payload.machinery_asset_id, company_id, "Machinery asset")
    _require_company_reference(db, Project, payload.project_id, company_id, "Project")
    _require_company_reference(db, ProjectLocation, payload.project_location_id, company_id, "Project location")

    incident = SafetyIncident(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        status="reported",
        **payload.model_dump(),
    )
    db.add(incident)
    try:
        db.flush()
        db.add(SafetyIncidentEvent(
            company_id=company_id,
            incident_id=incident.id,
            event_type="reported",
            event_at=incident.reported_at,
            recorded_by_user_id=auth.user.id,
            new_status="reported",
            details="Initial incident report recorded.",
        ))
        _audit(db, auth, request, company_id, incident)
        db.commit()
        db.refresh(incident)
        return incident
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An incident with this code already exists.")
    except Exception:
        db.rollback()
        raise


@router.get("/corrective-actions/overdue", response_model=list[SafetyIncidentActionRead])
def list_overdue_safety_corrective_actions(
    company_id: UUID,
    as_of: datetime | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    if as_of is not None and (as_of.tzinfo is None or as_of.utcoffset() is None):
        raise HTTPException(status_code=422, detail="The overdue assessment timestamp must include a timezone.")
    cutoff = as_of or datetime.now(timezone.utc)
    statement = (
        select(SafetyIncidentAction)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < cutoff,
            SafetyIncident.status.not_in({"resolved", "closed"}),
        )
        .order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
        .offset(offset)
        .limit(limit)
    )
    return db.scalars(statement).all()


@router.get("/dashboard/summary")
def get_safety_incident_dashboard_summary(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    known_statuses = (
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring", "resolved", "closed",
    )
    grouped_counts = db.execute(
        select(SafetyIncident.status, func.count(SafetyIncident.id))
        .where(SafetyIncident.company_id == company_id)
        .group_by(SafetyIncident.status)
    ).all()
    status_counts = {incident_status: 0 for incident_status in known_statuses}
    for incident_status, count in grouped_counts:
        status_counts[incident_status] = count

    unresolved_statuses = {
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring",
    }
    unresolved_count = sum(status_counts[value] for value in unresolved_statuses)
    assessment_at = datetime.now(timezone.utc)
    category_window_start = assessment_at - timedelta(days=30)
    category_rows = db.execute(
        select(SafetyIncident.category, func.count(SafetyIncident.id))
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(SafetyIncident.category)
        .order_by(func.count(SafetyIncident.id).desc(), SafetyIncident.category.asc())
    ).all()
    location_rows = db.execute(
        select(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
            func.count(SafetyIncident.id),
        )
        .outerjoin(
            ProjectLocation,
            (ProjectLocation.id == SafetyIncident.project_location_id)
            & (ProjectLocation.company_id == SafetyIncident.company_id),
        )
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
        )
        .order_by(func.count(SafetyIncident.id).desc(), ProjectLocation.name.asc().nulls_last())
    ).all()
    incident_location_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, _, _, count in location_rows),
        "by_location": [
            {
                "location_id": str(location_id) if location_id else None,
                "location_code": code,
                "location_name": name or "Location not recorded",
                "count": count,
            }
            for location_id, code, name, count in location_rows
        ],
    }
    incident_category_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, count in category_rows),
        "by_category": [
            {"category": category, "count": count}
            for category, count in category_rows
        ],
    }
    unresolved_reported_at = db.scalars(
        select(SafetyIncident.reported_at).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    aging_counts = {
        "under_1_day": 0,
        "1_to_7_days": 0,
        "7_to_30_days": 0,
        "30_days_or_more": 0,
    }
    oldest_unresolved_age_days = None
    for reported_at in unresolved_reported_at:
        age_seconds = max(0, (assessment_at - reported_at).total_seconds())
        age_days = int(age_seconds // 86400)
        oldest_unresolved_age_days = max(oldest_unresolved_age_days or 0, age_days)
        if age_seconds < 86400:
            aging_counts["under_1_day"] += 1
        elif age_seconds < 7 * 86400:
            aging_counts["1_to_7_days"] += 1
        elif age_seconds < 30 * 86400:
            aging_counts["7_to_30_days"] += 1
        else:
            aging_counts["30_days_or_more"] += 1
    critical_unresolved_count = db.scalar(
        select(func.count(SafetyIncident.id)).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.severity == "critical",
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    action_rows = db.execute(
        select(SafetyIncidentAction.status, SafetyIncidentAction.due_at, SafetyIncidentAction.assigned_to_employee_id)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    active_hazard_statuses = {"reported", "acknowledged", "immediate_action", "under_assessment", "action_assigned", "monitoring"}
    active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    critical_active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.severity == "critical",
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    active_stop_work_actions = db.scalar(
        select(func.count(SafetyStopWorkAction.id)).where(
            SafetyStopWorkAction.company_id == company_id,
            SafetyStopWorkAction.status.in_({"active", "review_pending"}),
        )
    ) or 0
    active_restrictions = db.scalar(
        select(func.count(SafetyOperationalRestriction.id)).where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
        )
    ) or 0

    high_risk_unresolved_matters = {
        "incidents": db.scalar(
            select(func.count(SafetyIncident.id)).where(
                SafetyIncident.company_id == company_id,
                SafetyIncident.severity.in_({"critical", "high"}),
                SafetyIncident.status.in_(unresolved_statuses),
            )
        ) or 0,
        "hazards": db.scalar(
            select(func.count(SafetyHazard.id)).where(
                SafetyHazard.company_id == company_id,
                SafetyHazard.severity.in_({"critical", "high"}),
                SafetyHazard.status.in_(active_hazard_statuses),
            )
        ) or 0,
        "operational_restrictions": db.scalar(
            select(func.count(SafetyOperationalRestriction.id)).where(
                SafetyOperationalRestriction.company_id == company_id,
                SafetyOperationalRestriction.severity.in_({"critical", "high"}),
                SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
            )
        ) or 0,
    }

    machinery_authorisation_definition_ids = select(
        MachineryTypeAuthorisationRequirement.authorisation_definition_id
    ).join(
        MachineryType,
        (MachineryType.id == MachineryTypeAuthorisationRequirement.machinery_type_id)
        & (MachineryType.company_id == MachineryTypeAuthorisationRequirement.company_id),
    ).where(
        MachineryTypeAuthorisationRequirement.company_id == company_id,
        MachineryTypeAuthorisationRequirement.is_required.is_(True),
        MachineryType.requires_operator_authorisation.is_(True),
        MachineryType.is_active.is_(True),
    )
    suspended_machinery_authorisation_rows = db.execute(
        select(
            AuthorisationDefinition.code,
            AuthorisationDefinition.name,
            func.count(EmployeeOperationalAuthorisation.id),
        )
        .join(
            EmployeeOperationalAuthorisation,
            (EmployeeOperationalAuthorisation.authorisation_definition_id == AuthorisationDefinition.id)
            & (EmployeeOperationalAuthorisation.company_id == AuthorisationDefinition.company_id),
        )
        .where(
            AuthorisationDefinition.company_id == company_id,
            AuthorisationDefinition.scope_type == "equipment_type",
            AuthorisationDefinition.id.in_(machinery_authorisation_definition_ids),
            EmployeeOperationalAuthorisation.status == "suspended",
            EmployeeOperationalAuthorisation.effective_start_date <= assessment_at.date(),
            or_(
                EmployeeOperationalAuthorisation.expiry_date.is_(None),
                EmployeeOperationalAuthorisation.expiry_date >= assessment_at.date(),
            ),
        )
        .group_by(AuthorisationDefinition.code, AuthorisationDefinition.name)
        .order_by(
            func.count(EmployeeOperationalAuthorisation.id).desc(),
            AuthorisationDefinition.code.asc(),
        )
    ).all()
    suspended_machinery_authorisations = {
        "total": sum(count for _, _, count in suspended_machinery_authorisation_rows),
        "by_authorisation": [
            {
                "authorisation_code": code,
                "authorisation_name": name,
                "count": count,
            }
            for code, name, count in suspended_machinery_authorisation_rows
        ],
    }

    overdue_high_risk_incident_actions = db.scalar(
        select(func.count(SafetyIncidentAction.id))
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < assessment_at,
            SafetyIncident.severity.in_({"high", "critical"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    corrective_action_counts = {
        "outstanding": len(action_rows),
        "open": 0,
        "in_progress": 0,
        "overdue": 0,
        "due_within_7_days": 0,
        "unassigned": 0,
    }
    due_soon_cutoff = assessment_at + timedelta(days=7)
    for action_status, due_at, assigned_to_employee_id in action_rows:
        corrective_action_counts[action_status] += 1
        if due_at < assessment_at:
            corrective_action_counts["overdue"] += 1
        elif due_at <= due_soon_cutoff:
            corrective_action_counts["due_within_7_days"] += 1
        if assigned_to_employee_id is None:
            corrective_action_counts["unassigned"] += 1

    return {
        "total_incidents": sum(status_counts.values()),
        "unresolved_incidents": unresolved_count,
        "critical_unresolved_incidents": critical_unresolved_count,
        "new_reports": status_counts["reported"],
        "acknowledged_incidents": status_counts["acknowledged"],
        "actions_in_progress": status_counts["under_investigation"] + status_counts["action_assigned"],
        "monitoring_incidents": status_counts["monitoring"],
        "resolved_incidents": status_counts["resolved"] + status_counts["closed"],
        "unresolved_aging": aging_counts,
        "oldest_unresolved_age_days": oldest_unresolved_age_days,
        "active_hazards": active_hazards,
        "critical_active_hazards": critical_active_hazards,
        "active_stop_work_actions": active_stop_work_actions,
        "active_operational_restrictions": active_restrictions,
        "high_risk_unresolved_matters": high_risk_unresolved_matters,
        "suspended_machinery_authorisations": suspended_machinery_authorisations,
        "incident_category_trends": incident_category_trends,
        "incident_location_trends": incident_location_trends,
        "corrective_actions": corrective_action_counts,
        "overdue_high_risk_incident_actions": overdue_high_risk_incident_actions,
        "status_counts": status_counts,
    }


@router.get("/{incident_id}", response_model=SafetyIncidentRead)
def get_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return _incident_or_404(db, company_id, incident_id)


@router.post("/{incident_id}/assignment", response_model=SafetyIncidentRead)
def assign_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentAssignment,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Resolved or closed incidents cannot be reassigned.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at)
        .where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        )
        .order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc())
        .limit(1)
    )
    if payload.event_at < max(incident.reported_at, latest_event_at or incident.reported_at):
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    previous_assignee_id = incident.assigned_to_employee_id
    if previous_assignee_id == payload.assigned_to_employee_id:
        raise HTTPException(status_code=409, detail="The incident is already assigned to this employee.")
    incident.assigned_to_employee_id = payload.assigned_to_employee_id
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type="assignment_changed",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_assigned_to_employee_id=previous_assignee_id,
        new_assigned_to_employee_id=payload.assigned_to_employee_id,
        details=payload.details,
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.assignment_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_assigned_to_employee_id": str(previous_assignee_id) if previous_assignee_id else None,
            "new_assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise



@router.post("/{incident_id}/evacuation-activations", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_evacuation_activation(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEvacuationActivationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.event_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Evacuation event cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Evacuation event must not precede the latest incident timeline event.")
    details = "; ".join([
        f"Travel classification: {payload.travel_classification}",
        f"Request/activation status: {payload.activation_status}",
        f"Provider or arrangement: {payload.provider_or_arrangement or 'Not recorded'}",
        f"Service reference: {payload.service_reference or 'Not recorded'}",
        f"Activation confirmation reference: {payload.activation_confirmation_reference or 'Not recorded'}",
        f"Cost treatment: {payload.cost_treatment}",
        f"Cost reference: {payload.cost_reference or 'Not recorded'}",
        f"Details: {payload.details}",
    ])
    event = SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="emergency_evacuation_recorded", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id, details=details,
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_evacuation_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"travel_classification": payload.travel_classification, "activation_status": payload.activation_status, "cost_treatment": payload.cost_treatment, "event_at": payload.event_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/evacuation-activations", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_evacuation_activations(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_evacuation_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-actions", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.action_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Emergency action cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.action_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Emergency action must not precede the latest incident timeline event.")
    detail_parts = [
        f"Action type: {payload.action_type}",
        f"Action taken: {payload.action_taken}",
        f"People affected summary: {payload.people_affected_summary or 'Not recorded'}",
        f"People accounted for: {payload.people_accounted_for_status}",
        f"Responsible management contact: {payload.management_contact or 'Not recorded'}",
        f"Evacuation/assistance/transport arrangements actually undertaken: {payload.arrangement_details or 'Not recorded'}",
        f"Evidence reference: {payload.evidence_reference or 'Not recorded'}",
        f"Follow-up: {payload.follow_up or 'Not recorded'}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_action_recorded",
        event_at=payload.action_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_action_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"action_type": payload.action_type, "people_accounted_for_status": payload.people_accounted_for_status, "action_at": payload.action_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-actions", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_action_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-contact-notifications", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_contact_notification(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyContactNotificationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.notified_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Contact notification cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.notified_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Contact notification must not precede the latest incident timeline event.")
    detail_parts = [
        f"Emergency contact notified: {payload.contact_name}",
        f"Organisation: {payload.organisation or 'Not recorded'}",
        f"Contact reference: {payload.contact_reference or 'Not recorded'}",
        f"Method: {payload.method}",
        f"Outcome: {payload.outcome}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_contact_notified",
        event_at=payload.notified_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_contact_notified",
        entity_type="safety_incident", entity_id=incident_id,
        details={"contact_name": payload.contact_name, "method": payload.method, "outcome": payload.outcome, "notified_at": payload.notified_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-contact-notifications", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_contact_notifications(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_contact_notified",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.get("/{incident_id}/events", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_events(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)
    ).all()



_ALLOWED_TRANSITIONS = {
    "reported": {"acknowledged"},
    "acknowledged": {"under_investigation"},
    "under_investigation": {"action_assigned", "monitoring"},
    "action_assigned": {"under_investigation", "monitoring"},
    "monitoring": {"under_investigation", "resolved"},
    "resolved": {"closed"},
    "closed": {"under_investigation"},
}


@router.post("/{incident_id}/transitions", response_model=SafetyIncidentRead)
def transition_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")

    previous_status = incident.status
    if payload.new_status not in _ALLOWED_TRANSITIONS[previous_status]:
        raise HTTPException(
            status_code=409,
            detail=f"Transition from {previous_status} to {payload.new_status} is not permitted.",
        )
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Transition event cannot precede the incident report.")
    if previous_status != "closed" and payload.reopening_reason is not None:
        raise HTTPException(status_code=422, detail="A reopening reason may only be supplied when reopening a closed incident.")
    if previous_status == "closed":
        if not payload.reopening_reason:
            raise HTTPException(status_code=422, detail="A specific reopening reason is required.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Reopening timestamp cannot precede the latest incident timeline event.")

    if payload.new_status == "resolved":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        conclusion_query = select(SafetyIncidentInvestigationConclusion.id).where(
            SafetyIncidentInvestigationConclusion.company_id == company_id,
            SafetyIncidentInvestigationConclusion.incident_id == incident_id,
        )
        if latest_reopening_at is not None:
            conclusion_query = conclusion_query.where(SafetyIncidentInvestigationConclusion.recorded_at > latest_reopening_at)
        conclusion_id = db.scalar(conclusion_query.order_by(
            SafetyIncidentInvestigationConclusion.recorded_at.desc(),
            SafetyIncidentInvestigationConclusion.id.desc(),
        ).limit(1))
        if conclusion_id is None:
            raise HTTPException(status_code=409, detail="A formal investigation conclusion must be recorded before the incident can be resolved.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Resolution timestamp cannot precede the latest incident timeline event.")
        actions = db.scalars(select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.id)).all()
        for action in actions:
            if action.status != "completed":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} must be completed before the incident can be resolved.")
            latest_verification = db.scalar(select(SafetyIncidentActionVerification).where(
                SafetyIncidentActionVerification.company_id == company_id,
                SafetyIncidentActionVerification.incident_id == incident_id,
                SafetyIncidentActionVerification.action_id == action.id,
            ).order_by(SafetyIncidentActionVerification.verified_at.desc(), SafetyIncidentActionVerification.id.desc()).limit(1))
            if latest_verification is None or latest_verification.outcome != "effective":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} requires a latest independent effectiveness verification with outcome effective before the incident can be resolved.")
        incident.resolved_at = payload.event_at
        incident.resolution_notes = payload.resolution_notes
        event_type = "resolved"
    elif payload.new_status == "closed":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        closure_review = db.scalar(select(SafetyIncidentClosureReview.id).where(
            SafetyIncidentClosureReview.company_id == company_id,
            SafetyIncidentClosureReview.incident_id == incident_id,
            *([SafetyIncidentClosureReview.reviewed_at > latest_reopening_at] if latest_reopening_at is not None else []),
        ).order_by(SafetyIncidentClosureReview.reviewed_at.desc(), SafetyIncidentClosureReview.id.desc()).limit(1))
        if closure_review is None:
            raise HTTPException(status_code=409, detail="A formal closure review must be recorded before the incident can be closed.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Closure timestamp cannot precede the latest incident timeline event.")
        event_type = "closed"
    elif previous_status == "closed":
        event_type = "reopened"
    elif payload.new_status == "acknowledged":
        event_type = "acknowledged"
    elif payload.new_status == "under_investigation":
        event_type = "investigation_started"
    else:
        event_type = "status_changed"

    incident.status = payload.new_status
    if previous_status == "closed":
        incident.resolved_at = None
        incident.resolution_notes = None
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_status=previous_status,
        new_status=payload.new_status,
        details=(f"{payload.details} Reopening reason: {payload.reopening_reason}" if previous_status == "closed" else payload.details),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.status_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_status": previous_status,
            "new_status": payload.new_status,
            "reopening_reason": payload.reopening_reason if previous_status == "closed" else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions", response_model=SafetyIncidentActionRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be added to a resolved or closed incident.")
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the incident report.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), payload.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the latest incident timeline event.")
    action = SafetyIncidentAction(
        company_id=company_id,
        incident_id=incident_id,
        title=payload.title,
        description=payload.description,
        assigned_to_employee_id=payload.assigned_to_employee_id,
        due_at=payload.due_at,
        status="open",
        created_by_user_id=auth.user.id,
    )
    db.add(action)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="corrective_action_created",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_created",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions", response_model=list[SafetyIncidentActionRead])
def list_safety_incident_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
    ).all()



@router.post("/{incident_id}/actions/{action_id}/progress", response_model=SafetyIncidentActionProgressRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionProgressCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"} or action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Progress can only be recorded for an open action on an unresolved incident.")
    reporter = db.scalar(select(Employee).where(
        Employee.id == payload.reported_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if reporter is None:
        raise HTTPException(status_code=404, detail="Progress-reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.progress_at.date(),
        detail="The progress reporter must be employed on the recorded progress date.",
    )
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.progress_at < action.created_at or (latest_event_at is not None and payload.progress_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Progress timestamp cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionProgressUpdate(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        progress_at=payload.progress_at, progress_summary=payload.progress_summary,
        blockers=payload.blockers, next_steps=payload.next_steps,
        reported_by_employee_id=payload.reported_by_employee_id,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_progress_recorded", event_at=payload.progress_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.progress_summary} (corrective action {action_id}; progress update {record.id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_progress_recorded",
        entity_type="safety_incident_action_progress_update", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "reported_by_employee_id": str(payload.reported_by_employee_id), "has_blockers": bool(payload.blockers)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/progress", response_model=list[SafetyIncidentActionProgressRead])
def list_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionProgressUpdate).where(
        SafetyIncidentActionProgressUpdate.company_id == company_id,
        SafetyIncidentActionProgressUpdate.incident_id == incident_id,
        SafetyIncidentActionProgressUpdate.action_id == action_id,
    ).order_by(SafetyIncidentActionProgressUpdate.progress_at, SafetyIncidentActionProgressUpdate.id)).all()


_ACTION_TRANSITIONS = {
    "open": {"in_progress", "completed", "cancelled"},
    "in_progress": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


@router.post("/{incident_id}/actions/{action_id}/transitions", response_model=SafetyIncidentActionRead)
def transition_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    action_id: UUID,
    payload: SafetyIncidentActionTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.id == action_id,
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).with_for_update()
    )
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    previous_status = action.status
    if payload.new_status not in _ACTION_TRANSITIONS[previous_status]:
        raise HTTPException(status_code=409, detail=f"Corrective action transition from {previous_status} to {payload.new_status} is not permitted.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if payload.event_at < action.created_at or (latest_event_at is not None and payload.event_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede its creation or the latest incident timeline event.")
    action.status = payload.new_status
    if payload.new_status == "cancelled":
        action.cancellation_reason = payload.cancellation_reason
    if payload.new_status == "completed":
        completing_employee = db.scalar(select(Employee).where(
            Employee.id == payload.completed_by_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if completing_employee is None:
            raise HTTPException(status_code=404, detail="Completing employee not found in this company.")
        require_employee_employment_on(
            db, completing_employee, payload.event_at.date(),
            detail="The completing employee must be employed on the recorded completion date.",
        )
        action.completed_at = payload.event_at
        action.completed_by_employee_id = completing_employee.id
        action.completion_notes = payload.completion_notes
        event_type = "corrective_action_completed"
    else:
        event_type = "corrective_action_status_changed"
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title}; {previous_status} -> {payload.new_status})" + (f" Completed by employee: {payload.completed_by_employee_id}" if payload.new_status == "completed" else "") + (f" Cancellation reason: {payload.cancellation_reason}" if payload.new_status == "cancelled" else ""),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_status_changed",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "previous_status": previous_status, "new_status": payload.new_status, "completed_by_employee_id": str(payload.completed_by_employee_id) if payload.new_status == "completed" else None, "cancellation_reason": payload.cancellation_reason if payload.new_status == "cancelled" else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions/{action_id}/assignments", response_model=SafetyIncidentActionAssignmentRead, status_code=status.HTTP_201_CREATED)
def reassign_safety_incident_action(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionAssignmentCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be reassigned on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can be reassigned.")
    if payload.event_at < action.created_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede corrective action creation.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.new_employee_id is not None:
        employee = db.scalar(select(Employee).where(
            Employee.id == payload.new_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if employee is None:
            raise HTTPException(status_code=404, detail="Assignee not found in this company.")
        require_employee_employment_interval(
            db, employee, payload.event_at.date(), action.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    previous_employee_id = action.assigned_to_employee_id
    if previous_employee_id == payload.new_employee_id:
        raise HTTPException(status_code=409, detail="Corrective action is already assigned to that employee.")
    record = SafetyIncidentActionAssignmentEvent(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_employee_id=previous_employee_id, new_employee_id=payload.new_employee_id,
        event_at=payload.event_at, details=payload.details, recorded_by_user_id=auth.user.id,
    )
    action.assigned_to_employee_id = payload.new_employee_id
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_assignment_changed", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action_id}; assigned employee {previous_employee_id} -> {payload.new_employee_id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_reassigned",
        entity_type="safety_incident_action", entity_id=action_id,
        details={"incident_id": str(incident_id), "previous_employee_id": str(previous_employee_id) if previous_employee_id else None, "new_employee_id": str(payload.new_employee_id) if payload.new_employee_id else None},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/assignments", response_model=list[SafetyIncidentActionAssignmentRead])
def list_safety_incident_action_assignments(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionAssignmentEvent).where(
        SafetyIncidentActionAssignmentEvent.company_id == company_id,
        SafetyIncidentActionAssignmentEvent.incident_id == incident_id,
        SafetyIncidentActionAssignmentEvent.action_id == action_id,
    ).order_by(SafetyIncidentActionAssignmentEvent.event_at, SafetyIncidentActionAssignmentEvent.id)).all()



@router.post("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=SafetyIncidentActionDueDateRevisionRead, status_code=status.HTTP_201_CREATED)
def revise_safety_incident_action_due_date(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionDueDateRevisionCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Due dates cannot be revised on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can have their due date revised.")
    if payload.new_due_at == action.due_at:
        raise HTTPException(status_code=409, detail="The revised due date must differ from the current due date.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.revised_at < action.created_at or (latest_event_at is not None and payload.revised_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Due-date revision cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionDueDateRevision(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_due_at=action.due_at, new_due_at=payload.new_due_at,
        revised_at=payload.revised_at, reason=payload.reason,
        recorded_by_user_id=auth.user.id,
    )
    action.due_at = payload.new_due_at
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_due_date_changed", event_at=payload.revised_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.reason} (corrective action {action_id}; due date {record.previous_due_at.isoformat()} -> {record.new_due_at.isoformat()})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_due_date_revised",
        entity_type="safety_incident_action_due_date_revision", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "previous_due_at": record.previous_due_at.isoformat(), "new_due_at": record.new_due_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=list[SafetyIncidentActionDueDateRevisionRead])
def list_safety_incident_action_due_date_revisions(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionDueDateRevision).where(
        SafetyIncidentActionDueDateRevision.company_id == company_id,
        SafetyIncidentActionDueDateRevision.incident_id == incident_id,
        SafetyIncidentActionDueDateRevision.action_id == action_id,
    ).order_by(SafetyIncidentActionDueDateRevision.revised_at, SafetyIncidentActionDueDateRevision.id)).all()



@router.post("/{incident_id}/actions/{action_id}/verifications", response_model=SafetyIncidentActionVerificationRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_verification(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionVerificationCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    AuthorisationDefinition,
    Employee,
    Department,
    EmployeeOperationalAuthorisation,
    MachineryType,
    MachineryTypeAuthorisationRequirement,
    MachineryAsset,
    Project,
    ProjectLocation,
    SafetyIncident,
    SafetyIncidentAction,
    SafetyIncidentActionVerification,
    SafetyIncidentActionAssignmentEvent,
    SafetyIncidentActionDueDateRevision,
    SafetyIncidentActionProgressUpdate,
    SafetyIncidentEvent,
    SafetyIncidentFinding,
    SafetyIncidentFindingReview,
    SafetyIncidentFindingSupersession,
    SafetyIncidentInvestigationConclusion,
    SafetyIncidentClosureReview,
    SafetyHazard,
    SafetyHazardAssignmentEvent,
    SafetyHazardRiskAssessmentEvent,
    AuditLog,
    SafetyStopWorkAction,
    SafetyStopWorkTarget,
    SafetyOperationalRestriction,
    SafetyRestrictionTarget,
)
from app.schemas.safety_incident import (
    SafetyIncidentActionCreate,
    SafetyIncidentActionRead,
    SafetyIncidentActionTransition,
    SafetyIncidentActionVerificationCreate,
    SafetyIncidentActionAssignmentCreate,
    SafetyIncidentActionAssignmentRead,
    SafetyIncidentActionDueDateRevisionCreate,
    SafetyIncidentActionDueDateRevisionRead,
    SafetyIncidentActionProgressCreate,
    SafetyIncidentActionProgressRead,
    SafetyIncidentActionVerificationRead,
    SafetyIncidentAssignment,
    SafetyIncidentCreate,
    SafetyIncidentEventRead,
    SafetyIncidentFindingCreate,
    SafetyIncidentFindingRead,
    SafetyIncidentFindingReviewCreate,
    SafetyIncidentFindingReviewRead,
    SafetyIncidentFindingSupersessionCreate,
    SafetyIncidentFindingSupersessionRead,
    SafetyIncidentInvestigationConclusionCreate,
    SafetyIncidentClosureReviewCreate,
    SafetyIncidentInvestigationConclusionRead,
    SafetyIncidentClosureReviewRead,
    SafetyIncidentEmergencyContactNotificationCreate,
    SafetyIncidentEmergencyActionCreate,
    SafetyIncidentEvacuationActivationCreate,
    SafetyIncidentRead,
    SafetyIncidentTransition,
    SafetyHazardCreate,
    SafetyHazardRead,
    SafetyHazardAssignmentChange,
    SafetyHazardAssignmentRead,
    SafetyHazardRiskAssessmentCreate,
    SafetyHazardRiskAssessmentRead,
    SafetyHazardTransition,
    SafetyHazardStatusChange,
    SafetyHazardStatusHistoryRead,
    SafetyStopWorkActionCreate,
    SafetyStopWorkActionRead,
    SafetyStopWorkResumeCreate,
    SafetyOperationalRestrictionCreate,
    SafetyOperationalRestrictionRead,
    SafetyRestrictionManagementApprovalCreate,
    SafetyRestrictionClearCreate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.safety_event_time import require_safety_event_time_not_future
from app.services.employment_eligibility import (
    require_employee_employment_interval,
    require_employee_employment_on,
)
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/incidents",
    tags=["Safety Incidents"],
)


def _incident_or_404(db: Session, company_id: UUID, incident_id: UUID) -> SafetyIncident:
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    return incident


def _require_company_reference(db: Session, model, record_id: UUID | None, company_id: UUID, label: str) -> None:
    if record_id is None:
        return
    found = db.scalar(
        select(model.id).where(
            model.id == record_id,
            model.company_id == company_id,
        )
    )
    if found is None:
        raise HTTPException(status_code=404, detail=f"{label} not found in this company.")


def _audit(db: Session, auth: CurrentAuth, request: Request, company_id: UUID, incident: SafetyIncident) -> None:
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.created",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "severity": incident.severity,
            "status": incident.status,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.get("", response_model=list[SafetyIncidentRead])
def list_safety_incidents(
    company_id: UUID,
    incident_status: str | None = Query(default=None, alias="status", pattern="^(reported|acknowledged|under_investigation|action_assigned|monitoring|resolved|closed)$"),
    severity: str | None = Query(default=None, pattern="^(critical|high|moderate|low)$"),
    machinery_asset_id: UUID | None = None,
    category: str | None = Query(default=None, min_length=1, max_length=60),
    reported_by_employee_id: UUID | None = None,
    assigned_to_employee_id: UUID | None = None,
    search_term: str | None = Query(default=None, alias="search", min_length=2, max_length=100),
    occurred_from: datetime | None = Query(default=None),
    occurred_to: datetime | None = Query(default=None),
    reported_from: datetime | None = Query(default=None),
    reported_to: datetime | None = Query(default=None),
    sort_by: str = Query(default="occurred_at", pattern="^(occurred_at|reported_at|severity|status|category|incident_code)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    response: Response = None,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    for label, value in (
        ("occurred_from", occurred_from), ("occurred_to", occurred_to),
        ("reported_from", reported_from), ("reported_to", reported_to),
    ):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise HTTPException(status_code=422, detail=f"{label} must include a timezone.")
    if occurred_from is not None and occurred_to is not None and occurred_from > occurred_to:
        raise HTTPException(status_code=422, detail="Occurrence date range is invalid.")
    if reported_from is not None and reported_to is not None and reported_from > reported_to:
        raise HTTPException(status_code=422, detail="Report date range is invalid.")
    statement = select(SafetyIncident).where(SafetyIncident.company_id == company_id)
    if occurred_from is not None:
        statement = statement.where(SafetyIncident.occurred_at >= occurred_from)
    if occurred_to is not None:
        statement = statement.where(SafetyIncident.occurred_at <= occurred_to)
    if reported_from is not None:
        statement = statement.where(SafetyIncident.reported_at >= reported_from)
    if reported_to is not None:
        statement = statement.where(SafetyIncident.reported_at <= reported_to)
    if incident_status is not None:
        statement = statement.where(SafetyIncident.status == incident_status)
    if severity is not None:
        statement = statement.where(SafetyIncident.severity == severity)
    if machinery_asset_id is not None:
        statement = statement.where(SafetyIncident.machinery_asset_id == machinery_asset_id)
    if category is not None:
        statement = statement.where(SafetyIncident.category == category.strip())
    if reported_by_employee_id is not None:
        statement = statement.where(SafetyIncident.reported_by_employee_id == reported_by_employee_id)
    if assigned_to_employee_id is not None:
        statement = statement.where(SafetyIncident.assigned_to_employee_id == assigned_to_employee_id)
    if search_term is not None:
        normalized_search = search_term.strip()
        if len(normalized_search) < 2:
            raise HTTPException(status_code=422, detail="search must contain at least 2 non-whitespace characters.")
        escaped_search = normalized_search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped_search}%"
        statement = statement.where(or_(
            SafetyIncident.incident_code.ilike(pattern, escape="\\"),
            SafetyIncident.description.ilike(pattern, escape="\\"),
        ))
    total_count = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery())) or 0
    response.headers["X-Total-Count"] = str(total_count)
    response.headers["X-Page-Limit"] = str(limit)
    response.headers["X-Page-Offset"] = str(offset)
    sort_columns = {
        "occurred_at": SafetyIncident.occurred_at,
        "reported_at": SafetyIncident.reported_at,
        "severity": SafetyIncident.severity,
        "status": SafetyIncident.status,
        "category": SafetyIncident.category,
        "incident_code": SafetyIncident.incident_code,
    }
    sort_column = sort_columns[sort_by]
    sort_expression = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    return db.scalars(
        statement.order_by(sort_expression, SafetyIncident.id.asc())
        .offset(offset)
        .limit(limit)
    ).all()


@router.post("", response_model=SafetyIncidentRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident(
    company_id: UUID,
    payload: SafetyIncidentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    employee_ids = {payload.reported_by_employee_id}
    if payload.assigned_to_employee_id is not None:
        employee_ids.add(payload.assigned_to_employee_id)
    locked_employees = db.scalars(
        select(Employee)
        .where(Employee.company_id == company_id, Employee.id.in_(employee_ids))
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    employees_by_id = {employee.id: employee for employee in locked_employees}
    reporter = employees_by_id.get(payload.reported_by_employee_id)
    if reporter is None:
        raise HTTPException(status_code=404, detail="Reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.reported_at.date(),
        detail="The reporting employee must be employed on the recorded report date.",
    )
    if payload.assigned_to_employee_id is not None:
        assignee = employees_by_id.get(payload.assigned_to_employee_id)
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.reported_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    _require_company_reference(db, MachineryAsset, payload.machinery_asset_id, company_id, "Machinery asset")
    _require_company_reference(db, Project, payload.project_id, company_id, "Project")
    _require_company_reference(db, ProjectLocation, payload.project_location_id, company_id, "Project location")

    incident = SafetyIncident(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        status="reported",
        **payload.model_dump(),
    )
    db.add(incident)
    try:
        db.flush()
        db.add(SafetyIncidentEvent(
            company_id=company_id,
            incident_id=incident.id,
            event_type="reported",
            event_at=incident.reported_at,
            recorded_by_user_id=auth.user.id,
            new_status="reported",
            details="Initial incident report recorded.",
        ))
        _audit(db, auth, request, company_id, incident)
        db.commit()
        db.refresh(incident)
        return incident
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An incident with this code already exists.")
    except Exception:
        db.rollback()
        raise


@router.get("/corrective-actions/overdue", response_model=list[SafetyIncidentActionRead])
def list_overdue_safety_corrective_actions(
    company_id: UUID,
    as_of: datetime | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    if as_of is not None and (as_of.tzinfo is None or as_of.utcoffset() is None):
        raise HTTPException(status_code=422, detail="The overdue assessment timestamp must include a timezone.")
    cutoff = as_of or datetime.now(timezone.utc)
    statement = (
        select(SafetyIncidentAction)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < cutoff,
            SafetyIncident.status.not_in({"resolved", "closed"}),
        )
        .order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
        .offset(offset)
        .limit(limit)
    )
    return db.scalars(statement).all()


@router.get("/dashboard/summary")
def get_safety_incident_dashboard_summary(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    known_statuses = (
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring", "resolved", "closed",
    )
    grouped_counts = db.execute(
        select(SafetyIncident.status, func.count(SafetyIncident.id))
        .where(SafetyIncident.company_id == company_id)
        .group_by(SafetyIncident.status)
    ).all()
    status_counts = {incident_status: 0 for incident_status in known_statuses}
    for incident_status, count in grouped_counts:
        status_counts[incident_status] = count

    unresolved_statuses = {
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring",
    }
    unresolved_count = sum(status_counts[value] for value in unresolved_statuses)
    assessment_at = datetime.now(timezone.utc)
    category_window_start = assessment_at - timedelta(days=30)
    category_rows = db.execute(
        select(SafetyIncident.category, func.count(SafetyIncident.id))
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(SafetyIncident.category)
        .order_by(func.count(SafetyIncident.id).desc(), SafetyIncident.category.asc())
    ).all()
    location_rows = db.execute(
        select(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
            func.count(SafetyIncident.id),
        )
        .outerjoin(
            ProjectLocation,
            (ProjectLocation.id == SafetyIncident.project_location_id)
            & (ProjectLocation.company_id == SafetyIncident.company_id),
        )
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
        )
        .order_by(func.count(SafetyIncident.id).desc(), ProjectLocation.name.asc().nulls_last())
    ).all()
    incident_location_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, _, _, count in location_rows),
        "by_location": [
            {
                "location_id": str(location_id) if location_id else None,
                "location_code": code,
                "location_name": name or "Location not recorded",
                "count": count,
            }
            for location_id, code, name, count in location_rows
        ],
    }
    incident_category_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, count in category_rows),
        "by_category": [
            {"category": category, "count": count}
            for category, count in category_rows
        ],
    }
    unresolved_reported_at = db.scalars(
        select(SafetyIncident.reported_at).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    aging_counts = {
        "under_1_day": 0,
        "1_to_7_days": 0,
        "7_to_30_days": 0,
        "30_days_or_more": 0,
    }
    oldest_unresolved_age_days = None
    for reported_at in unresolved_reported_at:
        age_seconds = max(0, (assessment_at - reported_at).total_seconds())
        age_days = int(age_seconds // 86400)
        oldest_unresolved_age_days = max(oldest_unresolved_age_days or 0, age_days)
        if age_seconds < 86400:
            aging_counts["under_1_day"] += 1
        elif age_seconds < 7 * 86400:
            aging_counts["1_to_7_days"] += 1
        elif age_seconds < 30 * 86400:
            aging_counts["7_to_30_days"] += 1
        else:
            aging_counts["30_days_or_more"] += 1
    critical_unresolved_count = db.scalar(
        select(func.count(SafetyIncident.id)).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.severity == "critical",
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    action_rows = db.execute(
        select(SafetyIncidentAction.status, SafetyIncidentAction.due_at, SafetyIncidentAction.assigned_to_employee_id)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    active_hazard_statuses = {"reported", "acknowledged", "immediate_action", "under_assessment", "action_assigned", "monitoring"}
    active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    critical_active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.severity == "critical",
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    active_stop_work_actions = db.scalar(
        select(func.count(SafetyStopWorkAction.id)).where(
            SafetyStopWorkAction.company_id == company_id,
            SafetyStopWorkAction.status.in_({"active", "review_pending"}),
        )
    ) or 0
    active_restrictions = db.scalar(
        select(func.count(SafetyOperationalRestriction.id)).where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
        )
    ) or 0

    high_risk_unresolved_matters = {
        "incidents": db.scalar(
            select(func.count(SafetyIncident.id)).where(
                SafetyIncident.company_id == company_id,
                SafetyIncident.severity.in_({"critical", "high"}),
                SafetyIncident.status.in_(unresolved_statuses),
            )
        ) or 0,
        "hazards": db.scalar(
            select(func.count(SafetyHazard.id)).where(
                SafetyHazard.company_id == company_id,
                SafetyHazard.severity.in_({"critical", "high"}),
                SafetyHazard.status.in_(active_hazard_statuses),
            )
        ) or 0,
        "operational_restrictions": db.scalar(
            select(func.count(SafetyOperationalRestriction.id)).where(
                SafetyOperationalRestriction.company_id == company_id,
                SafetyOperationalRestriction.severity.in_({"critical", "high"}),
                SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
            )
        ) or 0,
    }

    machinery_authorisation_definition_ids = select(
        MachineryTypeAuthorisationRequirement.authorisation_definition_id
    ).join(
        MachineryType,
        (MachineryType.id == MachineryTypeAuthorisationRequirement.machinery_type_id)
        & (MachineryType.company_id == MachineryTypeAuthorisationRequirement.company_id),
    ).where(
        MachineryTypeAuthorisationRequirement.company_id == company_id,
        MachineryTypeAuthorisationRequirement.is_required.is_(True),
        MachineryType.requires_operator_authorisation.is_(True),
        MachineryType.is_active.is_(True),
    )
    suspended_machinery_authorisation_rows = db.execute(
        select(
            AuthorisationDefinition.code,
            AuthorisationDefinition.name,
            func.count(EmployeeOperationalAuthorisation.id),
        )
        .join(
            EmployeeOperationalAuthorisation,
            (EmployeeOperationalAuthorisation.authorisation_definition_id == AuthorisationDefinition.id)
            & (EmployeeOperationalAuthorisation.company_id == AuthorisationDefinition.company_id),
        )
        .where(
            AuthorisationDefinition.company_id == company_id,
            AuthorisationDefinition.scope_type == "equipment_type",
            AuthorisationDefinition.id.in_(machinery_authorisation_definition_ids),
            EmployeeOperationalAuthorisation.status == "suspended",
            EmployeeOperationalAuthorisation.effective_start_date <= assessment_at.date(),
            or_(
                EmployeeOperationalAuthorisation.expiry_date.is_(None),
                EmployeeOperationalAuthorisation.expiry_date >= assessment_at.date(),
            ),
        )
        .group_by(AuthorisationDefinition.code, AuthorisationDefinition.name)
        .order_by(
            func.count(EmployeeOperationalAuthorisation.id).desc(),
            AuthorisationDefinition.code.asc(),
        )
    ).all()
    suspended_machinery_authorisations = {
        "total": sum(count for _, _, count in suspended_machinery_authorisation_rows),
        "by_authorisation": [
            {
                "authorisation_code": code,
                "authorisation_name": name,
                "count": count,
            }
            for code, name, count in suspended_machinery_authorisation_rows
        ],
    }

    overdue_high_risk_incident_actions = db.scalar(
        select(func.count(SafetyIncidentAction.id))
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < assessment_at,
            SafetyIncident.severity.in_({"high", "critical"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    corrective_action_counts = {
        "outstanding": len(action_rows),
        "open": 0,
        "in_progress": 0,
        "overdue": 0,
        "due_within_7_days": 0,
        "unassigned": 0,
    }
    due_soon_cutoff = assessment_at + timedelta(days=7)
    for action_status, due_at, assigned_to_employee_id in action_rows:
        corrective_action_counts[action_status] += 1
        if due_at < assessment_at:
            corrective_action_counts["overdue"] += 1
        elif due_at <= due_soon_cutoff:
            corrective_action_counts["due_within_7_days"] += 1
        if assigned_to_employee_id is None:
            corrective_action_counts["unassigned"] += 1

    return {
        "total_incidents": sum(status_counts.values()),
        "unresolved_incidents": unresolved_count,
        "critical_unresolved_incidents": critical_unresolved_count,
        "new_reports": status_counts["reported"],
        "acknowledged_incidents": status_counts["acknowledged"],
        "actions_in_progress": status_counts["under_investigation"] + status_counts["action_assigned"],
        "monitoring_incidents": status_counts["monitoring"],
        "resolved_incidents": status_counts["resolved"] + status_counts["closed"],
        "unresolved_aging": aging_counts,
        "oldest_unresolved_age_days": oldest_unresolved_age_days,
        "active_hazards": active_hazards,
        "critical_active_hazards": critical_active_hazards,
        "active_stop_work_actions": active_stop_work_actions,
        "active_operational_restrictions": active_restrictions,
        "high_risk_unresolved_matters": high_risk_unresolved_matters,
        "suspended_machinery_authorisations": suspended_machinery_authorisations,
        "incident_category_trends": incident_category_trends,
        "incident_location_trends": incident_location_trends,
        "corrective_actions": corrective_action_counts,
        "overdue_high_risk_incident_actions": overdue_high_risk_incident_actions,
        "status_counts": status_counts,
    }


@router.get("/{incident_id}", response_model=SafetyIncidentRead)
def get_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return _incident_or_404(db, company_id, incident_id)


@router.post("/{incident_id}/assignment", response_model=SafetyIncidentRead)
def assign_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentAssignment,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Resolved or closed incidents cannot be reassigned.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at)
        .where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        )
        .order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc())
        .limit(1)
    )
    if payload.event_at < max(incident.reported_at, latest_event_at or incident.reported_at):
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    previous_assignee_id = incident.assigned_to_employee_id
    if previous_assignee_id == payload.assigned_to_employee_id:
        raise HTTPException(status_code=409, detail="The incident is already assigned to this employee.")
    incident.assigned_to_employee_id = payload.assigned_to_employee_id
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type="assignment_changed",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_assigned_to_employee_id=previous_assignee_id,
        new_assigned_to_employee_id=payload.assigned_to_employee_id,
        details=payload.details,
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.assignment_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_assigned_to_employee_id": str(previous_assignee_id) if previous_assignee_id else None,
            "new_assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise



@router.post("/{incident_id}/evacuation-activations", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_evacuation_activation(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEvacuationActivationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.event_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Evacuation event cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Evacuation event must not precede the latest incident timeline event.")
    details = "; ".join([
        f"Travel classification: {payload.travel_classification}",
        f"Request/activation status: {payload.activation_status}",
        f"Provider or arrangement: {payload.provider_or_arrangement or 'Not recorded'}",
        f"Service reference: {payload.service_reference or 'Not recorded'}",
        f"Activation confirmation reference: {payload.activation_confirmation_reference or 'Not recorded'}",
        f"Cost treatment: {payload.cost_treatment}",
        f"Cost reference: {payload.cost_reference or 'Not recorded'}",
        f"Details: {payload.details}",
    ])
    event = SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="emergency_evacuation_recorded", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id, details=details,
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_evacuation_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"travel_classification": payload.travel_classification, "activation_status": payload.activation_status, "cost_treatment": payload.cost_treatment, "event_at": payload.event_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/evacuation-activations", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_evacuation_activations(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_evacuation_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-actions", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.action_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Emergency action cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.action_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Emergency action must not precede the latest incident timeline event.")
    detail_parts = [
        f"Action type: {payload.action_type}",
        f"Action taken: {payload.action_taken}",
        f"People affected summary: {payload.people_affected_summary or 'Not recorded'}",
        f"People accounted for: {payload.people_accounted_for_status}",
        f"Responsible management contact: {payload.management_contact or 'Not recorded'}",
        f"Evacuation/assistance/transport arrangements actually undertaken: {payload.arrangement_details or 'Not recorded'}",
        f"Evidence reference: {payload.evidence_reference or 'Not recorded'}",
        f"Follow-up: {payload.follow_up or 'Not recorded'}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_action_recorded",
        event_at=payload.action_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_action_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"action_type": payload.action_type, "people_accounted_for_status": payload.people_accounted_for_status, "action_at": payload.action_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-actions", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_action_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-contact-notifications", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_contact_notification(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyContactNotificationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.notified_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Contact notification cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.notified_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Contact notification must not precede the latest incident timeline event.")
    detail_parts = [
        f"Emergency contact notified: {payload.contact_name}",
        f"Organisation: {payload.organisation or 'Not recorded'}",
        f"Contact reference: {payload.contact_reference or 'Not recorded'}",
        f"Method: {payload.method}",
        f"Outcome: {payload.outcome}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_contact_notified",
        event_at=payload.notified_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_contact_notified",
        entity_type="safety_incident", entity_id=incident_id,
        details={"contact_name": payload.contact_name, "method": payload.method, "outcome": payload.outcome, "notified_at": payload.notified_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-contact-notifications", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_contact_notifications(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_contact_notified",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.get("/{incident_id}/events", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_events(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)
    ).all()



_ALLOWED_TRANSITIONS = {
    "reported": {"acknowledged"},
    "acknowledged": {"under_investigation"},
    "under_investigation": {"action_assigned", "monitoring"},
    "action_assigned": {"under_investigation", "monitoring"},
    "monitoring": {"under_investigation", "resolved"},
    "resolved": {"closed"},
    "closed": {"under_investigation"},
}


@router.post("/{incident_id}/transitions", response_model=SafetyIncidentRead)
def transition_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")

    previous_status = incident.status
    if payload.new_status not in _ALLOWED_TRANSITIONS[previous_status]:
        raise HTTPException(
            status_code=409,
            detail=f"Transition from {previous_status} to {payload.new_status} is not permitted.",
        )
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Transition event cannot precede the incident report.")
    if previous_status != "closed" and payload.reopening_reason is not None:
        raise HTTPException(status_code=422, detail="A reopening reason may only be supplied when reopening a closed incident.")
    if previous_status == "closed":
        if not payload.reopening_reason:
            raise HTTPException(status_code=422, detail="A specific reopening reason is required.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Reopening timestamp cannot precede the latest incident timeline event.")

    if payload.new_status == "resolved":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        conclusion_query = select(SafetyIncidentInvestigationConclusion.id).where(
            SafetyIncidentInvestigationConclusion.company_id == company_id,
            SafetyIncidentInvestigationConclusion.incident_id == incident_id,
        )
        if latest_reopening_at is not None:
            conclusion_query = conclusion_query.where(SafetyIncidentInvestigationConclusion.recorded_at > latest_reopening_at)
        conclusion_id = db.scalar(conclusion_query.order_by(
            SafetyIncidentInvestigationConclusion.recorded_at.desc(),
            SafetyIncidentInvestigationConclusion.id.desc(),
        ).limit(1))
        if conclusion_id is None:
            raise HTTPException(status_code=409, detail="A formal investigation conclusion must be recorded before the incident can be resolved.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Resolution timestamp cannot precede the latest incident timeline event.")
        actions = db.scalars(select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.id)).all()
        for action in actions:
            if action.status != "completed":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} must be completed before the incident can be resolved.")
            latest_verification = db.scalar(select(SafetyIncidentActionVerification).where(
                SafetyIncidentActionVerification.company_id == company_id,
                SafetyIncidentActionVerification.incident_id == incident_id,
                SafetyIncidentActionVerification.action_id == action.id,
            ).order_by(SafetyIncidentActionVerification.verified_at.desc(), SafetyIncidentActionVerification.id.desc()).limit(1))
            if latest_verification is None or latest_verification.outcome != "effective":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} requires a latest independent effectiveness verification with outcome effective before the incident can be resolved.")
        incident.resolved_at = payload.event_at
        incident.resolution_notes = payload.resolution_notes
        event_type = "resolved"
    elif payload.new_status == "closed":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        closure_review = db.scalar(select(SafetyIncidentClosureReview.id).where(
            SafetyIncidentClosureReview.company_id == company_id,
            SafetyIncidentClosureReview.incident_id == incident_id,
            *([SafetyIncidentClosureReview.reviewed_at > latest_reopening_at] if latest_reopening_at is not None else []),
        ).order_by(SafetyIncidentClosureReview.reviewed_at.desc(), SafetyIncidentClosureReview.id.desc()).limit(1))
        if closure_review is None:
            raise HTTPException(status_code=409, detail="A formal closure review must be recorded before the incident can be closed.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Closure timestamp cannot precede the latest incident timeline event.")
        event_type = "closed"
    elif previous_status == "closed":
        event_type = "reopened"
    elif payload.new_status == "acknowledged":
        event_type = "acknowledged"
    elif payload.new_status == "under_investigation":
        event_type = "investigation_started"
    else:
        event_type = "status_changed"

    incident.status = payload.new_status
    if previous_status == "closed":
        incident.resolved_at = None
        incident.resolution_notes = None
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_status=previous_status,
        new_status=payload.new_status,
        details=(f"{payload.details} Reopening reason: {payload.reopening_reason}" if previous_status == "closed" else payload.details),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.status_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_status": previous_status,
            "new_status": payload.new_status,
            "reopening_reason": payload.reopening_reason if previous_status == "closed" else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions", response_model=SafetyIncidentActionRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be added to a resolved or closed incident.")
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the incident report.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), payload.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the latest incident timeline event.")
    action = SafetyIncidentAction(
        company_id=company_id,
        incident_id=incident_id,
        title=payload.title,
        description=payload.description,
        assigned_to_employee_id=payload.assigned_to_employee_id,
        due_at=payload.due_at,
        status="open",
        created_by_user_id=auth.user.id,
    )
    db.add(action)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="corrective_action_created",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_created",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions", response_model=list[SafetyIncidentActionRead])
def list_safety_incident_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
    ).all()



@router.post("/{incident_id}/actions/{action_id}/progress", response_model=SafetyIncidentActionProgressRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionProgressCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"} or action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Progress can only be recorded for an open action on an unresolved incident.")
    reporter = db.scalar(select(Employee).where(
        Employee.id == payload.reported_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if reporter is None:
        raise HTTPException(status_code=404, detail="Progress-reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.progress_at.date(),
        detail="The progress reporter must be employed on the recorded progress date.",
    )
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.progress_at < action.created_at or (latest_event_at is not None and payload.progress_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Progress timestamp cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionProgressUpdate(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        progress_at=payload.progress_at, progress_summary=payload.progress_summary,
        blockers=payload.blockers, next_steps=payload.next_steps,
        reported_by_employee_id=payload.reported_by_employee_id,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_progress_recorded", event_at=payload.progress_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.progress_summary} (corrective action {action_id}; progress update {record.id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_progress_recorded",
        entity_type="safety_incident_action_progress_update", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "reported_by_employee_id": str(payload.reported_by_employee_id), "has_blockers": bool(payload.blockers)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/progress", response_model=list[SafetyIncidentActionProgressRead])
def list_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionProgressUpdate).where(
        SafetyIncidentActionProgressUpdate.company_id == company_id,
        SafetyIncidentActionProgressUpdate.incident_id == incident_id,
        SafetyIncidentActionProgressUpdate.action_id == action_id,
    ).order_by(SafetyIncidentActionProgressUpdate.progress_at, SafetyIncidentActionProgressUpdate.id)).all()


_ACTION_TRANSITIONS = {
    "open": {"in_progress", "completed", "cancelled"},
    "in_progress": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


@router.post("/{incident_id}/actions/{action_id}/transitions", response_model=SafetyIncidentActionRead)
def transition_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    action_id: UUID,
    payload: SafetyIncidentActionTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.id == action_id,
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).with_for_update()
    )
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    previous_status = action.status
    if payload.new_status not in _ACTION_TRANSITIONS[previous_status]:
        raise HTTPException(status_code=409, detail=f"Corrective action transition from {previous_status} to {payload.new_status} is not permitted.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if payload.event_at < action.created_at or (latest_event_at is not None and payload.event_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede its creation or the latest incident timeline event.")
    action.status = payload.new_status
    if payload.new_status == "cancelled":
        action.cancellation_reason = payload.cancellation_reason
    if payload.new_status == "completed":
        completing_employee = db.scalar(select(Employee).where(
            Employee.id == payload.completed_by_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if completing_employee is None:
            raise HTTPException(status_code=404, detail="Completing employee not found in this company.")
        require_employee_employment_on(
            db, completing_employee, payload.event_at.date(),
            detail="The completing employee must be employed on the recorded completion date.",
        )
        action.completed_at = payload.event_at
        action.completed_by_employee_id = completing_employee.id
        action.completion_notes = payload.completion_notes
        event_type = "corrective_action_completed"
    else:
        event_type = "corrective_action_status_changed"
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title}; {previous_status} -> {payload.new_status})" + (f" Completed by employee: {payload.completed_by_employee_id}" if payload.new_status == "completed" else "") + (f" Cancellation reason: {payload.cancellation_reason}" if payload.new_status == "cancelled" else ""),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_status_changed",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "previous_status": previous_status, "new_status": payload.new_status, "completed_by_employee_id": str(payload.completed_by_employee_id) if payload.new_status == "completed" else None, "cancellation_reason": payload.cancellation_reason if payload.new_status == "cancelled" else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions/{action_id}/assignments", response_model=SafetyIncidentActionAssignmentRead, status_code=status.HTTP_201_CREATED)
def reassign_safety_incident_action(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionAssignmentCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be reassigned on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can be reassigned.")
    if payload.event_at < action.created_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede corrective action creation.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.new_employee_id is not None:
        employee = db.scalar(select(Employee).where(
            Employee.id == payload.new_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if employee is None:
            raise HTTPException(status_code=404, detail="Assignee not found in this company.")
        require_employee_employment_interval(
            db, employee, payload.event_at.date(), action.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    previous_employee_id = action.assigned_to_employee_id
    if previous_employee_id == payload.new_employee_id:
        raise HTTPException(status_code=409, detail="Corrective action is already assigned to that employee.")
    record = SafetyIncidentActionAssignmentEvent(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_employee_id=previous_employee_id, new_employee_id=payload.new_employee_id,
        event_at=payload.event_at, details=payload.details, recorded_by_user_id=auth.user.id,
    )
    action.assigned_to_employee_id = payload.new_employee_id
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_assignment_changed", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action_id}; assigned employee {previous_employee_id} -> {payload.new_employee_id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_reassigned",
        entity_type="safety_incident_action", entity_id=action_id,
        details={"incident_id": str(incident_id), "previous_employee_id": str(previous_employee_id) if previous_employee_id else None, "new_employee_id": str(payload.new_employee_id) if payload.new_employee_id else None},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/assignments", response_model=list[SafetyIncidentActionAssignmentRead])
def list_safety_incident_action_assignments(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionAssignmentEvent).where(
        SafetyIncidentActionAssignmentEvent.company_id == company_id,
        SafetyIncidentActionAssignmentEvent.incident_id == incident_id,
        SafetyIncidentActionAssignmentEvent.action_id == action_id,
    ).order_by(SafetyIncidentActionAssignmentEvent.event_at, SafetyIncidentActionAssignmentEvent.id)).all()



@router.post("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=SafetyIncidentActionDueDateRevisionRead, status_code=status.HTTP_201_CREATED)
def revise_safety_incident_action_due_date(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionDueDateRevisionCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Due dates cannot be revised on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can have their due date revised.")
    if payload.new_due_at == action.due_at:
        raise HTTPException(status_code=409, detail="The revised due date must differ from the current due date.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.revised_at < action.created_at or (latest_event_at is not None and payload.revised_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Due-date revision cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionDueDateRevision(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_due_at=action.due_at, new_due_at=payload.new_due_at,
        revised_at=payload.revised_at, reason=payload.reason,
        recorded_by_user_id=auth.user.id,
    )
    action.due_at = payload.new_due_at
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_due_date_changed", event_at=payload.revised_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.reason} (corrective action {action_id}; due date {record.previous_due_at.isoformat()} -> {record.new_due_at.isoformat()})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_due_date_revised",
        entity_type="safety_incident_action_due_date_revision", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "previous_due_at": record.previous_due_at.isoformat(), "new_due_at": record.new_due_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=list[SafetyIncidentActionDueDateRevisionRead])
def list_safety_incident_action_due_date_revisions(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionDueDateRevision).where(
        SafetyIncidentActionDueDateRevision.company_id == company_id,
        SafetyIncidentActionDueDateRevision.incident_id == incident_id,
        SafetyIncidentActionDueDateRevision.action_id == action_id,
    ).order_by(SafetyIncidentActionDueDateRevision.revised_at, SafetyIncidentActionDueDateRevision.id)).all()



@router.post("/{incident_id}/actions/{action_id}/verifications", response_model=SafetyIncidentActionVerificationRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_verification(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionVerificationCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.verified_at, label="Corrective-action verification timestamp"
    )
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if action.status != "completed" or action.completed_at is None:
        raise HTTPException(status_code=409, detail="Corrective action effectiveness can only be verified after completion.")
    if payload.verified_at <= action.completed_at:
        raise HTTPException(status_code=422, detail="Effectiveness verification must occur after action completion.")
    verifier = db.scalar(select(Employee).where(
        Employee.id == payload.verified_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if verifier is None:
        raise HTTPException(status_code=404, detail="Verification employee not found in this company.")
    require_employee_employment_on(
        db, verifier, payload.verified_at.date(),
        detail="The verifier must be employed on the recorded verification date.",
    )
    if action.assigned_to_employee_id == payload.verified_by_employee_id:
        raise HTTPException(status_code=409, detail="The corrective action assignee cannot independently verify its effectiveness.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.verified_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Verification cannot precede the latest incident timeline event.")
    record = SafetyIncidentActionVerification(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        outcome=payload.outcome, notes=payload.notes, verified_at=payload.verified_at,
        verified_by_employee_id=payload.verified_by_employee_id,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_verification_recorded", event_at=payload.verified_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action_id}; effectiveness: {payload.outcome}; verification {record.id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_effectiveness_verified",
        entity_type="safety_incident_action_verification", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "outcome": payload.outcome, "verified_by_employee_id": str(payload.verified_by_employee_id)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/verifications", response_model=list[SafetyIncidentActionVerificationRead])
def list_safety_incident_action_verifications(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionVerification).where(
        SafetyIncidentActionVerification.company_id == company_id,
        SafetyIncidentActionVerification.incident_id == incident_id,
        SafetyIncidentActionVerification.action_id == action_id,
    ).order_by(SafetyIncidentActionVerification.verified_at, SafetyIncidentActionVerification.id)).all()


@router.post("/{incident_id}/findings", response_model=SafetyIncidentFindingRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_finding(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentFindingCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status not in {"under_investigation", "action_assigned", "monitoring"}:
        raise HTTPException(status_code=409, detail="Investigation findings can only be recorded while the incident is under investigation or monitoring.")
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Finding event cannot precede the incident report.")
    if payload.observed_at is not None and payload.observed_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Finding observation cannot precede the incident occurrence.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Finding event cannot precede the latest incident timeline event.")
    finding = SafetyIncidentFinding(
        company_id=company_id,
        incident_id=incident_id,
        finding_type=payload.finding_type,
        statement=payload.statement,
        source_person=payload.source_person,
        observed_at=payload.observed_at,
        recorded_by_user_id=auth.user.id,
    )
    db.add(finding)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="finding_recorded",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (finding {finding.id}: {payload.finding_type})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.investigation_finding_recorded",
        entity_type="safety_incident_finding",
        entity_id=finding.id,
        details={"incident_id": str(incident_id), "finding_type": payload.finding_type},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(finding)
        return finding
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/findings", response_model=list[SafetyIncidentFindingRead])
def list_safety_incident_findings(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentFinding).where(
            SafetyIncidentFinding.company_id == company_id,
            SafetyIncidentFinding.incident_id == incident_id,
        ).order_by(SafetyIncidentFinding.recorded_at, SafetyIncidentFinding.id)
    ).all()



@router.post("/{incident_id}/findings/{finding_id}/reviews", response_model=SafetyIncidentFindingReviewRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_finding_review(
    company_id: UUID,
    incident_id: UUID,
    finding_id: UUID,
    payload: SafetyIncidentFindingReviewCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Investigation finding review timestamp"
    )
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status not in {"under_investigation", "action_assigned", "monitoring"}:
        raise HTTPException(status_code=409, detail="Finding reviews can only be recorded while the incident is under investigation or monitoring.")
    finding = db.scalar(
        select(SafetyIncidentFinding).where(
            SafetyIncidentFinding.id == finding_id,
            SafetyIncidentFinding.company_id == company_id,
            SafetyIncidentFinding.incident_id == incident_id,
        )
    )
    if finding is None:
        raise HTTPException(status_code=404, detail="Investigation finding not found.")
    if payload.event_at < finding.recorded_at:
        raise HTTPException(status_code=422, detail="Finding review cannot precede the original finding.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Finding review cannot precede the latest incident timeline event.")
    review = SafetyIncidentFindingReview(
        company_id=company_id,
        incident_id=incident_id,
        finding_id=finding_id,
        review_outcome=payload.review_outcome,
        review_notes=payload.review_notes,
        reviewed_by_user_id=auth.user.id,
    )
    db.add(review)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="finding_review_recorded",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (finding {finding_id}; review {review.id}: {payload.review_outcome})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.investigation_finding_reviewed",
        entity_type="safety_incident_finding_review",
        entity_id=review.id,
        details={"incident_id": str(incident_id), "finding_id": str(finding_id), "review_outcome": payload.review_outcome},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(review)
        return review
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/findings/{finding_id}/reviews", response_model=list[SafetyIncidentFindingReviewRead])
def list_safety_incident_finding_reviews(
    company_id: UUID,
    incident_id: UUID,
    finding_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    finding = db.scalar(
        select(SafetyIncidentFinding.id).where(
            SafetyIncidentFinding.id == finding_id,
            SafetyIncidentFinding.company_id == company_id,
            SafetyIncidentFinding.incident_id == incident_id,
        )
    )
    if finding is None:
        raise HTTPException(status_code=404, detail="Investigation finding not found.")
    return db.scalars(
        select(SafetyIncidentFindingReview).where(
            SafetyIncidentFindingReview.company_id == company_id,
            SafetyIncidentFindingReview.incident_id == incident_id,
            SafetyIncidentFindingReview.finding_id == finding_id,
        ).order_by(SafetyIncidentFindingReview.reviewed_at, SafetyIncidentFindingReview.id)
    ).all()


@router.post("/{incident_id}/findings/{finding_id}/supersessions", response_model=SafetyIncidentFindingSupersessionRead, status_code=status.HTTP_201_CREATED)
def supersede_safety_incident_finding(
    company_id: UUID, incident_id: UUID, finding_id: UUID,
    payload: SafetyIncidentFindingSupersessionCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status not in {"under_investigation", "action_assigned", "monitoring"}:
        raise HTTPException(status_code=409, detail="Findings can only be superseded while an investigation is active.")
    findings = db.scalars(select(SafetyIncidentFinding).where(
        SafetyIncidentFinding.id.in_([finding_id, payload.replacement_finding_id]),
        SafetyIncidentFinding.company_id == company_id,
        SafetyIncidentFinding.incident_id == incident_id,
    )).all()
    by_id = {item.id: item for item in findings}
    original = by_id.get(finding_id)
    replacement = by_id.get(payload.replacement_finding_id)
    if original is None or replacement is None:
        raise HTTPException(status_code=404, detail="Both findings must belong to this incident and company.")
    if finding_id == payload.replacement_finding_id:
        raise HTTPException(status_code=422, detail="A finding cannot supersede itself.")
    existing = db.scalar(select(SafetyIncidentFindingSupersession.id).where(SafetyIncidentFindingSupersession.superseded_finding_id == finding_id))
    if existing is not None:
        raise HTTPException(status_code=409, detail="This finding has already been superseded.")
    if payload.event_at < max(original.recorded_at, replacement.recorded_at):
        raise HTTPException(status_code=422, detail="Supersession cannot precede either finding.")
    latest = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id, SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest is not None and payload.event_at < latest:
        raise HTTPException(status_code=422, detail="Supersession cannot precede the latest incident timeline event.")
    record = SafetyIncidentFindingSupersession(
        company_id=company_id, incident_id=incident_id, superseded_finding_id=finding_id,
        replacement_finding_id=payload.replacement_finding_id, reason=payload.reason,
        superseded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(company_id=company_id, incident_id=incident_id,
        event_type="finding_superseded", event_at=payload.event_at, recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (finding {finding_id} superseded by {payload.replacement_finding_id}; record {record.id})"))
    record_audit_event(db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.investigation_finding_superseded", entity_type="safety_incident_finding_supersession",
        entity_id=record.id, details={"incident_id": str(incident_id), "superseded_finding_id": str(finding_id), "replacement_finding_id": str(payload.replacement_finding_id)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None)
    try:
        db.commit(); db.refresh(record); return record
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="This finding has already been superseded or the replacement is already linked.")
    except Exception:
        db.rollback(); raise


@router.get("/{incident_id}/finding-supersessions", response_model=list[SafetyIncidentFindingSupersessionRead])
def list_safety_incident_finding_supersessions(
    company_id: UUID, incident_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentFindingSupersession).where(
        SafetyIncidentFindingSupersession.company_id == company_id,
        SafetyIncidentFindingSupersession.incident_id == incident_id,
    ).order_by(SafetyIncidentFindingSupersession.superseded_at, SafetyIncidentFindingSupersession.id)).all()


@router.post("/{incident_id}/investigation-conclusion", response_model=SafetyIncidentInvestigationConclusionRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_investigation_conclusion(
    company_id: UUID, incident_id: UUID, payload: SafetyIncidentInvestigationConclusionCreate,
    request: Request, db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status not in {"under_investigation", "action_assigned", "monitoring"}:
        raise HTTPException(status_code=409, detail="An investigation conclusion can only be recorded while the investigation is active.")
    latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "reopened",
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    existing_query = select(SafetyIncidentInvestigationConclusion.id).where(
        SafetyIncidentInvestigationConclusion.company_id == company_id,
        SafetyIncidentInvestigationConclusion.incident_id == incident_id,
    )
    if latest_reopening_at is not None:
        existing_query = existing_query.where(SafetyIncidentInvestigationConclusion.recorded_at > latest_reopening_at)
    existing = db.scalar(existing_query.limit(1))
    if existing is not None:
        raise HTTPException(status_code=409, detail="An investigation conclusion has already been recorded for the current investigation cycle.")
    latest = db.scalar(select(SafetyIncidentEvent.event_at).where(SafetyIncidentEvent.company_id == company_id, SafetyIncidentEvent.incident_id == incident_id).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest is not None and payload.event_at < latest:
        raise HTTPException(status_code=422, detail="Conclusion timestamp cannot precede the latest incident timeline event.")
    if latest_reopening_at is not None and payload.event_at <= latest_reopening_at:
        raise HTTPException(status_code=422, detail="A new investigation conclusion must follow the reopening event.")
    record = SafetyIncidentInvestigationConclusion(company_id=company_id, incident_id=incident_id,
        conclusion_type=payload.conclusion_type, summary=payload.summary, basis=payload.basis,
        limitations=payload.limitations, recorded_at=payload.event_at, recorded_by_user_id=auth.user.id)
    db.add(record); db.flush()
    db.add(SafetyIncidentEvent(company_id=company_id, incident_id=incident_id, event_type="investigation_concluded",
        event_at=payload.event_at, recorded_by_user_id=auth.user.id,
        details=f"Investigation conclusion recorded ({payload.conclusion_type}); conclusion record {record.id}."))
    record_audit_event(db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.investigation_concluded", entity_type="safety_incident_investigation_conclusion",
        entity_id=record.id, details={"incident_id": str(incident_id), "conclusion_type": payload.conclusion_type},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None)
    try:
        db.commit(); db.refresh(record); return record
    except IntegrityError:
        db.rollback(); raise HTTPException(status_code=409, detail="An investigation conclusion already exists for this incident.")
    except Exception:
        db.rollback(); raise


@router.get("/{incident_id}/investigation-conclusion", response_model=SafetyIncidentInvestigationConclusionRead)
def get_safety_incident_investigation_conclusion(
    company_id: UUID, incident_id: UUID, db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    record = db.scalar(select(SafetyIncidentInvestigationConclusion).where(SafetyIncidentInvestigationConclusion.company_id == company_id, SafetyIncidentInvestigationConclusion.incident_id == incident_id).order_by(SafetyIncidentInvestigationConclusion.recorded_at.desc(), SafetyIncidentInvestigationConclusion.id.desc()).limit(1))
    if record is None:
        raise HTTPException(status_code=404, detail="Investigation conclusion not found.")
    return record


@router.post("/{incident_id}/closure-review", response_model=SafetyIncidentClosureReviewRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_closure_review(
    company_id: UUID, incident_id: UUID, payload: SafetyIncidentClosureReviewCreate,
    request: Request, db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Incident closure review timestamp"
    )
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status != "resolved":
        raise HTTPException(status_code=409, detail="A closure review can only be recorded for a resolved incident.")
    reviewer = db.scalar(select(Employee).where(
        Employee.id == payload.reviewer_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if reviewer is None:
        raise HTTPException(status_code=404, detail="Closure reviewer not found in this company.")
    require_employee_employment_on(
        db, reviewer, payload.event_at.date(),
        detail="The closure reviewer must be employed on the recorded review date.",
    )
    latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "reopened",
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    existing_review = db.scalar(select(SafetyIncidentClosureReview.id).where(
        SafetyIncidentClosureReview.company_id == company_id,
        SafetyIncidentClosureReview.incident_id == incident_id,
        *([SafetyIncidentClosureReview.reviewed_at > latest_reopening_at] if latest_reopening_at is not None else []),
    ).limit(1))
    if existing_review is not None:
        raise HTTPException(status_code=409, detail="A formal closure review has already been recorded for the current closure cycle.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.event_at < incident.resolved_at or (latest_event_at is not None and payload.event_at < latest_event_at) or (latest_reopening_at is not None and payload.event_at <= latest_reopening_at):
        raise HTTPException(status_code=422, detail="Closure review timestamp must follow incident resolution, the latest timeline event and any reopening.")
    review = SafetyIncidentClosureReview(
        company_id=company_id,
        incident_id=incident_id,
        reviewer_employee_id=reviewer.id,
        reviewed_at=payload.event_at,
        findings_summary=payload.findings_summary,
        completed_actions_summary=payload.completed_actions_summary,
        outstanding_actions_summary=payload.outstanding_actions_summary,
        management_decision=payload.management_decision,
        recorded_by_user_id=auth.user.id,
    )
    db.add(review)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="closure_review_recorded",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"Formal closure review recorded by employee {reviewer.id} (review {review.id}).",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.closure_review_recorded",
        entity_type="safety_incident_closure_review", entity_id=review.id,
        details={"incident_id": str(incident_id), "reviewer_employee_id": str(reviewer.id), "reviewed_at": payload.event_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(review)
        return review
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A formal closure review already exists for this incident.")
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/closure-review", response_model=SafetyIncidentClosureReviewRead)
def get_safety_incident_closure_review(
    company_id: UUID, incident_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    review = db.scalar(select(SafetyIncidentClosureReview).where(
        SafetyIncidentClosureReview.company_id == company_id,
        SafetyIncidentClosureReview.incident_id == incident_id,
    ).order_by(SafetyIncidentClosureReview.reviewed_at.desc(), SafetyIncidentClosureReview.id.desc()).limit(1))
    if review is None:
        raise HTTPException(status_code=404, detail="Formal closure review not found.")
    return review



hazards_router = APIRouter(
    prefix="/companies/{company_id}/safety/hazards",
    tags=["Safety Hazards"],
)


def _hazard_or_404(
    db: Session, company_id: UUID, hazard_id: UUID, *, lock: bool = False
) -> SafetyHazard:
    statement = select(SafetyHazard).where(
        SafetyHazard.id == hazard_id,
        SafetyHazard.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()
    hazard = db.scalar(statement)
    if hazard is None:
        raise HTTPException(status_code=404, detail="Safety hazard not found.")
    return hazard


@hazards_router.get("", response_model=list[SafetyHazardRead])
def list_safety_hazards(
    company_id: UUID,
    hazard_status: str | None = Query(default=None, alias="status", pattern="^(reported|acknowledged|immediate_action|under_assessment|action_assigned|monitoring|resolved|closed)$"),
    severity: str | None = Query(default=None, pattern="^(critical|high|moderate|low)$"),
    category: str | None = Query(default=None, min_length=1, max_length=60),
    machinery_asset_id: UUID | None = None,
    reported_by_employee_id: UUID | None = None,
    assigned_to_employee_id: UUID | None = None,
    reported_from: datetime | None = None,
    reported_to: datetime | None = None,
    search_term: str | None = Query(default=None, alias="search", min_length=2, max_length=100),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    for label, value in (("reported_from", reported_from), ("reported_to", reported_to)):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise HTTPException(status_code=422, detail=f"{label} must include a timezone.")
    if reported_from is not None and reported_to is not None and reported_from > reported_to:
        raise HTTPException(status_code=422, detail="Hazard report date range is invalid.")
    statement = select(SafetyHazard).where(SafetyHazard.company_id == company_id)
    if hazard_status is not None:
        statement = statement.where(SafetyHazard.status == hazard_status)
    if severity is not None:
        statement = statement.where(SafetyHazard.severity == severity)
    if category is not None:
        statement = statement.where(SafetyHazard.category == category.strip())
    if machinery_asset_id is not None:
        statement = statement.where(SafetyHazard.machinery_asset_id == machinery_asset_id)
    if reported_by_employee_id is not None:
        statement = statement.where(SafetyHazard.reported_by_employee_id == reported_by_employee_id)
    if assigned_to_employee_id is not None:
        statement = statement.where(SafetyHazard.assigned_to_employee_id == assigned_to_employee_id)
    if reported_from is not None:
        statement = statement.where(SafetyHazard.reported_at >= reported_from)
    if reported_to is not None:
        statement = statement.where(SafetyHazard.reported_at <= reported_to)
    if search_term is not None:
        normalized_search = search_term.strip()
        if len(normalized_search) < 2:
            raise HTTPException(status_code=422, detail="search must contain at least 2 non-whitespace characters.")
        escaped_search = normalized_search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped_search}%"
        statement = statement.where(or_(
            SafetyHazard.hazard_code.ilike(pattern, escape="\\"),
            SafetyHazard.description.ilike(pattern, escape="\\"),
            SafetyHazard.category.ilike(pattern, escape="\\"),
        ))
    return db.scalars(
        statement.order_by(SafetyHazard.reported_at.desc(), SafetyHazard.id.desc())
        .limit(limit).offset(offset)
    ).all()


@hazards_router.get("/risk-assessments/overdue", response_model=list[SafetyHazardRiskAssessmentRead])
def list_overdue_safety_hazard_risk_assessments(
    company_id: UUID,
    as_of: datetime | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Return only the latest overdue risk assessment for each unresolved hazard."""
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    assessment_at = as_of or datetime.now(timezone.utc)
    if assessment_at.tzinfo is None or assessment_at.utcoffset() is None:
        raise HTTPException(status_code=422, detail="as_of must include a timezone.")

    latest_assessments = (
        select(
            SafetyHazardRiskAssessmentEvent.id.label("assessment_id"),
            func.row_number().over(
                partition_by=SafetyHazardRiskAssessmentEvent.hazard_id,
                order_by=(
                    SafetyHazardRiskAssessmentEvent.assessed_at.desc(),
                    SafetyHazardRiskAssessmentEvent.id.desc(),
                ),
            ).label("position"),
        )
        .where(SafetyHazardRiskAssessmentEvent.company_id == company_id)
        .subquery()
    )
    statement = (
        select(SafetyHazardRiskAssessmentEvent)
        .join(
            latest_assessments,
            latest_assessments.c.assessment_id == SafetyHazardRiskAssessmentEvent.id,
        )
        .join(
            SafetyHazard,
            (SafetyHazard.id == SafetyHazardRiskAssessmentEvent.hazard_id)
            & (SafetyHazard.company_id == SafetyHazardRiskAssessmentEvent.company_id),
        )
        .where(
            SafetyHazardRiskAssessmentEvent.company_id == company_id,
            latest_assessments.c.position == 1,
            SafetyHazardRiskAssessmentEvent.review_due_at.is_not(None),
            SafetyHazardRiskAssessmentEvent.review_due_at < assessment_at,
            SafetyHazard.status.not_in(("resolved", "closed")),
        )
        .order_by(
            SafetyHazardRiskAssessmentEvent.review_due_at.asc(),
            SafetyHazardRiskAssessmentEvent.hazard_id.asc(),
        )
        .limit(limit)
        .offset(offset)
    )
    return db.scalars(statement).all()


@hazards_router.post("", response_model=SafetyHazardRead, status_code=status.HTTP_201_CREATED)
def create_safety_hazard(
    company_id: UUID,
    payload: SafetyHazardCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.reported_at, label="Hazard report timestamp"
    )
    employee_ids = {payload.reported_by_employee_id}
    if payload.assigned_to_employee_id is not None:
        employee_ids.add(payload.assigned_to_employee_id)
    locked_employees = db.scalars(
        select(Employee)
        .where(
            Employee.company_id == company_id,
            Employee.id.in_(employee_ids),
        )
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    employees_by_id = {employee.id: employee for employee in locked_employees}
    reporter = employees_by_id.get(payload.reported_by_employee_id)
    if reporter is None:
        raise HTTPException(status_code=404, detail="Hazard reporter not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.reported_at.date(),
        detail="The hazard reporter must be employed on the recorded report date.",
    )
    if payload.assigned_to_employee_id is not None:
        assignee = employees_by_id.get(payload.assigned_to_employee_id)
        if assignee is None:
            raise HTTPException(status_code=404, detail="Hazard assignee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.reported_at.date(), None,
            detail="The hazard assignee must have an open employment period for this ongoing assignment.",
        )
    _require_company_reference(db, MachineryAsset, payload.machinery_asset_id, company_id, "Machinery asset")
    _require_company_reference(db, Project, payload.project_id, company_id, "Project")
    _require_company_reference(db, ProjectLocation, payload.project_location_id, company_id, "Project location")
    hazard = SafetyHazard(
        company_id=company_id,
        hazard_code=payload.hazard_code,
        reported_at=payload.reported_at,
        reported_by_employee_id=reporter.id,
        assigned_to_employee_id=payload.assigned_to_employee_id,
        machinery_asset_id=payload.machinery_asset_id,
        project_id=payload.project_id,
        project_location_id=payload.project_location_id,
        category=payload.category,
        severity=payload.severity,
        status="reported",
        description=payload.description,
        immediate_action=payload.immediate_action,
        created_by_user_id=auth.user.id,
    )
    db.add(hazard)
    db.flush()
    if hazard.assigned_to_employee_id is not None:
        db.add(SafetyHazardAssignmentEvent(
            company_id=company_id,
            hazard_id=hazard.id,
            previous_employee_id=None,
            new_employee_id=hazard.assigned_to_employee_id,
            event_at=hazard.reported_at,
            details="Initial assignment recorded with the hazard report.",
            recorded_by_user_id=auth.user.id,
        ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_hazard.created",
        entity_type="safety_hazard",
        entity_id=hazard.id,
        details={
            "hazard_code": hazard.hazard_code,
            "severity": hazard.severity,
            "category": hazard.category,
            "reported_by_employee_id": str(hazard.reported_by_employee_id),
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(hazard)
        return hazard
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Hazard code already exists in this company.")
    except Exception:
        db.rollback()
        raise



@hazards_router.post("/{hazard_id}/transitions", response_model=SafetyHazardRead)
def transition_safety_hazard(
    company_id: UUID,
    hazard_id: UUID,
    payload: SafetyHazardTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Hazard transition timestamp"
    )
    hazard = _hazard_or_404(db, company_id, hazard_id, lock=True)
    allowed = {
        "reported": {"acknowledged", "immediate_action", "under_assessment"},
        "acknowledged": {"immediate_action", "under_assessment", "action_assigned"},
        "immediate_action": {"under_assessment", "action_assigned"},
        "under_assessment": {"action_assigned", "monitoring", "resolved"},
        "action_assigned": {"under_assessment", "monitoring"},
        "monitoring": {"under_assessment", "resolved"},
        "resolved": {"closed"},
        "closed": set(),
    }
    if payload.new_status not in allowed.get(hazard.status, set()):
        raise HTTPException(
            status_code=409,
            detail=f"Hazard cannot transition from {hazard.status} to {payload.new_status}.",
        )
    if payload.event_at < hazard.reported_at:
        raise HTTPException(status_code=422, detail="Hazard transition cannot predate its report.")
    if payload.new_status == "action_assigned":
        if hazard.assigned_to_employee_id is None:
            raise HTTPException(status_code=422, detail="An active assignee is required when assigning corrective action.")
        active_assignee = db.scalar(select(Employee).where(
            Employee.id == hazard.assigned_to_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if active_assignee is None:
            raise HTTPException(status_code=409, detail="The current hazard assignee is unavailable.")
        require_employee_employment_interval(
            db, active_assignee, payload.event_at.date(), None,
            detail="The current hazard assignee must have an open employment period for this ongoing assignment.",
        )
    if hazard.resolved_at is not None and payload.event_at < hazard.resolved_at:
        raise HTTPException(status_code=422, detail="Hazard transition cannot predate its resolution.")
    if payload.new_status == "closed" and hazard.status != "resolved":
        raise HTTPException(status_code=409, detail="Only a resolved hazard can be closed.")
    previous_status = hazard.status
    hazard.status = payload.new_status
    if payload.new_status == "resolved":
        hazard.resolved_at = payload.event_at
        hazard.resolution_notes = payload.resolution_notes
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_hazard.status_changed",
        entity_type="safety_hazard",
        entity_id=hazard.id,
        details={
            "hazard_code": hazard.hazard_code,
            "previous_status": previous_status,
            "new_status": payload.new_status,
            "event_at": payload.event_at.isoformat(),
            "notes": payload.notes,
            "resolution_notes": payload.resolution_notes,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    db.commit()
    db.refresh(hazard)
    return hazard



@hazards_router.post("/{hazard_id}/status", response_model=SafetyHazardRead)
def change_safety_hazard_status(
    company_id: UUID,
    hazard_id: UUID,
    payload: SafetyHazardStatusChange,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Hazard status-change timestamp"
    )
    hazard = _hazard_or_404(db, company_id, hazard_id)
    allowed = {
        "reported": {"acknowledged", "immediate_action", "under_assessment"},
        "acknowledged": {"immediate_action", "under_assessment", "action_assigned"},
        "immediate_action": {"under_assessment", "action_assigned"},
        "under_assessment": {"action_assigned", "monitoring", "resolved"},
        "action_assigned": {"under_assessment", "monitoring"},
        "monitoring": {"under_assessment", "resolved"},
        "resolved": {"under_assessment", "closed"},
        "closed": set(),
    }
    if payload.status not in allowed.get(hazard.status, set()):
        raise HTTPException(status_code=409, detail=f"Hazard cannot transition from {hazard.status} to {payload.status}.")
    if payload.event_at < hazard.reported_at:
        raise HTTPException(status_code=422, detail="Hazard status timestamp cannot predate its report.")
    if payload.status == "action_assigned":
        if payload.assigned_to_employee_id is None:
            raise HTTPException(status_code=422, detail="An active assignee is required when assigning corrective action.")
        assignee = db.scalar(select(Employee).where(
            Employee.id == payload.assigned_to_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if assignee is None:
            raise HTTPException(status_code=404, detail="Hazard assignee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), None,
            detail="The hazard assignee must have an open employment period for this ongoing assignment.",
        )
        if payload.assigned_to_employee_id != hazard.assigned_to_employee_id:
            if payload.event_at <= hazard.reported_at:
                raise HTTPException(status_code=422, detail="Hazard assignment timestamp must follow the report timestamp.")
            latest_assignment_at = db.scalar(select(SafetyHazardAssignmentEvent.event_at).where(
                SafetyHazardAssignmentEvent.company_id == company_id,
                SafetyHazardAssignmentEvent.hazard_id == hazard_id,
            ).order_by(SafetyHazardAssignmentEvent.event_at.desc(), SafetyHazardAssignmentEvent.id.desc()).limit(1))
            if latest_assignment_at is not None and payload.event_at <= latest_assignment_at:
                raise HTTPException(status_code=422, detail="Hazard assignment timestamp must follow the previous assignment event.")
            db.add(SafetyHazardAssignmentEvent(
                company_id=company_id, hazard_id=hazard.id,
                previous_employee_id=hazard.assigned_to_employee_id,
                new_employee_id=assignee, event_at=payload.event_at,
                details=payload.notes, recorded_by_user_id=auth.user.id,
            ))
        hazard.assigned_to_employee_id = assignee
    elif payload.assigned_to_employee_id is not None:
        raise HTTPException(status_code=422, detail="An assignee can only be changed when assigning the hazard.")
    previous_status = hazard.status
    previous_resolution = {
        "resolved_at": hazard.resolved_at.isoformat() if hazard.resolved_at else None,
        "resolution_notes": hazard.resolution_notes,
    }
    hazard.status = payload.status
    if payload.status == "resolved":
        hazard.resolved_at = payload.event_at
        hazard.resolution_notes = payload.notes
    elif previous_status == "resolved" and payload.status == "under_assessment":
        hazard.resolved_at = None
        hazard.resolution_notes = None
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_hazard.status_changed",
        entity_type="safety_hazard",
        entity_id=hazard.id,
        details={
            "hazard_code": hazard.hazard_code,
            "previous_status": previous_status,
            "new_status": payload.status,
            "event_at": payload.event_at.isoformat(),
            "notes": payload.notes,
            "assigned_to_employee_id": str(hazard.assigned_to_employee_id) if hazard.assigned_to_employee_id else None,
            "previous_resolution": previous_resolution if previous_status == "resolved" else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    db.commit()
    db.refresh(hazard)
    return hazard


@hazards_router.get("/{hazard_id}/status-history", response_model=list[SafetyHazardStatusHistoryRead])
def list_safety_hazard_status_history(
    company_id: UUID,
    hazard_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=50000),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _hazard_or_404(db, company_id, hazard_id)
    events = db.scalars(
        select(AuditLog)
        .where(
            AuditLog.company_id == company_id,
            AuditLog.entity_type == "safety_hazard",
            AuditLog.entity_id == str(hazard_id),
            AuditLog.action == "safety_hazard.status_changed",
        )
        .order_by(AuditLog.created_at, AuditLog.id)
        .offset(offset)
        .limit(limit)
    ).all()
    history = []
    for event in events:
        details = event.details or {}
        event_at_value = details.get("event_at")
        event_at = datetime.fromisoformat(event_at_value) if event_at_value else event.created_at
        history.append({
            "id": event.id,
            "actor_user_id": event.actor_user_id,
            "previous_status": details.get("previous_status", "unknown"),
            "new_status": details.get("new_status", "unknown"),
            "event_at": event_at,
            "recorded_at": event.created_at,
            "notes": details.get("notes", ""),
            "assigned_to_employee_id": details.get("assigned_to_employee_id"),
            "previous_resolution": details.get("previous_resolution"),
        })
    return history


@hazards_router.post("/{hazard_id}/risk-assessments", response_model=SafetyHazardRiskAssessmentRead, status_code=status.HTTP_201_CREATED)
def create_safety_hazard_risk_assessment(
    company_id: UUID,
    hazard_id: UUID,
    payload: SafetyHazardRiskAssessmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
from uuid import UUID
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    AuthorisationDefinition,
    Employee,
    Department,
    EmployeeOperationalAuthorisation,
    MachineryType,
    MachineryTypeAuthorisationRequirement,
    MachineryAsset,
    Project,
    ProjectLocation,
    SafetyIncident,
    SafetyIncidentAction,
    SafetyIncidentActionVerification,
    SafetyIncidentActionAssignmentEvent,
    SafetyIncidentActionDueDateRevision,
    SafetyIncidentActionProgressUpdate,
    SafetyIncidentEvent,
    SafetyIncidentFinding,
    SafetyIncidentFindingReview,
    SafetyIncidentFindingSupersession,
    SafetyIncidentInvestigationConclusion,
    SafetyIncidentClosureReview,
    SafetyHazard,
    SafetyHazardAssignmentEvent,
    SafetyHazardRiskAssessmentEvent,
    AuditLog,
    SafetyStopWorkAction,
    SafetyStopWorkTarget,
    SafetyOperationalRestriction,
    SafetyRestrictionTarget,
)
from app.schemas.safety_incident import (
    SafetyIncidentActionCreate,
    SafetyIncidentActionRead,
    SafetyIncidentActionTransition,
    SafetyIncidentActionVerificationCreate,
    SafetyIncidentActionAssignmentCreate,
    SafetyIncidentActionAssignmentRead,
    SafetyIncidentActionDueDateRevisionCreate,
    SafetyIncidentActionDueDateRevisionRead,
    SafetyIncidentActionProgressCreate,
    SafetyIncidentActionProgressRead,
    SafetyIncidentActionVerificationRead,
    SafetyIncidentAssignment,
    SafetyIncidentCreate,
    SafetyIncidentEventRead,
    SafetyIncidentFindingCreate,
    SafetyIncidentFindingRead,
    SafetyIncidentFindingReviewCreate,
    SafetyIncidentFindingReviewRead,
    SafetyIncidentFindingSupersessionCreate,
    SafetyIncidentFindingSupersessionRead,
    SafetyIncidentInvestigationConclusionCreate,
    SafetyIncidentClosureReviewCreate,
    SafetyIncidentInvestigationConclusionRead,
    SafetyIncidentClosureReviewRead,
    SafetyIncidentEmergencyContactNotificationCreate,
    SafetyIncidentEmergencyActionCreate,
    SafetyIncidentEvacuationActivationCreate,
    SafetyIncidentRead,
    SafetyIncidentTransition,
    SafetyHazardCreate,
    SafetyHazardRead,
    SafetyHazardAssignmentChange,
    SafetyHazardAssignmentRead,
    SafetyHazardRiskAssessmentCreate,
    SafetyHazardRiskAssessmentRead,
    SafetyHazardTransition,
    SafetyHazardStatusChange,
    SafetyHazardStatusHistoryRead,
    SafetyStopWorkActionCreate,
    SafetyStopWorkActionRead,
    SafetyStopWorkResumeCreate,
    SafetyOperationalRestrictionCreate,
    SafetyOperationalRestrictionRead,
    SafetyRestrictionManagementApprovalCreate,
    SafetyRestrictionClearCreate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.safety_event_time import require_safety_event_time_not_future
from app.services.employment_eligibility import (
    require_employee_employment_interval,
    require_employee_employment_on,
)
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/incidents",
    tags=["Safety Incidents"],
)


def _incident_or_404(db: Session, company_id: UUID, incident_id: UUID) -> SafetyIncident:
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    return incident


def _require_company_reference(db: Session, model, record_id: UUID | None, company_id: UUID, label: str) -> None:
    if record_id is None:
        return
    found = db.scalar(
        select(model.id).where(
            model.id == record_id,
            model.company_id == company_id,
        )
    )
    if found is None:
        raise HTTPException(status_code=404, detail=f"{label} not found in this company.")


def _audit(db: Session, auth: CurrentAuth, request: Request, company_id: UUID, incident: SafetyIncident) -> None:
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.created",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "severity": incident.severity,
            "status": incident.status,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.get("", response_model=list[SafetyIncidentRead])
def list_safety_incidents(
    company_id: UUID,
    incident_status: str | None = Query(default=None, alias="status", pattern="^(reported|acknowledged|under_investigation|action_assigned|monitoring|resolved|closed)$"),
    severity: str | None = Query(default=None, pattern="^(critical|high|moderate|low)$"),
    machinery_asset_id: UUID | None = None,
    category: str | None = Query(default=None, min_length=1, max_length=60),
    reported_by_employee_id: UUID | None = None,
    assigned_to_employee_id: UUID | None = None,
    search_term: str | None = Query(default=None, alias="search", min_length=2, max_length=100),
    occurred_from: datetime | None = Query(default=None),
    occurred_to: datetime | None = Query(default=None),
    reported_from: datetime | None = Query(default=None),
    reported_to: datetime | None = Query(default=None),
    sort_by: str = Query(default="occurred_at", pattern="^(occurred_at|reported_at|severity|status|category|incident_code)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    response: Response = None,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    for label, value in (
        ("occurred_from", occurred_from), ("occurred_to", occurred_to),
        ("reported_from", reported_from), ("reported_to", reported_to),
    ):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise HTTPException(status_code=422, detail=f"{label} must include a timezone.")
    if occurred_from is not None and occurred_to is not None and occurred_from > occurred_to:
        raise HTTPException(status_code=422, detail="Occurrence date range is invalid.")
    if reported_from is not None and reported_to is not None and reported_from > reported_to:
        raise HTTPException(status_code=422, detail="Report date range is invalid.")
    statement = select(SafetyIncident).where(SafetyIncident.company_id == company_id)
    if occurred_from is not None:
        statement = statement.where(SafetyIncident.occurred_at >= occurred_from)
    if occurred_to is not None:
        statement = statement.where(SafetyIncident.occurred_at <= occurred_to)
    if reported_from is not None:
        statement = statement.where(SafetyIncident.reported_at >= reported_from)
    if reported_to is not None:
        statement = statement.where(SafetyIncident.reported_at <= reported_to)
    if incident_status is not None:
        statement = statement.where(SafetyIncident.status == incident_status)
    if severity is not None:
        statement = statement.where(SafetyIncident.severity == severity)
    if machinery_asset_id is not None:
        statement = statement.where(SafetyIncident.machinery_asset_id == machinery_asset_id)
    if category is not None:
        statement = statement.where(SafetyIncident.category == category.strip())
    if reported_by_employee_id is not None:
        statement = statement.where(SafetyIncident.reported_by_employee_id == reported_by_employee_id)
    if assigned_to_employee_id is not None:
        statement = statement.where(SafetyIncident.assigned_to_employee_id == assigned_to_employee_id)
    if search_term is not None:
        normalized_search = search_term.strip()
        if len(normalized_search) < 2:
            raise HTTPException(status_code=422, detail="search must contain at least 2 non-whitespace characters.")
        escaped_search = normalized_search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped_search}%"
        statement = statement.where(or_(
            SafetyIncident.incident_code.ilike(pattern, escape="\\"),
            SafetyIncident.description.ilike(pattern, escape="\\"),
        ))
    total_count = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery())) or 0
    response.headers["X-Total-Count"] = str(total_count)
    response.headers["X-Page-Limit"] = str(limit)
    response.headers["X-Page-Offset"] = str(offset)
    sort_columns = {
        "occurred_at": SafetyIncident.occurred_at,
        "reported_at": SafetyIncident.reported_at,
        "severity": SafetyIncident.severity,
        "status": SafetyIncident.status,
        "category": SafetyIncident.category,
        "incident_code": SafetyIncident.incident_code,
    }
    sort_column = sort_columns[sort_by]
    sort_expression = sort_column.desc() if sort_order == "desc" else sort_column.asc()
    return db.scalars(
        statement.order_by(sort_expression, SafetyIncident.id.asc())
        .offset(offset)
        .limit(limit)
    ).all()


@router.post("", response_model=SafetyIncidentRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident(
    company_id: UUID,
    payload: SafetyIncidentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    employee_ids = {payload.reported_by_employee_id}
    if payload.assigned_to_employee_id is not None:
        employee_ids.add(payload.assigned_to_employee_id)
    locked_employees = db.scalars(
        select(Employee)
        .where(Employee.company_id == company_id, Employee.id.in_(employee_ids))
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    employees_by_id = {employee.id: employee for employee in locked_employees}
    reporter = employees_by_id.get(payload.reported_by_employee_id)
    if reporter is None:
        raise HTTPException(status_code=404, detail="Reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.reported_at.date(),
        detail="The reporting employee must be employed on the recorded report date.",
    )
    if payload.assigned_to_employee_id is not None:
        assignee = employees_by_id.get(payload.assigned_to_employee_id)
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.reported_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    _require_company_reference(db, MachineryAsset, payload.machinery_asset_id, company_id, "Machinery asset")
    _require_company_reference(db, Project, payload.project_id, company_id, "Project")
    _require_company_reference(db, ProjectLocation, payload.project_location_id, company_id, "Project location")

    incident = SafetyIncident(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        status="reported",
        **payload.model_dump(),
    )
    db.add(incident)
    try:
        db.flush()
        db.add(SafetyIncidentEvent(
            company_id=company_id,
            incident_id=incident.id,
            event_type="reported",
            event_at=incident.reported_at,
            recorded_by_user_id=auth.user.id,
            new_status="reported",
            details="Initial incident report recorded.",
        ))
        _audit(db, auth, request, company_id, incident)
        db.commit()
        db.refresh(incident)
        return incident
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An incident with this code already exists.")
    except Exception:
        db.rollback()
        raise


@router.get("/corrective-actions/overdue", response_model=list[SafetyIncidentActionRead])
def list_overdue_safety_corrective_actions(
    company_id: UUID,
    as_of: datetime | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    if as_of is not None and (as_of.tzinfo is None or as_of.utcoffset() is None):
        raise HTTPException(status_code=422, detail="The overdue assessment timestamp must include a timezone.")
    cutoff = as_of or datetime.now(timezone.utc)
    statement = (
        select(SafetyIncidentAction)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < cutoff,
            SafetyIncident.status.not_in({"resolved", "closed"}),
        )
        .order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
        .offset(offset)
        .limit(limit)
    )
    return db.scalars(statement).all()


@router.get("/dashboard/summary")
def get_safety_incident_dashboard_summary(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    known_statuses = (
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring", "resolved", "closed",
    )
    grouped_counts = db.execute(
        select(SafetyIncident.status, func.count(SafetyIncident.id))
        .where(SafetyIncident.company_id == company_id)
        .group_by(SafetyIncident.status)
    ).all()
    status_counts = {incident_status: 0 for incident_status in known_statuses}
    for incident_status, count in grouped_counts:
        status_counts[incident_status] = count

    unresolved_statuses = {
        "reported", "acknowledged", "under_investigation",
        "action_assigned", "monitoring",
    }
    unresolved_count = sum(status_counts[value] for value in unresolved_statuses)
    assessment_at = datetime.now(timezone.utc)
    category_window_start = assessment_at - timedelta(days=30)
    category_rows = db.execute(
        select(SafetyIncident.category, func.count(SafetyIncident.id))
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(SafetyIncident.category)
        .order_by(func.count(SafetyIncident.id).desc(), SafetyIncident.category.asc())
    ).all()
    location_rows = db.execute(
        select(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
            func.count(SafetyIncident.id),
        )
        .outerjoin(
            ProjectLocation,
            (ProjectLocation.id == SafetyIncident.project_location_id)
            & (ProjectLocation.company_id == SafetyIncident.company_id),
        )
        .where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.occurred_at >= category_window_start,
            SafetyIncident.occurred_at <= assessment_at,
        )
        .group_by(
            SafetyIncident.project_location_id,
            ProjectLocation.code,
            ProjectLocation.name,
        )
        .order_by(func.count(SafetyIncident.id).desc(), ProjectLocation.name.asc().nulls_last())
    ).all()
    incident_location_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, _, _, count in location_rows),
        "by_location": [
            {
                "location_id": str(location_id) if location_id else None,
                "location_code": code,
                "location_name": name or "Location not recorded",
                "count": count,
            }
            for location_id, code, name, count in location_rows
        ],
    }
    incident_category_trends = {
        "period_days": 30,
        "window_start": category_window_start.isoformat(),
        "window_end": assessment_at.isoformat(),
        "reported_events": sum(count for _, count in category_rows),
        "by_category": [
            {"category": category, "count": count}
            for category, count in category_rows
        ],
    }
    unresolved_reported_at = db.scalars(
        select(SafetyIncident.reported_at).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    aging_counts = {
        "under_1_day": 0,
        "1_to_7_days": 0,
        "7_to_30_days": 0,
        "30_days_or_more": 0,
    }
    oldest_unresolved_age_days = None
    for reported_at in unresolved_reported_at:
        age_seconds = max(0, (assessment_at - reported_at).total_seconds())
        age_days = int(age_seconds // 86400)
        oldest_unresolved_age_days = max(oldest_unresolved_age_days or 0, age_days)
        if age_seconds < 86400:
            aging_counts["under_1_day"] += 1
        elif age_seconds < 7 * 86400:
            aging_counts["1_to_7_days"] += 1
        elif age_seconds < 30 * 86400:
            aging_counts["7_to_30_days"] += 1
        else:
            aging_counts["30_days_or_more"] += 1
    critical_unresolved_count = db.scalar(
        select(func.count(SafetyIncident.id)).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.severity == "critical",
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    action_rows = db.execute(
        select(SafetyIncidentAction.status, SafetyIncidentAction.due_at, SafetyIncidentAction.assigned_to_employee_id)
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ).all()
    active_hazard_statuses = {"reported", "acknowledged", "immediate_action", "under_assessment", "action_assigned", "monitoring"}
    active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    critical_active_hazards = db.scalar(
        select(func.count(SafetyHazard.id)).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.severity == "critical",
            SafetyHazard.status.in_(active_hazard_statuses),
        )
    ) or 0
    active_stop_work_actions = db.scalar(
        select(func.count(SafetyStopWorkAction.id)).where(
            SafetyStopWorkAction.company_id == company_id,
            SafetyStopWorkAction.status.in_({"active", "review_pending"}),
        )
    ) or 0
    active_restrictions = db.scalar(
        select(func.count(SafetyOperationalRestriction.id)).where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
        )
    ) or 0

    high_risk_unresolved_matters = {
        "incidents": db.scalar(
            select(func.count(SafetyIncident.id)).where(
                SafetyIncident.company_id == company_id,
                SafetyIncident.severity.in_({"critical", "high"}),
                SafetyIncident.status.in_(unresolved_statuses),
            )
        ) or 0,
        "hazards": db.scalar(
            select(func.count(SafetyHazard.id)).where(
                SafetyHazard.company_id == company_id,
                SafetyHazard.severity.in_({"critical", "high"}),
                SafetyHazard.status.in_(active_hazard_statuses),
            )
        ) or 0,
        "operational_restrictions": db.scalar(
            select(func.count(SafetyOperationalRestriction.id)).where(
                SafetyOperationalRestriction.company_id == company_id,
                SafetyOperationalRestriction.severity.in_({"critical", "high"}),
                SafetyOperationalRestriction.status.in_({"active", "review_pending"}),
            )
        ) or 0,
    }

    machinery_authorisation_definition_ids = select(
        MachineryTypeAuthorisationRequirement.authorisation_definition_id
    ).join(
        MachineryType,
        (MachineryType.id == MachineryTypeAuthorisationRequirement.machinery_type_id)
        & (MachineryType.company_id == MachineryTypeAuthorisationRequirement.company_id),
    ).where(
        MachineryTypeAuthorisationRequirement.company_id == company_id,
        MachineryTypeAuthorisationRequirement.is_required.is_(True),
        MachineryType.requires_operator_authorisation.is_(True),
        MachineryType.is_active.is_(True),
    )
    suspended_machinery_authorisation_rows = db.execute(
        select(
            AuthorisationDefinition.code,
            AuthorisationDefinition.name,
            func.count(EmployeeOperationalAuthorisation.id),
        )
        .join(
            EmployeeOperationalAuthorisation,
            (EmployeeOperationalAuthorisation.authorisation_definition_id == AuthorisationDefinition.id)
            & (EmployeeOperationalAuthorisation.company_id == AuthorisationDefinition.company_id),
        )
        .where(
            AuthorisationDefinition.company_id == company_id,
            AuthorisationDefinition.scope_type == "equipment_type",
            AuthorisationDefinition.id.in_(machinery_authorisation_definition_ids),
            EmployeeOperationalAuthorisation.status == "suspended",
            EmployeeOperationalAuthorisation.effective_start_date <= assessment_at.date(),
            or_(
                EmployeeOperationalAuthorisation.expiry_date.is_(None),
                EmployeeOperationalAuthorisation.expiry_date >= assessment_at.date(),
            ),
        )
        .group_by(AuthorisationDefinition.code, AuthorisationDefinition.name)
        .order_by(
            func.count(EmployeeOperationalAuthorisation.id).desc(),
            AuthorisationDefinition.code.asc(),
        )
    ).all()
    suspended_machinery_authorisations = {
        "total": sum(count for _, _, count in suspended_machinery_authorisation_rows),
        "by_authorisation": [
            {
                "authorisation_code": code,
                "authorisation_name": name,
                "count": count,
            }
            for code, name, count in suspended_machinery_authorisation_rows
        ],
    }

    overdue_high_risk_incident_actions = db.scalar(
        select(func.count(SafetyIncidentAction.id))
        .join(
            SafetyIncident,
            (SafetyIncident.id == SafetyIncidentAction.incident_id)
            & (SafetyIncident.company_id == SafetyIncidentAction.company_id),
        )
        .where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.status.in_({"open", "in_progress"}),
            SafetyIncidentAction.due_at < assessment_at,
            SafetyIncident.severity.in_({"high", "critical"}),
            SafetyIncident.status.in_(unresolved_statuses),
        )
    ) or 0

    corrective_action_counts = {
        "outstanding": len(action_rows),
        "open": 0,
        "in_progress": 0,
        "overdue": 0,
        "due_within_7_days": 0,
        "unassigned": 0,
    }
    due_soon_cutoff = assessment_at + timedelta(days=7)
    for action_status, due_at, assigned_to_employee_id in action_rows:
        corrective_action_counts[action_status] += 1
        if due_at < assessment_at:
            corrective_action_counts["overdue"] += 1
        elif due_at <= due_soon_cutoff:
            corrective_action_counts["due_within_7_days"] += 1
        if assigned_to_employee_id is None:
            corrective_action_counts["unassigned"] += 1

    return {
        "total_incidents": sum(status_counts.values()),
        "unresolved_incidents": unresolved_count,
        "critical_unresolved_incidents": critical_unresolved_count,
        "new_reports": status_counts["reported"],
        "acknowledged_incidents": status_counts["acknowledged"],
        "actions_in_progress": status_counts["under_investigation"] + status_counts["action_assigned"],
        "monitoring_incidents": status_counts["monitoring"],
        "resolved_incidents": status_counts["resolved"] + status_counts["closed"],
        "unresolved_aging": aging_counts,
        "oldest_unresolved_age_days": oldest_unresolved_age_days,
        "active_hazards": active_hazards,
        "critical_active_hazards": critical_active_hazards,
        "active_stop_work_actions": active_stop_work_actions,
        "active_operational_restrictions": active_restrictions,
        "high_risk_unresolved_matters": high_risk_unresolved_matters,
        "suspended_machinery_authorisations": suspended_machinery_authorisations,
        "incident_category_trends": incident_category_trends,
        "incident_location_trends": incident_location_trends,
        "corrective_actions": corrective_action_counts,
        "overdue_high_risk_incident_actions": overdue_high_risk_incident_actions,
        "status_counts": status_counts,
    }


@router.get("/{incident_id}", response_model=SafetyIncidentRead)
def get_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return _incident_or_404(db, company_id, incident_id)


@router.post("/{incident_id}/assignment", response_model=SafetyIncidentRead)
def assign_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentAssignment,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Resolved or closed incidents cannot be reassigned.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at)
        .where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        )
        .order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc())
        .limit(1)
    )
    if payload.event_at < max(incident.reported_at, latest_event_at or incident.reported_at):
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), None,
            detail="The incident assignee must have an open employment period for this ongoing assignment.",
        )
    previous_assignee_id = incident.assigned_to_employee_id
    if previous_assignee_id == payload.assigned_to_employee_id:
        raise HTTPException(status_code=409, detail="The incident is already assigned to this employee.")
    incident.assigned_to_employee_id = payload.assigned_to_employee_id
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type="assignment_changed",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_assigned_to_employee_id=previous_assignee_id,
        new_assigned_to_employee_id=payload.assigned_to_employee_id,
        details=payload.details,
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.assignment_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_assigned_to_employee_id": str(previous_assignee_id) if previous_assignee_id else None,
            "new_assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise



@router.post("/{incident_id}/evacuation-activations", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_evacuation_activation(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEvacuationActivationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.event_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Evacuation event cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Evacuation event must not precede the latest incident timeline event.")
    details = "; ".join([
        f"Travel classification: {payload.travel_classification}",
        f"Request/activation status: {payload.activation_status}",
        f"Provider or arrangement: {payload.provider_or_arrangement or 'Not recorded'}",
        f"Service reference: {payload.service_reference or 'Not recorded'}",
        f"Activation confirmation reference: {payload.activation_confirmation_reference or 'Not recorded'}",
        f"Cost treatment: {payload.cost_treatment}",
        f"Cost reference: {payload.cost_reference or 'Not recorded'}",
        f"Details: {payload.details}",
    ])
    event = SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="emergency_evacuation_recorded", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id, details=details,
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_evacuation_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"travel_classification": payload.travel_classification, "activation_status": payload.activation_status, "cost_treatment": payload.cost_treatment, "event_at": payload.event_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/evacuation-activations", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_evacuation_activations(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_evacuation_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-actions", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.action_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Emergency action cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.action_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Emergency action must not precede the latest incident timeline event.")
    detail_parts = [
        f"Action type: {payload.action_type}",
        f"Action taken: {payload.action_taken}",
        f"People affected summary: {payload.people_affected_summary or 'Not recorded'}",
        f"People accounted for: {payload.people_accounted_for_status}",
        f"Responsible management contact: {payload.management_contact or 'Not recorded'}",
        f"Evacuation/assistance/transport arrangements actually undertaken: {payload.arrangement_details or 'Not recorded'}",
        f"Evidence reference: {payload.evidence_reference or 'Not recorded'}",
        f"Follow-up: {payload.follow_up or 'Not recorded'}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_action_recorded",
        event_at=payload.action_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_action_recorded",
        entity_type="safety_incident", entity_id=incident_id,
        details={"action_type": payload.action_type, "people_accounted_for_status": payload.people_accounted_for_status, "action_at": payload.action_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-actions", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_action_recorded",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.post("/{incident_id}/emergency-contact-notifications", response_model=SafetyIncidentEventRead, status_code=status.HTTP_201_CREATED)
def record_safety_incident_emergency_contact_notification(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentEmergencyContactNotificationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if payload.notified_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Contact notification cannot precede the incident occurrence.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.notified_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Contact notification must not precede the latest incident timeline event.")
    detail_parts = [
        f"Emergency contact notified: {payload.contact_name}",
        f"Organisation: {payload.organisation or 'Not recorded'}",
        f"Contact reference: {payload.contact_reference or 'Not recorded'}",
        f"Method: {payload.method}",
        f"Outcome: {payload.outcome}",
        f"Details: {payload.details}",
    ]
    event = SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="emergency_contact_notified",
        event_at=payload.notified_at,
        recorded_by_user_id=auth.user.id,
        details="; ".join(detail_parts),
    )
    db.add(event)
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.emergency_contact_notified",
        entity_type="safety_incident", entity_id=incident_id,
        details={"contact_name": payload.contact_name, "method": payload.method, "outcome": payload.outcome, "notified_at": payload.notified_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/emergency-contact-notifications", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_emergency_contact_notifications(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentEvent).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "emergency_contact_notified",
    ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)).all()


@router.get("/{incident_id}/events", response_model=list[SafetyIncidentEventRead])
def list_safety_incident_events(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at, SafetyIncidentEvent.id)
    ).all()



_ALLOWED_TRANSITIONS = {
    "reported": {"acknowledged"},
    "acknowledged": {"under_investigation"},
    "under_investigation": {"action_assigned", "monitoring"},
    "action_assigned": {"under_investigation", "monitoring"},
    "monitoring": {"under_investigation", "resolved"},
    "resolved": {"closed"},
    "closed": {"under_investigation"},
}


@router.post("/{incident_id}/transitions", response_model=SafetyIncidentRead)
def transition_safety_incident(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident)
        .where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        )
        .with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")

    previous_status = incident.status
    if payload.new_status not in _ALLOWED_TRANSITIONS[previous_status]:
        raise HTTPException(
            status_code=409,
            detail=f"Transition from {previous_status} to {payload.new_status} is not permitted.",
        )
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Transition event cannot precede the incident report.")
    if previous_status != "closed" and payload.reopening_reason is not None:
        raise HTTPException(status_code=422, detail="A reopening reason may only be supplied when reopening a closed incident.")
    if previous_status == "closed":
        if not payload.reopening_reason:
            raise HTTPException(status_code=422, detail="A specific reopening reason is required.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Reopening timestamp cannot precede the latest incident timeline event.")

    if payload.new_status == "resolved":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        conclusion_query = select(SafetyIncidentInvestigationConclusion.id).where(
            SafetyIncidentInvestigationConclusion.company_id == company_id,
            SafetyIncidentInvestigationConclusion.incident_id == incident_id,
        )
        if latest_reopening_at is not None:
            conclusion_query = conclusion_query.where(SafetyIncidentInvestigationConclusion.recorded_at > latest_reopening_at)
        conclusion_id = db.scalar(conclusion_query.order_by(
            SafetyIncidentInvestigationConclusion.recorded_at.desc(),
            SafetyIncidentInvestigationConclusion.id.desc(),
        ).limit(1))
        if conclusion_id is None:
            raise HTTPException(status_code=409, detail="A formal investigation conclusion must be recorded before the incident can be resolved.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Resolution timestamp cannot precede the latest incident timeline event.")
        actions = db.scalars(select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.id)).all()
        for action in actions:
            if action.status != "completed":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} must be completed before the incident can be resolved.")
            latest_verification = db.scalar(select(SafetyIncidentActionVerification).where(
                SafetyIncidentActionVerification.company_id == company_id,
                SafetyIncidentActionVerification.incident_id == incident_id,
                SafetyIncidentActionVerification.action_id == action.id,
            ).order_by(SafetyIncidentActionVerification.verified_at.desc(), SafetyIncidentActionVerification.id.desc()).limit(1))
            if latest_verification is None or latest_verification.outcome != "effective":
                raise HTTPException(status_code=409, detail=f"Corrective action {action.id} requires a latest independent effectiveness verification with outcome effective before the incident can be resolved.")
        incident.resolved_at = payload.event_at
        incident.resolution_notes = payload.resolution_notes
        event_type = "resolved"
    elif payload.new_status == "closed":
        latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        closure_review = db.scalar(select(SafetyIncidentClosureReview.id).where(
            SafetyIncidentClosureReview.company_id == company_id,
            SafetyIncidentClosureReview.incident_id == incident_id,
            *([SafetyIncidentClosureReview.reviewed_at > latest_reopening_at] if latest_reopening_at is not None else []),
        ).order_by(SafetyIncidentClosureReview.reviewed_at.desc(), SafetyIncidentClosureReview.id.desc()).limit(1))
        if closure_review is None:
            raise HTTPException(status_code=409, detail="A formal closure review must be recorded before the incident can be closed.")
        latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
        if latest_event_at is not None and payload.event_at < latest_event_at:
            raise HTTPException(status_code=422, detail="Closure timestamp cannot precede the latest incident timeline event.")
        event_type = "closed"
    elif previous_status == "closed":
        event_type = "reopened"
    elif payload.new_status == "acknowledged":
        event_type = "acknowledged"
    elif payload.new_status == "under_investigation":
        event_type = "investigation_started"
    else:
        event_type = "status_changed"

    incident.status = payload.new_status
    if previous_status == "closed":
        incident.resolved_at = None
        incident.resolution_notes = None
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident.id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        previous_status=previous_status,
        new_status=payload.new_status,
        details=(f"{payload.details} Reopening reason: {payload.reopening_reason}" if previous_status == "closed" else payload.details),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.status_changed",
        entity_type="safety_incident",
        entity_id=incident.id,
        details={
            "incident_code": incident.incident_code,
            "previous_status": previous_status,
            "new_status": payload.new_status,
            "reopening_reason": payload.reopening_reason if previous_status == "closed" else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(incident)
        return incident
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions", response_model=SafetyIncidentActionRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be added to a resolved or closed incident.")
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the incident report.")
    if payload.assigned_to_employee_id is not None:
        assignee = db.scalar(
            select(Employee).where(
                Employee.id == payload.assigned_to_employee_id,
                Employee.company_id == company_id,
            ).with_for_update()
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), payload.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede the latest incident timeline event.")
    action = SafetyIncidentAction(
        company_id=company_id,
        incident_id=incident_id,
        title=payload.title,
        description=payload.description,
        assigned_to_employee_id=payload.assigned_to_employee_id,
        due_at=payload.due_at,
        status="open",
        created_by_user_id=auth.user.id,
    )
    db.add(action)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="corrective_action_created",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_created",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "assigned_to_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions", response_model=list[SafetyIncidentActionRead])
def list_safety_incident_actions(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).order_by(SafetyIncidentAction.due_at, SafetyIncidentAction.created_at, SafetyIncidentAction.id)
    ).all()



@router.post("/{incident_id}/actions/{action_id}/progress", response_model=SafetyIncidentActionProgressRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionProgressCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"} or action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Progress can only be recorded for an open action on an unresolved incident.")
    reporter = db.scalar(select(Employee).where(
        Employee.id == payload.reported_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if reporter is None:
        raise HTTPException(status_code=404, detail="Progress-reporting employee not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.progress_at.date(),
        detail="The progress reporter must be employed on the recorded progress date.",
    )
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.progress_at < action.created_at or (latest_event_at is not None and payload.progress_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Progress timestamp cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionProgressUpdate(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        progress_at=payload.progress_at, progress_summary=payload.progress_summary,
        blockers=payload.blockers, next_steps=payload.next_steps,
        reported_by_employee_id=payload.reported_by_employee_id,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_progress_recorded", event_at=payload.progress_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.progress_summary} (corrective action {action_id}; progress update {record.id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_progress_recorded",
        entity_type="safety_incident_action_progress_update", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "reported_by_employee_id": str(payload.reported_by_employee_id), "has_blockers": bool(payload.blockers)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/progress", response_model=list[SafetyIncidentActionProgressRead])
def list_safety_incident_action_progress(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionProgressUpdate).where(
        SafetyIncidentActionProgressUpdate.company_id == company_id,
        SafetyIncidentActionProgressUpdate.incident_id == incident_id,
        SafetyIncidentActionProgressUpdate.action_id == action_id,
    ).order_by(SafetyIncidentActionProgressUpdate.progress_at, SafetyIncidentActionProgressUpdate.id)).all()


_ACTION_TRANSITIONS = {
    "open": {"in_progress", "completed", "cancelled"},
    "in_progress": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


@router.post("/{incident_id}/actions/{action_id}/transitions", response_model=SafetyIncidentActionRead)
def transition_safety_incident_action(
    company_id: UUID,
    incident_id: UUID,
    action_id: UUID,
    payload: SafetyIncidentActionTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(
        select(SafetyIncidentAction).where(
            SafetyIncidentAction.id == action_id,
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_id,
        ).with_for_update()
    )
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    previous_status = action.status
    if payload.new_status not in _ACTION_TRANSITIONS[previous_status]:
        raise HTTPException(status_code=409, detail=f"Corrective action transition from {previous_status} to {payload.new_status} is not permitted.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if payload.event_at < action.created_at or (latest_event_at is not None and payload.event_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Corrective action event cannot precede its creation or the latest incident timeline event.")
    action.status = payload.new_status
    if payload.new_status == "cancelled":
        action.cancellation_reason = payload.cancellation_reason
    if payload.new_status == "completed":
        completing_employee = db.scalar(select(Employee).where(
            Employee.id == payload.completed_by_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if completing_employee is None:
            raise HTTPException(status_code=404, detail="Completing employee not found in this company.")
        require_employee_employment_on(
            db, completing_employee, payload.event_at.date(),
            detail="The completing employee must be employed on the recorded completion date.",
        )
        action.completed_at = payload.event_at
        action.completed_by_employee_id = completing_employee.id
        action.completion_notes = payload.completion_notes
        event_type = "corrective_action_completed"
    else:
        event_type = "corrective_action_status_changed"
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type=event_type,
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action.id}: {action.title}; {previous_status} -> {payload.new_status})" + (f" Completed by employee: {payload.completed_by_employee_id}" if payload.new_status == "completed" else "") + (f" Cancellation reason: {payload.cancellation_reason}" if payload.new_status == "cancelled" else ""),
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.corrective_action_status_changed",
        entity_type="safety_incident_action",
        entity_id=action.id,
        details={"incident_id": str(incident_id), "previous_status": previous_status, "new_status": payload.new_status, "completed_by_employee_id": str(payload.completed_by_employee_id) if payload.new_status == "completed" else None, "cancellation_reason": payload.cancellation_reason if payload.new_status == "cancelled" else None},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


@router.post("/{incident_id}/actions/{action_id}/assignments", response_model=SafetyIncidentActionAssignmentRead, status_code=status.HTTP_201_CREATED)
def reassign_safety_incident_action(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionAssignmentCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Corrective actions cannot be reassigned on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can be reassigned.")
    if payload.event_at < action.created_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede corrective action creation.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Assignment event cannot precede the latest incident timeline event.")
    if payload.new_employee_id is not None:
        employee = db.scalar(select(Employee).where(
            Employee.id == payload.new_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if employee is None:
            raise HTTPException(status_code=404, detail="Assignee not found in this company.")
        require_employee_employment_interval(
            db, employee, payload.event_at.date(), action.due_at.date(),
            detail="The corrective-action assignment must fall within the assignee's recorded employment period.",
        )
    previous_employee_id = action.assigned_to_employee_id
    if previous_employee_id == payload.new_employee_id:
        raise HTTPException(status_code=409, detail="Corrective action is already assigned to that employee.")
    record = SafetyIncidentActionAssignmentEvent(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_employee_id=previous_employee_id, new_employee_id=payload.new_employee_id,
        event_at=payload.event_at, details=payload.details, recorded_by_user_id=auth.user.id,
    )
    action.assigned_to_employee_id = payload.new_employee_id
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_assignment_changed", event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action_id}; assigned employee {previous_employee_id} -> {payload.new_employee_id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_reassigned",
        entity_type="safety_incident_action", entity_id=action_id,
        details={"incident_id": str(incident_id), "previous_employee_id": str(previous_employee_id) if previous_employee_id else None, "new_employee_id": str(payload.new_employee_id) if payload.new_employee_id else None},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/assignments", response_model=list[SafetyIncidentActionAssignmentRead])
def list_safety_incident_action_assignments(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionAssignmentEvent).where(
        SafetyIncidentActionAssignmentEvent.company_id == company_id,
        SafetyIncidentActionAssignmentEvent.incident_id == incident_id,
        SafetyIncidentActionAssignmentEvent.action_id == action_id,
    ).order_by(SafetyIncidentActionAssignmentEvent.event_at, SafetyIncidentActionAssignmentEvent.id)).all()



@router.post("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=SafetyIncidentActionDueDateRevisionRead, status_code=status.HTTP_201_CREATED)
def revise_safety_incident_action_due_date(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionDueDateRevisionCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if incident.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Due dates cannot be revised on a resolved or closed incident.")
    if action.status not in {"open", "in_progress"}:
        raise HTTPException(status_code=409, detail="Only open or in-progress corrective actions can have their due date revised.")
    if payload.new_due_at == action.due_at:
        raise HTTPException(status_code=409, detail="The revised due date must differ from the current due date.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.revised_at < action.created_at or (latest_event_at is not None and payload.revised_at < latest_event_at):
        raise HTTPException(status_code=422, detail="Due-date revision cannot precede action creation or the latest incident timeline event.")
    record = SafetyIncidentActionDueDateRevision(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        previous_due_at=action.due_at, new_due_at=payload.new_due_at,
        revised_at=payload.revised_at, reason=payload.reason,
        recorded_by_user_id=auth.user.id,
    )
    action.due_at = payload.new_due_at
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_due_date_changed", event_at=payload.revised_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.reason} (corrective action {action_id}; due date {record.previous_due_at.isoformat()} -> {record.new_due_at.isoformat()})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_due_date_revised",
        entity_type="safety_incident_action_due_date_revision", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "previous_due_at": record.previous_due_at.isoformat(), "new_due_at": record.new_due_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/due-date-revisions", response_model=list[SafetyIncidentActionDueDateRevisionRead])
def list_safety_incident_action_due_date_revisions(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionDueDateRevision).where(
        SafetyIncidentActionDueDateRevision.company_id == company_id,
        SafetyIncidentActionDueDateRevision.incident_id == incident_id,
        SafetyIncidentActionDueDateRevision.action_id == action_id,
    ).order_by(SafetyIncidentActionDueDateRevision.revised_at, SafetyIncidentActionDueDateRevision.id)).all()



@router.post("/{incident_id}/actions/{action_id}/verifications", response_model=SafetyIncidentActionVerificationRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_action_verification(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    payload: SafetyIncidentActionVerificationCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    action = db.scalar(select(SafetyIncidentAction).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    if action.status != "completed" or action.completed_at is None:
        raise HTTPException(status_code=409, detail="Corrective action effectiveness can only be verified after completion.")
    if payload.verified_at <= action.completed_at:
        raise HTTPException(status_code=422, detail="Effectiveness verification must occur after action completion.")
    verifier = db.scalar(select(Employee).where(
        Employee.id == payload.verified_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if verifier is None:
        raise HTTPException(status_code=404, detail="Verification employee not found in this company.")
    require_employee_employment_on(
        db, verifier, payload.verified_at.date(),
        detail="The verifier must be employed on the recorded verification date.",
    )
    if action.assigned_to_employee_id == payload.verified_by_employee_id:
        raise HTTPException(status_code=409, detail="The corrective action assignee cannot independently verify its effectiveness.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.verified_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Verification cannot precede the latest incident timeline event.")
    record = SafetyIncidentActionVerification(
        company_id=company_id, incident_id=incident_id, action_id=action_id,
        outcome=payload.outcome, notes=payload.notes, verified_at=payload.verified_at,
        verified_by_employee_id=payload.verified_by_employee_id,
        recorded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id, incident_id=incident_id,
        event_type="corrective_action_verification_recorded", event_at=payload.verified_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (corrective action {action_id}; effectiveness: {payload.outcome}; verification {record.id})",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.corrective_action_effectiveness_verified",
        entity_type="safety_incident_action_verification", entity_id=record.id,
        details={"incident_id": str(incident_id), "action_id": str(action_id), "outcome": payload.outcome, "verified_by_employee_id": str(payload.verified_by_employee_id)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/actions/{action_id}/verifications", response_model=list[SafetyIncidentActionVerificationRead])
def list_safety_incident_action_verifications(
    company_id: UUID, incident_id: UUID, action_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    action = db.scalar(select(SafetyIncidentAction.id).where(
        SafetyIncidentAction.id == action_id,
        SafetyIncidentAction.company_id == company_id,
        SafetyIncidentAction.incident_id == incident_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Corrective action not found.")
    return db.scalars(select(SafetyIncidentActionVerification).where(
        SafetyIncidentActionVerification.company_id == company_id,
        SafetyIncidentActionVerification.incident_id == incident_id,
        SafetyIncidentActionVerification.action_id == action_id,
    ).order_by(SafetyIncidentActionVerification.verified_at, SafetyIncidentActionVerification.id)).all()


@router.post("/{incident_id}/findings", response_model=SafetyIncidentFindingRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_finding(
    company_id: UUID,
    incident_id: UUID,
    payload: SafetyIncidentFindingCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status not in {"under_investigation", "action_assigned", "monitoring"}:
        raise HTTPException(status_code=409, detail="Investigation findings can only be recorded while the incident is under investigation or monitoring.")
    if payload.event_at < incident.reported_at:
        raise HTTPException(status_code=422, detail="Finding event cannot precede the incident report.")
    if payload.observed_at is not None and payload.observed_at < incident.occurred_at:
        raise HTTPException(status_code=422, detail="Finding observation cannot precede the incident occurrence.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Finding event cannot precede the latest incident timeline event.")
    finding = SafetyIncidentFinding(
        company_id=company_id,
        incident_id=incident_id,
        finding_type=payload.finding_type,
        statement=payload.statement,
        source_person=payload.source_person,
        observed_at=payload.observed_at,
        recorded_by_user_id=auth.user.id,
    )
    db.add(finding)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="finding_recorded",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (finding {finding.id}: {payload.finding_type})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.investigation_finding_recorded",
        entity_type="safety_incident_finding",
        entity_id=finding.id,
        details={"incident_id": str(incident_id), "finding_type": payload.finding_type},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(finding)
        return finding
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/findings", response_model=list[SafetyIncidentFindingRead])
def list_safety_incident_findings(
    company_id: UUID,
    incident_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(
        select(SafetyIncidentFinding).where(
            SafetyIncidentFinding.company_id == company_id,
            SafetyIncidentFinding.incident_id == incident_id,
        ).order_by(SafetyIncidentFinding.recorded_at, SafetyIncidentFinding.id)
    ).all()



@router.post("/{incident_id}/findings/{finding_id}/reviews", response_model=SafetyIncidentFindingReviewRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_finding_review(
    company_id: UUID,
    incident_id: UUID,
    finding_id: UUID,
    payload: SafetyIncidentFindingReviewCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(
        select(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ).with_for_update()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status not in {"under_investigation", "action_assigned", "monitoring"}:
        raise HTTPException(status_code=409, detail="Finding reviews can only be recorded while the incident is under investigation or monitoring.")
    finding = db.scalar(
        select(SafetyIncidentFinding).where(
            SafetyIncidentFinding.id == finding_id,
            SafetyIncidentFinding.company_id == company_id,
            SafetyIncidentFinding.incident_id == incident_id,
        )
    )
    if finding is None:
        raise HTTPException(status_code=404, detail="Investigation finding not found.")
    if payload.event_at < finding.recorded_at:
        raise HTTPException(status_code=422, detail="Finding review cannot precede the original finding.")
    latest_event_at = db.scalar(
        select(SafetyIncidentEvent.event_at).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1)
    )
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Finding review cannot precede the latest incident timeline event.")
    review = SafetyIncidentFindingReview(
        company_id=company_id,
        incident_id=incident_id,
        finding_id=finding_id,
        review_outcome=payload.review_outcome,
        review_notes=payload.review_notes,
        reviewed_by_user_id=auth.user.id,
    )
    db.add(review)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="finding_review_recorded",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (finding {finding_id}; review {review.id}: {payload.review_outcome})",
    ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_incident.investigation_finding_reviewed",
        entity_type="safety_incident_finding_review",
        entity_id=review.id,
        details={"incident_id": str(incident_id), "finding_id": str(finding_id), "review_outcome": payload.review_outcome},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(review)
        return review
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/findings/{finding_id}/reviews", response_model=list[SafetyIncidentFindingReviewRead])
def list_safety_incident_finding_reviews(
    company_id: UUID,
    incident_id: UUID,
    finding_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    finding = db.scalar(
        select(SafetyIncidentFinding.id).where(
            SafetyIncidentFinding.id == finding_id,
            SafetyIncidentFinding.company_id == company_id,
            SafetyIncidentFinding.incident_id == incident_id,
        )
    )
    if finding is None:
        raise HTTPException(status_code=404, detail="Investigation finding not found.")
    return db.scalars(
        select(SafetyIncidentFindingReview).where(
            SafetyIncidentFindingReview.company_id == company_id,
            SafetyIncidentFindingReview.incident_id == incident_id,
            SafetyIncidentFindingReview.finding_id == finding_id,
        ).order_by(SafetyIncidentFindingReview.reviewed_at, SafetyIncidentFindingReview.id)
    ).all()


@router.post("/{incident_id}/findings/{finding_id}/supersessions", response_model=SafetyIncidentFindingSupersessionRead, status_code=status.HTTP_201_CREATED)
def supersede_safety_incident_finding(
    company_id: UUID, incident_id: UUID, finding_id: UUID,
    payload: SafetyIncidentFindingSupersessionCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status not in {"under_investigation", "action_assigned", "monitoring"}:
        raise HTTPException(status_code=409, detail="Findings can only be superseded while an investigation is active.")
    findings = db.scalars(select(SafetyIncidentFinding).where(
        SafetyIncidentFinding.id.in_([finding_id, payload.replacement_finding_id]),
        SafetyIncidentFinding.company_id == company_id,
        SafetyIncidentFinding.incident_id == incident_id,
    )).all()
    by_id = {item.id: item for item in findings}
    original = by_id.get(finding_id)
    replacement = by_id.get(payload.replacement_finding_id)
    if original is None or replacement is None:
        raise HTTPException(status_code=404, detail="Both findings must belong to this incident and company.")
    if finding_id == payload.replacement_finding_id:
        raise HTTPException(status_code=422, detail="A finding cannot supersede itself.")
    existing = db.scalar(select(SafetyIncidentFindingSupersession.id).where(SafetyIncidentFindingSupersession.superseded_finding_id == finding_id))
    if existing is not None:
        raise HTTPException(status_code=409, detail="This finding has already been superseded.")
    if payload.event_at < max(original.recorded_at, replacement.recorded_at):
        raise HTTPException(status_code=422, detail="Supersession cannot precede either finding.")
    latest = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id, SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest is not None and payload.event_at < latest:
        raise HTTPException(status_code=422, detail="Supersession cannot precede the latest incident timeline event.")
    record = SafetyIncidentFindingSupersession(
        company_id=company_id, incident_id=incident_id, superseded_finding_id=finding_id,
        replacement_finding_id=payload.replacement_finding_id, reason=payload.reason,
        superseded_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    db.add(SafetyIncidentEvent(company_id=company_id, incident_id=incident_id,
        event_type="finding_superseded", event_at=payload.event_at, recorded_by_user_id=auth.user.id,
        details=f"{payload.details} (finding {finding_id} superseded by {payload.replacement_finding_id}; record {record.id})"))
    record_audit_event(db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.investigation_finding_superseded", entity_type="safety_incident_finding_supersession",
        entity_id=record.id, details={"incident_id": str(incident_id), "superseded_finding_id": str(finding_id), "replacement_finding_id": str(payload.replacement_finding_id)},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None)
    try:
        db.commit(); db.refresh(record); return record
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="This finding has already been superseded or the replacement is already linked.")
    except Exception:
        db.rollback(); raise


@router.get("/{incident_id}/finding-supersessions", response_model=list[SafetyIncidentFindingSupersessionRead])
def list_safety_incident_finding_supersessions(
    company_id: UUID, incident_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    return db.scalars(select(SafetyIncidentFindingSupersession).where(
        SafetyIncidentFindingSupersession.company_id == company_id,
        SafetyIncidentFindingSupersession.incident_id == incident_id,
    ).order_by(SafetyIncidentFindingSupersession.superseded_at, SafetyIncidentFindingSupersession.id)).all()


@router.post("/{incident_id}/investigation-conclusion", response_model=SafetyIncidentInvestigationConclusionRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_investigation_conclusion(
    company_id: UUID, incident_id: UUID, payload: SafetyIncidentInvestigationConclusionCreate,
    request: Request, db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status not in {"under_investigation", "action_assigned", "monitoring"}:
        raise HTTPException(status_code=409, detail="An investigation conclusion can only be recorded while the investigation is active.")
    latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "reopened",
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    existing_query = select(SafetyIncidentInvestigationConclusion.id).where(
        SafetyIncidentInvestigationConclusion.company_id == company_id,
        SafetyIncidentInvestigationConclusion.incident_id == incident_id,
    )
    if latest_reopening_at is not None:
        existing_query = existing_query.where(SafetyIncidentInvestigationConclusion.recorded_at > latest_reopening_at)
    existing = db.scalar(existing_query.limit(1))
    if existing is not None:
        raise HTTPException(status_code=409, detail="An investigation conclusion has already been recorded for the current investigation cycle.")
    latest = db.scalar(select(SafetyIncidentEvent.event_at).where(SafetyIncidentEvent.company_id == company_id, SafetyIncidentEvent.incident_id == incident_id).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if latest is not None and payload.event_at < latest:
        raise HTTPException(status_code=422, detail="Conclusion timestamp cannot precede the latest incident timeline event.")
    if latest_reopening_at is not None and payload.event_at <= latest_reopening_at:
        raise HTTPException(status_code=422, detail="A new investigation conclusion must follow the reopening event.")
    record = SafetyIncidentInvestigationConclusion(company_id=company_id, incident_id=incident_id,
        conclusion_type=payload.conclusion_type, summary=payload.summary, basis=payload.basis,
        limitations=payload.limitations, recorded_at=payload.event_at, recorded_by_user_id=auth.user.id)
    db.add(record); db.flush()
    db.add(SafetyIncidentEvent(company_id=company_id, incident_id=incident_id, event_type="investigation_concluded",
        event_at=payload.event_at, recorded_by_user_id=auth.user.id,
        details=f"Investigation conclusion recorded ({payload.conclusion_type}); conclusion record {record.id}."))
    record_audit_event(db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.investigation_concluded", entity_type="safety_incident_investigation_conclusion",
        entity_id=record.id, details={"incident_id": str(incident_id), "conclusion_type": payload.conclusion_type},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None)
    try:
        db.commit(); db.refresh(record); return record
    except IntegrityError:
        db.rollback(); raise HTTPException(status_code=409, detail="An investigation conclusion already exists for this incident.")
    except Exception:
        db.rollback(); raise


@router.get("/{incident_id}/investigation-conclusion", response_model=SafetyIncidentInvestigationConclusionRead)
def get_safety_incident_investigation_conclusion(
    company_id: UUID, incident_id: UUID, db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    record = db.scalar(select(SafetyIncidentInvestigationConclusion).where(SafetyIncidentInvestigationConclusion.company_id == company_id, SafetyIncidentInvestigationConclusion.incident_id == incident_id).order_by(SafetyIncidentInvestigationConclusion.recorded_at.desc(), SafetyIncidentInvestigationConclusion.id.desc()).limit(1))
    if record is None:
        raise HTTPException(status_code=404, detail="Investigation conclusion not found.")
    return record


@router.post("/{incident_id}/closure-review", response_model=SafetyIncidentClosureReviewRead, status_code=status.HTTP_201_CREATED)
def create_safety_incident_closure_review(
    company_id: UUID, incident_id: UUID, payload: SafetyIncidentClosureReviewCreate,
    request: Request, db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    incident = db.scalar(select(SafetyIncident).where(
        SafetyIncident.id == incident_id,
        SafetyIncident.company_id == company_id,
    ).with_for_update())
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if incident.status != "resolved":
        raise HTTPException(status_code=409, detail="A closure review can only be recorded for a resolved incident.")
    reviewer = db.scalar(select(Employee).where(
        Employee.id == payload.reviewer_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if reviewer is None:
        raise HTTPException(status_code=404, detail="Closure reviewer not found in this company.")
    require_employee_employment_on(
        db, reviewer, payload.event_at.date(),
        detail="The closure reviewer must be employed on the recorded review date.",
    )
    latest_reopening_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
        SafetyIncidentEvent.event_type == "reopened",
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    existing_review = db.scalar(select(SafetyIncidentClosureReview.id).where(
        SafetyIncidentClosureReview.company_id == company_id,
        SafetyIncidentClosureReview.incident_id == incident_id,
        *([SafetyIncidentClosureReview.reviewed_at > latest_reopening_at] if latest_reopening_at is not None else []),
    ).limit(1))
    if existing_review is not None:
        raise HTTPException(status_code=409, detail="A formal closure review has already been recorded for the current closure cycle.")
    latest_event_at = db.scalar(select(SafetyIncidentEvent.event_at).where(
        SafetyIncidentEvent.company_id == company_id,
        SafetyIncidentEvent.incident_id == incident_id,
    ).order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc()).limit(1))
    if payload.event_at < incident.resolved_at or (latest_event_at is not None and payload.event_at < latest_event_at) or (latest_reopening_at is not None and payload.event_at <= latest_reopening_at):
        raise HTTPException(status_code=422, detail="Closure review timestamp must follow incident resolution, the latest timeline event and any reopening.")
    review = SafetyIncidentClosureReview(
        company_id=company_id,
        incident_id=incident_id,
        reviewer_employee_id=reviewer.id,
        reviewed_at=payload.event_at,
        findings_summary=payload.findings_summary,
        completed_actions_summary=payload.completed_actions_summary,
        outstanding_actions_summary=payload.outstanding_actions_summary,
        management_decision=payload.management_decision,
        recorded_by_user_id=auth.user.id,
    )
    db.add(review)
    db.flush()
    db.add(SafetyIncidentEvent(
        company_id=company_id,
        incident_id=incident_id,
        event_type="closure_review_recorded",
        event_at=payload.event_at,
        recorded_by_user_id=auth.user.id,
        details=f"Formal closure review recorded by employee {reviewer.id} (review {review.id}).",
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_incident.closure_review_recorded",
        entity_type="safety_incident_closure_review", entity_id=review.id,
        details={"incident_id": str(incident_id), "reviewer_employee_id": str(reviewer.id), "reviewed_at": payload.event_at.isoformat()},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(review)
        return review
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A formal closure review already exists for this incident.")
    except Exception:
        db.rollback()
        raise


@router.get("/{incident_id}/closure-review", response_model=SafetyIncidentClosureReviewRead)
def get_safety_incident_closure_review(
    company_id: UUID, incident_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _incident_or_404(db, company_id, incident_id)
    review = db.scalar(select(SafetyIncidentClosureReview).where(
        SafetyIncidentClosureReview.company_id == company_id,
        SafetyIncidentClosureReview.incident_id == incident_id,
    ).order_by(SafetyIncidentClosureReview.reviewed_at.desc(), SafetyIncidentClosureReview.id.desc()).limit(1))
    if review is None:
        raise HTTPException(status_code=404, detail="Formal closure review not found.")
    return review



hazards_router = APIRouter(
    prefix="/companies/{company_id}/safety/hazards",
    tags=["Safety Hazards"],
)


def _hazard_or_404(
    db: Session, company_id: UUID, hazard_id: UUID, *, lock: bool = False
) -> SafetyHazard:
    statement = select(SafetyHazard).where(
        SafetyHazard.id == hazard_id,
        SafetyHazard.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()
    hazard = db.scalar(statement)
    if hazard is None:
        raise HTTPException(status_code=404, detail="Safety hazard not found.")
    return hazard


@hazards_router.get("", response_model=list[SafetyHazardRead])
def list_safety_hazards(
    company_id: UUID,
    hazard_status: str | None = Query(default=None, alias="status", pattern="^(reported|acknowledged|immediate_action|under_assessment|action_assigned|monitoring|resolved|closed)$"),
    severity: str | None = Query(default=None, pattern="^(critical|high|moderate|low)$"),
    category: str | None = Query(default=None, min_length=1, max_length=60),
    machinery_asset_id: UUID | None = None,
    reported_by_employee_id: UUID | None = None,
    assigned_to_employee_id: UUID | None = None,
    reported_from: datetime | None = None,
    reported_to: datetime | None = None,
    search_term: str | None = Query(default=None, alias="search", min_length=2, max_length=100),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    for label, value in (("reported_from", reported_from), ("reported_to", reported_to)):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise HTTPException(status_code=422, detail=f"{label} must include a timezone.")
    if reported_from is not None and reported_to is not None and reported_from > reported_to:
        raise HTTPException(status_code=422, detail="Hazard report date range is invalid.")
    statement = select(SafetyHazard).where(SafetyHazard.company_id == company_id)
    if hazard_status is not None:
        statement = statement.where(SafetyHazard.status == hazard_status)
    if severity is not None:
        statement = statement.where(SafetyHazard.severity == severity)
    if category is not None:
        statement = statement.where(SafetyHazard.category == category.strip())
    if machinery_asset_id is not None:
        statement = statement.where(SafetyHazard.machinery_asset_id == machinery_asset_id)
    if reported_by_employee_id is not None:
        statement = statement.where(SafetyHazard.reported_by_employee_id == reported_by_employee_id)
    if assigned_to_employee_id is not None:
        statement = statement.where(SafetyHazard.assigned_to_employee_id == assigned_to_employee_id)
    if reported_from is not None:
        statement = statement.where(SafetyHazard.reported_at >= reported_from)
    if reported_to is not None:
        statement = statement.where(SafetyHazard.reported_at <= reported_to)
    if search_term is not None:
        normalized_search = search_term.strip()
        if len(normalized_search) < 2:
            raise HTTPException(status_code=422, detail="search must contain at least 2 non-whitespace characters.")
        escaped_search = normalized_search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped_search}%"
        statement = statement.where(or_(
            SafetyHazard.hazard_code.ilike(pattern, escape="\\"),
            SafetyHazard.description.ilike(pattern, escape="\\"),
            SafetyHazard.category.ilike(pattern, escape="\\"),
        ))
    return db.scalars(
        statement.order_by(SafetyHazard.reported_at.desc(), SafetyHazard.id.desc())
        .limit(limit).offset(offset)
    ).all()


@hazards_router.get("/risk-assessments/overdue", response_model=list[SafetyHazardRiskAssessmentRead])
def list_overdue_safety_hazard_risk_assessments(
    company_id: UUID,
    as_of: datetime | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Return only the latest overdue risk assessment for each unresolved hazard."""
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    assessment_at = as_of or datetime.now(timezone.utc)
    if assessment_at.tzinfo is None or assessment_at.utcoffset() is None:
        raise HTTPException(status_code=422, detail="as_of must include a timezone.")

    latest_assessments = (
        select(
            SafetyHazardRiskAssessmentEvent.id.label("assessment_id"),
            func.row_number().over(
                partition_by=SafetyHazardRiskAssessmentEvent.hazard_id,
                order_by=(
                    SafetyHazardRiskAssessmentEvent.assessed_at.desc(),
                    SafetyHazardRiskAssessmentEvent.id.desc(),
                ),
            ).label("position"),
        )
        .where(SafetyHazardRiskAssessmentEvent.company_id == company_id)
        .subquery()
    )
    statement = (
        select(SafetyHazardRiskAssessmentEvent)
        .join(
            latest_assessments,
            latest_assessments.c.assessment_id == SafetyHazardRiskAssessmentEvent.id,
        )
        .join(
            SafetyHazard,
            (SafetyHazard.id == SafetyHazardRiskAssessmentEvent.hazard_id)
            & (SafetyHazard.company_id == SafetyHazardRiskAssessmentEvent.company_id),
        )
        .where(
            SafetyHazardRiskAssessmentEvent.company_id == company_id,
            latest_assessments.c.position == 1,
            SafetyHazardRiskAssessmentEvent.review_due_at.is_not(None),
            SafetyHazardRiskAssessmentEvent.review_due_at < assessment_at,
            SafetyHazard.status.not_in(("resolved", "closed")),
        )
        .order_by(
            SafetyHazardRiskAssessmentEvent.review_due_at.asc(),
            SafetyHazardRiskAssessmentEvent.hazard_id.asc(),
        )
        .limit(limit)
        .offset(offset)
    )
    return db.scalars(statement).all()


@hazards_router.post("", response_model=SafetyHazardRead, status_code=status.HTTP_201_CREATED)
def create_safety_hazard(
    company_id: UUID,
    payload: SafetyHazardCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    employee_ids = {payload.reported_by_employee_id}
    if payload.assigned_to_employee_id is not None:
        employee_ids.add(payload.assigned_to_employee_id)
    locked_employees = db.scalars(
        select(Employee)
        .where(
            Employee.company_id == company_id,
            Employee.id.in_(employee_ids),
        )
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    employees_by_id = {employee.id: employee for employee in locked_employees}
    reporter = employees_by_id.get(payload.reported_by_employee_id)
    if reporter is None:
        raise HTTPException(status_code=404, detail="Hazard reporter not found in this company.")
    require_employee_employment_on(
        db, reporter, payload.reported_at.date(),
        detail="The hazard reporter must be employed on the recorded report date.",
    )
    if payload.assigned_to_employee_id is not None:
        assignee = employees_by_id.get(payload.assigned_to_employee_id)
        if assignee is None:
            raise HTTPException(status_code=404, detail="Hazard assignee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.reported_at.date(), None,
            detail="The hazard assignee must have an open employment period for this ongoing assignment.",
        )
    _require_company_reference(db, MachineryAsset, payload.machinery_asset_id, company_id, "Machinery asset")
    _require_company_reference(db, Project, payload.project_id, company_id, "Project")
    _require_company_reference(db, ProjectLocation, payload.project_location_id, company_id, "Project location")
    hazard = SafetyHazard(
        company_id=company_id,
        hazard_code=payload.hazard_code,
        reported_at=payload.reported_at,
        reported_by_employee_id=reporter.id,
        assigned_to_employee_id=payload.assigned_to_employee_id,
        machinery_asset_id=payload.machinery_asset_id,
        project_id=payload.project_id,
        project_location_id=payload.project_location_id,
        category=payload.category,
        severity=payload.severity,
        status="reported",
        description=payload.description,
        immediate_action=payload.immediate_action,
        created_by_user_id=auth.user.id,
    )
    db.add(hazard)
    db.flush()
    if hazard.assigned_to_employee_id is not None:
        db.add(SafetyHazardAssignmentEvent(
            company_id=company_id,
            hazard_id=hazard.id,
            previous_employee_id=None,
            new_employee_id=hazard.assigned_to_employee_id,
            event_at=hazard.reported_at,
            details="Initial assignment recorded with the hazard report.",
            recorded_by_user_id=auth.user.id,
        ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_hazard.created",
        entity_type="safety_hazard",
        entity_id=hazard.id,
        details={
            "hazard_code": hazard.hazard_code,
            "severity": hazard.severity,
            "category": hazard.category,
            "reported_by_employee_id": str(hazard.reported_by_employee_id),
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(hazard)
        return hazard
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Hazard code already exists in this company.")
    except Exception:
        db.rollback()
        raise



@hazards_router.post("/{hazard_id}/transitions", response_model=SafetyHazardRead)
def transition_safety_hazard(
    company_id: UUID,
    hazard_id: UUID,
    payload: SafetyHazardTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    hazard = _hazard_or_404(db, company_id, hazard_id, lock=True)
    allowed = {
        "reported": {"acknowledged", "immediate_action", "under_assessment"},
        "acknowledged": {"immediate_action", "under_assessment", "action_assigned"},
        "immediate_action": {"under_assessment", "action_assigned"},
        "under_assessment": {"action_assigned", "monitoring", "resolved"},
        "action_assigned": {"under_assessment", "monitoring"},
        "monitoring": {"under_assessment", "resolved"},
        "resolved": {"closed"},
        "closed": set(),
    }
    if payload.new_status not in allowed.get(hazard.status, set()):
        raise HTTPException(
            status_code=409,
            detail=f"Hazard cannot transition from {hazard.status} to {payload.new_status}.",
        )
    if payload.event_at < hazard.reported_at:
        raise HTTPException(status_code=422, detail="Hazard transition cannot predate its report.")
    if payload.new_status == "action_assigned":
        if hazard.assigned_to_employee_id is None:
            raise HTTPException(status_code=422, detail="An active assignee is required when assigning corrective action.")
        active_assignee = db.scalar(select(Employee).where(
            Employee.id == hazard.assigned_to_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if active_assignee is None:
            raise HTTPException(status_code=409, detail="The current hazard assignee is unavailable.")
        require_employee_employment_interval(
            db, active_assignee, payload.event_at.date(), None,
            detail="The current hazard assignee must have an open employment period for this ongoing assignment.",
        )
    if hazard.resolved_at is not None and payload.event_at < hazard.resolved_at:
        raise HTTPException(status_code=422, detail="Hazard transition cannot predate its resolution.")
    if payload.new_status == "closed" and hazard.status != "resolved":
        raise HTTPException(status_code=409, detail="Only a resolved hazard can be closed.")
    previous_status = hazard.status
    hazard.status = payload.new_status
    if payload.new_status == "resolved":
        hazard.resolved_at = payload.event_at
        hazard.resolution_notes = payload.resolution_notes
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_hazard.status_changed",
        entity_type="safety_hazard",
        entity_id=hazard.id,
        details={
            "hazard_code": hazard.hazard_code,
            "previous_status": previous_status,
            "new_status": payload.new_status,
            "event_at": payload.event_at.isoformat(),
            "notes": payload.notes,
            "resolution_notes": payload.resolution_notes,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    db.commit()
    db.refresh(hazard)
    return hazard



@hazards_router.post("/{hazard_id}/status", response_model=SafetyHazardRead)
def change_safety_hazard_status(
    company_id: UUID,
    hazard_id: UUID,
    payload: SafetyHazardStatusChange,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    hazard = _hazard_or_404(db, company_id, hazard_id)
    allowed = {
        "reported": {"acknowledged", "immediate_action", "under_assessment"},
        "acknowledged": {"immediate_action", "under_assessment", "action_assigned"},
        "immediate_action": {"under_assessment", "action_assigned"},
        "under_assessment": {"action_assigned", "monitoring", "resolved"},
        "action_assigned": {"under_assessment", "monitoring"},
        "monitoring": {"under_assessment", "resolved"},
        "resolved": {"under_assessment", "closed"},
        "closed": set(),
    }
    if payload.status not in allowed.get(hazard.status, set()):
        raise HTTPException(status_code=409, detail=f"Hazard cannot transition from {hazard.status} to {payload.status}.")
    if payload.event_at < hazard.reported_at:
        raise HTTPException(status_code=422, detail="Hazard status timestamp cannot predate its report.")
    if payload.status == "action_assigned":
        if payload.assigned_to_employee_id is None:
            raise HTTPException(status_code=422, detail="An active assignee is required when assigning corrective action.")
        assignee = db.scalar(select(Employee).where(
            Employee.id == payload.assigned_to_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if assignee is None:
            raise HTTPException(status_code=404, detail="Hazard assignee not found in this company.")
        require_employee_employment_interval(
            db, assignee, payload.event_at.date(), None,
            detail="The hazard assignee must have an open employment period for this ongoing assignment.",
        )
        if payload.assigned_to_employee_id != hazard.assigned_to_employee_id:
            if payload.event_at <= hazard.reported_at:
                raise HTTPException(status_code=422, detail="Hazard assignment timestamp must follow the report timestamp.")
            latest_assignment_at = db.scalar(select(SafetyHazardAssignmentEvent.event_at).where(
                SafetyHazardAssignmentEvent.company_id == company_id,
                SafetyHazardAssignmentEvent.hazard_id == hazard_id,
            ).order_by(SafetyHazardAssignmentEvent.event_at.desc(), SafetyHazardAssignmentEvent.id.desc()).limit(1))
            if latest_assignment_at is not None and payload.event_at <= latest_assignment_at:
                raise HTTPException(status_code=422, detail="Hazard assignment timestamp must follow the previous assignment event.")
            db.add(SafetyHazardAssignmentEvent(
                company_id=company_id, hazard_id=hazard.id,
                previous_employee_id=hazard.assigned_to_employee_id,
                new_employee_id=assignee, event_at=payload.event_at,
                details=payload.notes, recorded_by_user_id=auth.user.id,
            ))
        hazard.assigned_to_employee_id = assignee
    elif payload.assigned_to_employee_id is not None:
        raise HTTPException(status_code=422, detail="An assignee can only be changed when assigning the hazard.")
    previous_status = hazard.status
    previous_resolution = {
        "resolved_at": hazard.resolved_at.isoformat() if hazard.resolved_at else None,
        "resolution_notes": hazard.resolution_notes,
    }
    hazard.status = payload.status
    if payload.status == "resolved":
        hazard.resolved_at = payload.event_at
        hazard.resolution_notes = payload.notes
    elif previous_status == "resolved" and payload.status == "under_assessment":
        hazard.resolved_at = None
        hazard.resolution_notes = None
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_hazard.status_changed",
        entity_type="safety_hazard",
        entity_id=hazard.id,
        details={
            "hazard_code": hazard.hazard_code,
            "previous_status": previous_status,
            "new_status": payload.status,
            "event_at": payload.event_at.isoformat(),
            "notes": payload.notes,
            "assigned_to_employee_id": str(hazard.assigned_to_employee_id) if hazard.assigned_to_employee_id else None,
            "previous_resolution": previous_resolution if previous_status == "resolved" else None,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    db.commit()
    db.refresh(hazard)
    return hazard


@hazards_router.get("/{hazard_id}/status-history", response_model=list[SafetyHazardStatusHistoryRead])
def list_safety_hazard_status_history(
    company_id: UUID,
    hazard_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=50000),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _hazard_or_404(db, company_id, hazard_id)
    events = db.scalars(
        select(AuditLog)
        .where(
            AuditLog.company_id == company_id,
            AuditLog.entity_type == "safety_hazard",
            AuditLog.entity_id == str(hazard_id),
            AuditLog.action == "safety_hazard.status_changed",
        )
        .order_by(AuditLog.created_at, AuditLog.id)
        .offset(offset)
        .limit(limit)
    ).all()
    history = []
    for event in events:
        details = event.details or {}
        event_at_value = details.get("event_at")
        event_at = datetime.fromisoformat(event_at_value) if event_at_value else event.created_at
        history.append({
            "id": event.id,
            "actor_user_id": event.actor_user_id,
            "previous_status": details.get("previous_status", "unknown"),
            "new_status": details.get("new_status", "unknown"),
            "event_at": event_at,
            "recorded_at": event.created_at,
            "notes": details.get("notes", ""),
            "assigned_to_employee_id": details.get("assigned_to_employee_id"),
            "previous_resolution": details.get("previous_resolution"),
        })
    return history


@hazards_router.post("/{hazard_id}/risk-assessments", response_model=SafetyHazardRiskAssessmentRead, status_code=status.HTTP_201_CREATED)
def create_safety_hazard_risk_assessment(
    company_id: UUID,
    hazard_id: UUID,
    payload: SafetyHazardRiskAssessmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.assessed_at, label="Risk assessment timestamp"
    )
    hazard = db.scalar(select(SafetyHazard).where(
        SafetyHazard.id == hazard_id,
        SafetyHazard.company_id == company_id,
    ).with_for_update())
    if hazard is None:
        raise HTTPException(status_code=404, detail="Safety hazard not found.")
    if hazard.status == "closed":
        raise HTTPException(status_code=409, detail="A closed hazard cannot receive a new risk assessment.")
    if payload.assessed_at < hazard.reported_at:
        raise HTTPException(status_code=422, detail="Risk assessment cannot predate the hazard report.")
    assessor = db.scalar(select(Employee).where(
        Employee.id == payload.assessed_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if assessor is None:
        raise HTTPException(status_code=404, detail="Risk assessor not found in this company.")
    require_employee_employment_on(
        db, assessor, payload.assessed_at.date(),
        detail="The risk assessor must be employed on the recorded assessment date.",
    )
    latest = db.scalar(select(SafetyHazardRiskAssessmentEvent).where(
        SafetyHazardRiskAssessmentEvent.company_id == company_id,
        SafetyHazardRiskAssessmentEvent.hazard_id == hazard_id,
    ).order_by(
        SafetyHazardRiskAssessmentEvent.assessed_at.desc(),
        SafetyHazardRiskAssessmentEvent.id.desc(),
    ).limit(1))
    if latest is not None and payload.assessed_at <= latest.assessed_at:
        raise HTTPException(status_code=422, detail="Risk assessment time must follow the previous assessment.")
    event = SafetyHazardRiskAssessmentEvent(
        company_id=company_id,
        hazard_id=hazard_id,
        assessed_by_employee_id=assessor.id,
        assessed_at=payload.assessed_at,
        inherent_likelihood=payload.inherent_likelihood,
        inherent_consequence=payload.inherent_consequence,
        controls_considered=payload.controls_considered,
        residual_likelihood=payload.residual_likelihood,
        residual_consequence=payload.residual_consequence,
        assessment_notes=payload.assessment_notes,
        review_due_at=payload.review_due_at,
        recorded_by_user_id=auth.user.id,
    )
    db.add(event)
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_hazard.risk_assessed",
        entity_type="safety_hazard",
        entity_id=hazard.id,
        details={
            "assessed_at": payload.assessed_at.isoformat(),
            "assessed_by_employee_id": str(assessor.id),
            "inherent_likelihood": payload.inherent_likelihood,
            "inherent_consequence": payload.inherent_consequence,
            "residual_likelihood": payload.residual_likelihood,
            "residual_consequence": payload.residual_consequence,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    db.commit()
    db.refresh(event)
    return event


@hazards_router.get("/{hazard_id}/risk-assessments", response_model=list[SafetyHazardRiskAssessmentRead])
def list_safety_hazard_risk_assessments(
    company_id: UUID,
    hazard_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _hazard_or_404(db, company_id, hazard_id)
    return db.scalars(select(SafetyHazardRiskAssessmentEvent).where(
        SafetyHazardRiskAssessmentEvent.company_id == company_id,
        SafetyHazardRiskAssessmentEvent.hazard_id == hazard_id,
    ).order_by(
        SafetyHazardRiskAssessmentEvent.assessed_at.asc(),
        SafetyHazardRiskAssessmentEvent.id.asc(),
    ).limit(limit).offset(offset)).all()


@hazards_router.post("/{hazard_id}/assignments", response_model=SafetyHazardAssignmentRead, status_code=status.HTTP_201_CREATED)
def change_safety_hazard_assignment(
    company_id: UUID, hazard_id: UUID, payload: SafetyHazardAssignmentChange, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    hazard = db.scalar(select(SafetyHazard).where(SafetyHazard.id == hazard_id, SafetyHazard.company_id == company_id).with_for_update())
    if hazard is None:
        raise HTTPException(status_code=404, detail="Safety hazard not found.")
    if hazard.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="A resolved or closed hazard cannot be reassigned.")
    if payload.event_at <= hazard.reported_at:
        raise HTTPException(status_code=422, detail="Hazard assignment timestamp must follow the report timestamp.")
    if payload.assigned_to_employee_id == hazard.assigned_to_employee_id:
        raise HTTPException(status_code=409, detail="The requested assignee is already assigned.")
    if payload.assigned_to_employee_id is None and hazard.status == "action_assigned":
        raise HTTPException(status_code=409, detail="An assigned-action hazard must retain an active assignee.")
    if payload.assigned_to_employee_id is not None:
        employee = db.scalar(select(Employee).where(
            Employee.id == payload.assigned_to_employee_id,
            Employee.company_id == company_id,
        ).with_for_update())
        if employee is None:
            raise HTTPException(status_code=404, detail="Hazard assignee not found in this company.")
        require_employee_employment_interval(
            db, employee, payload.event_at.date(), None,
            detail="The hazard assignee must have an open employment period for this ongoing assignment.",
        )
    latest_assignment_at = db.scalar(select(SafetyHazardAssignmentEvent.event_at).where(SafetyHazardAssignmentEvent.company_id == company_id, SafetyHazardAssignmentEvent.hazard_id == hazard_id).order_by(SafetyHazardAssignmentEvent.event_at.desc(), SafetyHazardAssignmentEvent.id.desc()).limit(1))
    if latest_assignment_at is not None and payload.event_at <= latest_assignment_at:
        raise HTTPException(status_code=422, detail="Hazard assignment timestamp must follow the previous assignment event.")
    previous_employee_id = hazard.assigned_to_employee_id
    hazard.assigned_to_employee_id = payload.assigned_to_employee_id
    event = SafetyHazardAssignmentEvent(company_id=company_id, hazard_id=hazard.id, previous_employee_id=previous_employee_id, new_employee_id=payload.assigned_to_employee_id, event_at=payload.event_at, details=payload.notes, recorded_by_user_id=auth.user.id)
    db.add(event)
    record_audit_event(db, actor_user_id=auth.user.id, company_id=company_id, action="safety_hazard.assignment_changed", entity_type="safety_hazard", entity_id=hazard.id, details={"previous_employee_id": str(previous_employee_id) if previous_employee_id else None, "new_employee_id": str(payload.assigned_to_employee_id) if payload.assigned_to_employee_id else None, "event_at": payload.event_at.isoformat(), "notes": payload.notes}, ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None)
    try:
        db.commit()
        db.refresh(event)
        return event
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Hazard assignment could not be recorded.")
    except Exception:
        db.rollback()
        raise


@hazards_router.get("/{hazard_id}/assignments", response_model=list[SafetyHazardAssignmentRead])
def list_safety_hazard_assignments(
    company_id: UUID, hazard_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=50000),
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    _hazard_or_404(db, company_id, hazard_id)
    return db.scalars(select(SafetyHazardAssignmentEvent).where(SafetyHazardAssignmentEvent.company_id == company_id, SafetyHazardAssignmentEvent.hazard_id == hazard_id).order_by(SafetyHazardAssignmentEvent.event_at, SafetyHazardAssignmentEvent.id).offset(offset).limit(limit)).all()

@hazards_router.get("/{hazard_id}", response_model=SafetyHazardRead)
def get_safety_hazard(
    company_id: UUID,
    hazard_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return _hazard_or_404(db, company_id, hazard_id)



stop_work_router = APIRouter(
    prefix="/companies/{company_id}/safety/stop-work-actions",
    tags=["Safety Stop-Work Actions"],
)


def _stop_work_action_read(db: Session, action: SafetyStopWorkAction) -> dict:
    return {
        **{column.name: getattr(action, column.name) for column in action.__table__.columns},
        "targets": db.scalars(
            select(SafetyStopWorkTarget).where(
                SafetyStopWorkTarget.company_id == action.company_id,
                SafetyStopWorkTarget.stop_work_action_id == action.id,
            ).order_by(SafetyStopWorkTarget.target_type, SafetyStopWorkTarget.id)
        ).all(),
    }


@stop_work_router.post("", response_model=SafetyStopWorkActionRead, status_code=201)
def create_safety_stop_work_action(
    company_id: UUID,
    payload: SafetyStopWorkActionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.stopped_at, label="Stop-work timestamp"
    )
    stopper = db.scalar(select(Employee).where(
        Employee.id == payload.stopped_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if stopper is None:
        raise HTTPException(status_code=404, detail="Stop-work employee not found in this company.")
    require_employee_employment_on(
        db, stopper, payload.stopped_at.date(),
        detail="The stop-work employee must be employed on the recorded stop date.",
    )
    if payload.hazard_id is not None:
        hazard = db.scalar(select(SafetyHazard).where(
            SafetyHazard.id == payload.hazard_id,
            SafetyHazard.company_id == company_id,
        ).with_for_update())
        if hazard is None:
            raise HTTPException(status_code=404, detail="Safety hazard not found in this company.")
        if hazard.status in {"resolved", "closed"}:
            raise HTTPException(status_code=409, detail="A stop-work action cannot be linked to a resolved or closed hazard.")

    target_models = {
        "employee": (Employee, "employee_id"),
        "machine": (MachineryAsset, "machinery_asset_id"),
        "project": (Project, "project_id"),
        "location": (ProjectLocation, "project_location_id"),
        "department": (Department, "department_id"),
    }
    for target in payload.targets:
        model, _ = target_models[target.target_type]
        exists = db.scalar(select(model.id).where(model.id == target.target_id, model.company_id == company_id))
        if exists is None:
            raise HTTPException(status_code=404, detail=f"Stop-work {target.target_type} target not found in this company.")

    action = SafetyStopWorkAction(
        company_id=company_id,
        action_code=payload.action_code,
        hazard_id=payload.hazard_id,
        stopped_by_employee_id=payload.stopped_by_employee_id,
        stopped_at=payload.stopped_at,
        scope_type=payload.scope_type,
        reason=payload.reason,
        protective_measures=payload.protective_measures,
        status="active",
        management_approval_required=payload.management_approval_required,
        created_by_user_id=auth.user.id,
    )
    db.add(action)
    db.flush()
    for target in payload.targets:
        _, field_name = target_models[target.target_type]
        db.add(SafetyStopWorkTarget(
            company_id=company_id,
            stop_work_action_id=action.id,
            target_type=target.target_type,
            **{field_name: target.target_id},
        ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_stop_work.created",
        entity_type="safety_stop_work_action",
        entity_id=action.id,
        details={"action_code": action.action_code, "scope_type": action.scope_type, "hazard_id": str(action.hazard_id) if action.hazard_id else None, "target_count": len(payload.targets)},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(action)
        return _stop_work_action_read(db, action)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stop-work action code already exists or the action conflicts with an existing record.")
    except Exception:
        db.rollback()
        raise


@stop_work_router.get("", response_model=list[SafetyStopWorkActionRead])
def list_safety_stop_work_actions(
    company_id: UUID,
    action_status: str | None = Query(default=None, alias="status", pattern="^(active|review_pending|resumed|cancelled)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    actions = db.scalars(
        select(SafetyStopWorkAction).where(
            SafetyStopWorkAction.company_id == company_id,
            *([SafetyStopWorkAction.status == action_status] if action_status else []),
        ).order_by(SafetyStopWorkAction.stopped_at.desc(), SafetyStopWorkAction.id.desc()).offset(offset).limit(limit)
    ).all()
    return [_stop_work_action_read(db, action) for action in actions]


@stop_work_router.get("/{action_id}", response_model=SafetyStopWorkActionRead)
def get_safety_stop_work_action(
    company_id: UUID,
    action_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    action = db.scalar(select(SafetyStopWorkAction).where(
        SafetyStopWorkAction.id == action_id,
        SafetyStopWorkAction.company_id == company_id,
    ))
    if action is None:
        raise HTTPException(status_code=404, detail="Stop-work action not found.")
    return _stop_work_action_read(db, action)


@stop_work_router.post("/{action_id}/management-approval", response_model=SafetyStopWorkActionRead)
def approve_safety_stop_work_resumption(
    company_id: UUID,
    action_id: UUID,
    claimed_approved_at: datetime = Query(..., alias="approved_at"),
    request: Request = None,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    action = db.scalar(select(SafetyStopWorkAction).where(
        SafetyStopWorkAction.id == action_id,
        SafetyStopWorkAction.company_id == company_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Stop-work action not found.")
    if action.status not in {"active", "review_pending"} or not action.management_approval_required:
        raise HTTPException(status_code=409, detail="This stop-work action is not awaiting management approval.")
    if action.created_by_user_id == UUID(str(auth.user.id)):
        raise HTTPException(status_code=409, detail="A different company member must approve stop-work resumption.")
    recorded_at = require_safety_event_time_not_future(
        claimed_approved_at, label="Management approval timestamp"
    )
    if claimed_approved_at < action.stopped_at or recorded_at < action.stopped_at:
        raise HTTPException(status_code=422, detail="Management approval cannot predate the stop-work action.")
    action.management_approved_by_user_id = auth.user.id
    action.management_approved_at = recorded_at
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_stop_work.resumption_approved",
        entity_type="safety_stop_work_action", entity_id=action.id,
        details={
            "approved_at": recorded_at.isoformat(),
            "claimed_approved_at": claimed_approved_at.isoformat(),
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    db.commit()
    db.refresh(action)
    return _stop_work_action_read(db, action)


@stop_work_router.post("/{action_id}/resume", response_model=SafetyStopWorkActionRead)
def resume_safety_stop_work_action(
    company_id: UUID,
    action_id: UUID,
    payload: SafetyStopWorkResumeCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.resumed_at, label="Stop-work resumption timestamp"
    )
    action = db.scalar(select(SafetyStopWorkAction).where(
        SafetyStopWorkAction.id == action_id,
        SafetyStopWorkAction.company_id == company_id,
    ).with_for_update())
    if action is None:
        raise HTTPException(status_code=404, detail="Stop-work action not found.")
    if action.status not in {"active", "review_pending"}:
        raise HTTPException(status_code=409, detail="Only an active stop-work action can be resumed.")
    if payload.resumed_at <= action.stopped_at:
        raise HTTPException(status_code=422, detail="Resumption must occur after the stop-work action.")
    if action.management_approval_required and action.management_approved_by_user_id is None:
        raise HTTPException(status_code=409, detail="Management approval is required before work can resume.")
    resumer = db.scalar(select(Employee).where(
        Employee.id == payload.resumed_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if resumer is None:
        raise HTTPException(status_code=404, detail="Resuming employee not found in this company.")
    require_employee_employment_on(
        db, resumer, payload.resumed_at.date(),
        detail="The resuming employee must be employed on the recorded resumption date.",
    )
    action.status = "resumed"
    action.resumed_at = payload.resumed_at
    action.resumed_by_employee_id = payload.resumed_by_employee_id
    action.resume_notes = payload.resume_notes
    record_audit_event(db, actor_user_id=auth.user.id, company_id=company_id, action="safety_stop_work.resumed", entity_type="safety_stop_work_action", entity_id=action.id, details={"resumed_at": payload.resumed_at.isoformat(), "resumed_by_employee_id": str(payload.resumed_by_employee_id)}, ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None)
    try:
        db.commit()
        db.refresh(action)
        return _stop_work_action_read(db, action)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stop-work resumption conflicts with required evidence.")
    except Exception:
        db.rollback()
        raise



restriction_router = APIRouter(
    prefix="/companies/{company_id}/safety/operational-restrictions",
    tags=["Safety Operational Restrictions"],
)


def _restriction_read(db: Session, restriction: SafetyOperationalRestriction) -> dict:
    return {
        **{column.name: getattr(restriction, column.name) for column in restriction.__table__.columns},
        "targets": db.scalars(
            select(SafetyRestrictionTarget).where(
                SafetyRestrictionTarget.company_id == restriction.company_id,
                SafetyRestrictionTarget.restriction_id == restriction.id,
            ).order_by(SafetyRestrictionTarget.target_type, SafetyRestrictionTarget.id)
        ).all(),
    }


@restriction_router.post("", response_model=SafetyOperationalRestrictionRead, status_code=201)
def create_safety_operational_restriction(
    company_id: UUID,
    payload: SafetyOperationalRestrictionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.imposed_at, label="Operational restriction imposition timestamp"
    )
    employee = db.scalar(select(Employee).where(
        Employee.id == payload.imposed_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if employee is None:
        raise HTTPException(status_code=404, detail="Restriction-imposing employee not found in this company.")
    require_employee_employment_on(
        db, employee, payload.imposed_at.date(),
        detail="The restriction-imposing employee must be employed on the recorded restriction date.",
    )
    if payload.hazard_id is not None:
        hazard = db.scalar(select(SafetyHazard).where(
            SafetyHazard.id == payload.hazard_id,
            SafetyHazard.company_id == company_id,
        ).with_for_update())
        if hazard is None:
            raise HTTPException(status_code=404, detail="Safety hazard not found in this company.")
        if hazard.status in {"resolved", "closed"}:
            raise HTTPException(status_code=409, detail="An operational restriction cannot be linked to a resolved or closed hazard.")
    if payload.stop_work_action_id is not None:
        action = db.scalar(select(SafetyStopWorkAction).where(
            SafetyStopWorkAction.id == payload.stop_work_action_id,
            SafetyStopWorkAction.company_id == company_id,
        ))
        if action is None:
            raise HTTPException(status_code=404, detail="Stop-work action not found in this company.")
        if action.status == "cancelled":
            raise HTTPException(status_code=409, detail="A restriction cannot be linked to a cancelled stop-work action.")

    target_models = {
        "employee": (Employee, "employee_id"),
        "machine": (MachineryAsset, "machinery_asset_id"),
        "project": (Project, "project_id"),
        "location": (ProjectLocation, "project_location_id"),
        "department": (Department, "department_id"),
    }
    for target in payload.targets:
        model, _ = target_models[target.target_type]
        exists = db.scalar(select(model.id).where(
            model.id == target.target_id,
            model.company_id == company_id,
        ))
        if exists is None:
            raise HTTPException(status_code=404, detail=f"Restriction {target.target_type} target not found in this company.")

    restriction = SafetyOperationalRestriction(
        company_id=company_id,
        restriction_code=payload.restriction_code,
        hazard_id=payload.hazard_id,
        stop_work_action_id=payload.stop_work_action_id,
        restriction_type=payload.restriction_type,
        severity=payload.severity,
        status="active",
        management_approval_required=payload.management_approval_required,
        reason=payload.reason,
        scope_code=payload.scope_code,
        controls=payload.controls,
        imposed_at=payload.imposed_at,
        review_due_at=payload.review_due_at,
        expires_at=payload.expires_at,
        imposed_by_employee_id=payload.imposed_by_employee_id,
        created_by_user_id=auth.user.id,
    )
    db.add(restriction)
    db.flush()
    for target in payload.targets:
        _, field_name = target_models[target.target_type]
        db.add(SafetyRestrictionTarget(
            company_id=company_id,
            restriction_id=restriction.id,
            target_type=target.target_type,
            **{field_name: target.target_id},
        ))
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="safety_operational_restriction.created",
        entity_type="safety_operational_restriction",
        entity_id=restriction.id,
        details={"restriction_code": restriction.restriction_code, "restriction_type": restriction.restriction_type, "severity": restriction.severity, "target_count": len(payload.targets)},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(restriction)
        return _restriction_read(db, restriction)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Restriction code already exists or the restriction conflicts with an existing record.")
    except Exception:
        db.rollback()
        raise


@restriction_router.get("", response_model=list[SafetyOperationalRestrictionRead])
def list_safety_operational_restrictions(
    company_id: UUID,
    restriction_status: str | None = Query(default=None, alias="status", pattern="^(active|review_pending|cleared|expired|cancelled)$"),
    severity: str | None = Query(default=None, pattern="^(critical|high|moderate|low)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    statement = select(SafetyOperationalRestriction).where(SafetyOperationalRestriction.company_id == company_id)
    if restriction_status is not None:
        statement = statement.where(SafetyOperationalRestriction.status == restriction_status)
    if severity is not None:
        statement = statement.where(SafetyOperationalRestriction.severity == severity)
    rows = db.scalars(statement.order_by(
        SafetyOperationalRestriction.imposed_at.desc(),
        SafetyOperationalRestriction.id.desc(),
    ).offset(offset).limit(limit)).all()
    return [_restriction_read(db, item) for item in rows]


@restriction_router.get("/{restriction_id}", response_model=SafetyOperationalRestrictionRead)
def get_safety_operational_restriction(
    company_id: UUID,
    restriction_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    restriction = db.scalar(select(SafetyOperationalRestriction).where(
        SafetyOperationalRestriction.id == restriction_id,
        SafetyOperationalRestriction.company_id == company_id,
    ))
    if restriction is None:
        raise HTTPException(status_code=404, detail="Operational restriction not found.")
    return _restriction_read(db, restriction)


@restriction_router.post("/{restriction_id}/management-approval", response_model=SafetyOperationalRestrictionRead)
def approve_safety_restriction_clearance(
    company_id: UUID,
    restriction_id: UUID,
    payload: SafetyRestrictionManagementApprovalCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    restriction = db.scalar(select(SafetyOperationalRestriction).where(
        SafetyOperationalRestriction.id == restriction_id,
        SafetyOperationalRestriction.company_id == company_id,
    ).with_for_update())
    if restriction is None:
        raise HTTPException(status_code=404, detail="Operational restriction not found.")
    if restriction.status not in {"active", "review_pending"} or not restriction.management_approval_required:
        raise HTTPException(status_code=409, detail="This restriction is not awaiting management clearance approval.")
    if restriction.created_by_user_id == UUID(str(auth.user.id)):
        raise HTTPException(status_code=409, detail="A different company member must approve restriction clearance.")
    recorded_at = datetime.now(timezone.utc)
    if payload.approved_at < restriction.imposed_at or recorded_at < restriction.imposed_at:
        raise HTTPException(status_code=422, detail="Management approval cannot predate restriction imposition.")
    if payload.approved_at > recorded_at + MAX_CLAIMED_APPROVAL_FUTURE_SKEW:
        raise HTTPException(status_code=422, detail="Claimed management approval time is too far in the future.")
    restriction.management_approved_by_user_id = auth.user.id
    restriction.management_approved_at = recorded_at
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_operational_restriction.clearance_approved",
        entity_type="safety_operational_restriction", entity_id=restriction.id,
        details={
            "approved_at": recorded_at.isoformat(),
            "claimed_approved_at": payload.approved_at.isoformat(),
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    db.commit()
    db.refresh(restriction)
    return _restriction_read(db, restriction)


@restriction_router.post("/{restriction_id}/clear", response_model=SafetyOperationalRestrictionRead)
def clear_safety_operational_restriction(
    company_id: UUID,
    restriction_id: UUID,
    payload: SafetyRestrictionClearCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    restriction = db.scalar(select(SafetyOperationalRestriction).where(
        SafetyOperationalRestriction.id == restriction_id,
        SafetyOperationalRestriction.company_id == company_id,
    ).with_for_update())
    if restriction is None:
        raise HTTPException(status_code=404, detail="Operational restriction not found.")
    if restriction.status not in {"active", "review_pending"}:
        raise HTTPException(status_code=409, detail="Only an active or review-pending restriction can be cleared.")
    if restriction.created_by_user_id == auth.user.id:
        raise HTTPException(status_code=409, detail="A different company member must clear this restriction.")
    recorded_at = require_safety_event_time_not_future(
        payload.cleared_at, label="Restriction clearance timestamp"
    )
    if payload.cleared_at < restriction.imposed_at or recorded_at < restriction.imposed_at:
        raise HTTPException(status_code=422, detail="Clearance cannot predate restriction imposition.")
    if restriction.management_approval_required and restriction.management_approved_by_user_id is None:
        raise HTTPException(status_code=409, detail="Management approval is required before this restriction can be cleared.")
    restriction.status = "cleared"
    restriction.cleared_at = recorded_at
    restriction.cleared_by_user_id = auth.user.id
    restriction.clearance_notes = payload.clearance_notes
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety_operational_restriction.cleared",
        entity_type="safety_operational_restriction", entity_id=restriction.id,
        details={
            "cleared_at": recorded_at.isoformat(),
            "claimed_cleared_at": payload.cleared_at.isoformat(),
            "clearance_notes": payload.clearance_notes,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(restriction)
        return _restriction_read(db, restriction)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Restriction clearance conflicts with required evidence.")
    except Exception:
        db.rollback()
        raise
