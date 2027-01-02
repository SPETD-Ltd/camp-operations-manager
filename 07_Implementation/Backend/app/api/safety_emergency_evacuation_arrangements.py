from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models.safety_emergency import SafetyEmergencyEvacuationArrangement, SafetyEmergencyEvacuationArrangementVerificationEvent, SafetyEmergencyEvacuationArrangementSupersession
from app.models.audit import AuditLog
from app.schemas.safety_emergency import (
    SafetyEmergencyEvacuationArrangementCreate,
    SafetyEmergencyEvacuationArrangementRead,
    SafetyEmergencyEvacuationArrangementVerification,
    SafetyEmergencyEvacuationArrangementReviewRequired,
    SafetyEmergencyEvacuationArrangementRetirement,
    SafetyEmergencyEvacuationArrangementStatusRead,
    SafetyEmergencyEvacuationArrangementVerificationEventRead,
    SafetyEmergencyEvacuationArrangementLifecycleEventRead,
    SafetyEmergencyEvacuationArrangementSupersessionCreate,
    SafetyEmergencyEvacuationArrangementSupersessionRead,
    SafetyEmergencyEvacuationArrangementSupersessionStatusRead,
    SafetyEmergencyEvacuationArrangementSupersessionChainRead,
    SafetyEmergencyEvacuationArrangementSupersessionReconciliationRead,
    SafetyEmergencyEvacuationArrangementSupersessionRecordReconciliationRead,
    SafetyEmergencyEvacuationArrangementSupersessionRegisterRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.safety_event_time import require_safety_event_time_not_future
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/emergency-evacuation-arrangements",
    tags=["Safety Emergency Information"],
)


@router.get("", response_model=list[SafetyEmergencyEvacuationArrangementRead])
def list_emergency_evacuation_arrangements(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return list(db.scalars(
        select(SafetyEmergencyEvacuationArrangement)
        .where(SafetyEmergencyEvacuationArrangement.company_id == company_id)
        .order_by(
            SafetyEmergencyEvacuationArrangement.arrangement_type,
            SafetyEmergencyEvacuationArrangement.arrangement_name,
            SafetyEmergencyEvacuationArrangement.id,
        )
    ).all())


@router.post("", response_model=SafetyEmergencyEvacuationArrangementRead, status_code=status.HTTP_201_CREATED)
def create_emergency_evacuation_arrangement(
    company_id: UUID,
    payload: SafetyEmergencyEvacuationArrangementCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    record = SafetyEmergencyEvacuationArrangement(
        company_id=company_id,
        **payload.model_dump(),
        created_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety.emergency_evacuation_arrangement.created",
        entity_type="safety_emergency_evacuation_arrangement", entity_id=record.id,
        details={"arrangement_type": record.arrangement_type, "verification_status": "unverified"},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Emergency evacuation arrangement could not be recorded.")
    except Exception:
        db.rollback()
        raise


@router.get("/{arrangement_id}/lifecycle-history", response_model=list[SafetyEmergencyEvacuationArrangementLifecycleEventRead])
def list_emergency_evacuation_arrangement_lifecycle_history(
    company_id: UUID,
    arrangement_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Return recorded arrangement lifecycle events, not live provider availability."""
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    arrangement = db.scalar(select(SafetyEmergencyEvacuationArrangement.id).where(
        SafetyEmergencyEvacuationArrangement.id == arrangement_id,
        SafetyEmergencyEvacuationArrangement.company_id == company_id,
    ))
    if arrangement is None:
        raise HTTPException(status_code=404, detail="Emergency evacuation arrangement not found.")

    verifications = db.scalars(select(SafetyEmergencyEvacuationArrangementVerificationEvent).where(
        SafetyEmergencyEvacuationArrangementVerificationEvent.company_id == company_id,
        SafetyEmergencyEvacuationArrangementVerificationEvent.arrangement_id == arrangement_id,
    )).all()
    audit_events = db.scalars(select(AuditLog).where(
        AuditLog.company_id == company_id,
        AuditLog.entity_type == "safety_emergency_evacuation_arrangement",
        AuditLog.entity_id == str(arrangement_id),
        AuditLog.action.in_([
            "safety.emergency_evacuation_arrangement.created",
            "safety.emergency_evacuation_arrangement.review_required",
            "safety.emergency_evacuation_arrangement.retired",
            "safety.emergency_evacuation_arrangement.superseded",
        ]),
    )).all()

    timeline = [{
        "id": event.id,
        "event_type": "verified",
        "occurred_at": event.created_at,
        "actor_user_id": event.recorded_by_user_id,
        "details": {
            "verified_at": event.verified_at.isoformat(),
            "verification_evidence": event.verification_evidence,
            "provider_name": event.provider_name,
            "service_or_contract_reference": event.service_or_contract_reference,
            "provider_confirmed_by": event.provider_confirmed_by,
            "provider_confirmation_reference": event.provider_confirmation_reference,
            "activation_instructions": event.activation_instructions,
            "valid_until": event.valid_until.isoformat() if event.valid_until else None,
            "review_due_date": event.review_due_date.isoformat() if event.review_due_date else None,
        },
    } for event in verifications]
    timeline.extend({
        "id": event.id,
        "event_type": event.action.rsplit(".", 1)[-1],
        "occurred_at": event.created_at,
        "actor_user_id": event.actor_user_id,
        "details": event.details or {},
    } for event in audit_events)
    timeline.sort(key=lambda item: (item["occurred_at"], str(item["id"])))
    return timeline


@router.get("/{arrangement_id}/verification-history", response_model=list[SafetyEmergencyEvacuationArrangementVerificationEventRead])
def list_emergency_evacuation_arrangement_verification_history(
    company_id: UUID,
    arrangement_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Return immutable provider-verification snapshots, not live service availability."""
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    arrangement = db.scalar(select(SafetyEmergencyEvacuationArrangement.id).where(
        SafetyEmergencyEvacuationArrangement.id == arrangement_id,
        SafetyEmergencyEvacuationArrangement.company_id == company_id,
    ))
    if arrangement is None:
        raise HTTPException(status_code=404, detail="Emergency evacuation arrangement not found.")
    return list(db.scalars(
        select(SafetyEmergencyEvacuationArrangementVerificationEvent).where(
            SafetyEmergencyEvacuationArrangementVerificationEvent.company_id == company_id,
            SafetyEmergencyEvacuationArrangementVerificationEvent.arrangement_id == arrangement_id,
        ).order_by(
            SafetyEmergencyEvacuationArrangementVerificationEvent.verified_at,
            SafetyEmergencyEvacuationArrangementVerificationEvent.created_at,
            SafetyEmergencyEvacuationArrangementVerificationEvent.id,
        )
    ).all())


@router.post("/{arrangement_id}/review-required", response_model=SafetyEmergencyEvacuationArrangementRead)
def mark_emergency_evacuation_arrangement_review_required(
    company_id: UUID,
    arrangement_id: UUID,
    payload: SafetyEmergencyEvacuationArrangementReviewRequired,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Record an evidence-backed loss of verification currency without erasing prior checks."""
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.event_at, label="Evacuation-arrangement review timestamp"
    )
    record = db.scalar(select(SafetyEmergencyEvacuationArrangement).where(
        SafetyEmergencyEvacuationArrangement.id == arrangement_id,
        SafetyEmergencyEvacuationArrangement.company_id == company_id,
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=404, detail="Emergency evacuation arrangement not found.")
    if record.verification_status != "verified":
        raise HTTPException(status_code=409, detail="Only a currently verified arrangement can be marked review-required.")
    record.verification_status = "review_required"
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety.emergency_evacuation_arrangement.review_required",
        entity_type="safety_emergency_evacuation_arrangement", entity_id=record.id,
        details={
            "event_at": payload.event_at.isoformat(),
            "reason": payload.reason,
            "evidence": payload.evidence,
            "reference": payload.reference,
            "previous_verified_at": record.verified_at.isoformat() if record.verified_at else None,
            "previous_provider_confirmation_reference": record.provider_confirmation_reference,
        },
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.post("/{arrangement_id}/retire", response_model=SafetyEmergencyEvacuationArrangementRead)
def retire_emergency_evacuation_arrangement(
    company_id: UUID,
    arrangement_id: UUID,
    payload: SafetyEmergencyEvacuationArrangementRetirement,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Retire an arrangement while retaining its provider and verification history."""
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.retired_at, label="Evacuation-arrangement retirement timestamp"
    )
    record = db.scalar(select(SafetyEmergencyEvacuationArrangement).where(
        SafetyEmergencyEvacuationArrangement.id == arrangement_id,
        SafetyEmergencyEvacuationArrangement.company_id == company_id,
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=404, detail="Emergency evacuation arrangement not found.")
    if record.verification_status not in {"verified", "review_required"}:
        raise HTTPException(status_code=409, detail="Only verified or review-required arrangements can be retired.")
    previous_verification_status = record.verification_status
    record.verification_status = "retired"
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety.emergency_evacuation_arrangement.retired",
        entity_type="safety_emergency_evacuation_arrangement", entity_id=record.id,
        details={
            "retired_at": payload.retired_at.isoformat(),
            "reason": payload.reason,
            "evidence": payload.evidence,
            "reference": payload.reference,
            "previous_verification_status": previous_verification_status,
            "previous_verified_at": record.verified_at.isoformat() if record.verified_at else None,
            "previous_provider_confirmation_reference": record.provider_confirmation_reference,
        },
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.post(
    "/{arrangement_id}/supersede",
    response_model=SafetyEmergencyEvacuationArrangementSupersessionRead,
    status_code=status.HTTP_201_CREATED,
)
def supersede_emergency_evacuation_arrangement(
    company_id: UUID,
    arrangement_id: UUID,
    payload: SafetyEmergencyEvacuationArrangementSupersessionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Retire an arrangement through an evidenced link to a separately verified replacement."""
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.superseded_at, label="Evacuation-arrangement supersession timestamp"
    )
    old_record = db.scalar(select(SafetyEmergencyEvacuationArrangement).where(
        SafetyEmergencyEvacuationArrangement.id == arrangement_id,
        SafetyEmergencyEvacuationArrangement.company_id == company_id,
    ).with_for_update())
    if old_record is None:
        raise HTTPException(status_code=404, detail="Emergency evacuation arrangement to supersede not found.")
    replacement = db.scalar(select(SafetyEmergencyEvacuationArrangement).where(
        SafetyEmergencyEvacuationArrangement.id == payload.replacement_arrangement_id,
        SafetyEmergencyEvacuationArrangement.company_id == company_id,
    ).with_for_update())
    if replacement is None:
        raise HTTPException(status_code=404, detail="Replacement emergency evacuation arrangement not found in this company.")
    if old_record.id == replacement.id:
        raise HTTPException(status_code=409, detail="An emergency evacuation arrangement cannot replace itself.")
    if old_record.verification_status not in {"verified", "review_required"}:
        raise HTTPException(status_code=409, detail="Only verified or review-required arrangements can be superseded.")
    if replacement.verification_status != "verified" or replacement.verified_at is None:
        raise HTTPException(status_code=409, detail="The replacement arrangement must be separately verified first.")
    if replacement.arrangement_type != old_record.arrangement_type:
        raise HTTPException(status_code=409, detail="The replacement must have the same arrangement type.")
    if payload.superseded_at < replacement.verified_at:
        raise HTTPException(status_code=422, detail="Supersession cannot precede the replacement verification.")
    if old_record.verified_at is not None and payload.superseded_at < old_record.verified_at:
        raise HTTPException(status_code=422, detail="Supersession cannot precede the prior arrangement verification.")

    record = SafetyEmergencyEvacuationArrangementSupersession(
        company_id=company_id,
        superseded_arrangement_id=old_record.id,
        replacement_arrangement_id=replacement.id,
        reason=payload.reason,
        evidence=payload.evidence,
        reference=payload.reference,
        superseded_at=payload.superseded_at,
        superseded_by_user_id=auth.user.id,
    )
    previous_status = old_record.verification_status
    old_record.verification_status = "retired"
    db.add(record)
    try:
        db.flush()
        record_audit_event(
            db, actor_user_id=auth.user.id, company_id=company_id,
            action="safety.emergency_evacuation_arrangement.superseded",
            entity_type="safety_emergency_evacuation_arrangement", entity_id=old_record.id,
            details={
                "superseded_at": payload.superseded_at.isoformat(),
                "replacement_arrangement_id": str(replacement.id),
                "replacement_arrangement_name": replacement.arrangement_name,
                "previous_verification_status": previous_status,
                "reason": payload.reason,
                "evidence": payload.evidence,
                "reference": payload.reference,
                "replacement_verification_reference": replacement.provider_confirmation_reference,
            },
            ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError as exc:
        db.rollback()
        constraint_name = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if constraint_name == "uq_safety_evac_arrangement_superseded_once":
            raise HTTPException(status_code=409, detail="This arrangement has already been superseded.")
        raise
    except Exception:
        db.rollback()
        raise


@router.get(
    "/{arrangement_id}/supersession-history",
    response_model=list[SafetyEmergencyEvacuationArrangementSupersessionRead],
)
def list_emergency_evacuation_arrangement_supersession_history(
    company_id: UUID,
    arrangement_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    arrangement = db.scalar(select(SafetyEmergencyEvacuationArrangement.id).where(
        SafetyEmergencyEvacuationArrangement.id == arrangement_id,
        SafetyEmergencyEvacuationArrangement.company_id == company_id,
    ))
    if arrangement is None:
        raise HTTPException(status_code=404, detail="Emergency evacuation arrangement not found.")
    return list(db.scalars(
        select(SafetyEmergencyEvacuationArrangementSupersession).where(
            SafetyEmergencyEvacuationArrangementSupersession.company_id == company_id,
            or_(
                SafetyEmergencyEvacuationArrangementSupersession.superseded_arrangement_id == arrangement_id,
                SafetyEmergencyEvacuationArrangementSupersession.replacement_arrangement_id == arrangement_id,
            ),
        ).order_by(
            SafetyEmergencyEvacuationArrangementSupersession.superseded_at,
            SafetyEmergencyEvacuationArrangementSupersession.id,
        )
    ).all())


@router.get(
    "/{arrangement_id}/supersession-lineage",
    response_model=list[SafetyEmergencyEvacuationArrangementSupersessionRead],
)
def list_emergency_evacuation_arrangement_supersession_lineage(
    company_id: UUID,
    arrangement_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Return every recorded replacement link connected to this arrangement."""
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    exists = db.scalar(select(SafetyEmergencyEvacuationArrangement.id).where(
        SafetyEmergencyEvacuationArrangement.id == arrangement_id,
        SafetyEmergencyEvacuationArrangement.company_id == company_id,
    ))
    if exists is None:
        raise HTTPException(status_code=404, detail="Emergency evacuation arrangement not found.")

    connected_ids = {arrangement_id}
    links_by_id = {}
    while True:
        connected = db.scalars(select(SafetyEmergencyEvacuationArrangementSupersession).where(
            SafetyEmergencyEvacuationArrangementSupersession.company_id == company_id,
            or_(
                SafetyEmergencyEvacuationArrangementSupersession.superseded_arrangement_id.in_(connected_ids),
                SafetyEmergencyEvacuationArrangementSupersession.replacement_arrangement_id.in_(connected_ids),
            ),
        )).all()
        newly_connected = set()
        for link in connected:
            links_by_id[link.id] = link
            newly_connected.add(link.superseded_arrangement_id)
            newly_connected.add(link.replacement_arrangement_id)
        newly_connected -= connected_ids
        if not newly_connected:
            break
        connected_ids.update(newly_connected)

    return sorted(
        links_by_id.values(),
        key=lambda link: (link.superseded_at, str(link.id)),
    )


@router.get(
    "/{arrangement_id}/supersession-status",
    response_model=SafetyEmergencyEvacuationArrangementSupersessionStatusRead,
)
def read_emergency_evacuation_arrangement_supersession_status(
    company_id: UUID,
    arrangement_id: UUID,
    as_of: date | None = Query(default=None, description="Evaluation date for administrative verification currency; defaults to today."),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Resolve the terminal record for an arrangement's immutable supersession chain."""
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    starting_record = db.scalar(select(SafetyEmergencyEvacuationArrangement).where(
        SafetyEmergencyEvacuationArrangement.id == arrangement_id,
        SafetyEmergencyEvacuationArrangement.company_id == company_id,
    ))
    if starting_record is None:
        raise HTTPException(status_code=404, detail="Emergency evacuation arrangement not found.")

    connected_ids = {arrangement_id}
    links_by_id = {}
    while True:
        connected = db.scalars(select(SafetyEmergencyEvacuationArrangementSupersession).where(
            SafetyEmergencyEvacuationArrangementSupersession.company_id == company_id,
            or_(
                SafetyEmergencyEvacuationArrangementSupersession.superseded_arrangement_id.in_(connected_ids),
                SafetyEmergencyEvacuationArrangementSupersession.replacement_arrangement_id.in_(connected_ids),
            ),
        )).all()
        newly_connected = set()
        for link in connected:
            links_by_id[link.id] = link
            newly_connected.add(link.superseded_arrangement_id)
            newly_connected.add(link.replacement_arrangement_id)
        newly_connected -= connected_ids
        if not newly_connected:
            break
        connected_ids.update(newly_connected)

    lineage = sorted(links_by_id.values(), key=lambda link: (link.superseded_at, str(link.id)))
    superseded_ids = {link.superseded_arrangement_id for link in lineage}
    terminal_ids = connected_ids - superseded_ids
    if len(terminal_ids) != 1:
        raise HTTPException(
            status_code=409,
            detail="Supersession lineage does not resolve to exactly one current terminal arrangement.",
        )
    terminal_id = next(iter(terminal_ids))
    terminal = db.scalar(select(SafetyEmergencyEvacuationArrangement).where(
        SafetyEmergencyEvacuationArrangement.id == terminal_id,
        SafetyEmergencyEvacuationArrangement.company_id == company_id,
    ))
    if terminal is None:
        raise HTTPException(status_code=409, detail="Supersession lineage references a missing arrangement.")

    evaluation_date = as_of or date.today()
    if terminal.verification_status == "retired":
        currency_status = "retired"
    elif terminal.verification_status == "review_required":
        currency_status = "review_required"
    elif terminal.verification_status != "verified":
        currency_status = "unverified"
    elif terminal.valid_until is not None and terminal.valid_until < evaluation_date:
        currency_status = "expired"
    elif terminal.review_due_date is not None and terminal.review_due_date <= evaluation_date:
        currency_status = "review_due"
    elif terminal.valid_until is None and terminal.review_due_date is None:
        currency_status = "undated"
    else:
        currency_status = "current"

    return SafetyEmergencyEvacuationArrangementSupersessionStatusRead(
        arrangement_id=arrangement_id,
        is_terminal_arrangement=arrangement_id == terminal_id,
        terminal_arrangement_id=terminal.id,
        terminal_arrangement_name=terminal.arrangement_name,
        terminal_verification_status=terminal.verification_status,
        terminal_currency_status=currency_status,
        evaluated_on=evaluation_date,
        terminal_verified_at=terminal.verified_at,
        terminal_valid_until=terminal.valid_until,
        terminal_review_due_date=terminal.review_due_date,
        lineage=lineage,
    )


@router.post("/{arrangement_id}/verify", response_model=SafetyEmergencyEvacuationArrangementRead)
def verify_emergency_evacuation_arrangement(
    company_id: UUID,
    arrangement_id: UUID,
    payload: SafetyEmergencyEvacuationArrangementVerification,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.verified_at, label="Evacuation-arrangement verification timestamp"
    )
    record = db.scalar(select(SafetyEmergencyEvacuationArrangement).where(
        SafetyEmergencyEvacuationArrangement.id == arrangement_id,
        SafetyEmergencyEvacuationArrangement.company_id == company_id,
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=404, detail="Emergency evacuation arrangement not found.")
    if record.verification_status == "retired":
        raise HTTPException(status_code=409, detail="Retired emergency evacuation arrangements cannot be reverified.")
    record.provider_name = payload.provider_name
    record.service_or_contract_reference = payload.service_or_contract_reference
    record.provider_confirmed_by = payload.provider_confirmed_by
    record.provider_confirmation_reference = payload.provider_confirmation_reference
    record.activation_instructions = payload.activation_instructions
    record.verification_status = "verified"
    record.verified_at = payload.verified_at
    record.verified_by_user_id = auth.user.id
    record.verification_evidence = payload.verification_evidence
    record.valid_until = payload.valid_until
    record.review_due_date = payload.review_due_date
    db.add(SafetyEmergencyEvacuationArrangementVerificationEvent(
        company_id=company_id,
        arrangement_id=record.id,
        verified_at=payload.verified_at,
        verification_evidence=payload.verification_evidence,
        provider_name=payload.provider_name,
        service_or_contract_reference=payload.service_or_contract_reference,
        provider_confirmed_by=payload.provider_confirmed_by,
        provider_confirmation_reference=payload.provider_confirmation_reference,
        activation_instructions=payload.activation_instructions,
        valid_until=payload.valid_until,
        review_due_date=payload.review_due_date,
        recorded_by_user_id=auth.user.id,
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety.emergency_evacuation_arrangement.verified",
        entity_type="safety_emergency_evacuation_arrangement", entity_id=record.id,
        details={
            "verified_at": payload.verified_at.isoformat(),
            "provider_name": payload.provider_name,
            "valid_until": payload.valid_until.isoformat() if payload.valid_until else None,
            "review_due_date": payload.review_due_date.isoformat() if payload.review_due_date else None,
        },
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise



@router.get("/status", response_model=list[SafetyEmergencyEvacuationArrangementStatusRead])
def list_emergency_evacuation_arrangement_status(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Return date-aware verification currency without asserting service availability."""
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    today = date.today()
    records = db.scalars(
        select(SafetyEmergencyEvacuationArrangement)
        .where(SafetyEmergencyEvacuationArrangement.company_id == company_id)
        .order_by(
            SafetyEmergencyEvacuationArrangement.arrangement_type,
            SafetyEmergencyEvacuationArrangement.arrangement_name,
            SafetyEmergencyEvacuationArrangement.id,
        )
    ).all()
    result = []
    for record in records:
        if record.verification_status == "retired":
            currency = "retired"
        elif record.verification_status == "unverified":
            currency = "unverified"
        elif record.verification_status == "review_required":
            currency = "review_required"
        elif record.valid_until is not None and record.valid_until < today:
            currency = "expired"
        elif record.review_due_date is not None and record.review_due_date <= today:
            currency = "review_due"
        else:
            currency = "verified_not_past_recorded_dates"
        result.append({
            "id": record.id,
            "company_id": record.company_id,
            "arrangement_type": record.arrangement_type,
            "arrangement_name": record.arrangement_name,
            "verification_status": record.verification_status,
            "verification_currency": currency,
            "as_of_date": today,
            "valid_until": record.valid_until,
            "review_due_date": record.review_due_date,
            "availability_confirmed": False,
        })
    return result


@router.get(
    "/supersession-reconciliation",
    response_model=list[SafetyEmergencyEvacuationArrangementSupersessionReconciliationRead],
)
def reconcile_emergency_evacuation_arrangement_supersession(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Report structural and record-level findings without mutating or hiding historical links."""
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    arrangements = db.scalars(
        select(SafetyEmergencyEvacuationArrangement).where(
            SafetyEmergencyEvacuationArrangement.company_id == company_id,
        ).order_by(SafetyEmergencyEvacuationArrangement.id)
    ).all()
    arrangements_by_id = {record.id: record for record in arrangements}
    links = db.scalars(
        select(SafetyEmergencyEvacuationArrangementSupersession).where(
            SafetyEmergencyEvacuationArrangementSupersession.company_id == company_id,
        ).order_by(
            SafetyEmergencyEvacuationArrangementSupersession.superseded_at,
            SafetyEmergencyEvacuationArrangementSupersession.id,
        )
    ).all()

    links_by_arrangement = {}
    for link in links:
        links_by_arrangement.setdefault(link.superseded_arrangement_id, []).append(link)
        links_by_arrangement.setdefault(link.replacement_arrangement_id, []).append(link)

    remaining = set(links_by_arrangement)
    reports = []
    while remaining:
        seed = min(remaining, key=str)
        component = {seed}
        component_links = {}
        frontier = [seed]
        while frontier:
            current_id = frontier.pop()
            for link in links_by_arrangement.get(current_id, []):
                component_links[link.id] = link
                for related_id in (link.superseded_arrangement_id, link.replacement_arrangement_id):
                    if related_id not in component:
                        component.add(related_id)
                        frontier.append(related_id)
        remaining -= component

        superseded_ids = {link.superseded_arrangement_id for link in component_links.values()}
        replacement_ids = {link.replacement_arrangement_id for link in component_links.values()}
        roots = component - replacement_ids
        terminals = component - superseded_ids
        findings = set()
        if len(roots) != 1:
            findings.add("root_count_not_one")
        if len(terminals) != 1:
            findings.add("terminal_count_not_one")
        for arrangement_id in component:
            if arrangement_id not in arrangements_by_id:
                findings.add("arrangement_reference_missing")

        links_by_prior = {}
        for link in component_links.values():
            links_by_prior.setdefault(link.superseded_arrangement_id, []).append(link)
            prior = arrangements_by_id.get(link.superseded_arrangement_id)
            replacement = arrangements_by_id.get(link.replacement_arrangement_id)
            if prior is not None and prior.verification_status != "retired":
                findings.add("prior_arrangement_not_retired")
            if replacement is not None:
                if replacement.verification_status != "verified":
                    findings.add("replacement_arrangement_not_verified")
                if prior is not None and replacement.arrangement_type != prior.arrangement_type:
                    findings.add("arrangement_type_mismatch")
                if replacement.verified_at is None or replacement.verified_at > link.superseded_at:
                    findings.add("replacement_verification_after_supersession")

        for link in component_links.values():
            for next_link in links_by_prior.get(link.replacement_arrangement_id, []):
                if next_link.superseded_at <= link.superseded_at:
                    findings.add("supersession_chronology_invalid")

        ordered_findings = sorted(findings)
        reports.append(SafetyEmergencyEvacuationArrangementSupersessionReconciliationRead(
            component_arrangement_ids=sorted(component, key=str),
            supersession_ids=sorted(component_links, key=str),
            arrangement_count=len(component),
            supersession_count=len(component_links),
            root_count=len(roots),
            terminal_count=len(terminals),
            integrity_status="issues_found" if ordered_findings else "consistent",
            findings=ordered_findings,
        ))

    return sorted(
        reports,
        key=lambda item: tuple(str(value) for value in item.component_arrangement_ids),
    )


@router.get(
    "/{arrangement_id}/supersession-reconciliation",
    response_model=SafetyEmergencyEvacuationArrangementSupersessionRecordReconciliationRead,
)
def reconcile_emergency_evacuation_arrangement_supersession_record(
    company_id: UUID,
    arrangement_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Return the selected arrangement's connected supersession integrity context."""
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    arrangement = db.scalar(select(SafetyEmergencyEvacuationArrangement).where(
        SafetyEmergencyEvacuationArrangement.id == arrangement_id,
        SafetyEmergencyEvacuationArrangement.company_id == company_id,
    ))
    if arrangement is None:
        raise HTTPException(status_code=404, detail="Emergency evacuation arrangement not found.")

    arrangements = db.scalars(select(SafetyEmergencyEvacuationArrangement).where(
        SafetyEmergencyEvacuationArrangement.company_id == company_id,
    )).all()
    arrangements_by_id = {record.id: record for record in arrangements}
    links = db.scalars(select(SafetyEmergencyEvacuationArrangementSupersession).where(
        SafetyEmergencyEvacuationArrangementSupersession.company_id == company_id,
    ).order_by(
        SafetyEmergencyEvacuationArrangementSupersession.superseded_at,
        SafetyEmergencyEvacuationArrangementSupersession.id,
    )).all()
    links_by_arrangement = {}
    for link in links:
        links_by_arrangement.setdefault(link.superseded_arrangement_id, []).append(link)
        links_by_arrangement.setdefault(link.replacement_arrangement_id, []).append(link)

    component_ids = {arrangement_id}
    component_links = {}
    frontier = [arrangement_id]
    while frontier:
        current_id = frontier.pop()
        for link in links_by_arrangement.get(current_id, []):
            component_links[link.id] = link
            for related_id in (link.superseded_arrangement_id, link.replacement_arrangement_id):
                if related_id not in component_ids:
                    component_ids.add(related_id)
                    frontier.append(related_id)

    superseded_ids = {link.superseded_arrangement_id for link in component_links.values()}
    replacement_ids = {link.replacement_arrangement_id for link in component_links.values()}
    roots = component_ids - replacement_ids
    terminals = component_ids - superseded_ids
    findings = set()
    if component_links and len(roots) != 1:
        findings.add("root_count_not_one")
    if component_links and len(terminals) != 1:
        findings.add("terminal_count_not_one")
    for related_id in component_ids:
        if related_id not in arrangements_by_id:
            findings.add("arrangement_reference_missing")

    links_by_prior = {}
    for link in component_links.values():
        links_by_prior.setdefault(link.superseded_arrangement_id, []).append(link)
        prior = arrangements_by_id.get(link.superseded_arrangement_id)
        replacement = arrangements_by_id.get(link.replacement_arrangement_id)
        if prior is not None and prior.verification_status != "retired":
            findings.add("prior_arrangement_not_retired")
        if replacement is not None:
            if replacement.verification_status != "verified":
                findings.add("replacement_arrangement_not_verified")
            if prior is not None and replacement.arrangement_type != prior.arrangement_type:
                findings.add("arrangement_type_mismatch")
            if replacement.verified_at is None or replacement.verified_at > link.superseded_at:
                findings.add("replacement_verification_after_supersession")
    for link in component_links.values():
        for next_link in links_by_prior.get(link.replacement_arrangement_id, []):
            if next_link.superseded_at <= link.superseded_at:
                findings.add("supersession_chronology_invalid")

    incoming = sorted(
        (link for link in component_links.values() if link.replacement_arrangement_id == arrangement_id),
        key=lambda link: (link.superseded_at, str(link.id)),
    )
    outgoing = sorted(
        (link for link in component_links.values() if link.superseded_arrangement_id == arrangement_id),
        key=lambda link: (link.superseded_at, str(link.id)),
    )
    return SafetyEmergencyEvacuationArrangementSupersessionRecordReconciliationRead(
        arrangement_id=arrangement.id,
        arrangement_name=arrangement.arrangement_name,
        arrangement_type=arrangement.arrangement_type,
        verification_status=arrangement.verification_status,
        component_arrangement_ids=sorted(component_ids, key=str),
        supersession_ids=sorted(component_links, key=str),
        root_count=len(roots) if component_links else 1,
        terminal_count=len(terminals) if component_links else 1,
        integrity_status="issues_found" if findings else ("consistent" if component_links else "not_linked"),
        findings=sorted(findings),
        incoming_links=incoming,
        outgoing_links=outgoing,
    )


@router.get(
    "/supersession-register",
    response_model=list[SafetyEmergencyEvacuationArrangementSupersessionRegisterRead],
)
def list_emergency_evacuation_arrangement_supersession_register(
    company_id: UUID,
    response: Response,
    as_of: date | None = Query(default=None, description="Evaluation date for administrative verification currency; defaults to today."),
    verification_status: Literal["unverified", "verified", "review_required", "retired"] | None = Query(default=None),
    integrity_status: Literal["not_linked", "consistent", "issues_found"] | None = Query(default=None),
    terminal_currency_status: Literal["unverified", "review_required", "retired", "expired", "review_due", "current", "undated"] | None = Query(default=None),
    root_currency_status: Literal["unverified", "review_required", "retired", "expired", "review_due", "current", "undated"] | None = Query(default=None, description="Administrative currency of the uniquely resolved root arrangement, evaluated on as_of."),
    arrangement_type: str | None = Query(default=None, min_length=1, max_length=100, description="Exact stored arrangement type."),
    arrangement_name: str | None = Query(default=None, min_length=1, max_length=200, description="Case-insensitive partial arrangement-name search."),
    terminal_arrangement_name: str | None = Query(default=None, min_length=1, max_length=200, description="Case-insensitive partial terminal-arrangement-name search."),
    root_arrangement_name: str | None = Query(default=None, min_length=1, max_length=200, description="Case-insensitive partial uniquely resolved root-arrangement-name search."),
    root_arrangement_type: str | None = Query(default=None, min_length=1, max_length=100, description="Exact stored type of the uniquely resolved root arrangement."),
    terminal_arrangement_type: str | None = Query(default=None, min_length=1, max_length=100, description="Exact stored type of the uniquely resolved terminal arrangement."),
    root_verification_status: Literal["unverified", "verified", "review_required", "retired"] | None = Query(default=None, description="Verification status of the uniquely resolved root arrangement."),
    terminal_verification_status: Literal["unverified", "verified", "review_required", "retired"] | None = Query(default=None, description="Verification status of the uniquely resolved terminal arrangement."),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """List every company arrangement once with its supersession integrity context."""
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    evaluation_date = as_of or date.today()
    arrangements = db.scalars(
        select(SafetyEmergencyEvacuationArrangement).where(
            SafetyEmergencyEvacuationArrangement.company_id == company_id,
        ).order_by(
            SafetyEmergencyEvacuationArrangement.arrangement_type,
            SafetyEmergencyEvacuationArrangement.arrangement_name,
            SafetyEmergencyEvacuationArrangement.id,
        )
    ).all()
    arrangements_by_id = {record.id: record for record in arrangements}
    links = db.scalars(
        select(SafetyEmergencyEvacuationArrangementSupersession).where(
            SafetyEmergencyEvacuationArrangementSupersession.company_id == company_id,
        ).order_by(
            SafetyEmergencyEvacuationArrangementSupersession.superseded_at,
            SafetyEmergencyEvacuationArrangementSupersession.id,
        )
    ).all()

    links_by_arrangement = {}
    for link in links:
        links_by_arrangement.setdefault(link.superseded_arrangement_id, []).append(link)
        links_by_arrangement.setdefault(link.replacement_arrangement_id, []).append(link)

    components = {}
    remaining = set(links_by_arrangement)
    while remaining:
        seed = min(remaining, key=str)
        component_ids = {seed}
        component_links = {}
        frontier = [seed]
        while frontier:
            current_id = frontier.pop()
            for link in links_by_arrangement.get(current_id, []):
                component_links[link.id] = link
                for related_id in (link.superseded_arrangement_id, link.replacement_arrangement_id):
                    if related_id not in component_ids:
                        component_ids.add(related_id)
                        frontier.append(related_id)
        remaining -= component_ids
        superseded_ids = {link.superseded_arrangement_id for link in component_links.values()}
        replacement_ids = {link.replacement_arrangement_id for link in component_links.values()}
        roots = component_ids - replacement_ids
        terminals = component_ids - superseded_ids
        findings = set()
        if len(roots) != 1:
            findings.add("root_count_not_one")
        if len(terminals) != 1:
            findings.add("terminal_count_not_one")
        for related_id in component_ids:
            if related_id not in arrangements_by_id:
                findings.add("arrangement_reference_missing")
        links_by_prior = {}
        for link in component_links.values():
            links_by_prior.setdefault(link.superseded_arrangement_id, []).append(link)
            prior = arrangements_by_id.get(link.superseded_arrangement_id)
            replacement = arrangements_by_id.get(link.replacement_arrangement_id)
            if prior is not None and prior.verification_status != "retired":
                findings.add("prior_arrangement_not_retired")
            if replacement is not None:
                if replacement.verification_status != "verified":
                    findings.add("replacement_arrangement_not_verified")
                if prior is not None and replacement.arrangement_type != prior.arrangement_type:
                    findings.add("arrangement_type_mismatch")
                if replacement.verified_at is None or replacement.verified_at > link.superseded_at:
                    findings.add("replacement_verification_after_supersession")
        for link in component_links.values():
            for next_link in links_by_prior.get(link.replacement_arrangement_id, []):
                if next_link.superseded_at <= link.superseded_at:
                    findings.add("supersession_chronology_invalid")

        root = arrangements_by_id.get(next(iter(roots))) if len(roots) == 1 else None
        terminal = arrangements_by_id.get(next(iter(terminals))) if len(terminals) == 1 else None
        if terminal is None:
            terminal_currency = None
        elif terminal.verification_status == "retired":
            terminal_currency = "retired"
        elif terminal.verification_status == "review_required":
            terminal_currency = "review_required"
        elif terminal.verification_status != "verified":
            terminal_currency = "unverified"
        elif terminal.valid_until is not None and terminal.valid_until < evaluation_date:
            terminal_currency = "expired"
        elif terminal.review_due_date is not None and terminal.review_due_date <= evaluation_date:
            terminal_currency = "review_due"
        elif terminal.valid_until is None and terminal.review_due_date is None:
            terminal_currency = "undated"
        else:
            terminal_currency = "current"

        if root is None:
            root_currency = None
        elif root.verification_status == "retired":
            root_currency = "retired"
        elif root.verification_status == "review_required":
            root_currency = "review_required"
        elif root.verification_status != "verified":
            root_currency = "unverified"
        elif root.valid_until is not None and root.valid_until < evaluation_date:
            root_currency = "expired"
        elif root.review_due_date is not None and root.review_due_date <= evaluation_date:
            root_currency = "review_due"
        elif root.valid_until is None and root.review_due_date is None:
            root_currency = "undated"
        else:
            root_currency = "current"

        component = {
            "component_arrangement_ids": sorted(component_ids, key=str),
            "supersession_ids": sorted(component_links, key=str),
            "root_arrangement_ids": sorted(roots, key=str),
            "terminal_arrangement_ids": sorted(terminals, key=str),
            "root_count": len(roots),
            "terminal_count": len(terminals),
            "integrity_status": "issues_found" if findings else "consistent",
            "findings": sorted(findings),
            "root_arrangement_name": root.arrangement_name if root else None,
            "root_arrangement_type": root.arrangement_type if root else None,
            "root_verification_status": root.verification_status if root else None,
            "root_currency_status": root_currency,
            "terminal_arrangement_id": terminal.id if terminal else None,
            "terminal_arrangement_name": terminal.arrangement_name if terminal else None,
            "terminal_arrangement_type": terminal.arrangement_type if terminal else None,
            "terminal_verification_status": terminal.verification_status if terminal else None,
            "terminal_currency_status": terminal_currency,
        }
        for related_id in component_ids:
            components[related_id] = component

    def arrangement_currency_status(record):
        if record.verification_status == "retired":
            return "retired"
        if record.verification_status == "review_required":
            return "review_required"
        if record.verification_status != "verified":
            return "unverified"
        if record.valid_until is not None and record.valid_until < evaluation_date:
            return "expired"
        if record.review_due_date is not None and record.review_due_date <= evaluation_date:
            return "review_due"
        if record.valid_until is None and record.review_due_date is None:
            return "undated"
        return "current"

    rows = []
    for record in arrangements:
        component = components.get(record.id)
        if component is None:
            component = {
                "component_arrangement_ids": [record.id],
                "supersession_ids": [],
                "root_arrangement_ids": [record.id],
                "terminal_arrangement_ids": [record.id],
                "root_count": 1,
                "terminal_count": 1,
                "integrity_status": "not_linked",
                "findings": [],
                "root_arrangement_name": record.arrangement_name,
                "root_arrangement_type": record.arrangement_type,
                "root_verification_status": record.verification_status,
                "root_currency_status": None,
                "terminal_arrangement_id": record.id,
                "terminal_arrangement_name": record.arrangement_name,
                "terminal_arrangement_type": record.arrangement_type,
                "terminal_verification_status": record.verification_status,
                "terminal_currency_status": None,
            }
            if record.verification_status == "retired":
                component["terminal_currency_status"] = "retired"
            elif record.verification_status == "review_required":
                component["terminal_currency_status"] = "review_required"
            elif record.verification_status != "verified":
                component["terminal_currency_status"] = "unverified"
            elif record.valid_until is not None and record.valid_until < evaluation_date:
                component["terminal_currency_status"] = "expired"
            elif record.review_due_date is not None and record.review_due_date <= evaluation_date:
                component["terminal_currency_status"] = "review_due"
            elif record.valid_until is None and record.review_due_date is None:
                component["terminal_currency_status"] = "undated"
            else:
                component["terminal_currency_status"] = "current"
            component["root_currency_status"] = component["terminal_currency_status"]
        rows.append({
            "arrangement_id": record.id,
            "arrangement_name": record.arrangement_name,
            "arrangement_type": record.arrangement_type,
            "verification_status": record.verification_status,
            "arrangement_currency_status": arrangement_currency_status(record),
            "verified_at": record.verified_at,
            "valid_until": record.valid_until,
            "review_due_date": record.review_due_date,
            "evaluated_on": evaluation_date,
            **component,
        })

    if verification_status is not None:
        rows = [row for row in rows if row["verification_status"] == verification_status]
    if integrity_status is not None:
        rows = [row for row in rows if row["integrity_status"] == integrity_status]
    if terminal_currency_status is not None:
        rows = [row for row in rows if row["terminal_currency_status"] == terminal_currency_status]
    if root_currency_status is not None:
        rows = [row for row in rows if row["root_currency_status"] == root_currency_status]
    if arrangement_type is not None:
        rows = [row for row in rows if row["arrangement_type"] == arrangement_type]
    if arrangement_name is not None:
        name_query = arrangement_name.casefold()
        rows = [row for row in rows if name_query in row["arrangement_name"].casefold()]
    if terminal_arrangement_name is not None:
        terminal_name_query = terminal_arrangement_name.casefold()
        rows = [row for row in rows if row["terminal_arrangement_name"] is not None and terminal_name_query in row["terminal_arrangement_name"].casefold()]
    if root_arrangement_name is not None:
        root_name_query = root_arrangement_name.casefold()
        rows = [row for row in rows if row["root_arrangement_name"] is not None and root_name_query in row["root_arrangement_name"].casefold()]
    if root_arrangement_type is not None:
        rows = [row for row in rows if row["root_arrangement_type"] == root_arrangement_type]
    if terminal_arrangement_type is not None:
        rows = [row for row in rows if row["terminal_arrangement_type"] == terminal_arrangement_type]
    if root_verification_status is not None:
        rows = [row for row in rows if row["root_verification_status"] == root_verification_status]
    if terminal_verification_status is not None:
        rows = [row for row in rows if row["terminal_verification_status"] == terminal_verification_status]

    response.headers["X-Total-Count"] = str(len(rows))
    response.headers["X-Page-Limit"] = str(limit)
    response.headers["X-Page-Offset"] = str(offset)
    return rows[offset:offset + limit]


@router.get("/supersession-register-summary")
def get_emergency_evacuation_arrangement_supersession_register_summary(
    company_id: UUID,
    as_of: date | None = Query(default=None, description="Evaluation date for administrative verification currency; defaults to today."),
    verification_status: Literal["unverified", "verified", "review_required", "retired"] | None = Query(default=None),
    integrity_status: Literal["not_linked", "consistent", "issues_found"] | None = Query(default=None),
    terminal_currency_status: Literal["unverified", "review_required", "retired", "expired", "review_due", "current", "undated"] | None = Query(default=None),
    root_currency_status: Literal["unverified", "review_required", "retired", "expired", "review_due", "current", "undated"] | None = Query(default=None, description="Administrative currency of the uniquely resolved root arrangement, evaluated on as_of."),
    arrangement_type: str | None = Query(default=None, min_length=1, max_length=100, description="Exact stored arrangement type."),
    arrangement_name: str | None = Query(default=None, min_length=1, max_length=200, description="Case-insensitive partial arrangement-name search."),
    terminal_arrangement_name: str | None = Query(default=None, min_length=1, max_length=200, description="Case-insensitive partial terminal-arrangement-name search."),
    root_arrangement_name: str | None = Query(default=None, min_length=1, max_length=200, description="Case-insensitive partial uniquely resolved root-arrangement-name search."),
    root_arrangement_type: str | None = Query(default=None, min_length=1, max_length=100, description="Exact stored type of the uniquely resolved root arrangement."),
    terminal_arrangement_type: str | None = Query(default=None, min_length=1, max_length=100, description="Exact stored type of the uniquely resolved terminal arrangement."),
    root_verification_status: Literal["unverified", "verified", "review_required", "retired"] | None = Query(default=None, description="Verification status of the uniquely resolved root arrangement."),
    terminal_verification_status: Literal["unverified", "verified", "review_required", "retired"] | None = Query(default=None, description="Verification status of the uniquely resolved terminal arrangement."),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Summarise the complete company register using the same scoped register logic."""
    evaluation_date = as_of or date.today()
    total_rows = []
    offset = 0
    while True:
        page_response = Response()
        page = list_emergency_evacuation_arrangement_supersession_register(
            company_id=company_id,
            response=page_response,
            as_of=evaluation_date,
            verification_status=verification_status,
            integrity_status=integrity_status,
            terminal_currency_status=terminal_currency_status,
            root_currency_status=root_currency_status,
            arrangement_type=arrangement_type,
            arrangement_name=arrangement_name,
            terminal_arrangement_name=terminal_arrangement_name,
            root_arrangement_name=root_arrangement_name,
            root_arrangement_type=root_arrangement_type,
            terminal_arrangement_type=terminal_arrangement_type,
            root_verification_status=root_verification_status,
            terminal_verification_status=terminal_verification_status,
            limit=500,
            offset=offset,
            db=db,
            auth=auth,
        )
        total_rows.extend(page)
        if len(page) < 500:
            break
        offset += 500

    def count_by(field, values):
        counts = {value: 0 for value in values}
        for row in total_rows:
            value = row[field]
            if value in counts:
                counts[value] += 1
        return counts

    def count_arrangement_integrity_finding_codes():
        counts = {}
        for row in total_rows:
            for finding_code in set(row["findings"]):
                counts[finding_code] = counts.get(finding_code, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangements_by_integrity_finding_count():
        counts = {}
        for row in total_rows:
            finding_count = len(set(row["findings"]))
            counts[finding_count] = counts.get(finding_count, 0) + 1
        return dict(sorted(counts.items()))

    def count_by_present(field):
        counts = {}
        for row in total_rows:
            value = row[field]
            if value is not None:
                counts[value] = counts.get(value, 0) + 1
        return dict(sorted(counts.items()))

    def arrangement_operational_state(row):
        return (
            f"type={row['arrangement_type'] or 'unresolved'};"
            f"verification={row['verification_status']};"
            f"currency={row['arrangement_currency_status']}"
        )

    def count_arrangement_operational_states():
        counts = {}
        for row in total_rows:
            state = arrangement_operational_state(row)
            counts[state] = counts.get(state, 0) + 1
        return dict(sorted(counts.items()))

    def arrangement_endpoint_operational_state_pair(row):
        def endpoint_state(prefix):
            return (
                f"type={row[f'{prefix}_arrangement_type'] or 'unresolved'};"
                f"verification={row[f'{prefix}_verification_status']};"
                f"currency={row[f'{prefix}_currency_status']}"
            )
        return f"root=({endpoint_state('root')})|terminal=({endpoint_state('terminal')})"

    def count_arrangement_endpoint_operational_state_pairs():
        counts = {}
        for row in total_rows:
            pair = arrangement_endpoint_operational_state_pair(row)
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_endpoint_count_pairs():
        counts = {}
        for row in total_rows:
            pair = f"root={row['root_count']}|terminal={row['terminal_count']}"
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_endpoint_verification_status_pairs():
        counts = {}
        for row in total_rows:
            root_status = row["root_verification_status"] or "unresolved"
            terminal_status = row["terminal_verification_status"] or "unresolved"
            pair = f"root={root_status}|terminal={terminal_status}"
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_endpoint_currency_status_pairs():
        counts = {}
        for row in total_rows:
            root_status = row["root_currency_status"] or "unresolved"
            terminal_status = row["terminal_currency_status"] or "unresolved"
            pair = f"root={root_status}|terminal={terminal_status}"
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_endpoint_arrangement_type_pairs():
        counts = {}
        for row in total_rows:
            root_type = row["root_arrangement_type"] or "unresolved"
            terminal_type = row["terminal_arrangement_type"] or "unresolved"
            pair = f"root={root_type}|terminal={terminal_type}"
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_endpoint_assurance_state_pairs():
        counts = {}
        for row in total_rows:
            root_state = (
                f"verification={row['root_verification_status'] or 'unresolved'};"
                f"currency={row['root_currency_status'] or 'unresolved'}"
            )
            terminal_state = (
                f"verification={row['terminal_verification_status'] or 'unresolved'};"
                f"currency={row['terminal_currency_status'] or 'unresolved'}"
            )
            pair = f"root=({root_state})|terminal=({terminal_state})"
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_size_pairs():
        counts = {}
        for row in total_rows:
            pair = (
                f"arrangements={len(row['component_arrangement_ids'])}"
                f"|supersessions={len(row['supersession_ids'])}"
            )
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_topology_signatures():
        counts = {}
        for row in total_rows:
            signature = (
                f"arrangements={len(row['component_arrangement_ids'])}"
                f"|supersessions={len(row['supersession_ids'])}"
                f"|roots={row['root_count']}"
                f"|terminals={row['terminal_count']}"
            )
            counts[signature] = counts.get(signature, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_sizes(field):
        counts = {}
        for row in total_rows:
            value = len(row[field])
            counts[value] = counts.get(value, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_values(field):
        counts = {}
        for row in total_rows:
            value = row[field]
            counts[value] = counts.get(value, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_status_values(field):
        counts = {}
        for row in total_rows:
            value = row[field]
            if value is not None:
                counts[value] = counts.get(value, 0) + 1
        return dict(sorted(counts.items()))

    component_assurance_state_counts = {}
    component_type_assurance_state_counts = {}
    for row in total_rows:
        component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
        assurance_state = (
            f"verification={row['verification_status'] or 'unresolved'};"
            f"currency={row['arrangement_currency_status'] or 'unresolved'}"
        )
        state_counts = component_assurance_state_counts.setdefault(component_key, {})
        state_counts[assurance_state] = state_counts.get(assurance_state, 0) + 1
        type_assurance_state = (
            f"type={row['arrangement_type'] or 'unresolved'};"
            f"{assurance_state}"
        )
        type_state_counts = component_type_assurance_state_counts.setdefault(component_key, {})
        type_state_counts[type_assurance_state] = type_state_counts.get(type_assurance_state, 0) + 1

    def arrangement_assurance_profile_signature(state_counts):
        states = ",".join(
            f"{state}:{state_counts[state]}" for state in sorted(state_counts)
        )
        return f"arrangements={sum(state_counts.values())}|states=[{states}]"

    def arrangement_type_assurance_profile_signature(state_counts):
        states = ",".join(
            f"{state}:{state_counts[state]}" for state in sorted(state_counts)
        )
        return f"arrangements={sum(state_counts.values())}|type_assurance_states=[{states}]"

    def arrangement_assurance_coverage(state_counts):
        arrangement_count = sum(state_counts.values())
        assured_count = state_counts.get("verification=verified;currency=current", 0)
        if assured_count == arrangement_count:
            coverage_class = "complete"
        elif assured_count:
            coverage_class = "partial"
        else:
            coverage_class = "none"
        coverage_percent = (
            round(assured_count * 100 / arrangement_count, 2)
            if arrangement_count else 0.0
        )
        return coverage_class, assured_count, coverage_percent

    component_metrics = {}
    for row in total_rows:
        component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
        component_metrics[component_key] = {
            "arrangement_count": len(component_key),
            "assurance_arrangement_count": sum(component_assurance_state_counts[component_key].values()),
            "supersession_count": len(set(row["supersession_ids"])),
            "integrity_status": row["integrity_status"],
            "integrity_findings": row["findings"],
            "integrity_finding_count": len(set(row["findings"])),
            "root_count": row["root_count"],
            "terminal_count": row["terminal_count"],
            "root_currency_status": row["root_currency_status"],
            "terminal_currency_status": row["terminal_currency_status"],
            "root_verification_status": row["root_verification_status"],
            "terminal_verification_status": row["terminal_verification_status"],
            "root_arrangement_type": row["root_arrangement_type"],
            "terminal_arrangement_type": row["terminal_arrangement_type"],
            "arrangement_assurance_profile": arrangement_assurance_profile_signature(
                component_assurance_state_counts[component_key]
            ),
            "arrangement_type_assurance_profile": arrangement_type_assurance_profile_signature(
                component_type_assurance_state_counts[component_key]
            ),
            "arrangement_assurance_coverage_class": arrangement_assurance_coverage(
                component_assurance_state_counts[component_key]
            )[0],
            "assured_arrangement_count": arrangement_assurance_coverage(
                component_assurance_state_counts[component_key]
            )[1],
            "assured_arrangement_coverage_percent": arrangement_assurance_coverage(
                component_assurance_state_counts[component_key]
            )[2],
        }

    def count_components_by(field):
        counts = {}
        for metrics in component_metrics.values():
            value = metrics[field]
            counts[value] = counts.get(value, 0) + 1
        return dict(sorted(counts.items()))

    def count_component_status_by(field):
        counts = {}
        for metrics in component_metrics.values():
            value = metrics[field]
            if value is not None:
                counts[value] = counts.get(value, 0) + 1
        return dict(sorted(counts.items()))

    def count_component_integrity_finding_codes():
        counts = {}
        for metrics in component_metrics.values():
            for finding_code in set(metrics["integrity_findings"]):
                counts[finding_code] = counts.get(finding_code, 0) + 1
        return dict(sorted(counts.items()))

    def verification_status_pair(root_status, terminal_status):
        root_value = root_status or "unresolved"
        terminal_value = terminal_status or "unresolved"
        return f"root={root_value}|terminal={terminal_value}"

    def count_component_endpoint_verification_status_pairs():
        counts = {}
        for metrics in component_metrics.values():
            pair = verification_status_pair(
                metrics["root_verification_status"],
                metrics["terminal_verification_status"],
            )
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_endpoint_verification_status_pairs():
        counts = {}
        for row in total_rows:
            component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
            metrics = component_metrics[component_key]
            pair = verification_status_pair(
                metrics["root_verification_status"],
                metrics["terminal_verification_status"],
            )
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def currency_status_pair(root_status, terminal_status):
        root_value = root_status or "unresolved"
        terminal_value = terminal_status or "unresolved"
        return f"root={root_value}|terminal={terminal_value}"

    def count_component_endpoint_currency_status_pairs():
        counts = {}
        for metrics in component_metrics.values():
            pair = currency_status_pair(
                metrics["root_currency_status"],
                metrics["terminal_currency_status"],
            )
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_endpoint_currency_status_pairs():
        counts = {}
        for row in total_rows:
            component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
            metrics = component_metrics[component_key]
            pair = currency_status_pair(
                metrics["root_currency_status"],
                metrics["terminal_currency_status"],
            )
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def arrangement_type_pair(root_type, terminal_type):
        root_value = root_type or "unresolved"
        terminal_value = terminal_type or "unresolved"
        return f"root={root_value}|terminal={terminal_value}"

    def count_component_endpoint_arrangement_type_pairs():
        counts = {}
        for metrics in component_metrics.values():
            pair = arrangement_type_pair(metrics["root_arrangement_type"], metrics["terminal_arrangement_type"])
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_endpoint_arrangement_type_pairs():
        counts = {}
        for row in total_rows:
            component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
            metrics = component_metrics[component_key]
            pair = arrangement_type_pair(metrics["root_arrangement_type"], metrics["terminal_arrangement_type"])
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def endpoint_operational_state(arrangement_type, verification_status, currency_status):
        return (
            f"type={arrangement_type or 'unresolved'};"
            f"verification={verification_status or 'unresolved'};"
            f"currency={currency_status or 'unresolved'}"
        )

    def endpoint_operational_state_pair(metrics):
        root_state = endpoint_operational_state(
            metrics["root_arrangement_type"],
            metrics["root_verification_status"],
            metrics["root_currency_status"],
        )
        terminal_state = endpoint_operational_state(
            metrics["terminal_arrangement_type"],
            metrics["terminal_verification_status"],
            metrics["terminal_currency_status"],
        )
        return f"root[{root_state}]|terminal[{terminal_state}]"

    def count_component_endpoint_operational_state_pairs():
        counts = {}
        for metrics in component_metrics.values():
            pair = endpoint_operational_state_pair(metrics)
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_endpoint_operational_state_pairs():
        counts = {}
        for row in total_rows:
            component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
            pair = endpoint_operational_state_pair(component_metrics[component_key])
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def endpoint_assurance_state_pair(metrics):
        root_state = (
            f"verification={metrics['root_verification_status'] or 'unresolved'};"
            f"currency={metrics['root_currency_status'] or 'unresolved'}"
        )
        terminal_state = (
            f"verification={metrics['terminal_verification_status'] or 'unresolved'};"
            f"currency={metrics['terminal_currency_status'] or 'unresolved'}"
        )
        return f"root=({root_state})|terminal=({terminal_state})"

    def count_component_endpoint_assurance_state_pairs():
        counts = {}
        for metrics in component_metrics.values():
            pair = endpoint_assurance_state_pair(metrics)
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_endpoint_assurance_state_pairs():
        counts = {}
        for row in total_rows:
            component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
            pair = endpoint_assurance_state_pair(component_metrics[component_key])
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def arrangement_assurance_gap_count_pair(metrics):
        unassured_count = metrics["assurance_arrangement_count"] - metrics["assured_arrangement_count"]
        return f"assured={metrics['assured_arrangement_count']}|unassured={unassured_count}"

    def count_component_assurance_gap_count_pairs():
        counts = {}
        for metrics in component_metrics.values():
            pair = arrangement_assurance_gap_count_pair(metrics)
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_assurance_gap_count_pairs():
        counts = {}
        for row in total_rows:
            component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
            pair = arrangement_assurance_gap_count_pair(component_metrics[component_key])
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_component_arrangement_assurance_coverage_bands():
        counts = {}
        for metrics in component_metrics.values():
            percent = metrics["assured_arrangement_coverage_percent"]
            band = (
                "100%" if percent == 100
                else "75-99%" if percent >= 75
                else "50-74%" if percent >= 50
                else "1-49%" if percent > 0
                else "0%"
            )
            counts[band] = counts.get(band, 0) + 1
        order = {"100%": 0, "75-99%": 1, "50-74%": 2, "1-49%": 3, "0%": 4}
        return dict(sorted(counts.items(), key=lambda item: order[item[0]]))

    def count_arrangement_component_assurance_coverage_bands():
        counts = {}
        for row in total_rows:
            component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
            percent = component_metrics[component_key]["assured_arrangement_coverage_percent"]
            band = (
                "100%" if percent == 100
                else "75-99%" if percent >= 75
                else "50-74%" if percent >= 50
                else "1-49%" if percent > 0
                else "0%"
            )
            counts[band] = counts.get(band, 0) + 1
        order = {"100%": 0, "75-99%": 1, "50-74%": 2, "1-49%": 3, "0%": 4}
        return dict(sorted(counts.items(), key=lambda item: order[item[0]]))

    def count_component_arrangement_assurance_coverage_classes():
        counts = {}
        for metrics in component_metrics.values():
            coverage_class = metrics["arrangement_assurance_coverage_class"]
            counts[coverage_class] = counts.get(coverage_class, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_assurance_coverage_classes():
        counts = {}
        for row in total_rows:
            component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
            coverage_class = component_metrics[component_key]["arrangement_assurance_coverage_class"]
            counts[coverage_class] = counts.get(coverage_class, 0) + 1
        return dict(sorted(counts.items()))

    def count_component_arrangement_assurance_profiles():
        counts = {}
        for metrics in component_metrics.values():
            profile = metrics["arrangement_assurance_profile"]
            counts[profile] = counts.get(profile, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_assurance_profiles():
        counts = {}
        for row in total_rows:
            component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
            profile = component_metrics[component_key]["arrangement_assurance_profile"]
            counts[profile] = counts.get(profile, 0) + 1
        return dict(sorted(counts.items()))

    def count_component_arrangement_type_assurance_profiles():
        counts = {}
        for metrics in component_metrics.values():
            profile = metrics["arrangement_type_assurance_profile"]
            counts[profile] = counts.get(profile, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_type_assurance_profiles():
        counts = {}
        for row in total_rows:
            component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
            profile = component_metrics[component_key]["arrangement_type_assurance_profile"]
            counts[profile] = counts.get(profile, 0) + 1
        return dict(sorted(counts.items()))

    def endpoint_count_pair(metrics):
        return f"root={metrics['root_count']}|terminal={metrics['terminal_count']}"

    def count_component_endpoint_count_pairs():
        counts = {}
        for metrics in component_metrics.values():
            pair = endpoint_count_pair(metrics)
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_endpoint_count_pairs():
        counts = {}
        for row in total_rows:
            component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
            pair = endpoint_count_pair(component_metrics[component_key])
            counts[pair] = counts.get(pair, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_integrity_finding_counts():
        counts = {}
        for row in total_rows:
            component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
            finding_count = component_metrics[component_key]["integrity_finding_count"]
            counts[finding_count] = counts.get(finding_count, 0) + 1
        return dict(sorted(counts.items()))

    def count_arrangement_component_integrity_finding_codes():
        counts = {}
        for row in total_rows:
            component_key = tuple(sorted(str(item) for item in row["component_arrangement_ids"]))
            for finding_code in set(component_metrics[component_key]["integrity_findings"]):
                counts[finding_code] = counts.get(finding_code, 0) + 1
        return dict(sorted(counts.items()))

    return {
        "evaluated_on": evaluation_date,
        "arrangement_count": len(total_rows),
        "supersession_component_count": len(component_metrics),
        "component_arrangement_count_counts": count_components_by("arrangement_count"),
        "component_supersession_count_counts": count_components_by("supersession_count"),
        "component_integrity_status_counts": count_component_status_by("integrity_status"),
        "component_integrity_finding_count_counts": count_components_by("integrity_finding_count"),
        "component_integrity_finding_code_counts": count_component_integrity_finding_codes(),
        "component_root_count_counts": count_components_by("root_count"),
        "component_terminal_count_counts": count_components_by("terminal_count"),
        "component_root_currency_status_counts": count_component_status_by("root_currency_status"),
        "component_terminal_currency_status_counts": count_component_status_by("terminal_currency_status"),
        "component_root_verification_status_counts": count_component_status_by("root_verification_status"),
        "component_terminal_verification_status_counts": count_component_status_by("terminal_verification_status"),
        "component_endpoint_verification_status_pair_counts": count_component_endpoint_verification_status_pairs(),
        "component_endpoint_currency_status_pair_counts": count_component_endpoint_currency_status_pairs(),
        "component_endpoint_arrangement_type_pair_counts": count_component_endpoint_arrangement_type_pairs(),
        "component_endpoint_operational_state_pair_counts": count_component_endpoint_operational_state_pairs(),
        "component_endpoint_assurance_state_pair_counts": count_component_endpoint_assurance_state_pairs(),
        "component_arrangement_assurance_profile_counts": count_component_arrangement_assurance_profiles(),
        "component_arrangement_type_assurance_profile_counts": count_component_arrangement_type_assurance_profiles(),
        "component_arrangement_assurance_coverage_class_counts": count_component_arrangement_assurance_coverage_classes(),
        "component_arrangement_assurance_coverage_band_counts": count_component_arrangement_assurance_coverage_bands(),
        "component_assurance_gap_count_pair_counts": count_component_assurance_gap_count_pairs(),
        "component_endpoint_count_pair_counts": count_component_endpoint_count_pairs(),
        "component_root_arrangement_type_counts": count_component_status_by("root_arrangement_type"),
        "component_terminal_arrangement_type_counts": count_component_status_by("terminal_arrangement_type"),
        "linked_arrangement_count": sum(bool(row["supersession_ids"]) for row in total_rows),
        "integrity_status_counts": count_by(
            "integrity_status", ("not_linked", "consistent", "issues_found")
        ),
        "integrity_finding_count_counts": count_arrangements_by_integrity_finding_count(),
        "integrity_finding_code_counts": count_arrangement_integrity_finding_codes(),
        "verification_status_counts": count_by(
            "verification_status", ("unverified", "verified", "review_required", "retired")
        ),
        "arrangement_currency_status_counts": count_by(
            "arrangement_currency_status", ("unverified", "review_required", "retired", "expired", "review_due", "current", "undated")
        ),
        "arrangement_type_counts": count_by_present("arrangement_type"),
        "arrangement_operational_state_counts": count_arrangement_operational_states(),
        "arrangement_endpoint_operational_state_pair_counts": count_arrangement_endpoint_operational_state_pairs(),
        "arrangement_endpoint_count_pair_counts": count_arrangement_endpoint_count_pairs(),
        "arrangement_endpoint_verification_status_pair_counts": count_arrangement_endpoint_verification_status_pairs(),
        "arrangement_endpoint_currency_status_pair_counts": count_arrangement_endpoint_currency_status_pairs(),
        "arrangement_endpoint_arrangement_type_pair_counts": count_arrangement_endpoint_arrangement_type_pairs(),
        "arrangement_endpoint_assurance_state_pair_counts": count_arrangement_endpoint_assurance_state_pairs(),
        "arrangement_component_size_pair_counts": count_arrangement_component_size_pairs(),
        "arrangement_component_topology_signature_counts": count_arrangement_component_topology_signatures(),
        "arrangement_component_arrangement_count_counts": count_arrangement_component_sizes("component_arrangement_ids"),
        "arrangement_component_supersession_count_counts": count_arrangement_component_sizes("supersession_ids"),
        "arrangement_component_root_count_counts": count_arrangement_component_values("root_count"),
        "arrangement_component_terminal_count_counts": count_arrangement_component_values("terminal_count"),
        "arrangement_component_root_currency_status_counts": count_arrangement_component_status_values("root_currency_status"),
        "arrangement_component_terminal_currency_status_counts": count_arrangement_component_status_values("terminal_currency_status"),
        "arrangement_component_root_verification_status_counts": count_arrangement_component_status_values("root_verification_status"),
        "arrangement_component_terminal_verification_status_counts": count_arrangement_component_status_values("terminal_verification_status"),
        "arrangement_component_endpoint_verification_status_pair_counts": count_arrangement_component_endpoint_verification_status_pairs(),
        "arrangement_component_endpoint_currency_status_pair_counts": count_arrangement_component_endpoint_currency_status_pairs(),
        "arrangement_component_endpoint_arrangement_type_pair_counts": count_arrangement_component_endpoint_arrangement_type_pairs(),
        "arrangement_component_endpoint_operational_state_pair_counts": count_arrangement_component_endpoint_operational_state_pairs(),
        "arrangement_component_endpoint_assurance_state_pair_counts": count_arrangement_component_endpoint_assurance_state_pairs(),
        "arrangement_component_assurance_profile_counts": count_arrangement_component_assurance_profiles(),
        "arrangement_component_type_assurance_profile_counts": count_arrangement_component_type_assurance_profiles(),
        "arrangement_component_assurance_coverage_class_counts": count_arrangement_component_assurance_coverage_classes(),
        "arrangement_component_assurance_coverage_band_counts": count_arrangement_component_assurance_coverage_bands(),
        "arrangement_component_assurance_gap_count_pair_counts": count_arrangement_component_assurance_gap_count_pairs(),
        "arrangement_component_endpoint_count_pair_counts": count_arrangement_component_endpoint_count_pairs(),
        "arrangement_component_root_arrangement_type_counts": count_arrangement_component_status_values("root_arrangement_type"),
        "arrangement_component_terminal_arrangement_type_counts": count_arrangement_component_status_values("terminal_arrangement_type"),
        "arrangement_component_integrity_status_counts": count_arrangement_component_status_values("integrity_status"),
        "arrangement_component_integrity_finding_count_counts": count_arrangement_component_integrity_finding_counts(),
        "arrangement_component_integrity_finding_code_counts": count_arrangement_component_integrity_finding_codes(),
        "root_verification_status_counts": count_by(
            "root_verification_status", ("unverified", "verified", "review_required", "retired")
        ),
        "terminal_verification_status_counts": count_by(
            "terminal_verification_status", ("unverified", "verified", "review_required", "retired")
        ),
        "root_arrangement_type_counts": count_by_present("root_arrangement_type"),
        "terminal_arrangement_type_counts": count_by_present("terminal_arrangement_type"),
        "terminal_currency_status_counts": count_by(
            "terminal_currency_status",
            ("unverified", "review_required", "retired", "expired", "review_due", "current", "undated"),
        ),
        "root_currency_status_counts": count_by(
            "root_currency_status",
            ("unverified", "review_required", "retired", "expired", "review_due", "current", "undated"),
        ),
    }


@router.get(
    "/supersession-chains",
    response_model=list[SafetyEmergencyEvacuationArrangementSupersessionChainRead],
)
def list_emergency_evacuation_arrangement_supersession_chains(
    company_id: UUID,
    as_of: date | None = Query(default=None, description="Evaluation date for administrative verification currency; defaults to today."),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """List complete company-scoped supersession chains and their terminal currency."""
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    evaluation_date = as_of or date.today()
    arrangements = db.scalars(
        select(SafetyEmergencyEvacuationArrangement).where(
            SafetyEmergencyEvacuationArrangement.company_id == company_id,
        ).order_by(
            SafetyEmergencyEvacuationArrangement.arrangement_type,
            SafetyEmergencyEvacuationArrangement.arrangement_name,
            SafetyEmergencyEvacuationArrangement.id,
        )
    ).all()
    arrangements_by_id = {record.id: record for record in arrangements}
    links = db.scalars(
        select(SafetyEmergencyEvacuationArrangementSupersession).where(
            SafetyEmergencyEvacuationArrangementSupersession.company_id == company_id,
        ).order_by(
            SafetyEmergencyEvacuationArrangementSupersession.superseded_at,
            SafetyEmergencyEvacuationArrangementSupersession.id,
        )
    ).all()

    links_by_arrangement = {}
    for link in links:
        links_by_arrangement.setdefault(link.superseded_arrangement_id, []).append(link)
        links_by_arrangement.setdefault(link.replacement_arrangement_id, []).append(link)

    remaining = set(links_by_arrangement)
    summaries = []
    while remaining:
        seed = min(remaining, key=str)
        component = {seed}
        component_links = {}
        frontier = [seed]
        while frontier:
            current_id = frontier.pop()
            for link in links_by_arrangement.get(current_id, []):
                component_links[link.id] = link
                for related_id in (link.superseded_arrangement_id, link.replacement_arrangement_id):
                    if related_id not in component:
                        component.add(related_id)
                        frontier.append(related_id)
        remaining -= component
        superseded_ids = {link.superseded_arrangement_id for link in component_links.values()}
        replacement_ids = {link.replacement_arrangement_id for link in component_links.values()}
        roots = component - replacement_ids
        terminals = component - superseded_ids
        if len(roots) != 1 or len(terminals) != 1 or not component_links:
            raise HTTPException(
                status_code=409,
                detail="A supersession component does not resolve to exactly one root and one terminal arrangement.",
            )
        root = arrangements_by_id.get(next(iter(roots)))
        terminal = arrangements_by_id.get(next(iter(terminals)))
        if root is None or terminal is None:
            raise HTTPException(status_code=409, detail="Supersession component references a missing arrangement.")

        if terminal.verification_status == "retired":
            currency_status = "retired"
        elif terminal.verification_status == "review_required":
            currency_status = "review_required"
        elif terminal.verification_status != "verified":
            currency_status = "unverified"
        elif terminal.valid_until is not None and terminal.valid_until < evaluation_date:
            currency_status = "expired"
        elif terminal.review_due_date is not None and terminal.review_due_date <= evaluation_date:
            currency_status = "review_due"
        elif terminal.valid_until is None and terminal.review_due_date is None:
            currency_status = "undated"
        else:
            currency_status = "current"

        ordered_lineage = sorted(
            component_links.values(),
            key=lambda link: (link.superseded_at, str(link.id)),
        )
        summaries.append(SafetyEmergencyEvacuationArrangementSupersessionChainRead(
            root_arrangement_id=root.id,
            root_arrangement_name=root.arrangement_name,
            arrangement_type=root.arrangement_type,
            terminal_arrangement_id=terminal.id,
            terminal_arrangement_name=terminal.arrangement_name,
            terminal_verification_status=terminal.verification_status,
            terminal_currency_status=currency_status,
            evaluated_on=evaluation_date,
            terminal_verified_at=terminal.verified_at,
            terminal_valid_until=terminal.valid_until,
            terminal_review_due_date=terminal.review_due_date,
            arrangement_count=len(component),
            supersession_count=len(component_links),
            lineage=ordered_lineage,
        ))

    return sorted(
        summaries,
        key=lambda item: (item.arrangement_type, item.root_arrangement_name, str(item.root_arrangement_id)),
    )
