from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.authorization import require_project_permission
from app.database import get_db
from app.models import Project, ProjectManagementDecision
from app.schemas.project_decision import (
    ProjectManagementDecisionCreate,
    ProjectManagementDecisionRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/projects/{project_id}/decisions",
    tags=["Project Management Decisions"],
)


def _get_project(db: Session, company_id: UUID, project_id: UUID):
    project = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.company_id == company_id,
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@router.get("", response_model=list[ProjectManagementDecisionRead])
def list_project_management_decisions(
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
        select(ProjectManagementDecision)
        .where(
            ProjectManagementDecision.company_id == company_id,
            ProjectManagementDecision.project_id == project_id,
        )
        .order_by(
            ProjectManagementDecision.decision_date,
            ProjectManagementDecision.created_at,
            ProjectManagementDecision.id,
        )
    ).all()


@router.post("", response_model=ProjectManagementDecisionRead, status_code=201)
def record_project_management_decision(
    company_id: UUID,
    project_id: UUID,
    payload: ProjectManagementDecisionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(
        db, auth, company_id, project_id, "projects.manage"
    )
    _get_project(db, company_id, project_id)

    decision = ProjectManagementDecision(
        company_id=company_id,
        project_id=project_id,
        decision_category=payload.decision_category,
        decision_date=datetime.now(timezone.utc),
        effective_at=payload.effective_at,
        decision_maker_user_id=auth.user.id,
        matter_considered=payload.matter_considered,
        decision_outcome=payload.decision_outcome,
        reason=payload.reason,
        related_record_type=payload.related_record_type,
        related_record_id=payload.related_record_id,
        supporting_record_references=payload.supporting_record_references,
    )
    db.add(decision)

    try:
        db.flush()
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=company_id,
            action="project.management_decision_recorded",
            entity_type="project_management_decision",
            entity_id=decision.id,
            details={
                "project_id": str(project_id),
                "decision_category": decision.decision_category,
                "decision_date": decision.decision_date.isoformat(),
                "effective_at": (
                    decision.effective_at.isoformat()
                    if decision.effective_at is not None
                    else None
                ),
                "related_record_type": decision.related_record_type,
                "related_record_id": (
                    str(decision.related_record_id)
                    if decision.related_record_id is not None
                    else None
                ),
            },
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(decision)
        return decision
    except Exception:
        db.rollback()
        raise
