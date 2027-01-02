from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_project_permission
from app.database import get_db
from app.models import Employee, Project, ProjectTeamAppointment, ProjectTeamHandover
from app.schemas.project_handover import (
    ProjectTeamHandoverAcknowledge,
    ProjectTeamHandoverCreate,
    ProjectTeamHandoverRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.employment_eligibility import require_employee_employment_on
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/projects/{project_id}/handovers",
    tags=["Project Handovers"],
)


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


def _get_project(db: Session, company_id: UUID, project_id: UUID, *, lock=False):
    statement = select(Project).where(
        Project.id == project_id, Project.company_id == company_id
    )
    if lock:
        statement = statement.with_for_update()
    project = db.scalar(statement)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


def _get_handover(
    db: Session, company_id: UUID, project_id: UUID, handover_id: UUID, *, lock=False
):
    statement = select(ProjectTeamHandover).where(
        ProjectTeamHandover.id == handover_id,
        ProjectTeamHandover.company_id == company_id,
        ProjectTeamHandover.project_id == project_id,
    )
    if lock:
        statement = statement.with_for_update()
    handover = db.scalar(statement)
    if handover is None:
        raise HTTPException(status_code=404, detail="Project handover not found.")
    return handover


@router.get("", response_model=list[ProjectTeamHandoverRead])
def list_project_handovers(
    company_id: UUID,
    project_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "project_teams.read")
    _get_project(db, company_id, project_id)
    return db.scalars(
        select(ProjectTeamHandover)
        .where(
            ProjectTeamHandover.company_id == company_id,
            ProjectTeamHandover.project_id == project_id,
        )
        .order_by(ProjectTeamHandover.handover_date.desc(), ProjectTeamHandover.created_at.desc())
    ).all()


@router.post(
    "/team-appointments/{appointment_id}",
    response_model=ProjectTeamHandoverRead,
    status_code=201,
)
def create_project_team_handover(
    company_id: UUID,
    project_id: UUID,
    appointment_id: UUID,
    payload: ProjectTeamHandoverCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    # Only an explicitly authorised project manager may change appointments.
    require_project_permission(db, auth, company_id, project_id, "project_teams.manage")
    project = _get_project(db, company_id, project_id, lock=True)
    if not project.is_active or project.status in {"completed", "abandoned"}:
        raise HTTPException(
            status_code=409,
            detail="A completed, abandoned or inactive project cannot receive a team handover.",
        )
    if payload.handover_date < date.today():
        raise HTTPException(
            status_code=422,
            detail="A project-team handover cannot be backdated.",
        )

    outgoing = db.scalar(
        select(ProjectTeamAppointment)
        .where(
            ProjectTeamAppointment.id == appointment_id,
            ProjectTeamAppointment.company_id == company_id,
            ProjectTeamAppointment.project_id == project_id,
        )
        .with_for_update()
    )
    if outgoing is None:
        raise HTTPException(status_code=404, detail="Project team appointment not found.")
    if outgoing.end_date is not None:
        raise HTTPException(status_code=409, detail="Only a current open-ended appointment can be handed over.")
    if payload.handover_date < outgoing.start_date:
        raise HTTPException(status_code=422, detail="Handover date cannot precede the outgoing appointment.")

    incoming_employee = db.scalar(
        select(Employee).where(
            Employee.id == payload.incoming_employee_id,
            Employee.company_id == company_id,
        ).with_for_update()
    )
    if incoming_employee is None:
        raise HTTPException(status_code=404, detail="Incoming employee not found.")
    if not incoming_employee.is_active:
        raise HTTPException(status_code=409, detail="An inactive employee cannot receive a project appointment.")
    if incoming_employee.id == outgoing.employee_id:
        raise HTTPException(status_code=409, detail="The incoming employee must differ from the outgoing employee.")

    outgoing_employee = db.get(Employee, outgoing.employee_id)
    if not outgoing_employee.is_active and not payload.outgoing_unavailable_reason:
        raise HTTPException(
            status_code=409,
            detail="The outgoing employee is inactive. Record why their acknowledgement is unavailable.",
        )

    incoming_start = payload.handover_date + timedelta(days=1)
    require_employee_employment_on(
        db,
        incoming_employee,
        incoming_start,
        detail="The incoming employee must be employed when the replacement project appointment begins.",
    )
    other_appointments = db.scalars(
        select(ProjectTeamAppointment)
        .where(
            ProjectTeamAppointment.company_id == company_id,
            ProjectTeamAppointment.project_id == project_id,
            ProjectTeamAppointment.responsibility == outgoing.responsibility,
            ProjectTeamAppointment.id != outgoing.id,
        )
        .with_for_update()
    ).all()
    if any(
        item.start_date <= date.max
        and (item.end_date is None or item.end_date >= incoming_start)
        for item in other_appointments
    ):
        raise HTTPException(
            status_code=409,
            detail="Another appointment already overlaps the incoming responsibility period.",
        )

    # The old appointment remains responsible through the handover date;
    # the incoming appointment starts the following day. This is atomic, so
    # an In progress project never has a gap in Team Leader coverage.
    outgoing.end_date = payload.handover_date
    incoming = ProjectTeamAppointment(
        company_id=company_id,
        project_id=project_id,
        employee_id=incoming_employee.id,
        responsibility=outgoing.responsibility,
        start_date=incoming_start,
        assigned_by_user_id=auth.user.id,
        scope_of_responsibility=(
            payload.incoming_scope_of_responsibility
            if payload.incoming_scope_of_responsibility is not None
            else outgoing.scope_of_responsibility
        ),
        notes="Created through a formal project-team handover.",
    )
    db.add(incoming)
    # Materialise the generated appointment UUID before referencing it from
    # the handover row; both inserts still commit in the same transaction.
    db.flush()

    handover_values = payload.model_dump(exclude={"incoming_employee_id", "incoming_scope_of_responsibility"})
    handover = ProjectTeamHandover(
        company_id=company_id,
        project_id=project_id,
        responsibility=outgoing.responsibility,
        outgoing_appointment_id=outgoing.id,
        incoming_appointment_id=incoming.id,
        outgoing_employee_id=outgoing.employee_id,
        incoming_employee_id=incoming_employee.id,
        created_by_user_id=auth.user.id,
        status="awaiting_acknowledgement",
        **handover_values,
    )
    db.add(handover)

    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "project_team_handover", handover.id,
            "project_team_handover.created",
            {
                "project_id": str(project_id),
                "responsibility": handover.responsibility,
                "outgoing_employee_id": str(outgoing.employee_id),
                "incoming_employee_id": str(incoming_employee.id),
                "handover_date": handover.handover_date.isoformat(),
                "outgoing_unavailable": bool(handover.outgoing_unavailable_reason),
            },
        )
        _audit(
            db, auth, request, company_id,
            "project_team_appointment", outgoing.id,
            "project_team_appointment.handed_over",
            {"handover_id": str(handover.id), "successor_appointment_id": str(incoming.id)},
        )
        db.commit()
        db.refresh(handover)
        return handover
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The handover conflicts with an existing project-team record.",
        )
    except Exception:
        db.rollback()
        raise


@router.post(
    "/{handover_id}/acknowledge",
    response_model=ProjectTeamHandoverRead,
)
def acknowledge_project_team_handover(
    company_id: UUID,
    project_id: UUID,
    handover_id: UUID,
    payload: ProjectTeamHandoverAcknowledge,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "project_teams.manage")
    _get_project(db, company_id, project_id, lock=True)
    handover = _get_handover(db, company_id, project_id, handover_id, lock=True)
    if handover.status != "awaiting_acknowledgement":
        raise HTTPException(status_code=409, detail="This handover is already finalised.")
    if date.today() < handover.handover_date:
        raise HTTPException(
            status_code=409,
            detail="Acknowledgement can be recorded on or after the effective handover date.",
        )

    now = datetime.now(timezone.utc)
    if payload.person == "outgoing":
        if handover.outgoing_unavailable_reason:
            raise HTTPException(
                status_code=409,
                detail="The outgoing acknowledgement was recorded as unavailable with a management reason.",
            )
        if handover.outgoing_acknowledged_at is not None:
            raise HTTPException(status_code=409, detail="The outgoing person has already acknowledged this handover.")
        handover.outgoing_acknowledged_at = now
        handover.outgoing_acknowledged_by_user_id = auth.user.id
        handover.outgoing_acknowledgement_note = payload.acknowledgement_note
        action = "project_team_handover.outgoing_acknowledged"
    else:
        if handover.incoming_acknowledged_at is not None:
            raise HTTPException(status_code=409, detail="The incoming person has already acknowledged this handover.")
        handover.incoming_acknowledged_at = now
        handover.incoming_acknowledged_by_user_id = auth.user.id
        handover.incoming_acknowledgement_note = payload.acknowledgement_note
        action = "project_team_handover.incoming_acknowledged"

    if handover.incoming_acknowledged_at is not None:
        if handover.outgoing_acknowledged_at is not None:
            handover.status = "completed"
        elif handover.outgoing_unavailable_reason:
            handover.status = "management_override"

    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "project_team_handover", handover.id, action,
            {
                "person": payload.person,
                "status": handover.status,
                "acknowledgement_note": payload.acknowledgement_note,
            },
        )
        db.commit()
        db.refresh(handover)
        return handover
    except Exception:
        db.rollback()
        raise
