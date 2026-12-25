from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import SafetyEmergencyResponseProcedure
from app.schemas.safety_emergency import (
    SafetyEmergencyResponseProcedureApproval,
    SafetyEmergencyResponseProcedureCreate,
    SafetyEmergencyResponseProcedureRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/emergency-response-procedures",
    tags=["Safety Emergency Information"],
)


@router.get("", response_model=list[SafetyEmergencyResponseProcedureRead])
def list_emergency_response_procedures(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return list(db.scalars(
        select(SafetyEmergencyResponseProcedure)
        .where(SafetyEmergencyResponseProcedure.company_id == company_id)
        .order_by(SafetyEmergencyResponseProcedure.procedure_type, SafetyEmergencyResponseProcedure.procedure_name, SafetyEmergencyResponseProcedure.version_number.desc())
    ).all())


@router.post("", response_model=SafetyEmergencyResponseProcedureRead, status_code=status.HTTP_201_CREATED)
def create_emergency_response_procedure(
    company_id: UUID,
    payload: SafetyEmergencyResponseProcedureCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    record = SafetyEmergencyResponseProcedure(
        company_id=company_id,
        **payload.model_dump(),
        approval_status="draft",
        created_by_user_id=auth.user.id,
    )
    db.add(record)
    try:
        db.flush()
        record_audit_event(
            db, actor_user_id=auth.user.id, company_id=company_id,
            action="safety.emergency_response_procedure.created",
            entity_type="safety_emergency_response_procedure", entity_id=record.id,
            details={"procedure_type": record.procedure_type, "version_number": record.version_number, "approval_status": "draft"},
            ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Emergency response procedure version already exists or is invalid.")
    except Exception:
        db.rollback()
        raise


@router.post("/{procedure_id}/approve", response_model=SafetyEmergencyResponseProcedureRead)
def approve_emergency_response_procedure(
    company_id: UUID,
    procedure_id: UUID,
    payload: SafetyEmergencyResponseProcedureApproval,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    record = db.scalar(select(SafetyEmergencyResponseProcedure).where(
        SafetyEmergencyResponseProcedure.id == procedure_id,
        SafetyEmergencyResponseProcedure.company_id == company_id,
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=404, detail="Emergency response procedure not found.")
    if record.approval_status not in {"draft", "unverified", "review_required"}:
        raise HTTPException(status_code=409, detail="Only draft or review-required procedures can be approved.")
    if payload.effective_from and payload.review_due_date and payload.review_due_date < payload.effective_from:
        raise HTTPException(status_code=422, detail="Review date cannot precede the effective date.")
    record.approval_status = "approved"
    record.approved_at = payload.approved_at
    record.approved_by_user_id = auth.user.id
    record.approval_evidence = payload.approval_evidence
    record.approval_reference = payload.approval_reference
    if payload.effective_from is not None:
        record.effective_from = payload.effective_from
    if payload.review_due_date is not None:
        record.review_due_date = payload.review_due_date
    try:
        record_audit_event(
            db, actor_user_id=auth.user.id, company_id=company_id,
            action="safety.emergency_response_procedure.approved",
            entity_type="safety_emergency_response_procedure", entity_id=record.id,
            details={"approved_at": payload.approved_at.isoformat(), "approval_reference": payload.approval_reference, "version_number": record.version_number},
            ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise
