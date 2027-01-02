from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_project_permission
from app.database import get_db
from app.models import (
    Employee,
    OperationalPlan,
    OperationalPlanRevision,
    Project,
    ProjectLocation,
    ProjectLocationAssignment,
    ProjectTeamAppointment,
)
from app.schemas.operational_plans import (
    OperationalPlanCreate,
    OperationalPlanRead,
    OperationalPlanRevisionCreate,
    OperationalPlanRevisionDecision,
    OperationalPlanRevisionRead,
    OperationalPlanRevisionUpdate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.request_context import get_client_ip
from app.services.employment_eligibility import require_employee_employment_interval


router = APIRouter(
    prefix="/companies/{company_id}/projects/{project_id}/operational-plans",
    tags=["Operational Plans"],
)


def _get_project(db: Session, company_id: UUID, project_id: UUID, *, lock=False):
    statement = select(Project).where(
        Project.id == project_id,
        Project.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()
    project = db.scalar(statement)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


def _get_plan(
    db: Session,
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    *,
    lock=False,
):
    statement = select(OperationalPlan).where(
        OperationalPlan.id == plan_id,
        OperationalPlan.company_id == company_id,
        OperationalPlan.project_id == project_id,
    )
    if lock:
        statement = statement.with_for_update()
    plan = db.scalar(statement)
    if plan is None:
        raise HTTPException(status_code=404, detail="Operational plan not found.")
    return plan


def _get_revision(
    db: Session,
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    *,
    lock=False,
):
    statement = select(OperationalPlanRevision).where(
        OperationalPlanRevision.id == revision_id,
        OperationalPlanRevision.company_id == company_id,
        OperationalPlanRevision.project_id == project_id,
        OperationalPlanRevision.plan_id == plan_id,
    )
    if lock:
        statement = statement.with_for_update()
    revision = db.scalar(statement)
    if revision is None:
        raise HTTPException(status_code=404, detail="Operational plan revision not found.")
    return revision


def _audit(db, auth, request, company_id, entity_type, entity_id, action, details):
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


def _validate_plan_references(
    db: Session,
    company_id: UUID,
    project_id: UUID,
    *,
    project_location_id: UUID | None,
    responsible_team_leader_appointment_id: UUID | None,
    planned_start_date: date | None,
    planned_completion_date: date | None,
):
    target_start = planned_start_date or date.today()

    if project_location_id is not None:
        location = db.scalar(
            select(ProjectLocation).where(
                ProjectLocation.id == project_location_id,
                ProjectLocation.company_id == company_id,
            )
        )
        if location is None:
            raise HTTPException(status_code=404, detail="Project location not found.")
        if not location.is_active:
            raise HTTPException(status_code=409, detail="An inactive project location cannot be used.")

        assignment_statement = select(ProjectLocationAssignment.id).where(
            ProjectLocationAssignment.company_id == company_id,
            ProjectLocationAssignment.project_id == project_id,
            ProjectLocationAssignment.location_id == project_location_id,
            ProjectLocationAssignment.start_date <= target_start,
            (
                ProjectLocationAssignment.end_date.is_(None)
                | (ProjectLocationAssignment.end_date >= target_start)
            ),
        )
        if planned_completion_date is not None:
            assignment_statement = assignment_statement.where(
                ProjectLocationAssignment.end_date.is_(None)
                | (ProjectLocationAssignment.end_date >= planned_completion_date)
            )
        if db.scalar(assignment_statement.limit(1)) is None:
            raise HTTPException(
                status_code=409,
                detail="The selected location is not assigned to this project for the planned period.",
            )

    if responsible_team_leader_appointment_id is not None:
        appointment_statement = select(ProjectTeamAppointment).where(
            ProjectTeamAppointment.id == responsible_team_leader_appointment_id,
            ProjectTeamAppointment.company_id == company_id,
            ProjectTeamAppointment.project_id == project_id,
            ProjectTeamAppointment.responsibility == "team_leader",
        )
        appointment = db.scalar(appointment_statement)
        if appointment is None:
            raise HTTPException(
                status_code=404,
                detail="The selected Team Leader appointment does not belong to this project.",
            )

        # Project-team workflows lock project, employee, then appointment.
        # The caller holds the project lock; preserve the remaining lock order.
        employee = db.scalar(
            select(Employee)
            .where(
                Employee.id == appointment.employee_id,
                Employee.company_id == company_id,
            )
            .with_for_update()
        )
        if employee is None:
            raise HTTPException(
                status_code=409,
                detail="The selected Team Leader employee was not found in this company.",
            )
        appointment = db.scalar(appointment_statement.with_for_update())
        if appointment is None:
            raise HTTPException(
                status_code=404,
                detail="The selected Team Leader appointment does not belong to this project.",
            )

        if (
            appointment.start_date > target_start
            or (
                appointment.end_date is not None
                and appointment.end_date < target_start
            )
            or (
                planned_completion_date is not None
                and appointment.end_date is not None
                and appointment.end_date < planned_completion_date
            )
        ):
            raise HTTPException(
                status_code=409,
                detail="The selected Team Leader appointment does not cover the full planned period.",
            )
        require_employee_employment_interval(
            db,
            employee,
            target_start,
            planned_completion_date,
            detail="The selected Team Leader must be employed throughout the planned period.",
        )


def _revision_values(payload):
    return {
        "title": payload.title,
        "description": payload.description,
        "objective": payload.objective,
        "project_location_id": payload.project_location_id,
        "responsible_team_leader_appointment_id": payload.responsible_team_leader_appointment_id,
        "planned_start_date": payload.planned_start_date,
        "planned_completion_date": payload.planned_completion_date,
        "estimated_duration_hours": payload.estimated_duration_hours,
        "priority": payload.priority,
        "revision_reason": payload.revision_reason,
    }


@router.get("", response_model=list[OperationalPlanRead])
def list_operational_plans(
    company_id: UUID,
    project_id: UUID,
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "operational_plans.read"
    )
    _get_project(db, company_id, project_id)
    statement = select(OperationalPlan).where(
        OperationalPlan.company_id == company_id,
        OperationalPlan.project_id == project_id,
    )
    if not include_inactive:
        statement = statement.where(OperationalPlan.is_active.is_(True))
    return db.scalars(
        statement.order_by(OperationalPlan.code, OperationalPlan.id)
    ).all()


@router.post("", response_model=OperationalPlanRead, status_code=201)
def create_operational_plan(
    company_id: UUID,
    project_id: UUID,
    payload: OperationalPlanCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "operational_plans.propose"
    )
    project = _get_project(db, company_id, project_id, lock=True)
    if not project.is_active or project.status in {"completed", "abandoned"}:
        raise HTTPException(
            status_code=409,
            detail="An inactive, completed or abandoned project cannot receive a new operational plan.",
        )

    _validate_plan_references(
        db,
        company_id,
        project_id,
        project_location_id=payload.project_location_id,
        responsible_team_leader_appointment_id=payload.responsible_team_leader_appointment_id,
        planned_start_date=payload.planned_start_date,
        planned_completion_date=payload.planned_completion_date,
    )

    plan = OperationalPlan(
        company_id=company_id,
        project_id=project_id,
        code=payload.code,
        created_by_user_id=auth.user.id,
    )
    db.add(plan)

    try:
        db.flush()
        revision = OperationalPlanRevision(
            company_id=company_id,
            project_id=project_id,
            plan_id=plan.id,
            revision_number=1,
            created_by_user_id=auth.user.id,
            status="draft",
            **_revision_values(payload),
        )
        db.add(revision)
        db.flush()
        _audit(
            db, auth, request, company_id,
            "operational_plan", plan.id,
            "operational_plan.created",
            {
                "project_id": str(project_id),
                "code": plan.code,
                "initial_revision_id": str(revision.id),
                "revision_number": 1,
            },
        )
        db.commit()
        db.refresh(plan)
        return plan
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An operational plan with this code already exists in the project.",
        )
    except Exception:
        db.rollback()
        raise


@router.get("/{plan_id}/revisions", response_model=list[OperationalPlanRevisionRead])
def list_operational_plan_revisions(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "operational_plans.read"
    )
    _get_project(db, company_id, project_id)
    _get_plan(db, company_id, project_id, plan_id)
    return db.scalars(
        select(OperationalPlanRevision)
        .where(
            OperationalPlanRevision.company_id == company_id,
            OperationalPlanRevision.project_id == project_id,
            OperationalPlanRevision.plan_id == plan_id,
        )
        .order_by(OperationalPlanRevision.revision_number)
    ).all()


@router.post(
    "/{plan_id}/revisions",
    response_model=OperationalPlanRevisionRead,
    status_code=201,
)
def create_operational_plan_revision(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    payload: OperationalPlanRevisionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "operational_plans.propose"
    )
    project = _get_project(db, company_id, project_id, lock=True)
    if not project.is_active or project.status in {"completed", "abandoned"}:
        raise HTTPException(status_code=409, detail="This project cannot receive a new plan revision.")
    plan = _get_plan(db, company_id, project_id, plan_id, lock=True)
    if not plan.is_active:
        raise HTTPException(status_code=409, detail="This operational plan is inactive.")

    latest = db.scalar(
        select(OperationalPlanRevision)
        .where(
            OperationalPlanRevision.company_id == company_id,
            OperationalPlanRevision.project_id == project_id,
            OperationalPlanRevision.plan_id == plan_id,
        )
        .order_by(OperationalPlanRevision.revision_number.desc())
        .limit(1)
        .with_for_update()
    )
    if latest is not None and latest.status in {"draft", "proposed"}:
        raise HTTPException(
            status_code=409,
            detail="The latest plan revision must be submitted and decided before another revision is created.",
        )

    _validate_plan_references(
        db,
        company_id,
        project_id,
        project_location_id=payload.project_location_id,
        responsible_team_leader_appointment_id=payload.responsible_team_leader_appointment_id,
        planned_start_date=payload.planned_start_date,
        planned_completion_date=payload.planned_completion_date,
    )

    revision_number = (latest.revision_number + 1) if latest is not None else 1
    revision = OperationalPlanRevision(
        company_id=company_id,
        project_id=project_id,
        plan_id=plan_id,
        revision_number=revision_number,
        created_by_user_id=auth.user.id,
        status="draft",
        **_revision_values(payload),
    )
    db.add(revision)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "operational_plan_revision", revision.id,
            "operational_plan_revision.created",
            {
                "plan_id": str(plan_id),
                "revision_number": revision.revision_number,
                "revision_reason": revision.revision_reason,
            },
        )
        db.commit()
        db.refresh(revision)
        return revision
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The plan revision conflicts with an existing revision.")
    except Exception:
        db.rollback()
        raise


@router.patch(
    "/{plan_id}/revisions/{revision_id}",
    response_model=OperationalPlanRevisionRead,
)
def update_operational_plan_draft(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    payload: OperationalPlanRevisionUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "operational_plans.propose"
    )
    project = _get_project(db, company_id, project_id, lock=True)
    if not project.is_active or project.status in {"completed", "abandoned"}:
        raise HTTPException(status_code=409, detail="This project cannot receive plan changes.")
    plan = _get_plan(db, company_id, project_id, plan_id, lock=True)
    if not plan.is_active:
        raise HTTPException(status_code=409, detail="This operational plan is inactive.")
    revision = _get_revision(
        db, company_id, project_id, plan_id, revision_id, lock=True
    )
    if revision.status != "draft":
        raise HTTPException(status_code=409, detail="Only a draft plan revision can be edited.")

    changes = payload.model_dump(exclude_unset=True)
    for field in ("title", "priority"):
        if field in changes and changes[field] is None:
            raise HTTPException(status_code=422, detail=f"{field} cannot be cleared.")

    merged = {
        "project_location_id": changes.get("project_location_id", revision.project_location_id),
        "responsible_team_leader_appointment_id": changes.get(
            "responsible_team_leader_appointment_id",
            revision.responsible_team_leader_appointment_id,
        ),
        "planned_start_date": changes.get("planned_start_date", revision.planned_start_date),
        "planned_completion_date": changes.get(
            "planned_completion_date", revision.planned_completion_date
        ),
    }
    if (
        merged["planned_start_date"] is not None
        and merged["planned_completion_date"] is not None
        and merged["planned_completion_date"] < merged["planned_start_date"]
    ):
        raise HTTPException(status_code=422, detail="Planned completion cannot precede planned start.")

    _validate_plan_references(
        db,
        company_id,
        project_id,
        **merged,
    )

    changed_fields = {}
    for field, value in changes.items():
        previous = getattr(revision, field)
        if previous != value:
            changed_fields[field] = {
                "from": str(previous) if previous is not None else None,
                "to": str(value) if value is not None else None,
            }
            setattr(revision, field, value)

    if not changed_fields:
        return revision

    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "operational_plan_revision", revision.id,
            "operational_plan_revision.draft_updated",
            {"plan_id": str(plan_id), "changes": changed_fields},
        )
        db.commit()
        db.refresh(revision)
        return revision
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="The draft update conflicts with an existing record.")
    except Exception:
        db.rollback()
        raise


@router.post(
    "/{plan_id}/revisions/{revision_id}/submit",
    response_model=OperationalPlanRevisionRead,
)
def submit_operational_plan_revision(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "operational_plans.propose"
    )
    project = _get_project(db, company_id, project_id, lock=True)
    if not project.is_active or project.status in {"completed", "abandoned"}:
        raise HTTPException(status_code=409, detail="This project cannot receive plan submissions.")
    plan = _get_plan(db, company_id, project_id, plan_id, lock=True)
    if not plan.is_active:
        raise HTTPException(status_code=409, detail="This operational plan is inactive.")
    revision = _get_revision(
        db, company_id, project_id, plan_id, revision_id, lock=True
    )
    if revision.status != "draft":
        raise HTTPException(status_code=409, detail="Only a draft plan revision can be submitted.")
    _validate_plan_references(
        db,
        company_id,
        project_id,
        project_location_id=revision.project_location_id,
        responsible_team_leader_appointment_id=revision.responsible_team_leader_appointment_id,
        planned_start_date=revision.planned_start_date,
        planned_completion_date=revision.planned_completion_date,
    )

    now = datetime.now(timezone.utc)
    revision.status = "proposed"
    revision.submitted_at = now
    revision.submitted_by_user_id = auth.user.id

    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "operational_plan_revision", revision.id,
            "operational_plan_revision.submitted",
            {"plan_id": str(plan_id), "revision_number": revision.revision_number},
        )
        db.commit()
        db.refresh(revision)
        return revision
    except Exception:
        db.rollback()
        raise


@router.post(
    "/{plan_id}/revisions/{revision_id}/decision",
    response_model=OperationalPlanRevisionRead,
)
def decide_operational_plan_revision(
    company_id: UUID,
    project_id: UUID,
    plan_id: UUID,
    revision_id: UUID,
    payload: OperationalPlanRevisionDecision,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "operational_plans.approve"
    )
    project = _get_project(db, company_id, project_id, lock=True)
    if not project.is_active or project.status in {"completed", "abandoned"}:
        raise HTTPException(status_code=409, detail="This project cannot receive plan decisions.")
    plan = _get_plan(db, company_id, project_id, plan_id, lock=True)
    if not plan.is_active:
        raise HTTPException(status_code=409, detail="This operational plan is inactive.")
    revision = _get_revision(
        db, company_id, project_id, plan_id, revision_id, lock=True
    )
    if revision.status != "proposed":
        raise HTTPException(
            status_code=409,
            detail="Only a submitted plan revision can receive a management decision.",
        )
    _validate_plan_references(
        db,
        company_id,
        project_id,
        project_location_id=revision.project_location_id,
        responsible_team_leader_appointment_id=revision.responsible_team_leader_appointment_id,
        planned_start_date=revision.planned_start_date,
        planned_completion_date=revision.planned_completion_date,
    )

    now = datetime.now(timezone.utc)
    revision.status = "approved" if payload.decision == "approve" else "rejected"
    revision.decision_by_user_id = auth.user.id
    revision.decision_at = now
    revision.decision_reason = payload.reason

    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "operational_plan_revision", revision.id,
            "operational_plan_revision.management_decision",
            {
                "plan_id": str(plan_id),
                "revision_number": revision.revision_number,
                "decision": payload.decision,
                "reason": payload.reason,
            },
        )
        db.commit()
        db.refresh(revision)
        return revision
    except Exception:
        db.rollback()
        raise
