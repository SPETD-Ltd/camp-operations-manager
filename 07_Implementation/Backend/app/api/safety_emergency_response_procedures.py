from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import SafetyEmergencyResponseProcedure, SafetyEmergencyResponseProcedureSupersession
from app.models.audit import AuditLog
from app.schemas.safety_emergency import (
    SafetyEmergencyResponseProcedureApproval,
    SafetyEmergencyResponseProcedureCreate,
    SafetyEmergencyResponseProcedureRead,
    SafetyEmergencyResponseProcedureReviewRequired,
    SafetyEmergencyResponseProcedureRetirement,
    SafetyEmergencyResponseProcedureStatusRead,
    SafetyEmergencyResponseProcedureSupersessionCreate,
    SafetyEmergencyResponseProcedureSupersessionRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.safety_event_time import require_safety_event_time_not_future
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/emergency-response-procedures",
    tags=["Safety Emergency Information"],
)


@router.get("/status", response_model=list[SafetyEmergencyResponseProcedureStatusRead])
def list_emergency_response_procedure_status(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    as_of_date = date.today()
    records = db.scalars(
        select(SafetyEmergencyResponseProcedure)
        .where(SafetyEmergencyResponseProcedure.company_id == company_id)
        .order_by(
            SafetyEmergencyResponseProcedure.procedure_type,
            SafetyEmergencyResponseProcedure.procedure_name,
            SafetyEmergencyResponseProcedure.version_number.desc(),
        )
    ).all()
    result = []
    for record in records:
        if record.approval_status == "draft":
            currency = "draft"
        elif record.approval_status == "unverified":
            currency = "unverified"
        elif record.approval_status == "retired":
            currency = "retired"
        elif record.approval_status == "review_required":
            currency = "review_required"
        elif record.effective_from is not None and record.effective_from > as_of_date:
            currency = "not_yet_effective"
        elif record.review_due_date is None:
            currency = "review_date_unspecified"
        elif record.review_due_date < as_of_date:
            currency = "review_overdue"
        elif record.review_due_date == as_of_date:
            currency = "review_due"
        elif record.effective_from is None:
            currency = "effective_date_unspecified"
        else:
            currency = "approved_within_recorded_dates"
        result.append({
            "id": record.id,
            "company_id": record.company_id,
            "procedure_type": record.procedure_type,
            "procedure_name": record.procedure_name,
            "version_number": record.version_number,
            "approval_status": record.approval_status,
            "procedure_currency": currency,
            "as_of_date": as_of_date,
            "effective_from": record.effective_from,
            "review_due_date": record.review_due_date,
        })
    return result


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


@router.post("/{procedure_id}/require-review", response_model=SafetyEmergencyResponseProcedureRead)
def require_emergency_response_procedure_review(
    company_id: UUID,
    procedure_id: UUID,
    payload: SafetyEmergencyResponseProcedureReviewRequired,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.review_required_at, label="Emergency-response procedure review timestamp"
    )
    record = db.scalar(select(SafetyEmergencyResponseProcedure).where(
        SafetyEmergencyResponseProcedure.id == procedure_id,
        SafetyEmergencyResponseProcedure.company_id == company_id,
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=404, detail="Emergency response procedure not found.")
    if record.approval_status != "approved":
        raise HTTPException(status_code=409, detail="Only currently approved procedures can be marked as requiring review.")
    record.approval_status = "review_required"
    try:
        record_audit_event(
            db, actor_user_id=auth.user.id, company_id=company_id,
            action="safety.emergency_response_procedure.review_required",
            entity_type="safety_emergency_response_procedure", entity_id=record.id,
            details={
                "review_required_at": payload.review_required_at.isoformat(),
                "reason": payload.reason,
                "evidence": payload.evidence,
                "reference": payload.reference,
                "version_number": record.version_number,
            },
            ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise



@router.post("/{procedure_id}/retire", response_model=SafetyEmergencyResponseProcedureRead)
def retire_emergency_response_procedure(
    company_id: UUID,
    procedure_id: UUID,
    payload: SafetyEmergencyResponseProcedureRetirement,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.retired_at, label="Emergency-response procedure retirement timestamp"
    )
    record = db.scalar(select(SafetyEmergencyResponseProcedure).where(
        SafetyEmergencyResponseProcedure.id == procedure_id,
        SafetyEmergencyResponseProcedure.company_id == company_id,
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=404, detail="Emergency response procedure not found.")
    if record.approval_status not in {"approved", "review_required"}:
        raise HTTPException(status_code=409, detail="Only approved or review-required procedures can be retired.")
    previous_approval_status = record.approval_status
    record.approval_status = "retired"
    try:
        record_audit_event(
            db, actor_user_id=auth.user.id, company_id=company_id,
            action="safety.emergency_response_procedure.retired",
            entity_type="safety_emergency_response_procedure", entity_id=record.id,
            details={
                "retired_at": payload.retired_at.isoformat(),
                "reason": payload.reason,
                "evidence": payload.evidence,
                "reference": payload.reference,
                "version_number": record.version_number,
                "previous_approval_status": previous_approval_status,
            },
            ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise




@router.post("/{procedure_id}/supersede", response_model=SafetyEmergencyResponseProcedureSupersessionRead, status_code=status.HTTP_201_CREATED)
def supersede_emergency_response_procedure(
    company_id: UUID,
    procedure_id: UUID,
    payload: SafetyEmergencyResponseProcedureSupersessionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.superseded_at, label="Emergency-response procedure supersession timestamp"
    )
    old_record = db.scalar(select(SafetyEmergencyResponseProcedure).where(
        SafetyEmergencyResponseProcedure.id == procedure_id,
        SafetyEmergencyResponseProcedure.company_id == company_id,
    ).with_for_update())
    if old_record is None:
        raise HTTPException(status_code=404, detail="Emergency response procedure to supersede not found.")
    replacement = db.scalar(select(SafetyEmergencyResponseProcedure).where(
        SafetyEmergencyResponseProcedure.id == payload.replacement_procedure_id,
        SafetyEmergencyResponseProcedure.company_id == company_id,
    ).with_for_update())
    if replacement is None:
        raise HTTPException(status_code=404, detail="Replacement emergency response procedure not found in this company.")
    if old_record.approval_status not in {"approved", "review_required"}:
        raise HTTPException(status_code=409, detail="Only an approved or review-required procedure can be superseded.")
    if replacement.approval_status != "approved":
        raise HTTPException(status_code=409, detail="The replacement procedure must be separately approved before supersession.")
    if (
        replacement.procedure_type != old_record.procedure_type
        or replacement.procedure_name != old_record.procedure_name
        or replacement.version_number <= old_record.version_number
    ):
        raise HTTPException(status_code=409, detail="The replacement must be a higher version in the same company procedure series.")
    if replacement.approved_at is None or payload.superseded_at < replacement.approved_at:
        raise HTTPException(status_code=422, detail="Supersession cannot precede the replacement procedure's approval.")
    if old_record.approved_at is not None and payload.superseded_at < old_record.approved_at:
        raise HTTPException(status_code=422, detail="Supersession cannot precede the prior procedure's approval.")
    if replacement.effective_from is not None and payload.superseded_at.date() < replacement.effective_from:
        raise HTTPException(status_code=409, detail="The replacement procedure is not yet effective on the supersession date.")

    record = SafetyEmergencyResponseProcedureSupersession(
        company_id=company_id,
        superseded_procedure_id=old_record.id,
        replacement_procedure_id=replacement.id,
        reason=payload.reason,
        evidence=payload.evidence,
        reference=payload.reference,
        superseded_at=payload.superseded_at,
        superseded_by_user_id=auth.user.id,
    )
    previous_status = old_record.approval_status
    old_record.approval_status = "retired"
    db.add(record)
    try:
        db.flush()
        record_audit_event(
            db, actor_user_id=auth.user.id, company_id=company_id,
            action="safety.emergency_response_procedure.superseded",
            entity_type="safety_emergency_response_procedure", entity_id=old_record.id,
            details={
                "superseded_at": payload.superseded_at.isoformat(),
                "replacement_procedure_id": str(replacement.id),
                "replacement_version_number": replacement.version_number,
                "previous_approval_status": previous_status,
                "reason": payload.reason,
                "evidence": payload.evidence,
                "reference": payload.reference,
            },
            ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A procedure version can be superseded or used as a replacement only once.")
    except Exception:
        db.rollback()
        raise


@router.get("/{procedure_id}/supersession-history", response_model=list[SafetyEmergencyResponseProcedureSupersessionRead])
def list_emergency_response_procedure_supersession_history(
    company_id: UUID,
    procedure_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    procedure = db.scalar(select(SafetyEmergencyResponseProcedure).where(
        SafetyEmergencyResponseProcedure.id == procedure_id,
        SafetyEmergencyResponseProcedure.company_id == company_id,
    ))
    if procedure is None:
        raise HTTPException(status_code=404, detail="Emergency response procedure not found.")
    return list(db.scalars(
        select(SafetyEmergencyResponseProcedureSupersession)
        .where(
            SafetyEmergencyResponseProcedureSupersession.company_id == company_id,
            or_(
                SafetyEmergencyResponseProcedureSupersession.superseded_procedure_id == procedure_id,
                SafetyEmergencyResponseProcedureSupersession.replacement_procedure_id == procedure_id,
            ),
        )
        .order_by(SafetyEmergencyResponseProcedureSupersession.superseded_at, SafetyEmergencyResponseProcedureSupersession.id)
    ).all())

@router.get("/{procedure_id}/lifecycle-history")
def list_emergency_response_procedure_lifecycle_history(
    company_id: UUID,
    procedure_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    record = db.scalar(select(SafetyEmergencyResponseProcedure).where(
        SafetyEmergencyResponseProcedure.id == procedure_id,
        SafetyEmergencyResponseProcedure.company_id == company_id,
    ))
    if record is None:
        raise HTTPException(status_code=404, detail="Emergency response procedure not found.")
    lifecycle_actions = (
        "safety.emergency_response_procedure.created",
        "safety.emergency_response_procedure.approved",
        "safety.emergency_response_procedure.review_required",
        "safety.emergency_response_procedure.retired",
        "safety.emergency_response_procedure.superseded",
    )
    events = db.scalars(
        select(AuditLog)
        .where(
            AuditLog.company_id == company_id,
            AuditLog.entity_type == "safety_emergency_response_procedure",
            AuditLog.entity_id == str(procedure_id),
            AuditLog.action.in_(lifecycle_actions),
        )
        .order_by(AuditLog.created_at, AuditLog.id)
    ).all()
    return [{
        "event_id": event.id,
        "event_type": event.action,
        "recorded_at": event.created_at,
        "recorded_by_user_id": event.actor_user_id,
        "details": event.details or {},
    } for event in events]


@router.get("/{procedure_id}/approval-history")
def list_emergency_response_procedure_approval_history(
    company_id: UUID,
    procedure_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    record = db.scalar(select(SafetyEmergencyResponseProcedure).where(
        SafetyEmergencyResponseProcedure.id == procedure_id,
        SafetyEmergencyResponseProcedure.company_id == company_id,
    ))
    if record is None:
        raise HTTPException(status_code=404, detail="Emergency response procedure not found.")
    events = db.scalars(
        select(AuditLog)
        .where(
            AuditLog.company_id == company_id,
            AuditLog.entity_type == "safety_emergency_response_procedure",
            AuditLog.entity_id == str(procedure_id),
            AuditLog.action == "safety.emergency_response_procedure.approved",
        )
        .order_by(AuditLog.created_at, AuditLog.id)
    ).all()
    return [{
        "event_id": event.id,
        "recorded_at": event.created_at,
        "approved_by_user_id": event.actor_user_id,
        "details": event.details or {},
    } for event in events]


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
    require_safety_event_time_not_future(
        payload.approved_at, label="Emergency-response procedure approval timestamp"
    )
    record = db.scalar(select(SafetyEmergencyResponseProcedure).where(
        SafetyEmergencyResponseProcedure.id == procedure_id,
        SafetyEmergencyResponseProcedure.company_id == company_id,
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=404, detail="Emergency response procedure not found.")
    if record.approval_status not in {"draft", "unverified", "review_required"}:
        raise HTTPException(status_code=409, detail="Only draft or review-required procedures can be approved.")
    previous_approval = None
    if record.approval_status == "review_required":
        previous_approval = {
            "approved_at": record.approved_at.isoformat() if record.approved_at else None,
            "approved_by_user_id": str(record.approved_by_user_id) if record.approved_by_user_id else None,
            "approval_evidence": record.approval_evidence,
            "approval_reference": record.approval_reference,
            "effective_from": record.effective_from.isoformat() if record.effective_from else None,
            "review_due_date": record.review_due_date.isoformat() if record.review_due_date else None,
        }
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
            details={
                "approved_at": payload.approved_at.isoformat(),
                "approved_by_user_id": str(auth.user.id),
                "approval_evidence": payload.approval_evidence,
                "approval_reference": payload.approval_reference,
                "effective_from": record.effective_from.isoformat() if record.effective_from else None,
                "review_due_date": record.review_due_date.isoformat() if record.review_due_date else None,
                "version_number": record.version_number,
                "approval_cycle": "reapproval" if previous_approval is not None else "initial",
                "previous_approval": previous_approval,
            },
            ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise
