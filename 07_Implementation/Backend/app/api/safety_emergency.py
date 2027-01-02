from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import SafetyEmergencyContact
from app.schemas.safety_emergency import (
    SafetyEmergencyContactCreate,
    SafetyEmergencyContactRead,
    SafetyEmergencyContactVerification,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.safety_event_time import require_safety_event_time_not_future
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/emergency-contacts",
    tags=["Safety Emergency Information"],
)


@router.get("", response_model=list[SafetyEmergencyContactRead])
def list_emergency_contacts(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return list(db.scalars(
        select(SafetyEmergencyContact)
        .where(SafetyEmergencyContact.company_id == company_id)
        .order_by(SafetyEmergencyContact.contact_type, SafetyEmergencyContact.contact_name, SafetyEmergencyContact.id)
    ).all())


@router.post("", response_model=SafetyEmergencyContactRead, status_code=status.HTTP_201_CREATED)
def create_emergency_contact(
    company_id: UUID,
    payload: SafetyEmergencyContactCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    record = SafetyEmergencyContact(
        company_id=company_id,
        **payload.model_dump(),
        created_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety.emergency_contact.created",
        entity_type="safety_emergency_contact", entity_id=record.id,
        details={"contact_type": record.contact_type, "verification_status": "unverified"},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Emergency contact could not be recorded.")
    except Exception:
        db.rollback()
        raise


@router.post("/{contact_id}/verify", response_model=SafetyEmergencyContactRead)
def verify_emergency_contact(
    company_id: UUID,
    contact_id: UUID,
    payload: SafetyEmergencyContactVerification,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.verified_at, label="Emergency contact verification timestamp"
    )
    record = db.scalar(select(SafetyEmergencyContact).where(
        SafetyEmergencyContact.id == contact_id,
        SafetyEmergencyContact.company_id == company_id,
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=404, detail="Emergency contact not found.")
    record.verification_status = "verified"
    record.verified_at = payload.verified_at
    record.verified_by_user_id = auth.user.id
    record.verification_evidence = payload.verification_evidence
    record.review_due_date = payload.review_due_date
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety.emergency_contact.verified",
        entity_type="safety_emergency_contact", entity_id=record.id,
        details={"verified_at": payload.verified_at.isoformat(), "review_due_date": payload.review_due_date.isoformat() if payload.review_due_date else None},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise
