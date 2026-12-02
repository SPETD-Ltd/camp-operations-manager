from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.authorization import require_project_permission
from app.database import get_db
from app.models import Project, ProjectPriorityHistory
from app.schemas.project_priority import (
    ProjectPriorityChange,
    ProjectPriorityHistoryRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.sync_events import record_project_sync_event
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/projects/{project_id}",
    tags=["Project Priority"],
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
    "/priority-history",
    response_model=list[ProjectPriorityHistoryRead],
)
def list_project_priority_history(
    company_id: UUID,
    project_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "projects.read"
    )
    _get_project(db, company_id, project_id)
    return db.scalars(
        select(ProjectPriorityHistory)
        .where(
            ProjectPriorityHistory.company_id == company_id,
            ProjectPriorityHistory.project_id == project_id,
        )
        .order_by(
            ProjectPriorityHistory.effective_at,
            ProjectPriorityHistory.created_at,
            ProjectPriorityHistory.id,
        )
    ).all()


@router.post(
    "/priority",
    response_model=ProjectPriorityHistoryRead,
    status_code=201,
)
def change_project_priority(
    company_id: UUID,
    project_id: UUID,
    payload: ProjectPriorityChange,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "projects.manage"
    )
    project = _get_project(db, company_id, project_id, lock=True)
    if not project.is_active or project.status in {"completed", "abandoned"}:
        raise HTTPException(
            status_code=409,
            detail="Priority cannot be changed for an inactive, completed or abandoned project.",
        )
    if payload.new_priority == project.priority:
        raise HTTPException(
            status_code=409,
            detail="The project already has this priority.",
        )

    effective_at = payload.effective_at or datetime.now(timezone.utc)
    now = datetime.now(timezone.utc)
    if effective_at > now:
        raise HTTPException(
            status_code=422,
            detail="A project priority change cannot be effective in the future.",
        )

    latest = db.scalar(
        select(ProjectPriorityHistory)
        .where(
            ProjectPriorityHistory.company_id == company_id,
            ProjectPriorityHistory.project_id == project_id,
        )
        .order_by(
            ProjectPriorityHistory.effective_at.desc(),
            ProjectPriorityHistory.created_at.desc(),
            ProjectPriorityHistory.id.desc(),
        )
        .limit(1)
        .with_for_update()
    )
    if latest is not None and effective_at <= latest.effective_at:
        raise HTTPException(
            status_code=409,
            detail="The effective time must be later than the latest recorded priority change.",
        )

    previous_priority = project.priority
    project.priority = payload.new_priority
    history = ProjectPriorityHistory(
        company_id=company_id,
        project_id=project_id,
        previous_priority=previous_priority,
        new_priority=payload.new_priority,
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
            changed_fields={"priority"},
        )
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=company_id,
            action="project.priority_changed",
            entity_type="project",
            entity_id=project.id,
            details={
                "previous_priority": previous_priority,
                "new_priority": payload.new_priority,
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
