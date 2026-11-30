from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import Employee, EmployeeQualification, EmployeeQualificationEvent
from app.schemas.employee_qualification import (
    EmployeeQualificationCreate,
    EmployeeQualificationEventRead,
    EmployeeQualificationRead,
    EmployeeQualificationSupersede,
    EmployeeQualificationTransition,
    EmployeeQualificationVerificationCreate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/employees/{employee_id}/qualifications",
    tags=["Employee Qualifications"],
)


def _get_employee(db: Session, company_id: UUID, employee_id: UUID, *, lock=False):
    statement = select(Employee).where(
        Employee.id == employee_id,
        Employee.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()
    employee = db.scalar(statement)
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found.")
    return employee


def _get_qualification(
    db: Session, company_id: UUID, employee_id: UUID, qualification_id: UUID, *, lock=False
):
    statement = select(EmployeeQualification).where(
        EmployeeQualification.id == qualification_id,
        EmployeeQualification.company_id == company_id,
        EmployeeQualification.employee_id == employee_id,
    )
    if lock:
        statement = statement.with_for_update()
    record = db.scalar(statement)
    if record is None:
        raise HTTPException(status_code=404, detail="Employee qualification not found.")
    return record


def _latest_verification(db: Session, record: EmployeeQualification):
    return db.scalar(
        select(EmployeeQualificationEvent)
        .where(
            EmployeeQualificationEvent.company_id == record.company_id,
            EmployeeQualificationEvent.employee_id == record.employee_id,
            EmployeeQualificationEvent.qualification_id == record.id,
            EmployeeQualificationEvent.event_type == "verification_recorded",
        )
        .order_by(
            EmployeeQualificationEvent.created_at.desc(),
            EmployeeQualificationEvent.id.desc(),
        )
        .limit(1)
    )


def _read_qualification(db: Session, record: EmployeeQualification):
    verification = _latest_verification(db, record)
    today = date.today()
    if record.record_status != "active":
        validity_status = record.record_status
    elif record.issue_date is not None and record.issue_date > today:
        validity_status = "not_yet_issued"
    elif record.expiry_date is not None and record.expiry_date < today:
        validity_status = "expired"
    elif record.issue_date is None:
        validity_status = "undated"
    else:
        validity_status = "current"

    return EmployeeQualificationRead(
        id=record.id,
        company_id=record.company_id,
        employee_id=record.employee_id,
        qualification_name=record.qualification_name,
        category_code=record.category_code,
        issuing_organisation=record.issuing_organisation,
        certificate_number=record.certificate_number,
        issue_date=record.issue_date,
        expiry_date=record.expiry_date,
        jurisdiction=record.jurisdiction,
        applicable_activities=record.applicable_activities,
        evidence_summary=record.evidence_summary,
        recorded_at=record.recorded_at,
        recorded_by_user_id=record.recorded_by_user_id,
        record_status=record.record_status,
        superseded_by_qualification_id=record.superseded_by_qualification_id,
        status_changed_at=record.status_changed_at,
        status_changed_by_user_id=record.status_changed_by_user_id,
        status_reason=record.status_reason,
        validity_status=validity_status,
        verification_status=(
            verification.verification_outcome if verification is not None else "unverified"
        ),
        latest_verification_event_id=verification.id if verification else None,
        latest_verification_at=verification.event_at if verification else None,
        latest_verification_method=verification.verification_method if verification else None,
        latest_verification_source=verification.verification_source if verification else None,
        latest_verification_concerns=verification.concerns if verification else None,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _audit(request, db, auth, company_id, action, record, details):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action=action,
        entity_type="employee_qualification",
        entity_id=record.id,
        details={
            "employee_id": str(record.employee_id),
            "qualification_name": record.qualification_name,
            **details,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.get("", response_model=list[EmployeeQualificationRead])
def list_employee_qualifications(
    company_id: UUID,
    employee_id: UUID,
    category_code: str | None = Query(default=None, max_length=60),
    record_status: str | None = Query(default=None, pattern="^(active|superseded|withdrawn)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "qualification_records.read")
    _get_employee(db, company_id, employee_id)
    statement = select(EmployeeQualification).where(
        EmployeeQualification.company_id == company_id,
        EmployeeQualification.employee_id == employee_id,
    )
    if category_code:
        statement = statement.where(
            EmployeeQualification.category_code == category_code.strip().upper()
        )
    if record_status:
        statement = statement.where(EmployeeQualification.record_status == record_status)
    records = db.scalars(
        statement.order_by(
            EmployeeQualification.recorded_at.desc(),
            EmployeeQualification.id.desc(),
        ).offset(offset).limit(limit)
    ).all()
    return [_read_qualification(db, record) for record in records]


@router.post("", response_model=EmployeeQualificationRead, status_code=201)
def create_employee_qualification(
    company_id: UUID,
    employee_id: UUID,
    payload: EmployeeQualificationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "qualification_records.manage")
    employee = _get_employee(db, company_id, employee_id, lock=True)
    if not employee.is_active:
        raise HTTPException(
            status_code=409,
            detail="A new qualification cannot be recorded for an inactive employee.",
        )

    now = datetime.now(timezone.utc)
    record = EmployeeQualification(
        company_id=company_id,
        employee_id=employee_id,
        qualification_name=payload.qualification_name,
        category_code=payload.category_code,
        issuing_organisation=payload.issuing_organisation,
        certificate_number=payload.certificate_number,
        issue_date=payload.issue_date,
        expiry_date=payload.expiry_date,
        jurisdiction=payload.jurisdiction,
        applicable_activities=payload.applicable_activities,
        evidence_summary=payload.evidence_summary,
        recorded_at=now,
        recorded_by_user_id=auth.user.id,
        record_status="active",
    )
    db.add(record)
    try:
        db.flush()
        _audit(
            request, db, auth, company_id, "employee.qualification_recorded", record,
            {
                "category_code": record.category_code,
                "issuing_organisation": record.issuing_organisation,
                "certificate_number_present": bool(record.certificate_number),
                "issue_date": record.issue_date.isoformat() if record.issue_date else None,
                "expiry_date": record.expiry_date.isoformat() if record.expiry_date else None,
            },
        )
        db.commit()
        db.refresh(record)
        return _read_qualification(db, record)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The qualification conflicts with an existing or incompatible record.",
        )
    except Exception:
        db.rollback()
        raise


@router.post(
    "/{qualification_id}/verifications",
    response_model=EmployeeQualificationRead,
    status_code=201,
)
def record_qualification_verification(
    company_id: UUID,
    employee_id: UUID,
    qualification_id: UUID,
    payload: EmployeeQualificationVerificationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "qualification_records.verify")
    _get_employee(db, company_id, employee_id, lock=True)
    record = _get_qualification(db, company_id, employee_id, qualification_id, lock=True)
    if record.record_status != "active":
        raise HTTPException(
            status_code=409,
            detail="A superseded or withdrawn qualification cannot receive a new verification decision.",
        )

    verified_at = payload.verified_at.astimezone(timezone.utc)
    if verified_at > datetime.now(timezone.utc):
        raise HTTPException(
            status_code=422,
            detail="A qualification verification cannot be recorded with a future verification time.",
        )

    event = EmployeeQualificationEvent(
        company_id=company_id,
        qualification_id=record.id,
        employee_id=employee_id,
        event_type="verification_recorded",
        event_at=payload.verified_at,
        actor_user_id=auth.user.id,
        verification_outcome=payload.verification_outcome,
        verification_method=payload.verification_method,
        original_document_inspected=payload.original_document_inspected,
        issuing_organisation_checked=payload.issuing_organisation_checked,
        verification_source=payload.verification_source,
        concerns=payload.concerns,
    )
    db.add(event)
    try:
        db.flush()
        _audit(
            request, db, auth, company_id, "employee.qualification_verification_recorded",
            record,
            {
                "verification_outcome": payload.verification_outcome,
                "verification_method": payload.verification_method,
                "original_document_inspected": payload.original_document_inspected,
                "issuing_organisation_checked": payload.issuing_organisation_checked,
                "verification_source_present": bool(payload.verification_source),
            },
        )
        db.commit()
        db.refresh(event)
        db.refresh(record)
        return _read_qualification(db, record)
    except Exception:
        db.rollback()
        raise


def _transition_qualification(
    *,
    company_id,
    employee_id,
    qualification_id,
    request,
    db,
    auth,
    action,
    permission_code,
    reason,
    replacement_qualification_id=None,
):
    require_company_permission(db, auth, company_id, permission_code)
    _get_employee(db, company_id, employee_id, lock=True)
    record = _get_qualification(db, company_id, employee_id, qualification_id, lock=True)
    if record.record_status != "active":
        raise HTTPException(
            status_code=409,
            detail="Only an active qualification record can be superseded or withdrawn.",
        )

    replacement = None
    if action == "superseded":
        if replacement_qualification_id is None or replacement_qualification_id == record.id:
            raise HTTPException(
                status_code=422,
                detail="A different replacement qualification record is required.",
            )
        replacement = _get_qualification(
            db, company_id, employee_id, replacement_qualification_id, lock=True
        )
        if replacement.record_status != "active":
            raise HTTPException(
                status_code=409,
                detail="The replacement qualification must be an active record.",
            )

    now = datetime.now(timezone.utc)
    record.record_status = action
    record.superseded_by_qualification_id = replacement.id if replacement else None
    record.status_changed_at = now
    record.status_changed_by_user_id = auth.user.id
    record.status_reason = reason
    event = EmployeeQualificationEvent(
        company_id=company_id,
        qualification_id=record.id,
        employee_id=employee_id,
        event_type=action,
        event_at=now,
        actor_user_id=auth.user.id,
        replacement_qualification_id=replacement.id if replacement else None,
        reason=reason,
    )
    db.add(event)
    try:
        db.flush()
        _audit(
            request, db, auth, company_id,
            f"employee.qualification_{action}", record,
            {
                "previous_status": "active",
                "new_status": action,
                "replacement_qualification_id": (
                    str(replacement.id) if replacement else None
                ),
                "reason": reason,
            },
        )
        db.commit()
        db.refresh(record)
        return _read_qualification(db, record)
    except Exception:
        db.rollback()
        raise


@router.post(
    "/{qualification_id}/supersede",
    response_model=EmployeeQualificationRead,
)
def supersede_employee_qualification(
    company_id: UUID,
    employee_id: UUID,
    qualification_id: UUID,
    payload: EmployeeQualificationSupersede,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    return _transition_qualification(
        company_id=company_id,
        employee_id=employee_id,
        qualification_id=qualification_id,
        request=request,
        db=db,
        auth=auth,
        action="superseded",
        permission_code="qualification_records.manage",
        reason=payload.reason,
        replacement_qualification_id=payload.replacement_qualification_id,
    )


@router.post(
    "/{qualification_id}/withdraw",
    response_model=EmployeeQualificationRead,
)
def withdraw_employee_qualification(
    company_id: UUID,
    employee_id: UUID,
    qualification_id: UUID,
    payload: EmployeeQualificationTransition,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    return _transition_qualification(
        company_id=company_id,
        employee_id=employee_id,
        qualification_id=qualification_id,
        request=request,
        db=db,
        auth=auth,
        action="withdrawn",
        permission_code="qualification_records.withdraw",
        reason=payload.reason,
    )


@router.get(
    "/{qualification_id}/history",
    response_model=list[EmployeeQualificationEventRead],
)
def list_employee_qualification_history(
    company_id: UUID,
    employee_id: UUID,
    qualification_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "qualification_records.read")
    _get_employee(db, company_id, employee_id)
    record = _get_qualification(db, company_id, employee_id, qualification_id)
    return db.scalars(
        select(EmployeeQualificationEvent)
        .where(
            EmployeeQualificationEvent.company_id == company_id,
            EmployeeQualificationEvent.employee_id == employee_id,
            EmployeeQualificationEvent.qualification_id == record.id,
        )
        .order_by(
            EmployeeQualificationEvent.created_at,
            EmployeeQualificationEvent.id,
        )
    ).all()
