from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission, require_employee_company_permission, require_scoped_permission
from app.database import get_db
from app.models import (
    AttendanceRecord,
    AttendanceReviewEvent,
    AttendanceWorkEntry,
    CompanyPayrollSettings,
    Employee,
    EmploymentAssignment,
    OvertimeRecord,
    OvertimeReviewEvent,
    Position,
    Project,
    Site,
)
from app.schemas.attendance import (
    AttendanceCreate,
    AttendanceCorrection,
    AttendanceDraftUpdate,
    AttendanceRead,
    AttendanceReviewAction,
    AttendanceReturnForCorrection,
    AttendanceReviewEventRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.employment_eligibility import require_employee_employment_on
from app.services.pay_rates import PayRateNotFoundError, resolve_pay_rate
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/employees/{employee_id}/attendance",
    tags=["Attendance"],
)


def _get_employee(db: Session, employee_id: UUID, *, lock=False) -> Employee:
    statement = select(Employee).where(Employee.id == employee_id)
    if lock:
        statement = statement.with_for_update()
    employee = db.scalar(statement)
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found.")
    return employee


def _require_record_permission(db, auth, record, permission):
    entries = db.scalars(
        select(AttendanceWorkEntry).where(
            AttendanceWorkEntry.company_id == record.company_id,
            AttendanceWorkEntry.attendance_id == record.id,
        )
    ).all()
    if not entries:
        require_company_permission(db, auth, record.company_id, permission)
        return
    for entry in entries:
        assignment = db.scalar(
            select(EmploymentAssignment).where(
                EmploymentAssignment.id == entry.assignment_id,
                EmploymentAssignment.company_id == record.company_id,
            )
        )
        if assignment is None:
            raise HTTPException(
                status_code=409,
                detail="The attendance work allocation references an unavailable assignment.",
            )
        require_scoped_permission(
            db, auth, record.company_id, permission,
            site_id=entry.site_id,
            project_id=entry.project_id,
            department_id=assignment.department_id,
        )


def _require_entries_permission(db, auth, company_id, entries, permission):
    # Absence/leave records have no work allocation to scope against, so only
    # a company-wide grant can authorise them. Never let an empty list bypass
    # the permission check.
    if not entries:
        require_company_permission(db, auth, company_id, permission)
        return

    for entry in entries:
        assignment = db.scalar(
            select(EmploymentAssignment).where(
                EmploymentAssignment.id == entry.assignment_id,
                EmploymentAssignment.company_id == company_id,
            )
        )
        if assignment is None:
            raise HTTPException(status_code=404, detail="Employment assignment not found.")
        require_scoped_permission(
            db, auth, company_id, permission,
            site_id=entry.site_id,
            department_id=assignment.department_id,
            project_id=entry.project_id,
        )


def _record_for_employee(db, employee_id, company_id, record_id):
    record = db.scalar(
        select(AttendanceRecord).where(
            AttendanceRecord.id == record_id,
            AttendanceRecord.employee_id == employee_id,
            AttendanceRecord.company_id == company_id,
        )
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Attendance record not found.")
    return record


def _read_record(db: Session, record: AttendanceRecord) -> AttendanceRead:
    entries = db.scalars(
        select(AttendanceWorkEntry)
        .where(
            AttendanceWorkEntry.company_id == record.company_id,
            AttendanceWorkEntry.attendance_id == record.id,
        )
        .order_by(AttendanceWorkEntry.created_at, AttendanceWorkEntry.id)
    ).all()

    return AttendanceRead.model_validate({
        "id": record.id,
        "company_id": record.company_id,
        "employee_id": record.employee_id,
        "work_date": record.work_date,
        "shift_type": record.shift_type,
        "status": record.status,
        "notes": record.notes,
        "revision": record.revision,
        "workflow_status": record.workflow_status,
        "submitted_by": record.submitted_by,
        "submitted_at": record.submitted_at,
        "approved_by": record.approved_by,
        "approved_at": record.approved_at,
        "work_entries": entries,
    })


def _validate_company_reference(
    db, model, item_id, company_id, label, allow_inactive=False
):
    if item_id is None:
        return

    item = db.scalar(
        select(model).where(
            model.id == item_id,
            model.company_id == company_id,
        )
    )
    if item is None:
        raise HTTPException(
            status_code=404,
            detail=f"{label} not found in this company.",
        )
    if not item.is_active and not allow_inactive:
        raise HTTPException(
            status_code=409,
            detail=f"Inactive {label.lower()} cannot be used for new attendance.",
        )


def _validate_work_entry(
    db, employee, work_date, entry, allow_inactive=False
):
    require_employee_employment_on(
        db,
        employee,
        work_date,
        detail="The employee must be employed on the recorded attendance date.",
    )
    assignment = db.scalar(
        select(EmploymentAssignment).where(
            EmploymentAssignment.id == entry.assignment_id,
            EmploymentAssignment.company_id == employee.company_id,
            EmploymentAssignment.employee_id == employee.id,
        ).with_for_update()
    )
    if assignment is None:
        raise HTTPException(
            status_code=404,
            detail="Employment assignment not found for this employee.",
        )

    if work_date < assignment.start_date or (
        assignment.end_date is not None and work_date > assignment.end_date
    ):
        raise HTTPException(
            status_code=409,
            detail="Attendance date falls outside the selected employment assignment.",
        )

    _validate_company_reference(
        db, Site, entry.site_id, employee.company_id, "Site", allow_inactive
    )
    _validate_company_reference(
        db, Position, entry.position_id, employee.company_id,
        "Position", allow_inactive
    )
    _validate_company_reference(
        db, Project, entry.project_id, employee.company_id,
        "Project", allow_inactive
    )


def _rain_rate_snapshot(db, employee, work_date, shift_type, entry):
    if entry.rain_hours <= 0:
        return None

    if shift_type in ("security_day", "security_night"):
        raise HTTPException(
            status_code=409,
            detail="Rain hours are not permitted on security shifts.",
        )

    position = db.scalar(
        select(Position).where(
            Position.id == entry.position_id,
            Position.company_id == employee.company_id,
        )
    )
    if position is None or not position.rain_day_eligible:
        raise HTTPException(
            status_code=409,
            detail="This position is not eligible for rain-day hours.",
        )

    try:
        pay_rate = resolve_pay_rate(
            db,
            company_id=employee.company_id,
            employee_id=employee.id,
            position_id=entry.position_id,
            work_date=work_date,
        )
    except PayRateNotFoundError:
        raise HTTPException(
            status_code=409,
            detail="A valid pay rate is required to confirm rain-day eligibility.",
        )

    if pay_rate.pay_type != "hourly":
        raise HTTPException(
            status_code=409,
            detail="Fixed-pay employees are not eligible for rain-day hours.",
        )

    settings = db.get(CompanyPayrollSettings, employee.company_id)
    if settings is None:
        raise HTTPException(
            status_code=409,
            detail="Company payroll settings must be configured before rain-day hours can be recorded.",
        )
    return Decimal(str(settings.rain_day_hourly_rate))


def _audit(db, auth, request, record, action, details):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=record.company_id,
        action=action,
        entity_type="attendance_record",
        entity_id=record.id,
        details=details,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.post("", response_model=AttendanceRead, status_code=status.HTTP_201_CREATED)
def create_attendance(
    employee_id: UUID,
    payload: AttendanceCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id, lock=True)
    _require_entries_permission(
        db, auth, employee.company_id, payload.work_entries, "attendance.manage"
    )

    rain_rates = []
    for entry in payload.work_entries:
        _validate_work_entry(db, employee, payload.work_date, entry)
        rain_rates.append(
            _rain_rate_snapshot(
                db, employee, payload.work_date, payload.shift_type, entry
            )
        )

    record = AttendanceRecord(
        company_id=employee.company_id,
        employee_id=employee.id,
        work_date=payload.work_date,
        shift_type=payload.shift_type,
        status=payload.status,
        notes=payload.notes,
    )
    db.add(record)

    try:
        db.flush()

        for entry, rain_rate in zip(payload.work_entries, rain_rates):
            db.add(AttendanceWorkEntry(
                company_id=employee.company_id,
                attendance_id=record.id,
                employee_id=employee.id,
                assignment_id=entry.assignment_id,
                site_id=entry.site_id,
                position_id=entry.position_id,
                project_id=entry.project_id,
                ordinary_hours=entry.ordinary_hours,
                rain_hours=entry.rain_hours,
                rain_rate_snapshot=rain_rate,
                notes=entry.notes,
            ))

        db.flush()
        _audit(
            db, auth, request, record, "attendance.created",
            {
                "work_date": record.work_date.isoformat(),
                "shift_type": record.shift_type,
                "status": record.status,
                "work_entry_count": len(payload.work_entries),
            },
        )
        db.commit()
        db.refresh(record)
        return _read_record(db, record)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An attendance record already exists for this employee, date and shift, or a reference is invalid.",
        )
    except Exception:
        db.rollback()
        raise




@router.put("/{record_id}/draft", response_model=AttendanceRead)
def update_attendance_draft(
    employee_id: UUID,
    record_id: UUID,
    payload: AttendanceDraftUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id, lock=True)
    record = _locked_record(db, employee_id, employee.company_id, record_id)

    _require_record_permission(db, auth, record, "attendance.manage")

    if record.workflow_status not in ("draft", "returned"):
        raise HTTPException(
            status_code=409,
            detail="Only draft or returned attendance records can be edited.",
        )
    rain_rates = _prepare_work_entry_rain_rates(
        db, auth, employee, record, payload, "attendance.manage"
    )

    before = _attendance_snapshot(db, record)
    after = {
        "work_date": payload.work_date.isoformat(),
        "shift_type": payload.shift_type,
        "status": payload.status,
        "notes": payload.notes,
        "work_entries": [
            {
                "assignment_id": str(entry.assignment_id),
                "site_id": str(entry.site_id),
                "position_id": str(entry.position_id),
                "project_id": str(entry.project_id) if entry.project_id else None,
                "ordinary_hours": str(entry.ordinary_hours),
                "rain_hours": str(entry.rain_hours),
                "rain_rate_snapshot": str(rate) if rate is not None else None,
                "notes": entry.notes,
            }
            for entry, rate in zip(payload.work_entries, rain_rates)
        ],
    }

    if _attendance_snapshots_equal(before, after):
        return _read_record(db, record)

    previous_revision = record.revision
    try:
        db.execute(
            delete(AttendanceWorkEntry).where(
                AttendanceWorkEntry.company_id == record.company_id,
                AttendanceWorkEntry.attendance_id == record.id,
            )
        )
        record.work_date = payload.work_date
        record.shift_type = payload.shift_type
        record.status = payload.status
        record.notes = payload.notes
        record.revision += 1

        for entry, rain_rate in zip(payload.work_entries, rain_rates):
            db.add(AttendanceWorkEntry(
                company_id=employee.company_id,
                attendance_id=record.id,
                employee_id=employee.id,
                assignment_id=entry.assignment_id,
                site_id=entry.site_id,
                position_id=entry.position_id,
                project_id=entry.project_id,
                ordinary_hours=entry.ordinary_hours,
                rain_hours=entry.rain_hours,
                rain_rate_snapshot=rain_rate,
                notes=entry.notes,
            ))

        overtime_count = _flag_related_overtime_for_attendance_revision(
            db, auth, request, record, previous_revision, payload.reason
        )
        details = {
            "reason": payload.reason,
            "revision_before": previous_revision,
            "revision_after": record.revision,
            "workflow_status": record.workflow_status,
            "before": before,
            "after": after,
            "overtime_records_flagged_for_reconciliation": overtime_count,
        }
        _record_review_event(
            db, auth, record, "draft_updated", payload.reason, details
        )
        _audit(db, auth, request, record, "attendance.draft_updated", details)
        db.commit()
        db.refresh(record)
        return _read_record(db, record)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The draft update conflicts with an existing attendance record or an invalid reference.",
        )
    except Exception:
        db.rollback()
        raise

@router.get("", response_model=list[AttendanceRead])
def list_attendance(
    employee_id: UUID,
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id)
    require_employee_company_permission(
        db, auth, employee.company_id, "attendance.read"
    )
    if from_date and to_date and from_date > to_date:
        raise HTTPException(
            status_code=422,
            detail="from_date cannot be after to_date.",
        )

    statement = select(AttendanceRecord).where(
        AttendanceRecord.company_id == employee.company_id,
        AttendanceRecord.employee_id == employee.id,
    )
    if from_date is not None:
        statement = statement.where(AttendanceRecord.work_date >= from_date)
    if to_date is not None:
        statement = statement.where(AttendanceRecord.work_date <= to_date)

    candidates = db.scalars(
        statement.order_by(
            AttendanceRecord.work_date.desc(),
            AttendanceRecord.shift_type,
            AttendanceRecord.id,
        )
    ).all()
    authorised = []
    for record in candidates:
        try:
            _require_record_permission(db, auth, record, "attendance.read")
        except HTTPException as exc:
            if exc.status_code != 403:
                raise
            continue
        authorised.append(record)
    return [_read_record(db, record) for record in authorised[offset:offset + limit]]


@router.get("/{record_id}", response_model=AttendanceRead)
def get_attendance(
    employee_id: UUID,
    record_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id)
    record = _record_for_employee(db, employee_id, employee.company_id, record_id)
    _require_record_permission(db, auth, record, "attendance.read")
    return _read_record(db, record)



def _locked_record(db, employee_id, company_id, record_id):
    record = db.scalar(
        select(AttendanceRecord)
        .where(
            AttendanceRecord.id == record_id,
            AttendanceRecord.employee_id == employee_id,
            AttendanceRecord.company_id == company_id,
        )
        .with_for_update()
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Attendance record not found.")
    return record


def _record_review_event(db, auth, record, action, notes, details=None):
    db.add(AttendanceReviewEvent(
        company_id=record.company_id,
        attendance_id=record.id,
        actor_user_id=auth.user.id,
        action=action,
        revision=record.revision,
        notes=notes,
        details=details,
        created_at=datetime.now(timezone.utc),
    ))


def _attendance_snapshot(db, record):
    entries = db.scalars(
        select(AttendanceWorkEntry)
        .where(
            AttendanceWorkEntry.company_id == record.company_id,
            AttendanceWorkEntry.attendance_id == record.id,
        )
        .order_by(AttendanceWorkEntry.created_at, AttendanceWorkEntry.id)
    ).all()

    return {
        "work_date": record.work_date.isoformat(),
        "shift_type": record.shift_type,
        "status": record.status,
        "notes": record.notes,
        "work_entries": [
            {
                "assignment_id": str(entry.assignment_id),
                "site_id": str(entry.site_id),
                "position_id": str(entry.position_id),
                "project_id": str(entry.project_id) if entry.project_id else None,
                "ordinary_hours": str(entry.ordinary_hours),
                "rain_hours": str(entry.rain_hours),
                "rain_rate_snapshot": (
                    str(entry.rain_rate_snapshot)
                    if entry.rain_rate_snapshot is not None else None
                ),
                "notes": entry.notes,
            }
            for entry in entries
        ],
    }


def _attendance_snapshots_equal(before, after):
    scalar_fields = ("work_date", "shift_type", "status", "notes")
    if any(before[field] != after[field] for field in scalar_fields):
        return False

    def entry_key(entry):
        return (
            entry["assignment_id"],
            entry["site_id"],
            entry["position_id"],
            entry["project_id"] or "",
            Decimal(entry["ordinary_hours"]),
            Decimal(entry["rain_hours"]),
            Decimal(entry["rain_rate_snapshot"] or "0"),
            entry["notes"] or "",
        )

    return sorted(map(entry_key, before["work_entries"])) == sorted(
        map(entry_key, after["work_entries"])
    )


def _prepare_work_entry_rain_rates(db, auth, employee, record, payload, permission):
    """Validate proposed allocations and preserve unchanged historical rain rates."""
    original_entries = db.scalars(
        select(AttendanceWorkEntry)
        .where(
            AttendanceWorkEntry.company_id == record.company_id,
            AttendanceWorkEntry.attendance_id == record.id,
        )
        .order_by(AttendanceWorkEntry.created_at, AttendanceWorkEntry.id)
        .with_for_update()
    ).all()
    unmatched_originals = list(original_entries)

    _require_entries_permission(
        db, auth, employee.company_id, payload.work_entries, permission
    )
    rain_rates = []
    for entry in payload.work_entries:
        allocation = (
            entry.assignment_id,
            entry.site_id,
            entry.position_id,
            entry.project_id,
        )
        candidates = [
            original for original in unmatched_originals
            if (
                original.assignment_id,
                original.site_id,
                original.position_id,
                original.project_id,
            ) == allocation
        ]
        _validate_work_entry(
            db, employee, payload.work_date, entry,
            allow_inactive=bool(candidates),
        )

        exact_match = next(
            (item for item in candidates if item.notes == entry.notes),
            None,
        )
        rain_matches = [item for item in candidates if item.rain_hours > 0]
        exact_rain_match = next(
            (item for item in rain_matches if item.notes == entry.notes),
            None,
        )
        same_historical_period = (
            record.work_date == payload.work_date
            and record.shift_type == payload.shift_type
        )

        if entry.rain_hours > 0 and same_historical_period:
            if exact_rain_match is not None:
                original = exact_rain_match
            elif len(rain_matches) == 1:
                original = rain_matches[0]
            elif len(rain_matches) > 1:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Historical rain-rate snapshots cannot be matched "
                        "unambiguously. This attendance correction needs "
                        "administrative review."
                    ),
                )
            else:
                original = exact_match or (candidates[0] if candidates else None)
        else:
            original = exact_match or (candidates[0] if candidates else None)

        if original is not None:
            unmatched_originals.remove(original)

        preserve_snapshot = (
            original is not None
            and same_historical_period
            and original.rain_hours > 0
            and entry.rain_hours > 0
        )
        if entry.rain_hours <= 0:
            rain_rate = None
        elif preserve_snapshot:
            if original.rain_rate_snapshot is None:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "The original rain-rate snapshot is missing. "
                        "This attendance record needs administrative review."
                    ),
                )
            rain_rate = original.rain_rate_snapshot
        else:
            rain_rate = _rain_rate_snapshot(
                db, employee, payload.work_date, payload.shift_type, entry
            )
        rain_rates.append(rain_rate)

    return rain_rates


def _flag_related_overtime_for_attendance_revision(
    db, auth, request, record, previous_revision, reason
):
    related_overtime = db.scalars(
        select(OvertimeRecord)
        .where(
            OvertimeRecord.company_id == record.company_id,
            OvertimeRecord.attendance_id == record.id,
        )
        .with_for_update()
    ).all()

    for overtime in related_overtime:
        overtime.attendance_reconciliation_required = True
        overtime.review_required = True
        overtime.review_reason = (
            "Attendance was corrected after overtime was recorded; "
            "reconcile overtime against the revised attendance."
        )
        db.add(OvertimeReviewEvent(
            company_id=overtime.company_id,
            overtime_id=overtime.id,
            actor_user_id=auth.user.id,
            action="reconciliation_required",
            notes=reason,
            details={
                "attendance_revision_before": previous_revision,
                "attendance_revision_after": record.revision,
            },
            created_at=datetime.now(timezone.utc),
        ))
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=overtime.company_id,
            action="overtime.reconciliation_required",
            entity_type="overtime_record",
            entity_id=overtime.id,
            details={
                "attendance_revision_before": previous_revision,
                "attendance_revision_after": record.revision,
                "reason": reason,
            },
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
    return len(related_overtime)


@router.post("/{record_id}/submit", response_model=AttendanceRead)
def submit_attendance(
    employee_id: UUID,
    record_id: UUID,
    payload: AttendanceReviewAction,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id)
    record = _locked_record(db, employee_id, employee.company_id, record_id)
    _require_record_permission(db, auth, record, "attendance.manage")

    if record.workflow_status not in ("draft", "returned"):
        raise HTTPException(
            status_code=409,
            detail="Only draft or returned attendance records can be submitted.",
        )

    now = datetime.now(timezone.utc)
    record.workflow_status = "submitted"
    record.submitted_by = auth.user.id
    record.submitted_at = now
    _record_review_event(db, auth, record, "submitted", payload.notes)
    _audit(
        db, auth, request, record, "attendance.submitted",
        {"revision": record.revision, "notes": payload.notes},
    )

    db.commit()
    db.refresh(record)
    return _read_record(db, record)




@router.post(
    "/{record_id}/return-for-correction",
    response_model=AttendanceRead,
)
def return_attendance_for_correction(
    employee_id: UUID,
    record_id: UUID,
    payload: AttendanceReturnForCorrection,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id)
    record = _locked_record(db, employee_id, employee.company_id, record_id)
    _require_record_permission(db, auth, record, "attendance.review")

    if record.workflow_status != "submitted":
        raise HTTPException(
            status_code=409,
            detail="Only submitted attendance records can be returned for correction.",
        )

    record.workflow_status = "returned"
    record.approved_by = None
    record.approved_at = None
    details = {
        "reason": payload.reason,
        "revision": record.revision,
        "previous_status": "submitted",
        "new_status": "returned",
    }
    _record_review_event(
        db, auth, record, "correction_requested", payload.reason, details
    )
    _audit(
        db, auth, request, record, "attendance.correction_requested", details
    )

    db.commit()
    db.refresh(record)
    return _read_record(db, record)


@router.post("/{record_id}/approve", response_model=AttendanceRead)
def approve_attendance(
    employee_id: UUID,
    record_id: UUID,
    payload: AttendanceReviewAction,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id)
    record = _locked_record(db, employee_id, employee.company_id, record_id)
    _require_record_permission(db, auth, record, "attendance.review")

    if record.workflow_status != "submitted":
        raise HTTPException(
            status_code=409,
            detail="Only submitted attendance records can be approved.",
        )

    now = datetime.now(timezone.utc)
    record.workflow_status = "approved"
    record.approved_by = auth.user.id
    record.approved_at = now
    _record_review_event(db, auth, record, "approved", payload.notes)
    _audit(
        db, auth, request, record, "attendance.approved",
        {"revision": record.revision, "notes": payload.notes},
    )

    db.commit()
    db.refresh(record)
    return _read_record(db, record)


@router.get(
    "/{record_id}/review-history",
    response_model=list[AttendanceReviewEventRead],
)
def get_attendance_review_history(
    employee_id: UUID,
    record_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id)
    record = _record_for_employee(
        db, employee_id, employee.company_id, record_id
    )
    _require_record_permission(db, auth, record, "attendance.read")

    return db.scalars(
        select(AttendanceReviewEvent)
        .where(
            AttendanceReviewEvent.company_id == employee.company_id,
            AttendanceReviewEvent.attendance_id == record.id,
        )
        .order_by(
            AttendanceReviewEvent.created_at,
            AttendanceReviewEvent.id,
        )
        .offset(offset)
        .limit(limit)
    ).all()



@router.post("/{record_id}/correct", response_model=AttendanceRead)
def correct_approved_attendance(
    employee_id: UUID,
    record_id: UUID,
    payload: AttendanceCorrection,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _get_employee(db, employee_id, lock=True)
    record = _locked_record(db, employee_id, employee.company_id, record_id)
    _require_record_permission(db, auth, record, "attendance.review")

    if record.workflow_status != "approved":
        raise HTTPException(
            status_code=409,
            detail="Only approved attendance records can be corrected.",
        )

    rain_rates = _prepare_work_entry_rain_rates(
        db, auth, employee, record, payload, "attendance.review"
    )

    before = _attendance_snapshot(db, record)
    after = {
        "work_date": payload.work_date.isoformat(),
        "shift_type": payload.shift_type,
        "status": payload.status,
        "notes": payload.notes,
        "work_entries": [
            {
                "assignment_id": str(entry.assignment_id),
                "site_id": str(entry.site_id),
                "position_id": str(entry.position_id),
                "project_id": str(entry.project_id) if entry.project_id else None,
                "ordinary_hours": str(entry.ordinary_hours),
                "rain_hours": str(entry.rain_hours),
                "rain_rate_snapshot": (
                    str(rain_rate) if rain_rate is not None else None
                ),
                "notes": entry.notes,
            }
            for entry, rain_rate in zip(payload.work_entries, rain_rates)
        ],
    }

    try:
        db.execute(
            delete(AttendanceWorkEntry).where(
                AttendanceWorkEntry.company_id == record.company_id,
                AttendanceWorkEntry.attendance_id == record.id,
            )
        )

        record.work_date = payload.work_date
        record.shift_type = payload.shift_type
        record.status = payload.status
        record.notes = payload.notes
        previous_revision = record.revision
        record.revision += 1
        record.workflow_status = "draft"
        record.submitted_by = None
        record.submitted_at = None
        record.approved_by = None
        record.approved_at = None

        for entry, rain_rate in zip(payload.work_entries, rain_rates):
            db.add(AttendanceWorkEntry(
                company_id=employee.company_id,
                attendance_id=record.id,
                employee_id=employee.id,
                assignment_id=entry.assignment_id,
                site_id=entry.site_id,
                position_id=entry.position_id,
                project_id=entry.project_id,
                ordinary_hours=entry.ordinary_hours,
                rain_hours=entry.rain_hours,
                rain_rate_snapshot=rain_rate,
                notes=entry.notes,
            ))

        overtime_count = _flag_related_overtime_for_attendance_revision(
            db, auth, request, record, previous_revision, payload.reason
        )

        details = {
            "reason": payload.reason,
            "before": before,
            "after": after,
            "overtime_records_flagged_for_reconciliation": overtime_count,
        }
        _record_review_event(
            db, auth, record, "corrected", payload.reason, details
        )
        _audit(
            db, auth, request, record, "attendance.corrected",
            {"revision": record.revision, **details},
        )

        db.commit()
        db.refresh(record)
        return _read_record(db, record)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The correction conflicts with an existing attendance record or an invalid reference.",
        )
    except Exception:
        db.rollback()
        raise
