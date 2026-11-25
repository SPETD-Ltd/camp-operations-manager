from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import AuditLog
from app.schemas.audit import AuditLogPage
from app.security import CurrentAuth, get_current_auth


router = APIRouter(tags=["Audit History"])


@router.get(
    "/companies/{company_id}/audit-logs",
    response_model=AuditLogPage,
)
def list_company_audit_logs(
    company_id: UUID,
    action: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    entity_type: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    actor_user_id: UUID | None = None,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "audit.read")

    if start_at is not None and start_at.tzinfo is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="start_at must include a timezone.",
        )
    if end_at is not None and end_at.tzinfo is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="end_at must include a timezone.",
        )
    if start_at is not None and end_at is not None and start_at > end_at:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="start_at must not be later than end_at.",
        )

    filters = [AuditLog.company_id == company_id]

    if action is not None:
        filters.append(AuditLog.action == action)
    if entity_type is not None:
        filters.append(AuditLog.entity_type == entity_type)
    if actor_user_id is not None:
        filters.append(AuditLog.actor_user_id == actor_user_id)
    if start_at is not None:
        filters.append(AuditLog.created_at >= start_at)
    if end_at is not None:
        filters.append(AuditLog.created_at <= end_at)

    total = db.scalar(
        select(func.count()).select_from(AuditLog).where(*filters)
    ) or 0

    statement = (
        select(AuditLog)
        .where(*filters)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(limit)
        .offset(offset)
    )

    return AuditLogPage(
        items=db.scalars(statement).all(),
        total=total,
        limit=limit,
        offset=offset,
    )
