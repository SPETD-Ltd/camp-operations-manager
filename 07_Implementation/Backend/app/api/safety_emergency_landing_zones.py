from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models.safety_emergency import SafetyEmergencyLandingZone, SafetyEmergencyLandingZoneVerificationEvent
from app.models.audit import AuditLog
from app.schemas.safety_emergency import (
    SafetyEmergencyLandingZoneCreate,
    SafetyEmergencyLandingZoneRead,
    SafetyEmergencyLandingZoneVerification,
    SafetyEmergencyLandingZoneStatusRead,
    SafetyEmergencyLandingZoneVerificationEventRead,
    SafetyEmergencyLandingZoneReviewRequired,
    SafetyEmergencyLandingZoneRetirement,
    SafetyEmergencyLandingZoneLifecycleEventRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.safety_event_time import require_safety_event_time_not_future
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/safety/emergency-landing-zones",
    tags=["Safety Emergency Information"],
)


@router.get("", response_model=list[SafetyEmergencyLandingZoneRead])
def list_emergency_landing_zones(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    return list(db.scalars(
        select(SafetyEmergencyLandingZone)
        .where(SafetyEmergencyLandingZone.company_id == company_id)
        .order_by(SafetyEmergencyLandingZone.location_name, SafetyEmergencyLandingZone.id)
    ).all())


@router.post("", response_model=SafetyEmergencyLandingZoneRead, status_code=status.HTTP_201_CREATED)
def create_emergency_landing_zone(
    company_id: UUID,
    payload: SafetyEmergencyLandingZoneCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    record = SafetyEmergencyLandingZone(
        company_id=company_id,
        **payload.model_dump(),
        created_by_user_id=auth.user.id,
    )
    db.add(record)
    db.flush()
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety.emergency_landing_zone.created",
        entity_type="safety_emergency_landing_zone", entity_id=record.id,
        details={"verification_status": "unverified", "coordinates_recorded": record.latitude is not None},
        ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    try:
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Emergency landing zone could not be recorded.")
    except Exception:
        db.rollback()
        raise


@router.post("/{landing_zone_id}/verify", response_model=SafetyEmergencyLandingZoneRead)
def verify_emergency_landing_zone(
    company_id: UUID,
    landing_zone_id: UUID,
    payload: SafetyEmergencyLandingZoneVerification,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.verified_at, label="Emergency landing-zone verification timestamp"
    )
    record = db.scalar(select(SafetyEmergencyLandingZone).where(
        SafetyEmergencyLandingZone.id == landing_zone_id,
        SafetyEmergencyLandingZone.company_id == company_id,
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=404, detail="Emergency landing zone not found.")
    if record.verification_status == "retired":
        raise HTTPException(status_code=409, detail="Retired emergency landing zones cannot be reverified.")
    record.verification_status = "verified"
    record.verified_at = payload.verified_at
    record.verified_by_user_id = auth.user.id
    record.verification_evidence = payload.verification_evidence
    record.operator_confirmed_by = payload.operator_confirmed_by
    record.operator_confirmation_reference = payload.operator_confirmation_reference
    record.review_due_date = payload.review_due_date
    db.add(SafetyEmergencyLandingZoneVerificationEvent(
        company_id=company_id,
        landing_zone_id=record.id,
        verified_at=payload.verified_at,
        verification_evidence=payload.verification_evidence,
        operator_confirmed_by=payload.operator_confirmed_by,
        operator_confirmation_reference=payload.operator_confirmation_reference,
        review_due_date=payload.review_due_date,
        recorded_by_user_id=auth.user.id,
    ))
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id,
        action="safety.emergency_landing_zone.verified",
        entity_type="safety_emergency_landing_zone", entity_id=record.id,
        details={
            "verified_at": payload.verified_at.isoformat(),
            "operator_confirmed_by": payload.operator_confirmed_by,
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



@router.post("/{landing_zone_id}/require-review", response_model=SafetyEmergencyLandingZoneRead)
def require_emergency_landing_zone_review(
    company_id: UUID,
    landing_zone_id: UUID,
    payload: SafetyEmergencyLandingZoneReviewRequired,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.review_required_at, label="Emergency landing-zone review timestamp"
    )
    record = db.scalar(select(SafetyEmergencyLandingZone).where(
        SafetyEmergencyLandingZone.id == landing_zone_id,
        SafetyEmergencyLandingZone.company_id == company_id,
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=404, detail="Emergency landing zone not found.")
    if record.verification_status != "verified":
        raise HTTPException(status_code=409, detail="Only currently verified landing zones can be marked as requiring review.")
    record.verification_status = "review_required"
    try:
        record_audit_event(
            db, actor_user_id=auth.user.id, company_id=company_id,
            action="safety.emergency_landing_zone.review_required",
            entity_type="safety_emergency_landing_zone", entity_id=record.id,
            details={
                "review_required_at": payload.review_required_at.isoformat(),
                "reason": payload.reason,
                "evidence": payload.evidence,
                "reference": payload.reference,
                "previous_verified_at": record.verified_at.isoformat() if record.verified_at else None,
                "previous_verification_reference": record.operator_confirmation_reference,
            },
            ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.post("/{landing_zone_id}/retire", response_model=SafetyEmergencyLandingZoneRead)
def retire_emergency_landing_zone(
    company_id: UUID,
    landing_zone_id: UUID,
    payload: SafetyEmergencyLandingZoneRetirement,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "safety.incidents.manage")
    require_safety_event_time_not_future(
        payload.retired_at, label="Emergency landing-zone retirement timestamp"
    )
    record = db.scalar(select(SafetyEmergencyLandingZone).where(
        SafetyEmergencyLandingZone.id == landing_zone_id,
        SafetyEmergencyLandingZone.company_id == company_id,
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=404, detail="Emergency landing zone not found.")
    if record.verification_status not in {"verified", "review_required"}:
        raise HTTPException(status_code=409, detail="Only verified or review-required landing zones can be retired.")
    previous_status = record.verification_status
    record.verification_status = "retired"
    try:
        record_audit_event(
            db, actor_user_id=auth.user.id, company_id=company_id,
            action="safety.emergency_landing_zone.retired",
            entity_type="safety_emergency_landing_zone", entity_id=record.id,
            details={
                "retired_at": payload.retired_at.isoformat(),
                "reason": payload.reason,
                "evidence": payload.evidence,
                "reference": payload.reference,
                "previous_verification_status": previous_status,
                "previous_verified_at": record.verified_at.isoformat() if record.verified_at else None,
                "previous_verification_reference": record.operator_confirmation_reference,
            },
            ip_address=get_client_ip(request), user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("/{landing_zone_id}/lifecycle-history", response_model=list[SafetyEmergencyLandingZoneLifecycleEventRead])
def list_emergency_landing_zone_lifecycle_history(
    company_id: UUID,
    landing_zone_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Return recorded lifecycle events; this is not a live suitability or availability assessment."""
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    zone = db.scalar(select(SafetyEmergencyLandingZone.id).where(
        SafetyEmergencyLandingZone.id == landing_zone_id,
        SafetyEmergencyLandingZone.company_id == company_id,
    ))
    if zone is None:
        raise HTTPException(status_code=404, detail="Emergency landing zone not found.")

    verifications = db.scalars(select(SafetyEmergencyLandingZoneVerificationEvent).where(
        SafetyEmergencyLandingZoneVerificationEvent.company_id == company_id,
        SafetyEmergencyLandingZoneVerificationEvent.landing_zone_id == landing_zone_id,
    )).all()
    audit_events = db.scalars(select(AuditLog).where(
        AuditLog.company_id == company_id,
        AuditLog.entity_type == "safety_emergency_landing_zone",
        AuditLog.entity_id == str(landing_zone_id),
        AuditLog.action.in_([
            "safety.emergency_landing_zone.created",
            "safety.emergency_landing_zone.review_required",
            "safety.emergency_landing_zone.retired",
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
            "operator_confirmed_by": event.operator_confirmed_by,
            "operator_confirmation_reference": event.operator_confirmation_reference,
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


@router.get("/{landing_zone_id}/verification-history", response_model=list[SafetyEmergencyLandingZoneVerificationEventRead])
def list_emergency_landing_zone_verification_history(
    company_id: UUID,
    landing_zone_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Return immutable verification snapshots, not present operational availability."""
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    zone = db.scalar(select(SafetyEmergencyLandingZone.id).where(
        SafetyEmergencyLandingZone.id == landing_zone_id,
        SafetyEmergencyLandingZone.company_id == company_id,
    ))
    if zone is None:
        raise HTTPException(status_code=404, detail="Emergency landing zone not found.")
    return list(db.scalars(
        select(SafetyEmergencyLandingZoneVerificationEvent).where(
            SafetyEmergencyLandingZoneVerificationEvent.company_id == company_id,
            SafetyEmergencyLandingZoneVerificationEvent.landing_zone_id == landing_zone_id,
        ).order_by(
            SafetyEmergencyLandingZoneVerificationEvent.verified_at,
            SafetyEmergencyLandingZoneVerificationEvent.created_at,
            SafetyEmergencyLandingZoneVerificationEvent.id,
        )
    ).all())



@router.get("/status", response_model=list[SafetyEmergencyLandingZoneStatusRead])
def list_emergency_landing_zone_status(
    company_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Return recorded verification currency without asserting live landing-zone availability."""
    require_company_permission(db, auth, company_id, "safety.incidents.read")
    today = date.today()
    records = db.scalars(
        select(SafetyEmergencyLandingZone)
        .where(SafetyEmergencyLandingZone.company_id == company_id)
        .order_by(SafetyEmergencyLandingZone.location_name, SafetyEmergencyLandingZone.id)
    ).all()
    result = []
    for record in records:
        if record.verification_status == "retired":
            currency = "retired"
        elif record.verification_status == "unverified":
            currency = "unverified"
        elif record.verification_status == "review_required":
            currency = "review_required"
        elif record.review_due_date is None:
            currency = "review_date_unspecified"
        elif record.review_due_date <= today:
            currency = "review_due"
        else:
            currency = "verified_within_review_date"
        result.append({
            "id": record.id,
            "company_id": record.company_id,
            "location_name": record.location_name,
            "verification_status": record.verification_status,
            "verification_currency": currency,
            "as_of_date": today,
            "review_due_date": record.review_due_date,
            "coordinates_recorded": record.latitude is not None and record.longitude is not None,
            "operator_suitability_confirmation_recorded": record.verification_status == "verified",
            "availability_confirmed": False,
        })
    return result
