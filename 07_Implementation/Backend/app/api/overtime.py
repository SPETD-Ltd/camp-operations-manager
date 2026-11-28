from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    AttendanceRecord,
    AttendanceWorkEntry,
    CompanyMembership,
    Department,
    Employee,
    EmploymentAssignment,
    MembershipRole,
    OvertimeRecord,
    OvertimeReviewEvent,
    Permission,
    Position,
    Project,
    Role,
    RolePermission,
    Site,
)
from app.schemas.overtime import (
    OvertimeActualUpdate,
    OvertimeCreate,
    OvertimeDecision,
    OvertimeRead,
    OvertimeReject,
    OvertimeReconciliation,
    OvertimeReviewEventRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.request_context import get_client_ip


router = APIRouter(
    prefix="/employees/{employee_id}/attendance/{attendance_id}/overtime",
    tags=["Overtime"],
)

MANUAL_REVIEW_CATEGORIES = {
    "saturday_afternoon",
    "sunday",
    "public_holiday",
    "security_exception",
}


def _employee(db, employee_id):
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(404, "Employee not found.")
    return employee


def _attendance(db, employee, attendance_id, lock=False):
    statement = select(AttendanceRecord).where(
        AttendanceRecord.id == attendance_id,
        AttendanceRecord.company_id == employee.company_id,
        AttendanceRecord.employee_id == employee.id,
    )
    if lock:
        statement = statement.with_for_update()
    record = db.scalar(statement)
    if record is None:
        raise HTTPException(404, "Attendance record not found.")
    return record


def _overtime(db, employee, attendance, overtime_id, lock=False):
    statement = select(OvertimeRecord).where(
        OvertimeRecord.id == overtime_id,
        OvertimeRecord.company_id == employee.company_id,
        OvertimeRecord.employee_id == employee.id,
        OvertimeRecord.attendance_id == attendance.id,
    )
    if lock:
        statement = statement.with_for_update()
    record = db.scalar(statement)
    if record is None:
        raise HTTPException(404, "Overtime record not found.")
    return record


def _permission(db, auth, employee, code):
    require_company_permission(db, auth, employee.company_id, code)


def _event(db, auth, record, action, notes=None, details=None):
    db.add(OvertimeReviewEvent(
        company_id=record.company_id,
        overtime_id=record.id,
        actor_user_id=auth.user.id,
        action=action,
        notes=notes,
        details=details,
        created_at=datetime.now(timezone.utc),
    ))


def _audit(db, auth, request, record, action, details=None):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=record.company_id,
        action=action,
        entity_type="overtime_record",
        entity_id=record.id,
        details=details,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


def _validate_reference(
    db, model, item_id, company_id, label, allow_inactive=False
):
    item = db.scalar(
        select(model).where(
            model.id == item_id,
            model.company_id == company_id,
        )
    )
    if item is None:
        raise HTTPException(404, f"{label} not found in this company.")
    if not item.is_active and not allow_inactive:
        raise HTTPException(409, f"Inactive {label.lower()} cannot be used.")


def _require_review_scope(db, auth, record):
    """Require overtime.review at company level or matching saved work scope."""

    scope_conditions = [MembershipRole.scope_type == "company"]

    if record.site_id is not None:
        scope_conditions.append(and_(
            MembershipRole.scope_type == "site",
            MembershipRole.site_id == record.site_id,
        ))
    if record.department_id is not None:
        scope_conditions.append(and_(
            MembershipRole.scope_type == "department",
            MembershipRole.department_id == record.department_id,
        ))
    if record.project_id is not None:
        scope_conditions.append(and_(
            MembershipRole.scope_type == "project",
            MembershipRole.project_id == record.project_id,
        ))

    allowed = db.scalar(
        select(MembershipRole.id)
        .join(
            CompanyMembership,
            CompanyMembership.id == MembershipRole.membership_id,
        )
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == record.company_id,
            CompanyMembership.is_active.is_(True),
            MembershipRole.company_id == record.company_id,
            MembershipRole.is_active.is_(True),
            Role.company_id == record.company_id,
            Role.is_system_role.is_(False),
            Permission.code == "overtime.review",
            or_(*scope_conditions),
        )
        .limit(1)
    )

    if allowed is None:
        raise HTTPException(
            403,
            "You are not authorised to review overtime in this work scope.",
        )


def _apply_review_state(record, reason):
    """Keep attendance-correction reconciliation flags until explicitly resolved."""
    if record.attendance_reconciliation_required:
        record.review_required = True
        record.review_reason = (
            "Attendance was corrected after overtime was recorded; "
            "reconcile overtime against the revised attendance."
        )
    else:
        record.review_required = reason is not None
        record.review_reason = reason


def _manual_review_reason(category, actual_hours, approved_hours, approval_status):
    reasons = []

    if category in MANUAL_REVIEW_CATEGORIES:
        reasons.append(f"{category.replace('_', ' ').capitalize()} requires policy review.")

    if actual_hours > approved_hours:
        reasons.append("Actual overtime exceeds approved hours.")

    if actual_hours > 0 and approval_status != "approved":
        reasons.append("Actual overtime was recorded without approval.")

    return " ".join(reasons) or None


@router.post("", response_model=OvertimeRead, status_code=status.HTTP_201_CREATED)
def create_overtime(
    employee_id: UUID,
    attendance_id: UUID,
    payload: OvertimeCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _employee(db, employee_id)
    _permission(db, auth, employee, "overtime.manage")
    attendance = _attendance(db, employee, attendance_id, lock=True)

    if attendance.status != "present":
        raise HTTPException(409, "Overtime requires a present attendance record.")

    assignment = db.scalar(
        select(EmploymentAssignment).where(
            EmploymentAssignment.id == payload.assignment_id,
            EmploymentAssignment.company_id == employee.company_id,
            EmploymentAssignment.employee_id == employee.id,
        ).with_for_update()
    )
    if assignment is None:
        raise HTTPException(404, "Employment assignment not found for this employee.")

    if attendance.work_date < assignment.start_date or (
        assignment.end_date is not None
        and attendance.work_date > assignment.end_date
    ):
        raise HTTPException(409, "Attendance date falls outside the selected assignment.")

    matching_work_entry = db.scalar(
        select(AttendanceWorkEntry.id).where(
            AttendanceWorkEntry.company_id == employee.company_id,
            AttendanceWorkEntry.attendance_id == attendance.id,
            AttendanceWorkEntry.employee_id == employee.id,
            AttendanceWorkEntry.assignment_id == assignment.id,
            AttendanceWorkEntry.site_id == payload.site_id,
            AttendanceWorkEntry.position_id == payload.position_id,
            AttendanceWorkEntry.project_id.is_not_distinct_from(
                payload.project_id
            ),
        ).limit(1)
    )
    if matching_work_entry is None:
        raise HTTPException(
            409,
            "Overtime context must match a work entry on this attendance record.",
        )

    # Exact attendance-entry matching establishes that these references
    # belong to recorded historical work, even if later deactivated.
    _validate_reference(
        db, Site, payload.site_id, employee.company_id, "Site",
        allow_inactive=True,
    )
    _validate_reference(
        db, Position, payload.position_id, employee.company_id, "Position",
        allow_inactive=True,
    )
    if payload.project_id is not None:
        _validate_reference(
            db, Project, payload.project_id, employee.company_id, "Project",
            allow_inactive=True,
        )

    existing_overtime = db.scalar(
        select(OvertimeRecord.id).where(
            OvertimeRecord.company_id == employee.company_id,
            OvertimeRecord.attendance_id == attendance.id,
            OvertimeRecord.employee_id == employee.id,
            OvertimeRecord.assignment_id == assignment.id,
            OvertimeRecord.site_id == payload.site_id,
            OvertimeRecord.position_id == payload.position_id,
            OvertimeRecord.project_id.is_not_distinct_from(payload.project_id),
        ).limit(1)
    )
    if existing_overtime is not None:
        raise HTTPException(
            409,
            "An overtime record already exists for this attendance work allocation.",
        )

    now = datetime.now(timezone.utc)
    requested = payload.requested_hours > 0
    actual = payload.actual_hours > 0
    approval_status = "pending" if requested else "not_requested"
    review_reason = _manual_review_reason(
        payload.category,
        payload.actual_hours,
        Decimal("0"),
        approval_status,
    )

    record = OvertimeRecord(
        company_id=employee.company_id,
        attendance_id=attendance.id,
        employee_id=employee.id,
        assignment_id=assignment.id,
        site_id=payload.site_id,
        department_id=assignment.department_id,
        position_id=payload.position_id,
        project_id=payload.project_id,
        work_date=attendance.work_date,
        category=payload.category,
        requested_hours=payload.requested_hours,
        approved_hours=Decimal("0"),
        actual_hours=payload.actual_hours,
        approval_status=approval_status,
        requested_by=auth.user.id if requested else None,
        requested_at=now if requested else None,
        actual_recorded_by=auth.user.id if actual else None,
        actual_recorded_at=now if actual else None,
        review_required=review_reason is not None,
        review_reason=review_reason,
        attendance_revision=attendance.revision,
        notes=payload.notes,
    )
    db.add(record)

    try:
        try:
            db.flush()
        except IntegrityError as exc:
            db.rollback()
            constraint_name = getattr(
                getattr(exc.orig, "diag", None), "constraint_name", None
            )
            if constraint_name in {
                "uq_overtime_allocation_no_project",
                "uq_overtime_allocation_with_project",
            }:
                raise HTTPException(
                    409,
                    "An overtime record already exists for this attendance work allocation.",
                ) from exc
            raise

        _event(
            db, auth, record, "created", payload.notes,
            {
                "requested_hours": str(record.requested_hours),
                "actual_hours": str(record.actual_hours),
                "approval_status": record.approval_status,
                "attendance_revision": record.attendance_revision,
            },
        )
        _audit(
            db, auth, request, record, "overtime.created",
            {
                "category": record.category,
                "requested_hours": str(record.requested_hours),
                "actual_hours": str(record.actual_hours),
                "approval_status": record.approval_status,
                "review_required": record.review_required,
            },
        )
        db.commit()
        db.refresh(record)
        return record
    except Exception:
        db.rollback()
        raise


@router.get("", response_model=list[OvertimeRead])
def list_overtime(
    employee_id: UUID,
    attendance_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _employee(db, employee_id)
    _permission(db, auth, employee, "overtime.read")
    attendance = _attendance(db, employee, attendance_id)

    return db.scalars(
        select(OvertimeRecord)
        .where(
            OvertimeRecord.company_id == employee.company_id,
            OvertimeRecord.employee_id == employee.id,
            OvertimeRecord.attendance_id == attendance.id,
        )
        .order_by(OvertimeRecord.created_at, OvertimeRecord.id)
        .offset(offset)
        .limit(limit)
    ).all()


@router.get("/{overtime_id}", response_model=OvertimeRead)
def get_overtime(
    employee_id: UUID,
    attendance_id: UUID,
    overtime_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _employee(db, employee_id)
    _permission(db, auth, employee, "overtime.read")
    attendance = _attendance(db, employee, attendance_id)
    return _overtime(db, employee, attendance, overtime_id)


@router.patch("/{overtime_id}/actual", response_model=OvertimeRead)
def update_actual_overtime(
    employee_id: UUID,
    attendance_id: UUID,
    overtime_id: UUID,
    payload: OvertimeActualUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _employee(db, employee_id)
    _permission(db, auth, employee, "overtime.manage")
    attendance = _attendance(db, employee, attendance_id)
    record = _overtime(db, employee, attendance, overtime_id, lock=True)

    before = record.actual_hours
    record.actual_hours = payload.actual_hours
    record.actual_recorded_by = auth.user.id
    record.actual_recorded_at = datetime.now(timezone.utc)
    if payload.notes is not None:
        record.notes = payload.notes.strip() or None

    reason = _manual_review_reason(
        record.category,
        record.actual_hours,
        record.approved_hours,
        record.approval_status,
    )
    _apply_review_state(record, reason)

    _event(
        db, auth, record, "actual_recorded", payload.notes,
        {"before": str(before), "after": str(record.actual_hours)},
    )
    _audit(
        db, auth, request, record, "overtime.actual_recorded",
        {
            "before": str(before),
            "after": str(record.actual_hours),
            "review_required": record.review_required,
        },
    )
    db.commit()
    db.refresh(record)
    return record


@router.post("/{overtime_id}/approve", response_model=OvertimeRead)
def approve_overtime(
    employee_id: UUID,
    attendance_id: UUID,
    overtime_id: UUID,
    payload: OvertimeDecision,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _employee(db, employee_id)
    attendance = _attendance(db, employee, attendance_id)
    record = _overtime(db, employee, attendance, overtime_id, lock=True)
    _require_review_scope(db, auth, record)

    if record.approval_status != "pending":
        raise HTTPException(409, "Only pending overtime requests can be approved.")
    if payload.approved_hours <= 0:
        raise HTTPException(422, "Approved hours must be greater than zero.")
    if payload.approved_hours > record.requested_hours:
        raise HTTPException(409, "Approved hours cannot exceed requested hours.")

    record.approved_hours = payload.approved_hours
    record.approval_status = "approved"
    record.approved_by = auth.user.id
    record.approved_at = datetime.now(timezone.utc)

    reason = _manual_review_reason(
        record.category,
        record.actual_hours,
        record.approved_hours,
        record.approval_status,
    )
    _apply_review_state(record, reason)

    _event(
        db, auth, record, "approved", payload.notes,
        {"approved_hours": str(record.approved_hours)},
    )
    _audit(
        db, auth, request, record, "overtime.approved",
        {
            "approved_hours": str(record.approved_hours),
            "review_required": record.review_required,
        },
    )
    db.commit()
    db.refresh(record)
    return record


@router.post("/{overtime_id}/reject", response_model=OvertimeRead)
def reject_overtime(
    employee_id: UUID,
    attendance_id: UUID,
    overtime_id: UUID,
    payload: OvertimeReject,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _employee(db, employee_id)
    attendance = _attendance(db, employee, attendance_id)
    record = _overtime(db, employee, attendance, overtime_id, lock=True)
    _require_review_scope(db, auth, record)

    if record.approval_status != "pending":
        raise HTTPException(409, "Only pending overtime requests can be rejected.")

    record.approved_hours = Decimal("0")
    record.approval_status = "rejected"
    record.approved_by = auth.user.id
    record.approved_at = datetime.now(timezone.utc)
    _apply_review_state(
        record,
        "Overtime request rejected; any actual hours require reconciliation.",
    )

    _event(db, auth, record, "rejected", payload.reason)
    _audit(
        db, auth, request, record, "overtime.rejected",
        {"reason": payload.reason, "actual_hours": str(record.actual_hours)},
    )
    db.commit()
    db.refresh(record)
    return record


@router.post("/{overtime_id}/reconcile", response_model=OvertimeRead)
def reconcile_overtime_attendance(
    employee_id: UUID,
    attendance_id: UUID,
    overtime_id: UUID,
    payload: OvertimeReconciliation,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _employee(db, employee_id)
    # Lock order matches attendance correction: attendance first, overtime second.
    attendance = _attendance(db, employee, attendance_id, lock=True)
    record = _overtime(db, employee, attendance, overtime_id, lock=True)
    _require_review_scope(db, auth, record)

    if not record.attendance_reconciliation_required:
        raise HTTPException(409, "This overtime record does not require attendance reconciliation.")

    if attendance.workflow_status != "approved":
        raise HTTPException(
            409,
            "Corrected attendance must be submitted and approved before overtime can be reconciled.",
        )

    if attendance.revision <= record.attendance_revision:
        raise HTTPException(
            409,
            "The approved attendance revision does not advance the overtime record's recorded revision.",
        )

    if attendance.status != "present":
        raise HTTPException(
            409,
            "Corrected attendance is not marked present; this overtime record requires separate manual resolution.",
        )

    matching_work_entry = db.scalar(
        select(AttendanceWorkEntry.id).where(
            AttendanceWorkEntry.company_id == record.company_id,
            AttendanceWorkEntry.attendance_id == attendance.id,
            AttendanceWorkEntry.employee_id == employee.id,
            AttendanceWorkEntry.assignment_id == record.assignment_id,
            AttendanceWorkEntry.site_id == record.site_id,
            AttendanceWorkEntry.position_id == record.position_id,
            AttendanceWorkEntry.project_id.is_not_distinct_from(record.project_id),
        ).limit(1)
    )
    if matching_work_entry is None:
        raise HTTPException(
            409,
            "Corrected attendance no longer contains this overtime work allocation; separate manual resolution is required.",
        )

    previous_revision = record.attendance_revision
    previous_reason = record.review_reason
    record.attendance_revision = attendance.revision
    record.attendance_reconciliation_required = False

    remaining_reason = _manual_review_reason(
        record.category,
        record.actual_hours,
        record.approved_hours,
        record.approval_status,
    )
    record.review_required = remaining_reason is not None
    record.review_reason = remaining_reason

    details = {
        "attendance_revision_before": previous_revision,
        "attendance_revision_after": attendance.revision,
        "previous_review_reason": previous_reason,
        "review_required_after": record.review_required,
        "review_reason_after": record.review_reason,
    }
    _event(db, auth, record, "reconciled", payload.reason, details)
    _audit(db, auth, request, record, "overtime.attendance_reconciled", details)

    db.commit()
    db.refresh(record)
    return record


@router.get("/{overtime_id}/review-history", response_model=list[OvertimeReviewEventRead])
def overtime_review_history(
    employee_id: UUID,
    attendance_id: UUID,
    overtime_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    employee = _employee(db, employee_id)
    _permission(db, auth, employee, "overtime.read")
    attendance = _attendance(db, employee, attendance_id)
    record = _overtime(db, employee, attendance, overtime_id)

    return db.scalars(
        select(OvertimeReviewEvent)
        .where(
            OvertimeReviewEvent.company_id == employee.company_id,
            OvertimeReviewEvent.overtime_id == record.id,
        )
        .order_by(OvertimeReviewEvent.created_at, OvertimeReviewEvent.id)
        .offset(offset)
        .limit(limit)
    ).all()
