from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import Employee, EmployeeExperienceEvent, EmployeeExperienceRecord
from app.schemas.employee_experience import (
    EmployeeExperienceCreate,
    EmployeeExperienceEventRead,
    EmployeeExperienceRead,
    EmployeeExperienceReviewCreate,
    EmployeeExperienceWithdraw,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/companies/{company_id}/employees/{employee_id}/experience",
    tags=["Employee Practical Experience"],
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


def _get_experience(
    db: Session, company_id: UUID, employee_id: UUID, experience_id: UUID, *, lock=False
):
    statement = select(EmployeeExperienceRecord).where(
        EmployeeExperienceRecord.id == experience_id,
        EmployeeExperienceRecord.company_id == company_id,
        EmployeeExperienceRecord.employee_id == employee_id,
    )
    if lock:
        statement = statement.with_for_update()
    record = db.scalar(statement)
    if record is None:
        raise HTTPException(status_code=404, detail="Employee experience record not found.")
    return record


def _latest_review(db: Session, record: EmployeeExperienceRecord):
    return db.scalar(
        select(EmployeeExperienceEvent)
        .where(
            EmployeeExperienceEvent.company_id == record.company_id,
            EmployeeExperienceEvent.employee_id == record.employee_id,
            EmployeeExperienceEvent.experience_id == record.id,
            EmployeeExperienceEvent.event_type == "review_recorded",
        )
        .order_by(
            EmployeeExperienceEvent.created_at.desc(),
            EmployeeExperienceEvent.id.desc(),
        )
        .limit(1)
    )


def _read_experience(db: Session, record: EmployeeExperienceRecord):
    review = _latest_review(db, record)
    return EmployeeExperienceRead(
        id=record.id,
        company_id=record.company_id,
        employee_id=record.employee_id,
        skill_or_activity=record.skill_or_activity,
        equipment_type_or_professional_area=record.equipment_type_or_professional_area,
        employer_or_organisation=record.employer_or_organisation,
        start_date=record.start_date,
        end_date=record.end_date,
        is_current=record.is_current,
        experience_duration_months=record.experience_duration_months,
        operating_conditions=record.operating_conditions,
        work_performed=record.work_performed,
        evidence_basis=record.evidence_basis,
        evidence_summary=record.evidence_summary,
        recorded_at=record.recorded_at,
        recorded_by_user_id=record.recorded_by_user_id,
        record_status=record.record_status,
        status_changed_at=record.status_changed_at,
        status_changed_by_user_id=record.status_changed_by_user_id,
        status_reason=record.status_reason,
        review_status=review.review_outcome if review is not None else "unreviewed",
        latest_review_event_id=review.id if review else None,
        latest_reviewed_at=review.event_at if review else None,
        latest_review_method=review.review_method if review else None,
        latest_review_source=review.review_source if review else None,
        latest_review_findings=review.findings if review else None,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _audit(request, db, auth, company_id, action, record, details):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action=action,
        entity_type="employee_experience_record",
        entity_id=record.id,
        details={
            "employee_id": str(record.employee_id),
            "skill_or_activity": record.skill_or_activity,
            **details,
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.get("", response_model=list[EmployeeExperienceRead])
def list_employee_experience(
    company_id: UUID,
    employee_id: UUID,
    evidence_basis: str | None = Query(
        default=None,
        pattern="^(self_reported|reference_supported|company_observed|external_documented)$",
    ),
    record_status: str | None = Query(default=None, pattern="^(active|withdrawn)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "experience_records.read")
    _get_employee(db, company_id, employee_id)
    statement = select(EmployeeExperienceRecord).where(
        EmployeeExperienceRecord.company_id == company_id,
        EmployeeExperienceRecord.employee_id == employee_id,
    )
    if evidence_basis:
        statement = statement.where(EmployeeExperienceRecord.evidence_basis == evidence_basis)
    if record_status:
        statement = statement.where(EmployeeExperienceRecord.record_status == record_status)
    records = db.scalars(
        statement.order_by(
            EmployeeExperienceRecord.recorded_at.desc(),
            EmployeeExperienceRecord.id.desc(),
        ).offset(offset).limit(limit)
    ).all()
    return [_read_experience(db, record) for record in records]


@router.post("", response_model=EmployeeExperienceRead, status_code=201)
def create_employee_experience(
    company_id: UUID,
    employee_id: UUID,
    payload: EmployeeExperienceCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "experience_records.manage")
    employee = _get_employee(db, company_id, employee_id, lock=True)
    if not employee.is_active:
        raise HTTPException(
            status_code=409,
            detail="A new experience record cannot be added to an inactive employee.",
        )

    now = datetime.now(timezone.utc)
    record = EmployeeExperienceRecord(
        company_id=company_id,
        employee_id=employee_id,
        skill_or_activity=payload.skill_or_activity,
        equipment_type_or_professional_area=payload.equipment_type_or_professional_area,
        employer_or_organisation=payload.employer_or_organisation,
        start_date=payload.start_date,
        end_date=payload.end_date,
        is_current=payload.is_current,
        experience_duration_months=payload.experience_duration_months,
        operating_conditions=payload.operating_conditions,
        work_performed=payload.work_performed,
        evidence_basis=payload.evidence_basis,
        evidence_summary=payload.evidence_summary,
        recorded_at=now,
        recorded_by_user_id=auth.user.id,
        record_status="active",
    )
    db.add(record)
    try:
        db.flush()
        _audit(
            request, db, auth, company_id, "employee.experience_recorded", record,
            {
                "evidence_basis": record.evidence_basis,
                "employer_or_organisation": record.employer_or_organisation,
                "start_date": record.start_date.isoformat() if record.start_date else None,
                "end_date": record.end_date.isoformat() if record.end_date else None,
            },
        )
        db.commit()
        db.refresh(record)
        return _read_experience(db, record)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The experience record conflicts with an existing or incompatible record.",
        )
    except Exception:
        db.rollback()
        raise


@router.post(
    "/{experience_id}/reviews",
    response_model=EmployeeExperienceRead,
    status_code=201,
)
def review_employee_experience(
    company_id: UUID,
    employee_id: UUID,
    experience_id: UUID,
    payload: EmployeeExperienceReviewCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "experience_records.review")
    _get_employee(db, company_id, employee_id, lock=True)
    record = _get_experience(db, company_id, employee_id, experience_id, lock=True)
    if record.record_status != "active":
        raise HTTPException(
            status_code=409,
            detail="A withdrawn experience record cannot receive a new review.",
        )

    reviewed_at = payload.reviewed_at.astimezone(timezone.utc)
    if reviewed_at > datetime.now(timezone.utc):
        raise HTTPException(
            status_code=422,
            detail="An experience review cannot be recorded with a future review time.",
        )

    event = EmployeeExperienceEvent(
        company_id=company_id,
        experience_id=record.id,
        employee_id=employee_id,
        event_type="review_recorded",
        event_at=payload.reviewed_at,
        actor_user_id=auth.user.id,
        review_outcome=payload.review_outcome,
        review_method=payload.review_method,
        review_source=payload.review_source,
        findings=payload.findings,
    )
    db.add(event)
    try:
        db.flush()
        _audit(
            request, db, auth, company_id, "employee.experience_review_recorded", record,
            {
                "review_outcome": payload.review_outcome,
                "review_method": payload.review_method,
                "review_source_present": bool(payload.review_source),
            },
        )
        db.commit()
        db.refresh(event)
        db.refresh(record)
        return _read_experience(db, record)
    except Exception:
        db.rollback()
        raise


@router.post(
    "/{experience_id}/withdraw",
    response_model=EmployeeExperienceRead,
)
def withdraw_employee_experience(
    company_id: UUID,
    employee_id: UUID,
    experience_id: UUID,
    payload: EmployeeExperienceWithdraw,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "experience_records.withdraw")
    _get_employee(db, company_id, employee_id, lock=True)
    record = _get_experience(db, company_id, employee_id, experience_id, lock=True)
    if record.record_status != "active":
        raise HTTPException(
            status_code=409,
            detail="This experience record has already been withdrawn.",
        )

    now = datetime.now(timezone.utc)
    record.record_status = "withdrawn"
    record.status_changed_at = now
    record.status_changed_by_user_id = auth.user.id
    record.status_reason = payload.reason
    db.add(
        EmployeeExperienceEvent(
            company_id=company_id,
            experience_id=record.id,
            employee_id=employee_id,
            event_type="withdrawn",
            event_at=now,
            actor_user_id=auth.user.id,
            reason=payload.reason,
        )
    )
    try:
        db.flush()
        _audit(
            request, db, auth, company_id, "employee.experience_withdrawn", record,
            {"previous_status": "active", "new_status": "withdrawn", "reason": payload.reason},
        )
        db.commit()
        db.refresh(record)
        return _read_experience(db, record)
    except Exception:
        db.rollback()
        raise


@router.get(
    "/{experience_id}/history",
    response_model=list[EmployeeExperienceEventRead],
)
def list_employee_experience_history(
    company_id: UUID,
    employee_id: UUID,
    experience_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "experience_records.read")
    _get_employee(db, company_id, employee_id)
    record = _get_experience(db, company_id, employee_id, experience_id)
    return db.scalars(
        select(EmployeeExperienceEvent)
        .where(
            EmployeeExperienceEvent.company_id == company_id,
            EmployeeExperienceEvent.employee_id == employee_id,
            EmployeeExperienceEvent.experience_id == record.id,
        )
        .order_by(
            EmployeeExperienceEvent.created_at,
            EmployeeExperienceEvent.id,
        )
    ).all()
