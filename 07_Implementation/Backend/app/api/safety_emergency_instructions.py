from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import SafetyEmergencyInstruction, SafetyEmergencyInstructionEvent
from app.schemas.safety_emergency import (
    SafetyEmergencyInstructionCreate,
    SafetyEmergencyInstructionEventCreate,
    SafetyEmergencyInstructionEventRead,
    SafetyEmergencyInstructionRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.safety_event_time import require_safety_event_time_not_future
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/emergency-instructions",
    tags=["Safety Emergency Information"],
)


@router.get("", response_model=list[SafetyEmergencyInstructionRead])
def list_emergency_instructions(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return list(db.scalars(
        select(SafetyEmergencyInstruction)
        .where(SafetyEmergencyInstruction.company_id == company_id)
        .order_by(SafetyEmergencyInstruction.issued_at.desc(), SafetyEmergencyInstruction.id)
    ).all())


@router.post("", response_model=SafetyEmergencyInstructionRead, status_code=status.HTTP_201_CREATED)
def issue_emergency_instruction(
    company_id: UUID,
    payload: SafetyEmergencyInstructionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.issued_at, label="Emergency instruction issue timestamp"
    )
    record = SafetyEmergencyInstruction(
        company_id=company_id,
        **payload.model_dump(),
        issued_by_user_id=auth.user.id,
        status="active",
    )
    db.add(record)
    try:
        db.flush()
        record_audit_event(
            db, actor_user_id=auth.user.id, company_id=company_id,
            action="safety.emergency_instruction.issued",
            entity_type="safety_emergency_instruction", entity_id=record.id,
            details={
                "emergency_type": record.emergency_type,
                "affected_scope_type": record.affected_scope_type,
                "affected_scope_description": record.affected_scope_description,
                "issued_at": record.issued_at.isoformat(),
            },
            ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Emergency instruction could not be recorded.")
    except Exception:
        db.rollback()
        raise


@router.get("/{instruction_id}/events", response_model=list[SafetyEmergencyInstructionEventRead])
def list_emergency_instruction_events(
    company_id: UUID,
    instruction_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    instruction = db.scalar(select(SafetyEmergencyInstruction).where(
        SafetyEmergencyInstruction.id == instruction_id,
        SafetyEmergencyInstruction.company_id == company_id,
    ))
    if instruction is None:
        raise HTTPException(status_code=404, detail="Emergency instruction not found.")
    return list(db.scalars(
        select(SafetyEmergencyInstructionEvent)
        .where(
            SafetyEmergencyInstructionEvent.company_id == company_id,
            SafetyEmergencyInstructionEvent.instruction_id == instruction_id,
        )
        .order_by(SafetyEmergencyInstructionEvent.event_at, SafetyEmergencyInstructionEvent.id)
    ).all())


@router.post("/{instruction_id}/events", response_model=SafetyEmergencyInstructionEventRead, status_code=status.HTTP_201_CREATED)
def record_emergency_instruction_event(
    company_id: UUID,
    instruction_id: UUID,
    payload: SafetyEmergencyInstructionEventCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Emergency instruction event timestamp"
    )
    instruction = db.scalar(select(SafetyEmergencyInstruction).where(
        SafetyEmergencyInstruction.id == instruction_id,
        SafetyEmergencyInstruction.company_id == company_id,
    ).with_for_update())
    if instruction is None:
        raise HTTPException(status_code=404, detail="Emergency instruction not found.")
    if instruction.status == "cancelled":
        raise HTTPException(status_code=409, detail="Cancelled emergency instructions cannot receive further events.")
    if payload.event_at < instruction.issued_at:
        raise HTTPException(status_code=422, detail="Instruction event cannot precede its issue timestamp.")
    latest_event_at = db.scalar(select(SafetyEmergencyInstructionEvent.event_at).where(
        SafetyEmergencyInstructionEvent.company_id == company_id,
        SafetyEmergencyInstructionEvent.instruction_id == instruction_id,
    ).order_by(SafetyEmergencyInstructionEvent.event_at.desc(), SafetyEmergencyInstructionEvent.id.desc()).limit(1))
    if latest_event_at is not None and payload.event_at < latest_event_at:
        raise HTTPException(status_code=422, detail="Instruction event must not precede the latest recorded event.")

    event = SafetyEmergencyInstructionEvent(
        company_id=company_id,
        instruction_id=instruction_id,
        recorded_by_user_id=auth.user.id,
        **payload.model_dump(),
    )
    db.add(event)
    if payload.event_type == "cancelled":
        instruction.status = "cancelled"
        instruction.cancelled_at = payload.event_at
    try:
        db.flush()
        record_audit_event(
            db, actor_user_id=auth.user.id, company_id=company_id,
            action=f"safety.emergency_instruction.{payload.event_type}",
            entity_type="safety_emergency_instruction", entity_id=instruction_id,
            details={
                "event_id": str(event.id),
                "event_at": payload.event_at.isoformat(),
                "recipient_reference": payload.recipient_reference,
                "delivery_status": payload.delivery_status,
                "acknowledgement_status": payload.acknowledgement_status,
                "evidence_reference": payload.evidence_reference,
            },
            ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(event)
        return event
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Emergency instruction event could not be recorded.")
    except Exception:
        db.rollback()
        raise
