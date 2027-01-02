from datetime import date, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_project_permission
from app.database import get_db
from app.models import Employee, Project, ProjectTeamAppointment
from app.schemas.project_team import (
    ProjectTeamAppointmentCreate,
    ProjectTeamAppointmentEnd,
    ProjectTeamAppointmentRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.employment_eligibility import require_employee_employment_interval
from app.services.sync_events import record_project_relationship_sync_event
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/projects/{project_id}/team-appointments",
    tags=["Project Teams"],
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


def _get_appointment(
    db: Session, company_id: UUID, project_id: UUID, appointment_id: UUID, *, lock=False
):
    statement = select(ProjectTeamAppointment).where(
        ProjectTeamAppointment.id == appointment_id,
        ProjectTeamAppointment.company_id == company_id,
        ProjectTeamAppointment.project_id == project_id,
    )
    if lock:
        statement = statement.with_for_update()
    appointment = db.scalar(statement)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Project team appointment not found.")
    return appointment


def _audit(db, auth, request, appointment, action, details):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=appointment.company_id,
        action=action,
        entity_type="project_team_appointment",
        entity_id=appointment.id,
        details=details,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


def _overlaps(existing, start_date: date, end_date: date | None) -> bool:
    proposed_end = end_date or date.max
    existing_end = existing.end_date or date.max
    return existing.start_date <= proposed_end and existing_end >= start_date


@router.get("", response_model=list[ProjectTeamAppointmentRead])
def list_project_team_appointments(
    company_id: UUID,
    project_id: UUID,
    as_of: date | None = None,
    include_history: bool = False,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "project_teams.read"
    )
    _get_project(db, company_id, project_id)

    statement = select(ProjectTeamAppointment).where(
        ProjectTeamAppointment.company_id == company_id,
        ProjectTeamAppointment.project_id == project_id,
    )
    if not include_history:
        target_date = as_of or date.today()
        statement = statement.where(
            ProjectTeamAppointment.start_date <= target_date,
            or_(
                ProjectTeamAppointment.end_date.is_(None),
                ProjectTeamAppointment.end_date >= target_date,
            ),
        )

    return db.scalars(
        statement.order_by(
            ProjectTeamAppointment.responsibility,
            ProjectTeamAppointment.start_date.desc(),
            ProjectTeamAppointment.id,
        )
    ).all()


@router.post(
    "",
    response_model=ProjectTeamAppointmentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_project_team_appointment(
    company_id: UUID,
    project_id: UUID,
    payload: ProjectTeamAppointmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "project_teams.manage"
    )
    project = _get_project(db, company_id, project_id, lock=True)
    if not project.is_active:
        raise HTTPException(
            status_code=409, detail="An inactive project cannot receive a new appointment."
        )
    if (
        project.status == "in_progress"
        and payload.responsibility == "team_leader"
        and payload.start_date <= date.today()
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "The active Team Leader cannot be replaced while the project is In progress. "
                "Suspend the project before changing its Team Leader."
            ),
        )

    employee = db.scalar(
        select(Employee).where(
            Employee.id == payload.employee_id,
            Employee.company_id == company_id,
        ).with_for_update()
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found.")
    require_employee_employment_interval(
        db,
        employee,
        payload.start_date,
        payload.end_date,
        detail="The project-team appointment dates must fall within the employee's recorded employment period.",
    )

    existing = db.scalars(
        select(ProjectTeamAppointment).where(
            ProjectTeamAppointment.company_id == company_id,
            ProjectTeamAppointment.project_id == project_id,
            ProjectTeamAppointment.responsibility == payload.responsibility,
        ).with_for_update()
    ).all()
    if any(_overlaps(item, payload.start_date, payload.end_date) for item in existing):
        raise HTTPException(
            status_code=409,
            detail="This project already has an overlapping appointment for that responsibility.",
        )
    if (
        project.status == "in_progress"
        and payload.responsibility == "team_leader"
        and payload.start_date > date.today()
        and payload.end_date is not None
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "A future Team Leader appointment for an In progress project "
                "must remain open-ended until a successor is recorded."
            ),
        )
    if (
        project.status == "in_progress"
        and payload.responsibility == "team_leader"
        and payload.start_date > date.today()
        and not any(
            item.end_date is not None
            and item.end_date + timedelta(days=1) == payload.start_date
            for item in existing
        )
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "A future Team Leader appointment must continue directly from an "
                "existing appointment. Suspend the project before making a non-contiguous change."
            ),
        )

    appointment = ProjectTeamAppointment(
        company_id=company_id,
        project_id=project_id,
        employee_id=employee.id,
        responsibility=payload.responsibility,
        start_date=payload.start_date,
        end_date=payload.end_date,
        assigned_by_user_id=auth.user.id,
        scope_of_responsibility=payload.scope_of_responsibility,
        notes=payload.notes,
    )
    db.add(appointment)

    try:
        db.flush()
        record_project_relationship_sync_event(
            db,
            record=appointment,
            entity_type="project_team_appointment",
            actor_user_id=auth.user.id,
            operation_type="create",
        )
        _audit(
            db, auth, request, appointment, "project_team_appointment.created",
            {
                "project_id": str(project_id),
                "employee_id": str(employee.id),
                "responsibility": appointment.responsibility,
                "start_date": appointment.start_date.isoformat(),
                "end_date": appointment.end_date.isoformat() if appointment.end_date else None,
            },
        )
        db.commit()
        db.refresh(appointment)
        return appointment
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The appointment references invalid or incompatible records.",
        )
    except Exception:
        db.rollback()
        raise


@router.post(
    "/{appointment_id}/end",
    response_model=ProjectTeamAppointmentRead,
)
def end_project_team_appointment(
    company_id: UUID,
    project_id: UUID,
    appointment_id: UUID,
    payload: ProjectTeamAppointmentEnd,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "project_teams.manage"
    )
    project = _get_project(db, company_id, project_id, lock=True)
    appointment = _get_appointment(
        db, company_id, project_id, appointment_id
    )
    employee = db.scalar(
        select(Employee).where(
            Employee.id == appointment.employee_id,
            Employee.company_id == company_id,
        ).with_for_update()
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="Appointment employee not found.")
    appointment = _get_appointment(
        db, company_id, project_id, appointment_id, lock=True
    )
    require_employee_employment_interval(
        db,
        employee,
        appointment.start_date,
        payload.end_date,
        detail="The appointment end date must fall within the employee's recorded employment period.",
    )
    if appointment.end_date is not None:
        raise HTTPException(status_code=409, detail="This appointment has already ended.")
    if payload.end_date < appointment.start_date:
        raise HTTPException(
            status_code=422, detail="End date cannot be before the appointment start date."
        )
    if (
        project.status == "in_progress"
        and appointment.responsibility == "team_leader"
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "Team Leader appointments cannot be changed while the project is In progress. "
                "Suspend the project before changing its Team Leader; a controlled "
                "handover operation has not yet been implemented."
            ),
        )

    other_appointments = db.scalars(
        select(ProjectTeamAppointment).where(
            ProjectTeamAppointment.company_id == company_id,
            ProjectTeamAppointment.project_id == project_id,
            ProjectTeamAppointment.responsibility == appointment.responsibility,
            ProjectTeamAppointment.id != appointment.id,
        ).with_for_update()
    ).all()
    if any(_overlaps(item, appointment.start_date, payload.end_date) for item in other_appointments):
        raise HTTPException(
            status_code=409,
            detail="The end date would overlap another appointment for this responsibility.",
        )

    appointment.end_date = payload.end_date
    try:
        db.flush()
        record_project_relationship_sync_event(
            db,
            record=appointment,
            entity_type="project_team_appointment",
            actor_user_id=auth.user.id,
            operation_type="update",
            changed_fields={"end_date"},
        )
        _audit(
            db, auth, request, appointment, "project_team_appointment.ended",
            {"end_date": payload.end_date.isoformat()},
        )
        db.commit()
        db.refresh(appointment)
        return appointment
    except Exception:
        db.rollback()
        raise
