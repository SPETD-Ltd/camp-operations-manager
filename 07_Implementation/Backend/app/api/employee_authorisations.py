from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    AuthorisationDefinition,
    Employee,
    EmployeeAuthorisationEvent,
    EmployeeCompetencyAssessment,
    EmployeeOperationalAuthorisation,
    Project,
    Site,
)
from app.schemas.employee_authorisation import (
    EmployeeAuthorisationEventRead,
    EmployeeAuthorisationTransition,
    EmployeeOperationalAuthorisationCreate,
    EmployeeOperationalAuthorisationRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.employment_eligibility import require_employee_employment_interval
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/employees/{employee_id}/authorisations",
    tags=["Employee Operational Authorisations"],
)

_SUPPORTED_SCOPE_TYPES = ("activity", "equipment_type", "site", "project")


def _get_employee(db, company_id, employee_id, *, lock=False):
    statement = select(Employee).where(
        Employee.id == employee_id,
        Employee.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()
    employee = db.scalar(statement)
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found.")
    return employee


def _get_authorisation(db, company_id, employee_id, authorisation_id, *, lock=False):
    statement = select(EmployeeOperationalAuthorisation).where(
        EmployeeOperationalAuthorisation.id == authorisation_id,
        EmployeeOperationalAuthorisation.company_id == company_id,
        EmployeeOperationalAuthorisation.employee_id == employee_id,
    )
    if lock:
        statement = statement.with_for_update()
    record = db.scalar(statement)
    if record is None:
        raise HTTPException(status_code=404, detail="Employee authorisation not found.")
    return record


def _effective_status(record, today=None):
    today = today or date.today()
    if record.status == "withdrawn":
        return "withdrawn"
    if record.status == "suspended":
        return "suspended"
    if record.effective_start_date > today:
        return "not_yet_effective"
    if record.expiry_date is not None and record.expiry_date < today:
        return "expired"
    return "active"


def _read_authorisation(record, definition, site=None, project=None):
    return EmployeeOperationalAuthorisationRead(
        id=record.id,
        company_id=record.company_id,
        employee_id=record.employee_id,
        authorisation_definition_id=record.authorisation_definition_id,
        authorisation_code=definition.code,
        authorisation_name=definition.name,
        scope_type=record.scope_type,
        scope_code=record.scope_code,
        site_id=record.site_id,
        site_code=site.code if site else None,
        site_name=site.name if site else None,
        project_id=record.project_id,
        project_code=project.code if project else None,
        project_name=project.name if project else None,
        authorisation_level=record.authorisation_level,
        effective_start_date=record.effective_start_date,
        expiry_date=record.expiry_date,
        conditions=record.conditions,
        restrictions=record.restrictions,
        supporting_assessment_id=record.supporting_assessment_id,
        grant_reason=record.grant_reason,
        granted_at=record.granted_at,
        granted_by_user_id=record.granted_by_user_id,
        status=record.status,
        effective_status=_effective_status(record),
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _load_authorisation_read(db, record):
    definition = db.scalar(
        select(AuthorisationDefinition).where(
            AuthorisationDefinition.id == record.authorisation_definition_id,
            AuthorisationDefinition.company_id == record.company_id,
        )
    )
    site = (
        db.scalar(select(Site).where(
            Site.id == record.site_id,
            Site.company_id == record.company_id,
        ))
        if record.site_id else None
    )
    project = (
        db.scalar(select(Project).where(
            Project.id == record.project_id,
            Project.company_id == record.company_id,
        ))
        if record.project_id else None
    )
    return _read_authorisation(record, definition, site, project)


@router.get("", response_model=list[EmployeeOperationalAuthorisationRead])
def list_employee_authorisations(
    company_id: UUID,
    employee_id: UUID,
    authorisation_definition_id: UUID | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "authorisation_records.read")
    _get_employee(db, company_id, employee_id)

    statement = (
        select(
            EmployeeOperationalAuthorisation,
            AuthorisationDefinition,
            Site,
            Project,
        )
        .join(
            AuthorisationDefinition,
            and_(
                AuthorisationDefinition.id
                == EmployeeOperationalAuthorisation.authorisation_definition_id,
                AuthorisationDefinition.company_id
                == EmployeeOperationalAuthorisation.company_id,
            ),
        )
        .outerjoin(
            Site,
            and_(
                Site.id == EmployeeOperationalAuthorisation.site_id,
                Site.company_id == EmployeeOperationalAuthorisation.company_id,
            ),
        )
        .outerjoin(
            Project,
            and_(
                Project.id == EmployeeOperationalAuthorisation.project_id,
                Project.company_id == EmployeeOperationalAuthorisation.company_id,
            ),
        )
        .where(
            EmployeeOperationalAuthorisation.company_id == company_id,
            EmployeeOperationalAuthorisation.employee_id == employee_id,
        )
        .order_by(
            AuthorisationDefinition.code,
            EmployeeOperationalAuthorisation.effective_start_date.desc(),
            EmployeeOperationalAuthorisation.created_at.desc(),
        )
        .offset(offset)
        .limit(limit)
    )
    rows = db.execute(statement).all()
    return [
        _read_authorisation(record, definition, site, project)
        for record, definition, site, project in rows
    ]


@router.post("", response_model=EmployeeOperationalAuthorisationRead, status_code=201)
def grant_employee_authorisation(
    company_id: UUID,
    employee_id: UUID,
    payload: EmployeeOperationalAuthorisationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "authorisation_records.grant")
    employee = _get_employee(db, company_id, employee_id, lock=True)
    if not employee.is_active:
        raise HTTPException(
            status_code=409,
            detail="A new operational authorisation cannot be granted to an inactive employee.",
        )

    require_employee_employment_interval(
        db,
        employee,
        payload.effective_start_date,
        payload.expiry_date,
        detail="The authorisation dates must fall within the employee's recorded employment period.",
    )

    definition = db.scalar(
        select(AuthorisationDefinition)
        .where(
            AuthorisationDefinition.id == payload.authorisation_definition_id,
            AuthorisationDefinition.company_id == company_id,
        )
        .with_for_update()
    )
    if definition is None:
        raise HTTPException(status_code=404, detail="Authorisation definition not found.")
    if not definition.is_active:
        raise HTTPException(
            status_code=409,
            detail="A retired authorisation definition cannot be used for a new grant.",
        )
    if definition.scope_type == "specific_machine":
        raise HTTPException(
            status_code=409,
            detail=(
                "Specific-machine authorisations are deferred until DM-004 "
                "provides authoritative machine identity records."
            ),
        )
    if definition.scope_type not in _SUPPORTED_SCOPE_TYPES:
        raise HTTPException(status_code=409, detail="This authorisation scope is not supported.")

    scope_type = definition.scope_type
    if scope_type in ("activity", "equipment_type"):
        if payload.scope_code is None or payload.site_id is not None or payload.project_id is not None:
            raise HTTPException(
                status_code=422,
                detail=f"The {scope_type} authorisation requires a scope_code only.",
            )
        site = None
        project = None
    elif scope_type == "site":
        if payload.site_id is None or payload.scope_code is not None or payload.project_id is not None:
            raise HTTPException(
                status_code=422,
                detail="A site authorisation requires site_id only.",
            )
        site = db.scalar(
            select(Site).where(
                Site.id == payload.site_id,
                Site.company_id == company_id,
            )
        )
        if site is None:
            raise HTTPException(status_code=404, detail="Site not found.")
        if not site.is_active:
            raise HTTPException(status_code=409, detail="An inactive site cannot receive a new authorisation.")
        project = None
    else:
        if payload.project_id is None or payload.scope_code is not None or payload.site_id is not None:
            raise HTTPException(
                status_code=422,
                detail="A project authorisation requires project_id only.",
            )
        project = db.scalar(
            select(Project).where(
                Project.id == payload.project_id,
                Project.company_id == company_id,
            )
        )
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found.")
        if not project.is_active or project.status in ("completed", "abandoned"):
            raise HTTPException(
                status_code=409,
                detail="An inactive or closed project cannot receive a new authorisation.",
            )
        site = None

    if payload.supporting_assessment_id is not None:
        supporting_assessment = db.scalar(
            select(EmployeeCompetencyAssessment).where(
                EmployeeCompetencyAssessment.id == payload.supporting_assessment_id,
                EmployeeCompetencyAssessment.company_id == company_id,
                EmployeeCompetencyAssessment.employee_id == employee_id,
            )
        )
        if supporting_assessment is None:
            raise HTTPException(
                status_code=404,
                detail="Supporting competency assessment not found for this employee.",
            )

    overlap_filters = [
        EmployeeOperationalAuthorisation.company_id == company_id,
        EmployeeOperationalAuthorisation.employee_id == employee_id,
        EmployeeOperationalAuthorisation.authorisation_definition_id == definition.id,
        EmployeeOperationalAuthorisation.scope_type == scope_type,
        EmployeeOperationalAuthorisation.status.in_(("active", "suspended")),
        or_(
            EmployeeOperationalAuthorisation.expiry_date.is_(None),
            EmployeeOperationalAuthorisation.expiry_date >= payload.effective_start_date,
        ),
    ]
    if payload.expiry_date is not None:
        overlap_filters.append(
            EmployeeOperationalAuthorisation.effective_start_date <= payload.expiry_date
        )
    if scope_type in ("activity", "equipment_type"):
        overlap_filters.append(
            EmployeeOperationalAuthorisation.scope_code == payload.scope_code
        )
    elif scope_type == "site":
        overlap_filters.append(
            EmployeeOperationalAuthorisation.site_id == payload.site_id
        )
    else:
        overlap_filters.append(
            EmployeeOperationalAuthorisation.project_id == payload.project_id
        )

    overlapping = db.scalar(
        select(EmployeeOperationalAuthorisation.id)
        .where(*overlap_filters)
        .limit(1)
        .with_for_update()
    )
    if overlapping is not None:
        raise HTTPException(
            status_code=409,
            detail="An active or suspended authorisation already overlaps this employee, definition and scope.",
        )

    now = datetime.now(timezone.utc)
    record = EmployeeOperationalAuthorisation(
        company_id=company_id,
        employee_id=employee_id,
        authorisation_definition_id=definition.id,
        scope_type=scope_type,
        scope_code=payload.scope_code,
        site_id=payload.site_id,
        project_id=payload.project_id,
        authorisation_level=payload.authorisation_level,
        effective_start_date=payload.effective_start_date,
        expiry_date=payload.expiry_date,
        conditions=payload.conditions,
        restrictions=payload.restrictions,
        supporting_assessment_id=payload.supporting_assessment_id,
        grant_reason=payload.grant_reason,
        granted_at=now,
        granted_by_user_id=auth.user.id,
        status="active",
    )
    db.add(record)

    try:
        db.flush()
        db.add(
            EmployeeAuthorisationEvent(
                company_id=company_id,
                authorisation_id=record.id,
                employee_id=employee_id,
                event_type="granted",
                event_at=now,
                effective_date=payload.effective_start_date,
                reason=payload.grant_reason,
                actor_user_id=auth.user.id,
            )
        )
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=company_id,
            action="employee.authorisation_granted",
            entity_type="employee_operational_authorisation",
            entity_id=record.id,
            details={
                "employee_id": str(employee_id),
                "authorisation_definition_id": str(definition.id),
                "authorisation_code": definition.code,
                "scope_type": scope_type,
                "scope_code": payload.scope_code,
                "site_id": str(payload.site_id) if payload.site_id else None,
                "project_id": str(payload.project_id) if payload.project_id else None,
                "authorisation_level": payload.authorisation_level,
                "effective_start_date": payload.effective_start_date.isoformat(),
                "expiry_date": payload.expiry_date.isoformat() if payload.expiry_date else None,
                "supporting_assessment_id": (
                    str(payload.supporting_assessment_id)
                    if payload.supporting_assessment_id else None
                ),
            },
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(record)
        return _read_authorisation(record, definition, site, project)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The authorisation grant conflicts with an existing or incompatible record.",
        )
    except Exception:
        db.rollback()
        raise


def _transition_authorisation(
    *,
    company_id,
    employee_id,
    authorisation_id,
    payload,
    request,
    db,
    auth,
    action,
    new_status,
    permission_code,
):
    require_company_permission(db, auth, company_id, permission_code)
    _get_employee(db, company_id, employee_id, lock=True)
    record = _get_authorisation(
        db, company_id, employee_id, authorisation_id, lock=True
    )
    today = date.today()

    if action == "suspended":
        if record.status != "active" or _effective_status(record, today) != "active":
            raise HTTPException(
                status_code=409,
                detail="Only a currently effective active authorisation can be suspended.",
            )
    elif action == "restored":
        if record.status != "suspended":
            raise HTTPException(
                status_code=409,
                detail="Only a suspended authorisation can be restored.",
            )
        if record.expiry_date is not None and record.expiry_date < today:
            raise HTTPException(
                status_code=409,
                detail="An expired authorisation cannot be restored. A new grant is required.",
            )
    elif action == "withdrawn" and record.status == "withdrawn":
        raise HTTPException(
            status_code=409,
            detail="This authorisation has already been withdrawn.",
        )

    now = datetime.now(timezone.utc)
    previous_status = record.status
    record.status = new_status
    db.add(
        EmployeeAuthorisationEvent(
            company_id=company_id,
            authorisation_id=record.id,
            employee_id=employee_id,
            event_type=action,
            event_at=now,
            effective_date=today,
            reason=payload.reason,
            actor_user_id=auth.user.id,
        )
    )
    try:
        db.flush()
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=company_id,
            action=f"employee.authorisation_{action}",
            entity_type="employee_operational_authorisation",
            entity_id=record.id,
            details={
                "employee_id": str(employee_id),
                "previous_status": previous_status,
                "new_status": new_status,
                "reason": payload.reason,
                "effective_date": today.isoformat(),
            },
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(record)
        return _load_authorisation_read(db, record)
    except Exception:
        db.rollback()
        raise


@router.post(
    "/{authorisation_id}/suspend",
    response_model=EmployeeOperationalAuthorisationRead,
)
def suspend_employee_authorisation(
    company_id: UUID,
    employee_id: UUID,
    authorisation_id: UUID,
    payload: EmployeeAuthorisationTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    return _transition_authorisation(
        company_id=company_id,
        employee_id=employee_id,
        authorisation_id=authorisation_id,
        payload=payload,
        request=request,
        db=db,
        auth=auth,
        action="suspended",
        new_status="suspended",
        permission_code="authorisation_records.suspend",
    )


@router.post(
    "/{authorisation_id}/restore",
    response_model=EmployeeOperationalAuthorisationRead,
)
def restore_employee_authorisation(
    company_id: UUID,
    employee_id: UUID,
    authorisation_id: UUID,
    payload: EmployeeAuthorisationTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    return _transition_authorisation(
        company_id=company_id,
        employee_id=employee_id,
        authorisation_id=authorisation_id,
        payload=payload,
        request=request,
        db=db,
        auth=auth,
        action="restored",
        new_status="active",
        permission_code="authorisation_records.restore",
    )


@router.post(
    "/{authorisation_id}/withdraw",
    response_model=EmployeeOperationalAuthorisationRead,
)
def withdraw_employee_authorisation(
    company_id: UUID,
    employee_id: UUID,
    authorisation_id: UUID,
    payload: EmployeeAuthorisationTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    return _transition_authorisation(
        company_id=company_id,
        employee_id=employee_id,
        authorisation_id=authorisation_id,
        payload=payload,
        request=request,
        db=db,
        auth=auth,
        action="withdrawn",
        new_status="withdrawn",
        permission_code="authorisation_records.withdraw",
    )


@router.get(
    "/{authorisation_id}/history",
    response_model=list[EmployeeAuthorisationEventRead],
)
def list_employee_authorisation_history(
    company_id: UUID,
    employee_id: UUID,
    authorisation_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "authorisation_records.read")
    _get_employee(db, company_id, employee_id)
    record = _get_authorisation(db, company_id, employee_id, authorisation_id)
    return db.scalars(
        select(EmployeeAuthorisationEvent)
        .where(
            EmployeeAuthorisationEvent.company_id == company_id,
            EmployeeAuthorisationEvent.employee_id == employee_id,
            EmployeeAuthorisationEvent.authorisation_id == record.id,
        )
        .order_by(
            EmployeeAuthorisationEvent.event_at,
            EmployeeAuthorisationEvent.id,
        )
    ).all()
