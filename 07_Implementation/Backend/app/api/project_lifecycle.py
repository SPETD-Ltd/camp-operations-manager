from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.authorization import require_project_permission
from app.database import get_db
from app.models import Project, ProjectStatusHistory, ProjectTeamAppointment
from app.schemas.project_lifecycle import (
    ProjectStatusChange,
    ProjectStatusHistoryRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.sync_events import record_project_sync_event
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/projects/{project_id}",
    tags=["Project Lifecycle"],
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


@router.get(
    "/status-history",
    response_model=list[ProjectStatusHistoryRead],
)
def list_project_status_history(
    company_id: UUID,
    project_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "projects.read"
    )
    _get_project(db, company_id, project_id)
    statement = (
        select(ProjectStatusHistory)
        .where(
            ProjectStatusHistory.company_id == company_id,
            ProjectStatusHistory.project_id == project_id,
        )
        .order_by(
            ProjectStatusHistory.effective_at,
            ProjectStatusHistory.created_at,
            ProjectStatusHistory.id,
        )
    )
    return db.scalars(statement).all()


@router.post(
    "/status",
    response_model=ProjectStatusHistoryRead,
    status_code=201,
)
def change_project_status(
    company_id: UUID,
    project_id: UUID,
    payload: ProjectStatusChange,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "projects.manage"
    )
    project = _get_project(db, company_id, project_id, lock=True)

    if not project.is_active:
        raise HTTPException(
            status_code=409,
            detail="An inactive project cannot change lifecycle status.",
        )
    if payload.new_status == project.status:
        raise HTTPException(
            status_code=409,
            detail="The project already has this lifecycle status.",
        )

    # Keep lifecycle transitions deliberate. Completion remains blocked until
    # the project completion report, management verification and closeout
    # workflow are implemented; a task-level completion is not enough.
    allowed_transitions = {
        "planned": {"in_progress", "abandoned"},
        "in_progress": {"suspended", "abandoned"},
        "suspended": {"in_progress", "abandoned"},
        "completed": {"in_progress"},
        "abandoned": set(),
    }
    if payload.new_status == "completed":
        raise HTTPException(
            status_code=409,
            detail=(
                "Project completion is not available until the project completion "
                "report, management verification and closeout workflow are implemented."
            ),
        )
    if payload.new_status not in allowed_transitions.get(project.status, set()):
        raise HTTPException(
            status_code=409,
            detail=f"The project cannot move from {project.status} to {payload.new_status}.",
        )

    effective_at = payload.effective_at or datetime.now(timezone.utc)
    now = datetime.now(timezone.utc)
    if effective_at > now:
        raise HTTPException(
            status_code=422,
            detail="A project status change cannot be effective in the future.",
        )

    latest = db.scalar(
        select(ProjectStatusHistory)
        .where(
            ProjectStatusHistory.company_id == company_id,
            ProjectStatusHistory.project_id == project_id,
        )
        .order_by(
            ProjectStatusHistory.effective_at.desc(),
            ProjectStatusHistory.created_at.desc(),
            ProjectStatusHistory.id.desc(),
        )
        .limit(1)
        .with_for_update()
    )
    if latest is not None and effective_at <= latest.effective_at:
        raise HTTPException(
            status_code=409,
            detail="The effective time must be later than the latest recorded project status change.",
        )

    if payload.new_status == "in_progress":
        # Project appointments use the operating site's local calendar date.
        # Convert the UTC-aware effective timestamp to the server's configured
        # local timezone (currently Pacific/Guadalcanal) before checking coverage.
        target_date = effective_at.astimezone().date()
        leaders = db.scalars(
            select(ProjectTeamAppointment)
            .where(
                ProjectTeamAppointment.company_id == company_id,
                ProjectTeamAppointment.project_id == project_id,
                ProjectTeamAppointment.responsibility == "team_leader",
            )
            .order_by(
                ProjectTeamAppointment.start_date,
                ProjectTeamAppointment.id,
            )
        ).all()
        covering = [
            item for item in leaders
            if item.start_date <= target_date
            and (item.end_date is None or item.end_date >= target_date)
        ]
        if not covering:
            raise HTTPException(
                status_code=409,
                detail="A project must have a designated Team Leader before it can move to In progress.",
            )

        # Follow the dated appointment chain. An active project must not be
        # knowingly left without a Team Leader when a finite appointment ends.
        current_leader = covering[0]
        while current_leader.end_date is not None:
            next_start = current_leader.end_date + timedelta(days=1)
            successor = next(
                (item for item in leaders if item.start_date == next_start),
                None,
            )
            if successor is None:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "The Team Leader appointment does not provide continuous "
                        "coverage. Extend it or record a directly succeeding appointment."
                    ),
                )
            current_leader = successor

    previous_status = project.status
    project.status = payload.new_status
    history = ProjectStatusHistory(
        company_id=company_id,
        project_id=project_id,
        previous_status=previous_status,
        new_status=payload.new_status,
        effective_at=effective_at,
        changed_by_user_id=auth.user.id,
        reason=payload.reason,
    )
    db.add(history)

    try:
        db.flush()
        record_project_sync_event(
            db,
            project=project,
            actor_user_id=auth.user.id,
            operation_type="update",
            changed_fields={"status"},
        )
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=company_id,
            action="project.status_changed",
            entity_type="project",
            entity_id=project.id,
            details={
                "previous_status": previous_status,
                "new_status": payload.new_status,
                "effective_at": effective_at.isoformat(),
                "reason": payload.reason,
            },
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(history)
        return history
    except Exception:
        db.rollback()
        raise
