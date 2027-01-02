from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    Employee, Project, InventoryStockIssue, InventoryStockReturn, InventoryStockReturnLine, InventoryStockTransaction, InventoryStockTransactionLine, InventoryItem, InventoryLocation, InventoryStockRequest, MachineryAsset, MachineryInspectionChecklistTemplate, MachineryType, MachineryCategory, MachineryInspection, MachineryBreakdown,
    MachineryDefect, MachineryDefectLifecycleEvent, MachineryDefectAssignmentEvent, MachineryBreakdownLifecycleEvent, MachineryBreakdownRepair, MachineryRepair, MachineryRepairDefect,
    MachineryRepairProgressEvent, MachineryRepairAssignment, MachineryRepairAssignmentEvent, MachineryRepairLabourEntry, MachineryRepairLabourApprovalEvent, MachineryRepairPartIssue, MachineryRepairPartDisposition, MachineryMaintenanceEvent, MachineryMaintenancePartIssue, MachineryFuelIssue, MachineryExternalServiceRecord,
    MachineryMeterReading, MachineryMeterReadingCorrection, MachineryOperatorAssignment,
    MachineryOperationalStatusEvent,
)
from app.request_context import get_client_ip
from app.schemas.machinery_workshop import (
    MachineryInspectionCreate, MachineryInspectionRead,
    MachineryInspectionChecklistTemplateCreate, MachineryInspectionChecklistTemplateRead,
    MachineryBreakdownCreate, MachineryBreakdownRead, MachineryBreakdownLifecycleEventRead,
    MachineryDefectCreate, MachineryDefectRead, MachineryDefectTransition, MachineryDefectLifecycleEventRead, MachineryDefectAssignmentCreate, MachineryDefectAssignmentEventRead,
    MachineryRepairCreate, MachineryRepairRead, MachineryRepairTransition,
    MachineryOperationalOverviewRead, MachineryRepairAssignmentCreate, MachineryRepairAssignmentRead, MachineryRepairAssignmentEnd, MachineryRepairAssignmentEventRead, MachineryRepairProgressEventRead,
    MachineryOperationalStatusCreate, MachineryOperationalStatusRead, MachineryOperationalStatusEventRead,
    MachineryRepairLabourEntryCreate, MachineryRepairLabourEntryRead, MachineryRepairLabourApprovalCreate, MachineryRepairLabourApprovalRead,
    MachineryExternalServiceRecordCreate, MachineryExternalServiceRecordRead, MachineryFuelIssueCreate, MachineryFuelIssueRead, MachineryFuelIssueSummaryRead, MachineryFuelIssueOperatorSummaryRead, MachineryFuelIssueProjectSummaryRead, MachineryFuelIssueMeterIntervalRead,
    MachineryRepairPartIssueCreate, MachineryRepairPartIssueRead, MachineryRepairPartDispositionCreate, MachineryRepairPartDispositionRead,
    MachineryRepairExecutionSummaryRead, MachineryRepairCompletionVerificationCreate,
    MachineryRepairFuelIssueCreate, MachineryRepairHandoverAcknowledgementCreate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.employment_eligibility import require_employee_employment_on
from app.services.safety_restrictions import get_effective_safety_restrictions


router = APIRouter(prefix="/companies/{company_id}/machinery", tags=["Machinery Workshop"])


def _audit(db, auth, request, company_id, entity_type, entity_id, action, details):
    record_audit_event(
        db, actor_user_id=auth.user.id, company_id=company_id, action=action,
        entity_type=entity_type, entity_id=entity_id, details=details,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


def _asset(db, company_id, asset_id, active=True, *, for_update=False):
    stmt = select(MachineryAsset).where(
        MachineryAsset.id == asset_id, MachineryAsset.company_id == company_id
    )
    if active:
        stmt = stmt.where(MachineryAsset.lifecycle_status == "active")
    if for_update:
        stmt = stmt.with_for_update()
    asset = db.scalar(stmt)
    if asset is None:
        raise HTTPException(404, "Active machinery asset not found.")
    return asset


def _employee(db, company_id, employee_id, *, effective_date=None):
    statement = select(Employee).where(
        Employee.id == employee_id, Employee.company_id == company_id,
    )
    if effective_date is None:
        statement = statement.where(Employee.is_active.is_(True))
    employee = db.scalar(statement.with_for_update())
    if employee is None:
        raise HTTPException(404, "Active company employee not found.")
    if effective_date is not None:
        require_employee_employment_on(
            db,
            employee,
            effective_date,
            detail="The employee must be employed on the recorded machinery-work date.",
        )
    return employee


def _require_no_employee_task_restriction(
    db, company_id, employee_id, at, *, detail
):
    now = datetime.now(timezone.utc)
    for evaluation_at in (at, now):
        restrictions = get_effective_safety_restrictions(
            db,
            company_id,
            evaluation_at,
            targets=[("employee", employee_id)],
            restriction_types={"employee_task_restricted", "activity_suspended"},
            for_update=True,
            limit=1,
        )
        if restrictions:
            raise HTTPException(status_code=409, detail=detail)


def _active_machine_restrictions(db, company_id, asset_id, at):
    """Lock and return formal machine restrictions effective at a given instant."""
    return get_effective_safety_restrictions(
        db,
        company_id,
        at,
        targets=[("machine", asset_id)],
        for_update=True,
    )


def _integrity_conflict(db, detail):
    db.rollback()
    raise HTTPException(409, detail)


def _ensure_repair_has_no_closed_linked_defects(db, company_id, repair_id):
    closed_linked_defect = db.scalar(
        select(MachineryDefect.id)
        .join(
            MachineryRepairDefect,
            (MachineryRepairDefect.defect_id == MachineryDefect.id)
            & (MachineryRepairDefect.company_id == MachineryDefect.company_id),
        )
        .where(
            MachineryRepairDefect.company_id == company_id,
            MachineryRepairDefect.repair_id == repair_id,
            MachineryDefect.status == "closed",
        )
        .with_for_update(of=MachineryDefect)
        .limit(1)
    )
    if closed_linked_defect is not None:
        raise HTTPException(
            409,
            "A repair linked to a closed machinery defect cannot be changed.",
        )


@router.post("/inspection-checklist-templates", response_model=MachineryInspectionChecklistTemplateRead, status_code=201)
def create_inspection_checklist_template(
    company_id: UUID, payload: MachineryInspectionChecklistTemplateCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    if payload.machinery_category_id is not None:
        scope = db.scalar(select(MachineryCategory).where(
            MachineryCategory.id == payload.machinery_category_id,
            MachineryCategory.company_id == company_id,
            MachineryCategory.is_active.is_(True),
        ))
    else:
        scope = db.scalar(select(MachineryType).where(
            MachineryType.id == payload.machinery_type_id,
            MachineryType.company_id == company_id,
            MachineryType.is_active.is_(True),
        ))
    if scope is None:
        raise HTTPException(404, "Active machinery category or type not found.")

    prior = db.scalars(
        select(MachineryInspectionChecklistTemplate)
        .where(
            MachineryInspectionChecklistTemplate.company_id == company_id,
            MachineryInspectionChecklistTemplate.template_code == payload.template_code,
        )
        .order_by(MachineryInspectionChecklistTemplate.version.desc())
        .with_for_update()
    ).all()
    if prior and any(
        previous.inspection_type != payload.inspection_type
        or previous.machinery_category_id != payload.machinery_category_id
        or previous.machinery_type_id != payload.machinery_type_id
        for previous in prior
    ):
        raise HTTPException(409, "A template code cannot be reused for a different scope or inspection type.")
    version = (prior[0].version + 1) if prior else 1
    for previous in prior:
        if previous.is_active:
            previous.is_active = False

    template = MachineryInspectionChecklistTemplate(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        version=version,
        items=[item.model_dump() for item in payload.items],
        **payload.model_dump(exclude={"items"}),
    )
    db.add(template)
    try:
        db.flush()
        _audit(db, auth, request, company_id, "machinery_inspection_checklist_template",
               template.id, "machinery_inspection_checklist_template.version_created", {
                   "template_code": template.template_code,
                   "version": template.version,
                   "inspection_type": template.inspection_type,
                   "item_count": len(template.items),
               })
        db.commit()
        db.refresh(template)
        return template
    except IntegrityError:
        _integrity_conflict(db, "Checklist template conflicts with an existing version or invalid scope.")
    except Exception:
        db.rollback()
        raise


@router.get("/inspection-checklist-templates", response_model=list[MachineryInspectionChecklistTemplateRead])
def list_inspection_checklist_templates(
    company_id: UUID, include_inactive: bool = False,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    stmt = select(MachineryInspectionChecklistTemplate).where(
        MachineryInspectionChecklistTemplate.company_id == company_id
    )
    if not include_inactive:
        stmt = stmt.where(MachineryInspectionChecklistTemplate.is_active.is_(True))
    return db.scalars(stmt.order_by(
        MachineryInspectionChecklistTemplate.template_code,
        MachineryInspectionChecklistTemplate.version.desc(),
    )).all()


@router.post("/assets/{asset_id}/inspections", response_model=MachineryInspectionRead, status_code=201)
def create_inspection(
    company_id: UUID, asset_id: UUID, payload: MachineryInspectionCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    _asset(db, company_id, asset_id)
    _employee(db, company_id, payload.inspector_employee_id, effective_date=payload.inspected_at.date())
    _require_no_employee_task_restriction(
        db, company_id, payload.inspector_employee_id, payload.inspected_at,
        detail="An effective employee safety restriction prevents this machinery inspection.",
    )
    template = None
    if payload.checklist_template_id is not None:
        template = db.scalar(select(MachineryInspectionChecklistTemplate).where(
            MachineryInspectionChecklistTemplate.id == payload.checklist_template_id,
            MachineryInspectionChecklistTemplate.company_id == company_id,
            MachineryInspectionChecklistTemplate.is_active.is_(True),
        ))
        if template is None:
            raise HTTPException(404, "Active inspection checklist template not found.")
        asset = _asset(db, company_id, asset_id)
        machinery_type = db.scalar(select(MachineryType).where(
            MachineryType.id == asset.machinery_type_id,
            MachineryType.company_id == company_id,
        ))
        applicable = (
            template.inspection_type == payload.inspection_type
            and (
                template.machinery_type_id == asset.machinery_type_id
                or (
                    template.machinery_category_id is not None
                    and machinery_type is not None
                    and template.machinery_category_id == machinery_type.category_id
                )
            )
        )
        if not applicable:
            raise HTTPException(409, "Checklist template does not apply to this asset and inspection type.")
        template_items = {item["item_code"].casefold(): item for item in template.items}
        submitted_items = {item.item_code.casefold(): item for item in payload.checklist_results}
        if not submitted_items:
            raise HTTPException(422, "A completed result is required for every checklist template item.")
        unknown_codes = set(submitted_items) - set(template_items)
        missing_codes = set(template_items) - set(submitted_items)
        if unknown_codes or missing_codes:
            raise HTTPException(422, "Checklist results must contain every template item exactly once and no unknown items.")
        checklist_results = []
        for item_code, template_item in template_items.items():
            submitted = submitted_items[item_code]
            if submitted.label != template_item["label"]:
                raise HTTPException(422, "Checklist item labels must match the selected template version.")
            if submitted.result == "not_checked":
                raise HTTPException(422, "Template checklist items must be checked or marked not applicable.")
            checklist_results.append(submitted.model_dump())
    else:
        checklist_results = [item.model_dump() for item in payload.checklist_results]

    inspection = MachineryInspection(
        company_id=company_id, machinery_asset_id=asset_id,
        created_by_user_id=auth.user.id,
        checklist_template_id=template.id if template else None,
        checklist_template_version=template.version if template else None,
        checklist_results=checklist_results,
        **payload.model_dump(exclude={"checklist_template_id", "checklist_results"}),
    )
    db.add(inspection)
    try:
        db.flush()
        _audit(db, auth, request, company_id, "machinery_inspection", inspection.id,
               "machinery_inspection.recorded", {
                   "asset_id": str(asset_id), "inspection_type": inspection.inspection_type,
                   "outcome": inspection.outcome, "machine_condition": inspection.machine_condition,
                   "checklist_item_count": len(inspection.checklist_results or []),
                   "failed_checklist_item_count": sum(1 for item in (inspection.checklist_results or []) if item.get("result") == "fail"),
               })
        db.commit()
        db.refresh(inspection)
        return inspection
    except IntegrityError:
        _integrity_conflict(db, "Inspection references an invalid company employee, project or location.")
    except Exception:
        db.rollback()
        raise


@router.get("/assets/{asset_id}/inspections", response_model=list[MachineryInspectionRead])
def list_inspections(
    company_id: UUID, asset_id: UUID, limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0), db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    _asset(db, company_id, asset_id, active=False)
    return db.scalars(select(MachineryInspection).where(
        MachineryInspection.company_id == company_id,
        MachineryInspection.machinery_asset_id == asset_id,
    ).order_by(MachineryInspection.inspected_at.desc(), MachineryInspection.id)
      .offset(offset).limit(limit)).all()


@router.post("/assets/{asset_id}/breakdowns", response_model=MachineryBreakdownRead, status_code=201)
def report_breakdown(
    company_id: UUID, asset_id: UUID, payload: MachineryBreakdownCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    _asset(db, company_id, asset_id)
    _employee(db, company_id, payload.reported_by_employee_id, effective_date=payload.reported_at.date())
    breakdown = MachineryBreakdown(
        company_id=company_id, machinery_asset_id=asset_id,
        created_by_user_id=auth.user.id, **payload.model_dump(),
    )
    db.add(breakdown)
    try:
        db.flush()
        db.add(MachineryBreakdownLifecycleEvent(
            company_id=company_id, breakdown_id=breakdown.id,
            previous_status=None, new_status=breakdown.status,
            recorded_by_employee_id=breakdown.reported_by_employee_id,
            created_by_user_id=auth.user.id, recorded_at=breakdown.reported_at,
            notes=f"Breakdown reported: {breakdown.description}",
        ))
        _audit(db, auth, request, company_id, "machinery_breakdown", breakdown.id,
               "machinery_breakdown.reported", {
                   "asset_id": str(asset_id), "machine_stopped": breakdown.machine_stopped,
                   "safety_concern": breakdown.safety_concern,
               })
        db.commit()
        db.refresh(breakdown)
        return breakdown
    except IntegrityError:
        _integrity_conflict(db, "Breakdown references an invalid company employee, project or location.")
    except Exception:
        db.rollback()
        raise


@router.get("/assets/{asset_id}/breakdowns", response_model=list[MachineryBreakdownRead])
def list_breakdowns(
    company_id: UUID, asset_id: UUID, breakdown_status: str | None = Query(None, alias="status"),
    limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    _asset(db, company_id, asset_id, active=False)
    stmt = select(MachineryBreakdown).where(
        MachineryBreakdown.company_id == company_id,
        MachineryBreakdown.machinery_asset_id == asset_id,
    )
    if breakdown_status:
        stmt = stmt.where(MachineryBreakdown.status == breakdown_status)
    return db.scalars(stmt.order_by(MachineryBreakdown.reported_at.desc())
                      .offset(offset).limit(limit)).all()



@router.get("/breakdowns/{breakdown_id}/lifecycle-events", response_model=list[MachineryBreakdownLifecycleEventRead])
def list_breakdown_lifecycle_events(
    company_id: UUID, breakdown_id: UUID,
    limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    breakdown = db.scalar(select(MachineryBreakdown).where(
        MachineryBreakdown.id == breakdown_id,
        MachineryBreakdown.company_id == company_id,
    ))
    if breakdown is None:
        raise HTTPException(404, "Machinery breakdown not found.")
    return db.scalars(select(MachineryBreakdownLifecycleEvent).where(
        MachineryBreakdownLifecycleEvent.company_id == company_id,
        MachineryBreakdownLifecycleEvent.breakdown_id == breakdown_id,
    ).order_by(
        MachineryBreakdownLifecycleEvent.recorded_at,
        MachineryBreakdownLifecycleEvent.id,
    ).offset(offset).limit(limit)).all()


@router.post("/assets/{asset_id}/defects", response_model=MachineryDefectRead, status_code=201)
def report_defect(
    company_id: UUID, asset_id: UUID, payload: MachineryDefectCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    _asset(db, company_id, asset_id)
    _employee(db, company_id, payload.reported_by_employee_id, effective_date=payload.reported_at.date())
    if payload.assigned_to_employee_id:
        _employee(db, company_id, payload.assigned_to_employee_id, effective_date=payload.reported_at.date())
        _require_no_employee_task_restriction(
            db, company_id, payload.assigned_to_employee_id, payload.reported_at,
            detail="An effective employee safety restriction prevents assigning this machinery defect.",
        )
    inspection = None
    if payload.inspection_id:
        inspection = db.scalar(select(MachineryInspection).where(
            MachineryInspection.id == payload.inspection_id,
            MachineryInspection.company_id == company_id,
            MachineryInspection.machinery_asset_id == asset_id,
        ))
        if inspection is None:
            raise HTTPException(404, "Inspection not found for this asset.")
    if payload.checklist_item_code is not None:
        if inspection is None:
            raise HTTPException(422, "A checklist item link requires an inspection.")
        checklist_item = next(
            (
                item for item in (inspection.checklist_results or [])
                if isinstance(item, dict)
                and isinstance(item.get("item_code"), str)
                and item["item_code"].casefold() == payload.checklist_item_code.casefold()
            ),
            None,
        )
        if checklist_item is None:
            raise HTTPException(422, "Checklist item was not recorded on this inspection.")
        if checklist_item.get("result") != "fail":
            raise HTTPException(422, "A defect can only link to a failed checklist item.")
        checklist_item_code = checklist_item["item_code"]
    else:
        checklist_item_code = None
    if payload.breakdown_id:
        breakdown = db.scalar(select(MachineryBreakdown).where(
            MachineryBreakdown.id == payload.breakdown_id,
            MachineryBreakdown.company_id == company_id,
            MachineryBreakdown.machinery_asset_id == asset_id,
        ))
        if breakdown is None:
            raise HTTPException(404, "Breakdown not found for this asset.")
    defect_data = payload.model_dump()
    defect_data["checklist_item_code"] = checklist_item_code
    defect = MachineryDefect(
        company_id=company_id, machinery_asset_id=asset_id,
        created_by_user_id=auth.user.id, **defect_data,
    )
    db.add(defect)
    try:
        db.flush()
        if defect.assigned_to_employee_id is not None:
            db.add(MachineryDefectAssignmentEvent(
                company_id=company_id,
                defect_id=defect.id,
                previous_assignee_employee_id=None,
                new_assignee_employee_id=defect.assigned_to_employee_id,
                recorded_by_employee_id=defect.reported_by_employee_id,
                created_by_user_id=auth.user.id,
                recorded_at=defect.reported_at,
                notes="Initial assignment recorded when the defect was reported.",
            ))
        _audit(db, auth, request, company_id, "machinery_defect", defect.id,
               "machinery_defect.reported", {
                   "asset_id": str(asset_id), "severity": defect.severity,
                   "category": defect.category, "safety_related": defect.safety_related,
                   "operation_restricted": defect.operation_restricted,
               })
        db.commit()
        db.refresh(defect)
        return defect
    except IntegrityError:
        _integrity_conflict(db, "Defect references invalid company data.")
    except Exception:
        db.rollback()
        raise


@router.get("/assets/{asset_id}/defects", response_model=list[MachineryDefectRead])
def list_defects(
    company_id: UUID, asset_id: UUID, defect_status: str | None = Query(None, alias="status"),
    limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    _asset(db, company_id, asset_id, active=False)
    stmt = select(MachineryDefect).where(
        MachineryDefect.company_id == company_id, MachineryDefect.machinery_asset_id == asset_id
    )
    if defect_status:
        stmt = stmt.where(MachineryDefect.status == defect_status)
    return db.scalars(stmt.order_by(MachineryDefect.reported_at.desc())
                      .offset(offset).limit(limit)).all()


@router.get(
    "/defects/{defect_id}/lifecycle-events",
    response_model=list[MachineryDefectLifecycleEventRead],
)
def list_defect_lifecycle_events(
    company_id: UUID, defect_id: UUID,
    limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    defect = db.scalar(select(MachineryDefect.id).where(
        MachineryDefect.id == defect_id, MachineryDefect.company_id == company_id,
    ))
    if defect is None:
        raise HTTPException(404, "Machinery defect not found.")
    return db.scalars(
        select(MachineryDefectLifecycleEvent).where(
            MachineryDefectLifecycleEvent.company_id == company_id,
            MachineryDefectLifecycleEvent.defect_id == defect_id,
        ).order_by(
            MachineryDefectLifecycleEvent.recorded_at,
            MachineryDefectLifecycleEvent.created_at,
            MachineryDefectLifecycleEvent.id,
        ).offset(offset).limit(limit)
    ).all()


@router.get(
    "/defects/{defect_id}/assignment-events",
    response_model=list[MachineryDefectAssignmentEventRead],
)
def list_defect_assignment_events(
    company_id: UUID, defect_id: UUID,
    limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    defect_exists = db.scalar(select(MachineryDefect.id).where(
        MachineryDefect.id == defect_id,
        MachineryDefect.company_id == company_id,
    ))
    if defect_exists is None:
        raise HTTPException(404, "Machinery defect not found.")
    return db.scalars(
        select(MachineryDefectAssignmentEvent).where(
            MachineryDefectAssignmentEvent.company_id == company_id,
            MachineryDefectAssignmentEvent.defect_id == defect_id,
        ).order_by(
            MachineryDefectAssignmentEvent.recorded_at,
            MachineryDefectAssignmentEvent.created_at,
            MachineryDefectAssignmentEvent.id,
        ).offset(offset).limit(limit)
    ).all()


@router.post(
    "/defects/{defect_id}/assignment",
    response_model=MachineryDefectRead,
)
def assign_defect(
    company_id: UUID, defect_id: UUID, payload: MachineryDefectAssignmentCreate,
    request: Request, db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    asset_id = db.scalar(select(MachineryDefect.machinery_asset_id).where(
        MachineryDefect.id == defect_id,
        MachineryDefect.company_id == company_id,
    ))
    if asset_id is None:
        raise HTTPException(404, "Machinery defect not found.")
    _asset(db, company_id, asset_id, active=False, for_update=True)
    defect = db.scalar(select(MachineryDefect).where(
        MachineryDefect.id == defect_id,
        MachineryDefect.company_id == company_id,
    ).with_for_update())
    if defect is None:
        raise HTTPException(404, "Machinery defect not found.")
    if defect.status in {"accepted_risk", "closed"}:
        raise HTTPException(
            409, "A defect accepted as risk or closed cannot be reassigned."
        )
    recorder = _employee(db, company_id, payload.recorded_by_employee_id, effective_date=payload.recorded_at.date())
    if payload.recorded_at < defect.reported_at:
        raise HTTPException(422, "Defect assignment cannot precede the defect report.")
    latest_assignment_at = db.scalar(
        select(MachineryDefectAssignmentEvent.recorded_at).where(
            MachineryDefectAssignmentEvent.company_id == company_id,
            MachineryDefectAssignmentEvent.defect_id == defect_id,
        ).order_by(
            MachineryDefectAssignmentEvent.recorded_at.desc(),
            MachineryDefectAssignmentEvent.created_at.desc(),
            MachineryDefectAssignmentEvent.id.desc(),
        ).limit(1)
    )
    if latest_assignment_at is not None and payload.recorded_at < latest_assignment_at:
        raise HTTPException(422, "Defect assignment events cannot be backdated before the latest assignment.")
    if payload.new_assignee_employee_id is not None:
        _employee(db, company_id, payload.new_assignee_employee_id, effective_date=payload.recorded_at.date())
        _require_no_employee_task_restriction(
            db, company_id, payload.new_assignee_employee_id, payload.recorded_at,
            detail="An effective employee safety restriction prevents assigning this machinery defect.",
        )
    previous = defect.assigned_to_employee_id
    if previous == payload.new_assignee_employee_id:
        raise HTTPException(409, "The defect is already assigned to that employee.")
    defect.assigned_to_employee_id = payload.new_assignee_employee_id
    db.add(MachineryDefectAssignmentEvent(
        company_id=company_id,
        defect_id=defect.id,
        previous_assignee_employee_id=previous,
        new_assignee_employee_id=payload.new_assignee_employee_id,
        recorded_by_employee_id=recorder.id,
        created_by_user_id=auth.user.id,
        recorded_at=payload.recorded_at,
        notes=payload.notes,
    ))
    _audit(
        db, auth, request, company_id, "machinery_defect", defect.id,
        "machinery_defect.assignment_changed",
        {
            "asset_id": str(defect.machinery_asset_id),
            "previous_assignee_employee_id": str(previous) if previous else None,
            "new_assignee_employee_id": (
                str(payload.new_assignee_employee_id)
                if payload.new_assignee_employee_id else None
            ),
            "recorded_at": payload.recorded_at.isoformat(),
            "recorded_by_employee_id": str(recorder.id),
            "notes": payload.notes,
        },
    )
    try:
        db.commit()
        db.refresh(defect)
        return defect
    except IntegrityError:
        _integrity_conflict(db, "Defect assignment conflicts with a company or employee constraint.")
    except Exception:
        db.rollback()
        raise


@router.post("/defects/{defect_id}/transition", response_model=MachineryDefectRead)
def transition_defect(
    company_id: UUID, defect_id: UUID, payload: MachineryDefectTransition,
    request: Request, db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    asset_id = db.scalar(select(MachineryDefect.machinery_asset_id).where(
        MachineryDefect.id == defect_id,
        MachineryDefect.company_id == company_id,
    ))
    if asset_id is None:
        raise HTTPException(404, "Machinery defect not found.")
    _asset(db, company_id, asset_id, active=False, for_update=True)
    defect = db.scalar(select(MachineryDefect).where(
        MachineryDefect.id == defect_id,
        MachineryDefect.company_id == company_id,
    ).with_for_update())
    if defect is None:
        raise HTTPException(404, "Machinery defect not found.")
    employee = _employee(db, company_id, payload.recorded_by_employee_id, effective_date=payload.recorded_at.date())
    _require_no_employee_task_restriction(
        db, company_id, employee.id, payload.recorded_at,
        detail="An effective employee safety restriction prevents this machinery defect action.",
    )
    if payload.recorded_at < defect.reported_at:
        raise HTTPException(422, "Defect lifecycle event cannot precede the defect report.")
    latest_lifecycle_event = db.scalar(
        select(MachineryDefectLifecycleEvent.recorded_at).where(
            MachineryDefectLifecycleEvent.company_id == company_id,
            MachineryDefectLifecycleEvent.defect_id == defect.id,
        ).order_by(
            MachineryDefectLifecycleEvent.recorded_at.desc(),
            MachineryDefectLifecycleEvent.created_at.desc(),
            MachineryDefectLifecycleEvent.id.desc(),
        ).limit(1)
    )
    if latest_lifecycle_event is not None and payload.recorded_at <= latest_lifecycle_event:
        raise HTTPException(
            409, "A defect lifecycle transition must be later than its latest recorded event."
        )

    allowed = {
        "open": {"assessed", "repair_planned", "accepted_risk"},
        "assessed": {"repair_planned", "in_repair", "resolved", "accepted_risk"},
        "repair_planned": {"assessed", "in_repair", "accepted_risk"},
        "in_repair": {"assessed"},
        "resolved": {"in_repair", "closed"},
        "accepted_risk": {"assessed", "closed"},
        "closed": set(),
    }
    if payload.status not in allowed.get(defect.status, set()):
        raise HTTPException(
            409, f"Defect cannot transition from {defect.status} to {payload.status}."
        )
    if payload.status == "assessed" and not (payload.notes or "").strip():
        raise HTTPException(422, "Defect assessment requires documented inspection findings.")
    if payload.status == "repair_planned" and not (payload.notes or "").strip():
        raise HTTPException(422, "Defect repair planning requires a documented work scope and rationale.")
    if payload.status == "in_repair" and not (payload.notes or "").strip():
        raise HTTPException(422, "Defect repair commencement requires documented work-start evidence.")
    if payload.status == "closed" and not (payload.notes or "").strip():
        raise HTTPException(422, "Defect closure requires documented final review and disposition evidence.")
    if payload.status == "closed" and (
        employee.id == defect.reported_by_employee_id
        or employee.id == defect.assigned_to_employee_id
    ):
        raise HTTPException(
            409,
            "Defect closeout must be recorded by an employee other than the original reporter and current assignee.",
        )

    linked_repairs = db.scalars(select(MachineryRepair).join(
        MachineryRepairDefect,
        (MachineryRepairDefect.repair_id == MachineryRepair.id)
        & (MachineryRepairDefect.company_id == MachineryRepair.company_id),
    ).where(
        MachineryRepairDefect.company_id == company_id,
        MachineryRepairDefect.defect_id == defect.id,
        MachineryRepair.status.notin_(("returned_to_service", "cancelled", "superseded")),
    ).with_for_update()).all()

    if payload.status == "repair_planned" and not linked_repairs:
        raise HTTPException(409, "A repair work order must be linked before planning repair for this defect.")
    if payload.status == "in_repair" and not any(
        repair.status in ("in_progress", "testing") for repair in linked_repairs
    ):
        raise HTTPException(409, "An active repair work order must be in progress or testing.")
    if payload.status == "resolved" and linked_repairs:
        raise HTTPException(
            409, "Resolve this defect through its linked repair's return-to-service transition."
        )
    if payload.status == "resolved" and not (payload.notes or "").strip():
        raise HTTPException(422, "Defect resolution requires nonblank corrective-action evidence.")
    if payload.status == "accepted_risk" and not (payload.notes or "").strip():
        raise HTTPException(422, "Accepting defect risk requires a documented rationale and mitigation record.")
    if payload.status == "accepted_risk" and defect.safety_related:
        if not defect.operation_restricted:
            raise HTTPException(422, "A safety-related accepted risk must remain operationally restricted.")
        restrictions_at_event = _active_machine_restrictions(
            db, company_id, defect.machinery_asset_id, payload.recorded_at
        )
        restrictions_now = _active_machine_restrictions(
            db, company_id, defect.machinery_asset_id, datetime.now(timezone.utc)
        )
        restriction_ids_at_event = {item.id for item in restrictions_at_event}
        restriction_ids_now = {item.id for item in restrictions_now}
        if not restriction_ids_at_event.intersection(restriction_ids_now):
            raise HTTPException(
                422,
                "Accepting a safety-related risk requires the same formal machine restriction to be active at the event time and when the event is recorded.",
            )
    if payload.status == "closed" and defect.status not in ("resolved", "accepted_risk"):
        raise HTTPException(409, "Only resolved or formally accepted-risk defects can be closed.")
    if payload.status == "closed" and linked_repairs:
        raise HTTPException(
            409, "A defect cannot be closed while it has an active linked repair work order."
        )
    if payload.status == "closed" and defect.status == "accepted_risk" and defect.safety_related:
        restrictions_at_event = _active_machine_restrictions(
            db, company_id, defect.machinery_asset_id, payload.recorded_at
        )
        restrictions_now = _active_machine_restrictions(
            db, company_id, defect.machinery_asset_id, datetime.now(timezone.utc)
        )
        restriction_ids_at_event = {item.id for item in restrictions_at_event}
        restriction_ids_now = {item.id for item in restrictions_now}
        if not restriction_ids_at_event.intersection(restriction_ids_now):
            raise HTTPException(
                409,
                "A safety-related accepted-risk defect cannot be closed unless the same formal machine restriction is active at the event time and at closeout.",
            )

    previous = defect.status
    defect.status = payload.status
    if payload.status == "resolved":
        defect.resolved_at = payload.recorded_at
        defect.resolution_notes = payload.notes
    elif payload.status == "in_repair":
        defect.resolved_at = None
        defect.resolution_notes = None
    elif payload.status == "accepted_risk":
        defect.resolution_notes = payload.notes

    db.add(MachineryDefectLifecycleEvent(
        company_id=company_id,
        defect_id=defect.id,
        recorded_by_employee_id=employee.id,
        created_by_user_id=auth.user.id,
        previous_status=previous,
        new_status=defect.status,
        recorded_at=payload.recorded_at,
        notes=payload.notes,
    ))

    _audit(
        db, auth, request, company_id, "machinery_defect", defect.id,
        "machinery_defect.status_changed",
        {
            "asset_id": str(defect.machinery_asset_id),
            "previous_status": previous,
            "new_status": defect.status,
            "recorded_at": payload.recorded_at.isoformat(),
            "employee_id": str(employee.id),
            "notes": payload.notes,
        },
    )
    try:
        db.commit()
        db.refresh(defect)
        return defect
    except IntegrityError:
        _integrity_conflict(db, "Defect transition conflicts with a company or lifecycle constraint.")
    except Exception:
        db.rollback()
        raise


@router.post("/assets/{asset_id}/repairs", response_model=MachineryRepairRead, status_code=201)
def create_repair(
    company_id: UUID, asset_id: UUID, payload: MachineryRepairCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    _asset(db, company_id, asset_id)
    requested_breakdown_ids = list(dict.fromkeys(
        ([payload.breakdown_id] if payload.breakdown_id else []) + payload.breakdown_ids
    ))
    breakdowns = []
    if requested_breakdown_ids:
        breakdowns = db.scalars(select(MachineryBreakdown).where(
            MachineryBreakdown.id.in_(requested_breakdown_ids),
            MachineryBreakdown.company_id == company_id,
            MachineryBreakdown.machinery_asset_id == asset_id,
        ).with_for_update()).all()
        if len(breakdowns) != len(requested_breakdown_ids):
            raise HTTPException(404, "One or more breakdowns were not found for this asset.")
        if any(b.status in ("resolved", "cancelled") for b in breakdowns):
            raise HTTPException(409, "A resolved or cancelled breakdown cannot create a repair.")
    defects = []
    if payload.defect_ids:
        defects = db.scalars(select(MachineryDefect).where(
            MachineryDefect.company_id == company_id,
            MachineryDefect.machinery_asset_id == asset_id,
            MachineryDefect.id.in_(payload.defect_ids),
        ).with_for_update()).all()
        if len(defects) != len(set(payload.defect_ids)):
            raise HTTPException(404, "One or more defects were not found for this asset.")
        if any(d.status in ("resolved", "closed", "accepted_risk") for d in defects):
            raise HTTPException(409, "Resolved, closed or accepted-risk defects cannot be added to a new repair.")
    repair = MachineryRepair(
        company_id=company_id, machinery_asset_id=asset_id,
        created_by_user_id=auth.user.id, **payload.model_dump(exclude={"defect_ids", "breakdown_ids"}),
    )
    db.add(repair)
    try:
        db.flush()
        for defect in defects:
            db.add(MachineryRepairDefect(
                company_id=company_id, repair_id=repair.id,
                defect_id=defect.id, machinery_asset_id=asset_id,
            ))
            defect.status = "repair_planned"
        for breakdown in breakdowns:
            db.add(MachineryBreakdownRepair(
                company_id=company_id, breakdown_id=breakdown.id,
                repair_id=repair.id, machinery_asset_id=asset_id,
            ))
            if breakdown.status != "repair_created":
                previous_breakdown_status = breakdown.status
                breakdown.status = "repair_created"
                db.add(MachineryBreakdownLifecycleEvent(
                    company_id=company_id, breakdown_id=breakdown.id,
                    previous_status=previous_breakdown_status, new_status=breakdown.status,
                    recorded_by_employee_id=None, created_by_user_id=auth.user.id,
                    recorded_at=repair.created_at,
                    notes=f"Repair work order {repair.repair_code} created.",
                ))
        _audit(db, auth, request, company_id, "machinery_repair", repair.id,
               "machinery_repair.created", {
                   "asset_id": str(asset_id), "breakdown_ids": [str(b.id) for b in breakdowns],
                   "defect_ids": [str(d.id) for d in defects], "priority": repair.priority,
               })
        db.commit()
        db.refresh(repair)
        return repair
    except IntegrityError:
        _integrity_conflict(db, "Repair code already exists or a linked record conflicts.")
    except Exception:
        db.rollback()
        raise


@router.get("/assets/{asset_id}/repairs", response_model=list[MachineryRepairRead])
def list_repairs(
    company_id: UUID, asset_id: UUID, repair_status: str | None = Query(None, alias="status"),
    limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    _asset(db, company_id, asset_id, active=False)
    stmt = select(MachineryRepair).where(
        MachineryRepair.company_id == company_id, MachineryRepair.machinery_asset_id == asset_id
    )
    if repair_status:
        stmt = stmt.where(MachineryRepair.status == repair_status)
    return db.scalars(stmt.order_by(MachineryRepair.created_at.desc())
                      .offset(offset).limit(limit)).all()


@router.get("/repairs/{repair_id}/breakdowns", response_model=list[MachineryBreakdownRead])
def list_repair_breakdowns(
    company_id: UUID, repair_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id, MachineryRepair.company_id == company_id,
    ))
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    return db.scalars(
        select(MachineryBreakdown)
        .join(MachineryBreakdownRepair,
            (MachineryBreakdownRepair.breakdown_id == MachineryBreakdown.id)
            & (MachineryBreakdownRepair.company_id == MachineryBreakdown.company_id))
        .where(
            MachineryBreakdownRepair.company_id == company_id,
            MachineryBreakdownRepair.repair_id == repair.id,
        )
        .order_by(MachineryBreakdown.reported_at, MachineryBreakdown.id)
    ).all()


@router.get("/breakdowns/{breakdown_id}/repairs", response_model=list[MachineryRepairRead])
def list_breakdown_repairs(
    company_id: UUID, breakdown_id: UUID,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    breakdown = db.scalar(select(MachineryBreakdown).where(
        MachineryBreakdown.id == breakdown_id, MachineryBreakdown.company_id == company_id,
    ))
    if breakdown is None:
        raise HTTPException(404, "Machinery breakdown not found.")
    return db.scalars(
        select(MachineryRepair)
        .join(MachineryBreakdownRepair,
            (MachineryBreakdownRepair.repair_id == MachineryRepair.id)
            & (MachineryBreakdownRepair.company_id == MachineryRepair.company_id))
        .where(
            MachineryBreakdownRepair.company_id == company_id,
            MachineryBreakdownRepair.breakdown_id == breakdown.id,
        )
        .order_by(MachineryRepair.created_at, MachineryRepair.id)
    ).all()


@router.post("/repairs/{repair_id}/transition", response_model=MachineryRepairRead)
def transition_repair(
    company_id: UUID, repair_id: UUID, payload: MachineryRepairTransition, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    asset_id = db.scalar(select(MachineryRepair.machinery_asset_id).where(
        MachineryRepair.id == repair_id,
        MachineryRepair.company_id == company_id,
    ))
    if asset_id is None:
        raise HTTPException(404, "Repair work order not found.")
    _asset(db, company_id, asset_id, active=False, for_update=True)
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id, MachineryRepair.company_id == company_id
    ).with_for_update())
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    employee = _employee(
        db, company_id, payload.recorded_by_employee_id,
        effective_date=payload.recorded_at.date(),
    )
    if payload.status in {"in_progress", "testing", "completed", "returned_to_service"}:
        _require_no_employee_task_restriction(
            db, company_id, employee.id, payload.recorded_at,
            detail="An effective employee safety restriction prevents this machinery repair work or release action.",
        )
    allowed = {
        "reported": {"assessed", "cancelled"},
        "assessed": {"awaiting_parts", "awaiting_external_assistance", "in_progress", "cancelled"},
        "awaiting_parts": {"in_progress", "awaiting_external_assistance", "cancelled"},
        "awaiting_external_assistance": {"in_progress", "awaiting_parts", "cancelled"},
        "in_progress": {"awaiting_parts", "awaiting_external_assistance", "testing", "completed", "cancelled"},
        "testing": {"in_progress", "completed", "cancelled"},
        "completed": {"in_progress", "returned_to_service"},
    }
    if payload.status not in allowed.get(repair.status, set()):
        raise HTTPException(409, f"Repair cannot transition from {repair.status} to {payload.status}.")
    _ensure_repair_has_no_closed_linked_defects(db, company_id, repair.id)
    if payload.status == "completed":
        asset_meter = db.execute(
            select(MachineryAsset, MachineryType.meter_type)
            .join(MachineryType, (MachineryType.id == MachineryAsset.machinery_type_id)
                  & (MachineryType.company_id == MachineryAsset.company_id))
            .where(
                MachineryAsset.id == repair.machinery_asset_id,
                MachineryAsset.company_id == company_id,
            )
        ).one()
        asset, meter_type = asset_meter
        if meter_type != "none":
            if payload.final_meter_reading_value is None:
                raise HTTPException(
                    409,
                    "A final machinery meter reading is required before repair completion.",
                )
            latest_meter = db.execute(
                select(
                    MachineryMeterReading,
                    MachineryMeterReadingCorrection.action,
                    MachineryMeterReadingCorrection.corrected_value,
                )
                .outerjoin(
                    MachineryMeterReadingCorrection,
                    (MachineryMeterReadingCorrection.original_reading_id == MachineryMeterReading.id)
                    & (MachineryMeterReadingCorrection.company_id == MachineryMeterReading.company_id),
                )
                .where(
                    MachineryMeterReading.company_id == company_id,
                    MachineryMeterReading.machinery_asset_id == asset.id,
                    MachineryMeterReading.meter_type == meter_type,
                    MachineryMeterReading.reading_at <= payload.recorded_at,
                )
                .order_by(
                    MachineryMeterReading.reading_at.desc(),
                    MachineryMeterReading.created_at.desc(),
                    MachineryMeterReading.id.desc(),
                )
            ).all()
            previous_reading = next(
                (
                    (reading, corrected_value if action == "corrected" else reading.reading_value)
                    for reading, action, corrected_value in latest_meter
                    if action != "voided"
                ),
                None,
            )
            if previous_reading is not None and payload.final_meter_reading_value < previous_reading[1]:
                raise HTTPException(
                    409,
                    "Final repair meter reading cannot be lower than the latest valid machinery meter reading.",
                )
            unit = "hours" if meter_type == "hour_meter" else "km" if meter_type == "odometer" else "other"
            db.add(MachineryMeterReading(
                company_id=company_id,
                machinery_asset_id=asset.id,
                meter_type=meter_type,
                reading_value=payload.final_meter_reading_value,
                unit=unit,
                reading_at=payload.recorded_at,
                source="manual",
                recorded_by_user_id=auth.user.id,
                notes=f"Final meter reading recorded at repair {repair.repair_code} completion.",
            ))
        elif payload.final_meter_reading_value is not None:
            raise HTTPException(
                422,
                "A final meter reading cannot be supplied for machinery configured without a meter.",
            )
    if payload.status in ("completed", "cancelled"):
        part_issues = db.scalars(
            select(MachineryRepairPartIssue)
            .where(
                MachineryRepairPartIssue.company_id == company_id,
                MachineryRepairPartIssue.repair_id == repair.id,
            )
            .order_by(MachineryRepairPartIssue.issued_at, MachineryRepairPartIssue.id)
            .with_for_update()
        ).all()
        unresolved_parts = []
        for part_issue in part_issues:
            returned_quantity = db.scalar(
                select(func.coalesce(func.sum(InventoryStockReturnLine.quantity_returned), 0))
                .join(
                    InventoryStockReturn,
                    (InventoryStockReturn.id == InventoryStockReturnLine.return_id)
                    & (InventoryStockReturn.company_id == InventoryStockReturnLine.company_id),
                )
                .where(
                    InventoryStockReturnLine.company_id == company_id,
                    InventoryStockReturnLine.original_issue_transaction_line_id == part_issue.stock_transaction_line_id,
                    InventoryStockReturn.status.in_(("posted", "acknowledged")),
                )
            ) or Decimal("0")
            disposition = db.scalar(select(MachineryRepairPartDisposition).where(
                MachineryRepairPartDisposition.company_id == company_id,
                MachineryRepairPartDisposition.part_issue_id == part_issue.id,
            ))
            disposed_quantity = Decimal("0")
            if disposition is not None:
                disposed_quantity = (
                    disposition.installed_quantity
                    + disposition.scrapped_quantity
                    + disposition.retained_quantity
                )
            if returned_quantity + disposed_quantity != part_issue.quantity:
                unresolved_parts.append(part_issue.id)
        if unresolved_parts:
            raise HTTPException(
                409,
                "Every repair parts issue must be fully accounted for by posted/acknowledged returns and a recorded disposition before completion or cancellation.",
            )
    if payload.status == "completed":
        labour_entries = db.scalars(
            select(MachineryRepairLabourEntry)
            .where(
                MachineryRepairLabourEntry.company_id == company_id,
                MachineryRepairLabourEntry.repair_id == repair.id,
            )
            .order_by(MachineryRepairLabourEntry.worked_at, MachineryRepairLabourEntry.id)
        ).all()
        if labour_entries:
            approval_events = db.scalars(
                select(MachineryRepairLabourApprovalEvent)
                .where(
                    MachineryRepairLabourApprovalEvent.company_id == company_id,
                    MachineryRepairLabourApprovalEvent.repair_id == repair.id,
                )
                .order_by(
                    MachineryRepairLabourApprovalEvent.labour_entry_id,
                    MachineryRepairLabourApprovalEvent.decided_at.desc(),
                    MachineryRepairLabourApprovalEvent.id.desc(),
                )
            ).all()
            latest_approvals = {}
            for approval_event in approval_events:
                latest_approvals.setdefault(approval_event.labour_entry_id, approval_event)
            for labour_entry in labour_entries:
                latest_approval = latest_approvals.get(labour_entry.id)
                if latest_approval is None or latest_approval.outcome != "approved":
                    raise HTTPException(
                        409,
                        "Every repair labour entry must have a latest approved independent review before completion.",
                    )
                if latest_approval.decided_at >= payload.recorded_at:
                    raise HTTPException(
                        409,
                        "Every repair labour approval must be recorded before repair completion.",
                    )
    if repair.started_at and payload.recorded_at < repair.started_at:
        raise HTTPException(422, "Repair event cannot precede its start time.")
    if repair.completed_at and payload.status == "returned_to_service" and payload.recorded_at < repair.completed_at:
        raise HTTPException(422, "Return-to-service time cannot precede repair completion.")
    if payload.status in ("returned_to_service", "cancelled"):
        active_assignments = db.scalars(
            select(MachineryRepairAssignment)
            .where(
                MachineryRepairAssignment.company_id == company_id,
                MachineryRepairAssignment.repair_id == repair.id,
                MachineryRepairAssignment.unassigned_at.is_(None),
            )
            .order_by(MachineryRepairAssignment.assigned_at, MachineryRepairAssignment.id)
            .with_for_update()
        ).all()
        if any(item.assigned_at > payload.recorded_at for item in active_assignments):
            raise HTTPException(409, "A repair cannot close before an active mechanic assignment begins.")
        for assignment in active_assignments:
            assignment.unassigned_at = payload.recorded_at
            db.add(MachineryRepairAssignmentEvent(
                company_id=company_id, repair_id=repair.id, assignment_id=assignment.id,
                employee_id=assignment.employee_id, event_type="unassigned",
                recorded_by_user_id=auth.user.id, recorded_at=payload.recorded_at,
                notes=f"Mechanic assignment ended by repair {payload.status} close-out.",
            ))
            _audit(
                db, auth, request, company_id, "machinery_repair_assignment", assignment.id,
                "machinery_repair.mechanic_unassigned_at_closeout", {
                    "repair_id": str(repair.id),
                    "employee_id": str(assignment.employee_id),
                    "unassigned_at": payload.recorded_at.isoformat(),
                    "closeout_status": payload.status,
                },
            )
    if repair.status == "completed" and payload.status == "in_progress":
        verification_events = db.scalars(
            select(MachineryRepairProgressEvent)
            .where(
                MachineryRepairProgressEvent.company_id == company_id,
                MachineryRepairProgressEvent.repair_id == repair.id,
                MachineryRepairProgressEvent.event_type == "readiness_decision",
            )
            .order_by(
                MachineryRepairProgressEvent.recorded_at.desc(),
                MachineryRepairProgressEvent.id.desc(),
            )
        ).all()
        latest_verification = next(
            (event for event in verification_events
             if event.notes and event.notes.startswith("completion_verification_outcome=")),
            None,
        )
        if latest_verification is None or not latest_verification.notes.startswith("completion_verification_outcome=rework_required\\n"):
            raise HTTPException(409, "A completed repair can only be reopened after an independent rework-required decision.")
        if payload.recorded_at <= latest_verification.recorded_at:
            raise HTTPException(409, "Rework must be started after the independent rework decision.")
    previous = repair.status
    repair.status = payload.status
    if previous == "completed" and payload.status == "in_progress":
        repair.completed_at = None
        repair.readiness_outcome = None
        repair.restrictions = None
        repair.test_results = None
    if payload.status == "in_progress" and repair.started_at is None:
        repair.started_at = payload.recorded_at
    if payload.diagnosis is not None:
        repair.diagnosis = payload.diagnosis.strip() or None
    if payload.work_performed is not None:
        repair.work_performed = payload.work_performed.strip() or None
    if payload.time_spent_minutes is not None:
        repair.time_spent_minutes = (repair.time_spent_minutes or 0) + payload.time_spent_minutes
    if payload.test_results is not None:
        repair.test_results = payload.test_results.strip() or None
    if payload.status == "completed":
        repair.completed_at = payload.recorded_at
        repair.readiness_outcome = payload.readiness_outcome
        repair.restrictions = payload.restrictions.strip() if payload.restrictions else None
    if payload.status == "cancelled":
        repair.cancelled_at = payload.recorded_at
        repair.cancelled_by_employee_id = employee.id
    if payload.status == "returned_to_service":
        completion_event = db.scalar(select(MachineryRepairProgressEvent).where(MachineryRepairProgressEvent.company_id == company_id, MachineryRepairProgressEvent.repair_id == repair.id, MachineryRepairProgressEvent.event_type == "status_change", MachineryRepairProgressEvent.status_after == "completed").order_by(MachineryRepairProgressEvent.recorded_at.desc(), MachineryRepairProgressEvent.id.desc()))
        if completion_event is None:
            raise HTTPException(409, "A recorded repair completion event is required before final inspection.")
        final_inspection = db.scalar(select(MachineryInspection).where(MachineryInspection.company_id == company_id, MachineryInspection.machinery_asset_id == repair.machinery_asset_id, MachineryInspection.inspection_type == "post_repair", MachineryInspection.inspected_at > completion_event.recorded_at, MachineryInspection.inspected_at <= payload.recorded_at).order_by(MachineryInspection.inspected_at.desc(), MachineryInspection.id.desc()).limit(1))
        if final_inspection is None:
            raise HTTPException(409, "A post-repair inspection recorded after completion is required before return to service.")
        if final_inspection.inspector_employee_id == completion_event.recorded_by_employee_id:
            raise HTTPException(409, "The repair completion employee cannot perform the final post-repair inspection.")
        if final_inspection.outcome not in ("ready", "ready_with_restrictions"):
            raise HTTPException(409, "The latest post-repair inspection does not approve the machinery for return to service.")
        if any(isinstance(item, dict) and item.get("result") == "fail" for item in (final_inspection.checklist_results or [])):
            raise HTTPException(409, "A post-repair inspection with failed checklist items cannot release machinery.")
        verification_events = db.scalars(
            select(MachineryRepairProgressEvent)
            .where(
                MachineryRepairProgressEvent.company_id == company_id,
                MachineryRepairProgressEvent.repair_id == repair.id,
                MachineryRepairProgressEvent.event_type == "readiness_decision",
            )
            .order_by(
                MachineryRepairProgressEvent.recorded_at.desc(),
                MachineryRepairProgressEvent.id.desc(),
            )
        ).all()
        latest_verification = next(
            (
                event for event in verification_events
                if event.notes and event.notes.startswith("completion_verification_outcome=")
            ),
            None,
        )
        if latest_verification is None:
            raise HTTPException(409, "Independent completion verification is required before return to service.")
        if not latest_verification.notes.startswith("completion_verification_outcome=approved\\n"):
            raise HTTPException(409, "The latest independent completion verification requires rework; return to service is blocked.")
        if payload.recorded_at <= latest_verification.recorded_at:
            raise HTTPException(409, "Return-to-service must be recorded after independent completion verification.")
        if repair.readiness_outcome not in ("ready", "ready_with_restrictions"):
            raise HTTPException(409, "Repair readiness evidence does not permit return to service.")
        repair.returned_to_service_at = payload.recorded_at
        repair.returned_to_service_by_employee_id = employee.id
        status_value = "restricted" if repair.readiness_outcome == "ready_with_restrictions" else "available"
        if status_value == "restricted":
            restriction_at_event = next(
                (
                    item for item in _active_machine_restrictions(
                        db, company_id, repair.machinery_asset_id, payload.recorded_at
                    )
                    if item.id == payload.safety_restriction_id
                ),
                None,
            )
            restriction_now = next(
                (
                    item for item in _active_machine_restrictions(
                        db, company_id, repair.machinery_asset_id, datetime.now(timezone.utc)
                    )
                    if item.id == payload.safety_restriction_id
                ),
                None,
            )
            if restriction_at_event is None or restriction_now is None:
                raise HTTPException(
                    422,
                    "The linked safety restriction must target this machine and remain active at the event time and when return-to-service is recorded.",
                )
            restriction = restriction_at_event
        else:
            if payload.safety_restriction_id is not None:
                raise HTTPException(422, "A safety restriction cannot be linked to an unrestricted return-to-service event.")
            restrictions_at_event = _active_machine_restrictions(
                db, company_id, repair.machinery_asset_id, payload.recorded_at
            )
            restrictions_now = _active_machine_restrictions(
                db, company_id, repair.machinery_asset_id, datetime.now(timezone.utc)
            )
            if restrictions_at_event or restrictions_now:
                raise HTTPException(
                    409,
                    "An active formal safety restriction prevents unrestricted return-to-service; clear the restriction or record a restricted readiness outcome.",
                )
            restriction = None
        status_event = MachineryOperationalStatusEvent(
            company_id=company_id,
            machinery_asset_id=repair.machinery_asset_id,
            status=status_value,
            safety_restriction_id=restriction.id if restriction else None,
            effective_at=payload.recorded_at,
            reason=f"Repair {repair.repair_code} returned to service: {payload.notes}",
            notes=repair.restrictions if status_value == "restricted" else payload.notes,
            recorded_by_user_id=auth.user.id,
        )
        db.add(status_event)
        db.flush()
        _audit(
            db, auth, request, company_id,
            "machinery_operational_status_event", status_event.id,
            "machinery.operational_status.recorded",
            {
                "asset_id": str(repair.machinery_asset_id),
                "status": status_event.status,
                "effective_at": status_event.effective_at.isoformat(),
                "repair_id": str(repair.id),
                "safety_restriction_id": (
                    str(status_event.safety_restriction_id)
                    if status_event.safety_restriction_id else None
                ),
            },
        )
    progress = MachineryRepairProgressEvent(
        company_id=company_id, repair_id=repair.id, recorded_by_employee_id=employee.id,
        event_type="status_change", recorded_at=payload.recorded_at,
        status_after=payload.status, notes=payload.notes,
    )
    db.add(progress)
    if payload.status in ("returned_to_service", "cancelled"):
        breakdown_links = db.scalars(select(MachineryBreakdownRepair).where(
            MachineryBreakdownRepair.company_id == company_id,
            MachineryBreakdownRepair.repair_id == repair.id,
        )).all()
        linked_breakdown_ids = {link.breakdown_id for link in breakdown_links}
        if repair.breakdown_id is not None:
            linked_breakdown_ids.add(repair.breakdown_id)
        for linked_breakdown_id in linked_breakdown_ids:
            breakdown = db.scalar(select(MachineryBreakdown).where(
                MachineryBreakdown.id == linked_breakdown_id,
                MachineryBreakdown.company_id == company_id,
                MachineryBreakdown.machinery_asset_id == repair.machinery_asset_id,
            ).with_for_update())
            if breakdown is None or breakdown.status in ("resolved", "cancelled"):
                continue
            remaining_repairs = db.scalars(
                select(MachineryRepair)
                .join(MachineryBreakdownRepair,
                    (MachineryBreakdownRepair.repair_id == MachineryRepair.id)
                    & (MachineryBreakdownRepair.company_id == MachineryRepair.company_id))
                .where(
                    MachineryBreakdownRepair.company_id == company_id,
                    MachineryBreakdownRepair.breakdown_id == breakdown.id,
                    MachineryRepair.id != repair.id,
                    MachineryRepair.status.notin_(("returned_to_service", "cancelled", "superseded")),
                ).with_for_update(of=MachineryRepair)
            ).all()
            previous_breakdown_status = breakdown.status
            if remaining_repairs:
                breakdown.status = "repair_created"
                breakdown.resolved_at = None
                breakdown.resolution_notes = None
            elif payload.status == "cancelled":
                breakdown.status = "assessed"
                breakdown.resolved_at = None
                breakdown.resolution_notes = None
            elif payload.status == "returned_to_service":
                # Physical release is not complete until an independent operator
                # acknowledges custody, matching the linked-defect lifecycle.
                breakdown.status = "repair_created"
                breakdown.resolved_at = None
                breakdown.resolution_notes = None
            else:
                breakdown.status = "assessed"
                breakdown.resolved_at = None
                breakdown.resolution_notes = None
            if breakdown.status != previous_breakdown_status:
                latest_breakdown_event = db.scalar(select(MachineryBreakdownLifecycleEvent).where(
                    MachineryBreakdownLifecycleEvent.company_id == company_id,
                    MachineryBreakdownLifecycleEvent.breakdown_id == breakdown.id,
                ).order_by(
                    MachineryBreakdownLifecycleEvent.recorded_at.desc(),
                    MachineryBreakdownLifecycleEvent.id.desc(),
                ).limit(1))
                if latest_breakdown_event and payload.recorded_at < latest_breakdown_event.recorded_at:
                    raise HTTPException(422, "Breakdown lifecycle event cannot precede its latest recorded event.")
                db.add(MachineryBreakdownLifecycleEvent(
                    company_id=company_id, breakdown_id=breakdown.id,
                    previous_status=previous_breakdown_status, new_status=breakdown.status,
                    recorded_by_employee_id=employee.id, created_by_user_id=auth.user.id,
                    recorded_at=payload.recorded_at,
                    notes=f"Repair {repair.repair_code} {payload.status}: {payload.notes}",
                ))
    links = db.scalars(select(MachineryRepairDefect).where(
        MachineryRepairDefect.company_id == company_id,
        MachineryRepairDefect.repair_id == repair.id,
    )).all()
    for link in links:
        defect = db.scalar(select(MachineryDefect).where(
            MachineryDefect.id == link.defect_id, MachineryDefect.company_id == company_id
        ).with_for_update())
        previous_defect_status = defect.status if defect else None
        if defect and payload.status == "in_progress":
            defect.status = "in_repair"
        elif defect and payload.status in ("returned_to_service", "cancelled"):
            # A defect may be addressed by several repair work orders. Closing or
            # cancelling one work order must reconcile the defect against every
            # other linked repair before changing its lifecycle state.
            remaining_repairs = db.scalars(
                select(MachineryRepair)
                .join(
                    MachineryRepairDefect,
                    (MachineryRepairDefect.repair_id == MachineryRepair.id)
                    & (MachineryRepairDefect.company_id == MachineryRepair.company_id),
                )
                .where(
                    MachineryRepairDefect.company_id == company_id,
                    MachineryRepairDefect.defect_id == defect.id,
                    MachineryRepair.id != repair.id,
                    MachineryRepair.status.notin_(
                        ("returned_to_service", "cancelled", "superseded")
                    ),
                )
                .with_for_update(of=MachineryRepair)
            ).all()
            if remaining_repairs:
                defect.status = (
                    "in_repair"
                    if any(item.status in ("in_progress", "testing") for item in remaining_repairs)
                    else "repair_planned"
                )
                defect.resolved_at = None
                defect.resolution_notes = None
            elif payload.status == "cancelled":
                # No repair remains to carry the defect through close-out. Return
                # it to assessment so a new plan can be made without stale status.
                defect.status = "assessed"
                defect.resolved_at = None
                defect.resolution_notes = None
            else:
                # A returned machine is not operationally handed over until its
                # receiving employee has acknowledged custody.
                defect.status = "in_repair"
                defect.resolved_at = None
                defect.resolution_notes = None
        if defect and defect.status != previous_defect_status:
            db.add(MachineryDefectLifecycleEvent(
                company_id=company_id,
                defect_id=defect.id,
                recorded_by_employee_id=employee.id,
                created_by_user_id=auth.user.id,
                previous_status=previous_defect_status,
                new_status=defect.status,
                recorded_at=payload.recorded_at,
                notes=f"Updated through repair {repair.repair_code}: {payload.notes}",
            ))
    _audit(db, auth, request, company_id, "machinery_repair", repair.id,
           "machinery_repair.status_changed", {
               "previous_status": previous, "new_status": payload.status,
               "recorded_at": payload.recorded_at.isoformat(), "employee_id": str(employee.id),
           })
    try:
        db.commit()
        db.refresh(repair)
        return repair
    except IntegrityError:
        _integrity_conflict(db, "Repair transition conflicts with a work-order constraint.")
    except Exception:
        db.rollback()
        raise




@router.post(
    "/repairs/{repair_id}/completion-verifications",
    response_model=MachineryRepairProgressEventRead,
    status_code=201,
)
def verify_repair_completion(
    company_id: UUID, repair_id: UUID,
    payload: MachineryRepairCompletionVerificationCreate,
    request: Request, db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Record independent, attributable review of completed repair work."""
    require_company_permission(db, auth, company_id, "machinery.manage")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id,
        MachineryRepair.company_id == company_id,
    ).with_for_update())
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    _ensure_repair_has_no_closed_linked_defects(db, company_id, repair.id)
    if repair.status != "completed" or repair.completed_at is None:
        raise HTTPException(409, "Only a completed repair can be independently verified.")
    verifier = _employee(db, company_id, payload.verified_by_employee_id, effective_date=payload.verified_at.date())
    _require_no_employee_task_restriction(
        db, company_id, verifier.id, payload.verified_at,
        detail="An effective employee safety restriction prevents this independent repair verification.",
    )
    completion_event = db.scalar(
        select(MachineryRepairProgressEvent)
        .where(
            MachineryRepairProgressEvent.company_id == company_id,
            MachineryRepairProgressEvent.repair_id == repair.id,
            MachineryRepairProgressEvent.event_type == "status_change",
            MachineryRepairProgressEvent.status_after == "completed",
        )
        .order_by(
            MachineryRepairProgressEvent.recorded_at.desc(),
            MachineryRepairProgressEvent.id.desc(),
        )
        .limit(1)
    )
    if completion_event is None:
        raise HTTPException(409, "The repair completion event is missing; independent verification cannot be recorded.")
    if completion_event.recorded_by_employee_id == verifier.id:
        raise HTTPException(409, "The completion verifier must be a different employee from the completing mechanic.")
    if payload.verified_at < repair.completed_at:
        raise HTTPException(422, "Verification cannot precede repair completion.")
    verification_events = db.scalars(
        select(MachineryRepairProgressEvent)
        .where(
            MachineryRepairProgressEvent.company_id == company_id,
            MachineryRepairProgressEvent.repair_id == repair.id,
            MachineryRepairProgressEvent.event_type == "readiness_decision",
        )
        .order_by(
            MachineryRepairProgressEvent.recorded_at.desc(),
            MachineryRepairProgressEvent.id.desc(),
        )
    ).all()
    latest_verification = next(
        (
            event for event in verification_events
            if event.notes and event.notes.startswith("completion_verification_outcome=")
        ),
        None,
    )
    if latest_verification and payload.verified_at < latest_verification.recorded_at:
        raise HTTPException(422, "Verification cannot precede the latest recorded verification.")
    event = MachineryRepairProgressEvent(
        company_id=company_id,
        repair_id=repair.id,
        recorded_by_employee_id=verifier.id,
        event_type="readiness_decision",
        recorded_at=payload.verified_at,
        status_after="completed",
        notes=f"completion_verification_outcome={payload.outcome}\\n{payload.notes}",
    )
    db.add(event)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "machinery_repair_completion_verification", event.id,
            "machinery_repair.completion_verified",
            {
                "repair_id": str(repair.id),
                "verifier_employee_id": str(verifier.id),
                "outcome": payload.outcome,
                "verified_at": payload.verified_at.isoformat(),
            },
        )
        db.commit()
        db.refresh(event)
        return event
    except IntegrityError:
        _integrity_conflict(db, "Repair completion verification references invalid company data.")
    except Exception:
        db.rollback()
        raise


@router.post(
    "/repairs/{repair_id}/labour-entries",
    response_model=MachineryRepairLabourEntryRead,
    status_code=201,
)
def record_repair_labour(
    company_id: UUID, repair_id: UUID, payload: MachineryRepairLabourEntryCreate,
    request: Request, db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id, MachineryRepair.company_id == company_id
    ).with_for_update())
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    _ensure_repair_has_no_closed_linked_defects(db, company_id, repair.id)
    if repair.status in ("completed", "returned_to_service", "cancelled", "superseded"):
        raise HTTPException(409, "A completed or closed repair cannot receive new labour entries.")
    employee = db.scalar(select(Employee).where(
        Employee.id == payload.employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if employee is None:
        raise HTTPException(404, "Active company employee not found.")
    require_employee_employment_on(
        db, employee, payload.worked_at.date(),
        detail="The mechanic must be employed on the recorded repair-work date.",
    )
    _require_no_employee_task_restriction(
        db, company_id, employee.id, payload.worked_at,
        detail="An effective employee safety restriction prevents recording machinery repair labour.",
    )
    assignment = db.scalar(select(MachineryRepairAssignment).where(
        MachineryRepairAssignment.company_id == company_id,
        MachineryRepairAssignment.repair_id == repair.id,
        MachineryRepairAssignment.employee_id == employee.id,
        MachineryRepairAssignment.assigned_at <= payload.worked_at,
        (MachineryRepairAssignment.unassigned_at.is_(None)
         | (MachineryRepairAssignment.unassigned_at >= payload.worked_at)),
    ).order_by(MachineryRepairAssignment.assigned_at.desc()).limit(1).with_for_update())
    if assignment is None:
        raise HTTPException(
            409, "The mechanic must have an assignment covering the recorded work time."
        )
    work_ends_at = payload.worked_at + timedelta(minutes=payload.minutes_spent)
    if assignment.unassigned_at is not None and work_ends_at > assignment.unassigned_at:
        raise HTTPException(
            409, "The recorded labour duration extends beyond the mechanic assignment."
        )
    if repair.started_at and payload.worked_at < repair.started_at:
        raise HTTPException(422, "Labour time cannot precede the repair start time.")
    if repair.completed_at and work_ends_at > repair.completed_at:
        raise HTTPException(422, "Labour duration cannot extend beyond repair completion.")
    possible_overlaps = db.scalars(select(MachineryRepairLabourEntry).where(
        MachineryRepairLabourEntry.company_id == company_id,
        MachineryRepairLabourEntry.employee_id == employee.id,
        MachineryRepairLabourEntry.worked_at < work_ends_at,
        MachineryRepairLabourEntry.worked_at >= payload.worked_at - timedelta(days=1),
    )).all()
    if any(
        existing.worked_at < work_ends_at
        and existing.worked_at + timedelta(minutes=existing.minutes_spent) > payload.worked_at
        for existing in possible_overlaps
    ):
        raise HTTPException(409, "The mechanic already has a labour entry overlapping this time interval.")
    entry = MachineryRepairLabourEntry(
        company_id=company_id, repair_id=repair.id, employee_id=employee.id,
        recorded_by_user_id=auth.user.id, worked_at=payload.worked_at,
        minutes_spent=payload.minutes_spent,
        work_description=payload.work_description,
    )
    db.add(entry)
    try:
        db.flush()
        _audit(db, auth, request, company_id, "machinery_repair_labour_entry", entry.id,
               "machinery_repair.labour_recorded", {
                   "repair_id": str(repair.id), "employee_id": str(employee.id),
                   "worked_at": payload.worked_at.isoformat(),
                   "minutes_spent": payload.minutes_spent,
               })
        db.commit()
        db.refresh(entry)
        return entry
    except IntegrityError:
        _integrity_conflict(db, "Labour entry references invalid company data.")
    except Exception:
        db.rollback()
        raise


@router.post(
    "/repairs/{repair_id}/labour-entries/{labour_entry_id}/approvals",
    response_model=MachineryRepairLabourApprovalRead, status_code=201,
)
def record_repair_labour_approval(
    company_id: UUID, repair_id: UUID, labour_entry_id: UUID,
    payload: MachineryRepairLabourApprovalCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id, MachineryRepair.company_id == company_id
    ).with_for_update())
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    _ensure_repair_has_no_closed_linked_defects(db, company_id, repair.id)
    if repair.status in ("completed", "returned_to_service", "cancelled", "superseded"):
        raise HTTPException(409, "A completed or closed repair cannot receive new labour approval events.")
    entry = db.scalar(select(MachineryRepairLabourEntry).where(
        MachineryRepairLabourEntry.id == labour_entry_id,
        MachineryRepairLabourEntry.company_id == company_id,
        MachineryRepairLabourEntry.repair_id == repair.id,
    ).with_for_update())
    if entry is None:
        raise HTTPException(404, "Repair labour entry not found.")
    reviewer = db.scalar(select(Employee).where(
        Employee.id == payload.approved_by_employee_id,
        Employee.company_id == company_id,
    ).with_for_update())
    if reviewer is None:
        raise HTTPException(404, "Active company reviewer not found.")
    require_employee_employment_on(
        db, reviewer, payload.decided_at.date(),
        detail="The reviewer must be employed on the recorded decision date.",
    )
    if reviewer.id == entry.employee_id:
        raise HTTPException(409, "A mechanic cannot approve or reject their own labour entry.")
    work_ends_at = entry.worked_at + timedelta(minutes=entry.minutes_spent)
    if payload.decided_at < work_ends_at:
        raise HTTPException(422, "Labour can only be reviewed after the recorded work interval ends.")
    latest = db.scalar(select(MachineryRepairLabourApprovalEvent).where(
        MachineryRepairLabourApprovalEvent.company_id == company_id,
        MachineryRepairLabourApprovalEvent.labour_entry_id == entry.id,
    ).order_by(
        MachineryRepairLabourApprovalEvent.decided_at.desc(),
        MachineryRepairLabourApprovalEvent.id.desc(),
    ).limit(1).with_for_update())
    if latest is not None and payload.decided_at <= latest.decided_at:
        raise HTTPException(409, "A new labour decision must be later than the previous decision.")
    event = MachineryRepairLabourApprovalEvent(
        company_id=company_id, labour_entry_id=entry.id, repair_id=repair.id,
        approved_by_employee_id=reviewer.id, recorded_by_user_id=auth.user.id,
        outcome=payload.outcome, decided_at=payload.decided_at, notes=payload.notes,
    )
    db.add(event)
    try:
        db.flush()
        _audit(db, auth, request, company_id, "machinery_repair_labour_approval", event.id,
               "machinery_repair.labour_reviewed", {
                   "repair_id": str(repair.id), "labour_entry_id": str(entry.id),
                   "approved_by_employee_id": str(reviewer.id),
                   "outcome": payload.outcome, "decided_at": payload.decided_at.isoformat(),
               })
        db.commit()
        db.refresh(event)
        return event
    except IntegrityError:
        _integrity_conflict(db, "Labour approval references invalid company data.")
    except Exception:
        db.rollback()
        raise


@router.get(
    "/repairs/{repair_id}/labour-entries/{labour_entry_id}/approvals",
    response_model=list[MachineryRepairLabourApprovalRead],
)
def list_repair_labour_approvals(
    company_id: UUID, repair_id: UUID, labour_entry_id: UUID,
    limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    entry = db.scalar(select(MachineryRepairLabourEntry).where(
        MachineryRepairLabourEntry.id == labour_entry_id,
        MachineryRepairLabourEntry.company_id == company_id,
        MachineryRepairLabourEntry.repair_id == repair_id,
    ))
    if entry is None:
        raise HTTPException(404, "Repair labour entry not found.")
    return db.scalars(select(MachineryRepairLabourApprovalEvent).where(
        MachineryRepairLabourApprovalEvent.company_id == company_id,
        MachineryRepairLabourApprovalEvent.labour_entry_id == entry.id,
    ).order_by(
        MachineryRepairLabourApprovalEvent.decided_at.asc(),
        MachineryRepairLabourApprovalEvent.id.asc(),
    ).offset(offset).limit(limit)).all()


@router.get(
    "/repairs/{repair_id}/labour-entries",
    response_model=list[MachineryRepairLabourEntryRead],
)
def list_repair_labour(
    company_id: UUID, repair_id: UUID, employee_id: UUID | None = None,
    limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id, MachineryRepair.company_id == company_id
    ))
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    stmt = select(MachineryRepairLabourEntry).where(
        MachineryRepairLabourEntry.company_id == company_id,
        MachineryRepairLabourEntry.repair_id == repair.id,
    )
    if employee_id is not None:
        stmt = stmt.where(MachineryRepairLabourEntry.employee_id == employee_id)
    return db.scalars(
        stmt.order_by(MachineryRepairLabourEntry.worked_at.desc(),
                      MachineryRepairLabourEntry.id)
        .offset(offset).limit(limit)
    ).all()


@router.post("/repairs/{repair_id}/assignments", response_model=MachineryRepairAssignmentRead, status_code=201)
def assign_repair_mechanic(
    company_id: UUID, repair_id: UUID, payload: MachineryRepairAssignmentCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id, MachineryRepair.company_id == company_id
    ).with_for_update())
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    _ensure_repair_has_no_closed_linked_defects(db, company_id, repair.id)
    if repair.status in ("completed", "returned_to_service", "cancelled", "superseded"):
        raise HTTPException(409, "A completed or closed repair cannot receive new mechanic assignments.")
    employee = db.scalar(select(Employee).where(
        Employee.id == payload.employee_id, Employee.company_id == company_id,
    ).with_for_update())
    if employee is None:
        raise HTTPException(404, "Active company employee not found.")
    require_employee_employment_on(
        db, employee, payload.assigned_at.date(),
        detail="The mechanic must be employed on the repair assignment date.",
    )
    _require_no_employee_task_restriction(
        db, company_id, employee.id, payload.assigned_at,
        detail="An effective employee safety restriction prevents assigning this mechanic to repair work.",
    )
    overlapping_assignment = db.scalar(select(MachineryRepairAssignment.id).where(
        MachineryRepairAssignment.company_id == company_id,
        MachineryRepairAssignment.employee_id == employee.id,
        (MachineryRepairAssignment.unassigned_at.is_(None)
         | (MachineryRepairAssignment.unassigned_at >= payload.assigned_at)),
    ).limit(1))
    if overlapping_assignment is not None:
        raise HTTPException(409, "This mechanic already has an assignment covering the proposed start time.")
    assignment = MachineryRepairAssignment(
        company_id=company_id, repair_id=repair.id, employee_id=employee.id,
        assigned_by_user_id=auth.user.id, assigned_at=payload.assigned_at,
        role=payload.role, notes=payload.notes,
    )
    db.add(assignment)
    try:
        db.flush()
        db.add(MachineryRepairAssignmentEvent(
            company_id=company_id, repair_id=repair.id, assignment_id=assignment.id,
            employee_id=employee.id, event_type="assigned",
            recorded_by_user_id=auth.user.id, recorded_at=payload.assigned_at,
            notes="Mechanic assigned to repair work order.",
        ))
        _audit(db, auth, request, company_id, "machinery_repair_assignment", assignment.id,
               "machinery_repair.mechanic_assigned", {
                   "repair_id": str(repair.id), "employee_id": str(employee.id),
                   "assigned_at": payload.assigned_at.isoformat(), "role": payload.role,
               })
        db.commit()
        db.refresh(assignment)
        return assignment
    except IntegrityError:
        _integrity_conflict(db, "This mechanic already has an active assignment to the repair, or the assignment conflicts with company data.")
    except Exception:
        db.rollback()
        raise


@router.get("/repairs/{repair_id}/assignments", response_model=list[MachineryRepairAssignmentRead])
def list_repair_assignments(
    company_id: UUID, repair_id: UUID, active_only: bool = False,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id, MachineryRepair.company_id == company_id
    ))
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    statement = select(MachineryRepairAssignment).where(
        MachineryRepairAssignment.company_id == company_id,
        MachineryRepairAssignment.repair_id == repair_id,
    )
    if active_only:
        statement = statement.where(MachineryRepairAssignment.unassigned_at.is_(None))
    return db.scalars(statement.order_by(MachineryRepairAssignment.assigned_at, MachineryRepairAssignment.id)).all()


@router.get("/repairs/{repair_id}/assignment-events", response_model=list[MachineryRepairAssignmentEventRead])
def list_repair_assignment_events(
    company_id: UUID, repair_id: UUID, limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0), db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id, MachineryRepair.company_id == company_id
    ))
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    return db.scalars(select(MachineryRepairAssignmentEvent).where(
        MachineryRepairAssignmentEvent.company_id == company_id,
        MachineryRepairAssignmentEvent.repair_id == repair_id,
    ).order_by(
        MachineryRepairAssignmentEvent.recorded_at,
        MachineryRepairAssignmentEvent.id,
    ).offset(offset).limit(limit)).all()


@router.post("/repairs/{repair_id}/assignments/{assignment_id}/end", response_model=MachineryRepairAssignmentRead)
def end_repair_assignment(
    company_id: UUID, repair_id: UUID, assignment_id: UUID, payload: MachineryRepairAssignmentEnd,
    request: Request, db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id,
        MachineryRepair.company_id == company_id,
    ).with_for_update())
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    assignment = db.scalar(select(MachineryRepairAssignment).where(
        MachineryRepairAssignment.id == assignment_id,
        MachineryRepairAssignment.repair_id == repair.id,
        MachineryRepairAssignment.company_id == company_id,
    ).with_for_update())
    if assignment is None:
        raise HTTPException(404, "Repair assignment not found.")
    _ensure_repair_has_no_closed_linked_defects(db, company_id, repair.id)
    if assignment.unassigned_at is not None:
        raise HTTPException(409, "Repair assignment has already ended.")
    if payload.unassigned_at < assignment.assigned_at:
        raise HTTPException(422, "Assignment end time cannot precede its start time.")
    labour_entries = db.scalars(select(MachineryRepairLabourEntry).where(
        MachineryRepairLabourEntry.company_id == company_id,
        MachineryRepairLabourEntry.repair_id == repair.id,
        MachineryRepairLabourEntry.employee_id == assignment.employee_id,
        MachineryRepairLabourEntry.worked_at >= assignment.assigned_at,
    )).all()
    if any(
        entry.worked_at + timedelta(minutes=entry.minutes_spent) > payload.unassigned_at
        for entry in labour_entries
    ):
        raise HTTPException(
            409,
            "A repair assignment cannot end before its recorded labour intervals finish.",
        )
    assignment.unassigned_at = payload.unassigned_at
    db.add(MachineryRepairAssignmentEvent(
        company_id=company_id, repair_id=repair_id, assignment_id=assignment.id,
        employee_id=assignment.employee_id, event_type="unassigned",
        recorded_by_user_id=auth.user.id, recorded_at=payload.unassigned_at,
        notes="Mechanic assignment ended.",
    ))
    _audit(db, auth, request, company_id, "machinery_repair_assignment", assignment.id,
           "machinery_repair.mechanic_unassigned", {
               "repair_id": str(repair_id), "employee_id": str(assignment.employee_id),
               "unassigned_at": payload.unassigned_at.isoformat(),
           })
    try:
        db.commit()
        db.refresh(assignment)
        return assignment
    except Exception:
        db.rollback()
        raise


@router.post(
    "/repairs/{repair_id}/handover-acknowledgements",
    response_model=MachineryRepairProgressEventRead,
    status_code=201,
)
def acknowledge_repair_handover(
    company_id: UUID, repair_id: UUID, payload: MachineryRepairHandoverAcknowledgementCreate,
    request: Request, db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Record the receiving operator's independent acknowledgement of a released machine."""
    require_company_permission(db, auth, company_id, "machinery.manage")
    asset_id = db.scalar(select(MachineryRepair.machinery_asset_id).where(
        MachineryRepair.id == repair_id,
        MachineryRepair.company_id == company_id,
    ))
    if asset_id is None:
        raise HTTPException(404, "Repair work order not found.")
    _asset(db, company_id, asset_id, active=False, for_update=True)
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id,
        MachineryRepair.company_id == company_id,
    ).with_for_update())
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    _ensure_repair_has_no_closed_linked_defects(db, company_id, repair.id)
    if repair.status != "returned_to_service":
        raise HTTPException(409, "A repair must be returned to service before handover can be acknowledged.")
    recipient = _employee(db, company_id, payload.acknowledged_by_employee_id, effective_date=payload.acknowledged_at.date())
    _require_no_employee_task_restriction(
        db, company_id, recipient.id, payload.acknowledged_at,
        detail="An effective employee safety restriction prevents this machinery handover acknowledgement.",
    )
    if recipient.id == repair.returned_to_service_by_employee_id:
        raise HTTPException(409, "The receiving employee must be different from the employee who released the machinery.")
    repair_team_employee_ids = set(db.scalars(select(MachineryRepairAssignment.employee_id).where(
        MachineryRepairAssignment.company_id == company_id,
        MachineryRepairAssignment.repair_id == repair.id,
    )).all())
    repair_team_employee_ids.update(db.scalars(select(MachineryRepairLabourEntry.employee_id).where(
        MachineryRepairLabourEntry.company_id == company_id,
        MachineryRepairLabourEntry.repair_id == repair.id,
    )).all())
    completion_employee_id = db.scalar(select(MachineryRepairProgressEvent.recorded_by_employee_id).where(
        MachineryRepairProgressEvent.company_id == company_id,
        MachineryRepairProgressEvent.repair_id == repair.id,
        MachineryRepairProgressEvent.event_type == "status_change",
        MachineryRepairProgressEvent.status_after == "completed",
    ).order_by(
        MachineryRepairProgressEvent.recorded_at.desc(),
        MachineryRepairProgressEvent.id.desc(),
    ).limit(1))
    if completion_employee_id is not None:
        repair_team_employee_ids.add(completion_employee_id)
    if recipient.id in repair_team_employee_ids:
        raise HTTPException(409, "The receiving employee must not be part of the repair execution team.")
    if repair.returned_to_service_at is None or payload.acknowledged_at <= repair.returned_to_service_at:
        raise HTTPException(422, "Handover acknowledgement must be recorded after return to service.")
    latest_progress_at = db.scalar(select(MachineryRepairProgressEvent.recorded_at).where(
        MachineryRepairProgressEvent.company_id == company_id,
        MachineryRepairProgressEvent.repair_id == repair.id,
    ).order_by(
        MachineryRepairProgressEvent.recorded_at.desc(),
        MachineryRepairProgressEvent.id.desc(),
    ).limit(1))
    if latest_progress_at is not None and payload.acknowledged_at <= latest_progress_at:
        raise HTTPException(409, "Handover acknowledgement must be later than the latest recorded repair progress event.")
    marker = "HANDOVER_ACKNOWLEDGED:"
    existing = db.scalar(select(MachineryRepairProgressEvent.id).where(
        MachineryRepairProgressEvent.company_id == company_id,
        MachineryRepairProgressEvent.repair_id == repair_id,
        MachineryRepairProgressEvent.event_type == "other",
        MachineryRepairProgressEvent.notes.startswith(marker),
    ))
    if existing is not None:
        raise HTTPException(409, "Repair handover has already been acknowledged.")
    event = MachineryRepairProgressEvent(
        company_id=company_id,
        repair_id=repair_id,
        recorded_by_employee_id=recipient.id,
        event_type="other",
        recorded_at=payload.acknowledged_at,
        status_after="returned_to_service",
        notes=f"{marker} {payload.notes}",
    )
    db.add(event)
    db.flush()
    defect_links = db.scalars(select(MachineryRepairDefect).where(
        MachineryRepairDefect.company_id == company_id,
        MachineryRepairDefect.repair_id == repair.id,
    )).all()
    for link in defect_links:
        defect = db.scalar(select(MachineryDefect).where(
            MachineryDefect.company_id == company_id,
            MachineryDefect.id == link.defect_id,
        ).with_for_update())
        if defect is None or defect.status in ("resolved", "closed"):
            continue
        linked_repairs = db.scalars(
            select(MachineryRepair)
            .join(
                MachineryRepairDefect,
                (MachineryRepairDefect.repair_id == MachineryRepair.id)
                & (MachineryRepairDefect.company_id == MachineryRepair.company_id),
            )
            .where(
                MachineryRepairDefect.company_id == company_id,
                MachineryRepairDefect.defect_id == defect.id,
            )
            .order_by(MachineryRepair.id)
            .with_for_update(of=MachineryRepair)
        ).all()
        if any(item.status not in ("returned_to_service", "cancelled", "superseded") for item in linked_repairs):
            continue
        all_handover_acknowledged = True
        for linked_repair in linked_repairs:
            if linked_repair.status != "returned_to_service":
                continue
            acknowledged = db.scalar(select(MachineryRepairProgressEvent.id).where(
                MachineryRepairProgressEvent.company_id == company_id,
                MachineryRepairProgressEvent.repair_id == linked_repair.id,
                MachineryRepairProgressEvent.event_type == "other",
                MachineryRepairProgressEvent.notes.startswith("HANDOVER_ACKNOWLEDGED:"),
            ))
            if acknowledged is None:
                all_handover_acknowledged = False
                break
        if not all_handover_acknowledged:
            continue
        previous_defect_status = defect.status
        defect.status = "resolved"
        defect.resolved_at = payload.acknowledged_at
        defect.resolution_notes = f"All linked repairs handed over. {payload.notes}"
        db.add(MachineryDefectLifecycleEvent(
            company_id=company_id,
            defect_id=defect.id,
            recorded_by_employee_id=recipient.id,
            created_by_user_id=auth.user.id,
            previous_status=previous_defect_status,
            new_status="resolved",
            recorded_at=payload.acknowledged_at,
            notes=f"Resolved after all linked repair handovers were acknowledged: {payload.notes}",
        ))
    breakdown_links = db.scalars(select(MachineryBreakdownRepair).where(
        MachineryBreakdownRepair.company_id == company_id,
        MachineryBreakdownRepair.repair_id == repair.id,
    )).all()
    linked_breakdown_ids = {link.breakdown_id for link in breakdown_links}
    if repair.breakdown_id is not None:
        linked_breakdown_ids.add(repair.breakdown_id)
    for breakdown_id in linked_breakdown_ids:
        breakdown = db.scalar(select(MachineryBreakdown).where(
            MachineryBreakdown.company_id == company_id,
            MachineryBreakdown.id == breakdown_id,
        ).with_for_update())
        if breakdown is None or breakdown.status in ("resolved", "cancelled"):
            continue
        linked_repairs = db.scalars(
            select(MachineryRepair)
            .join(
                MachineryBreakdownRepair,
                (MachineryBreakdownRepair.repair_id == MachineryRepair.id)
                & (MachineryBreakdownRepair.company_id == MachineryRepair.company_id),
            )
            .where(
                MachineryBreakdownRepair.company_id == company_id,
                MachineryBreakdownRepair.breakdown_id == breakdown.id,
            )
            .order_by(MachineryRepair.id)
            .with_for_update(of=MachineryRepair)
        ).all()
        if any(item.status not in ("returned_to_service", "cancelled", "superseded")
               for item in linked_repairs):
            continue
        all_handover_acknowledged = True
        for linked_repair in linked_repairs:
            if linked_repair.status != "returned_to_service":
                continue
            acknowledged = db.scalar(select(MachineryRepairProgressEvent.id).where(
                MachineryRepairProgressEvent.company_id == company_id,
                MachineryRepairProgressEvent.repair_id == linked_repair.id,
                MachineryRepairProgressEvent.event_type == "other",
                MachineryRepairProgressEvent.notes.startswith("HANDOVER_ACKNOWLEDGED:"),
            ))
            if acknowledged is None:
                all_handover_acknowledged = False
                break
        if not all_handover_acknowledged:
            continue
        previous_breakdown_status = breakdown.status
        breakdown.status = "resolved"
        breakdown.resolved_at = payload.acknowledged_at
        breakdown.resolution_notes = f"All linked repairs handed over. {payload.notes}"
        if previous_breakdown_status != "resolved":
            latest_breakdown_event = db.scalar(select(MachineryBreakdownLifecycleEvent).where(
                MachineryBreakdownLifecycleEvent.company_id == company_id,
                MachineryBreakdownLifecycleEvent.breakdown_id == breakdown.id,
            ).order_by(
                MachineryBreakdownLifecycleEvent.recorded_at.desc(),
                MachineryBreakdownLifecycleEvent.id.desc(),
            ).limit(1))
            if latest_breakdown_event and payload.acknowledged_at < latest_breakdown_event.recorded_at:
                raise HTTPException(422, "Breakdown lifecycle event cannot precede its latest recorded event.")
            db.add(MachineryBreakdownLifecycleEvent(
                company_id=company_id,
                breakdown_id=breakdown.id,
                previous_status=previous_breakdown_status,
                new_status="resolved",
                recorded_by_employee_id=recipient.id,
                created_by_user_id=auth.user.id,
                recorded_at=payload.acknowledged_at,
                notes=f"Resolved after all linked repair handovers were acknowledged: {payload.notes}",
            ))
    _audit(db, auth, request, company_id, "machinery_repair", repair.id,
           "machinery_repair.handover_acknowledged", {
               "acknowledged_by_employee_id": str(recipient.id),
               "acknowledged_at": payload.acknowledged_at.isoformat(),
           })
    try:
        db.commit()
        db.refresh(event)
        return event
    except Exception:
        db.rollback()
        raise


@router.get("/repairs/{repair_id}/progress", response_model=list[MachineryRepairProgressEventRead])
def list_repair_progress(
    company_id: UUID, repair_id: UUID, limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0), db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id, MachineryRepair.company_id == company_id
    ))
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    return db.scalars(select(MachineryRepairProgressEvent).where(
        MachineryRepairProgressEvent.company_id == company_id,
        MachineryRepairProgressEvent.repair_id == repair_id,
    ).order_by(MachineryRepairProgressEvent.recorded_at, MachineryRepairProgressEvent.id)
      .offset(offset).limit(limit)).all()


@router.get(
    "/assets/{asset_id}/operational-status",
    response_model=MachineryOperationalStatusEventRead | None,
)
def get_machinery_operational_status_as_of(
    company_id: UUID,
    asset_id: UUID,
    at: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    asset = db.scalar(select(MachineryAsset.id).where(
        MachineryAsset.id == asset_id, MachineryAsset.company_id == company_id
    ))
    if asset is None:
        raise HTTPException(404, "Machinery asset not found.")
    if at is not None and (at.tzinfo is None or at.utcoffset() is None):
        raise HTTPException(422, "The operational status lookup timestamp must include a timezone.")
    statement = select(MachineryOperationalStatusEvent).where(
        MachineryOperationalStatusEvent.company_id == company_id,
        MachineryOperationalStatusEvent.machinery_asset_id == asset_id,
    )
    if at is not None:
        statement = statement.where(MachineryOperationalStatusEvent.effective_at <= at)
    return db.scalar(statement.order_by(
        MachineryOperationalStatusEvent.effective_at.desc(),
        MachineryOperationalStatusEvent.created_at.desc(),
        MachineryOperationalStatusEvent.id.desc(),
    ).limit(1))


@router.get(
    "/assets/{asset_id}/operational-status-events",
    response_model=list[MachineryOperationalStatusEventRead],
)
def list_machinery_operational_status_events(
    company_id: UUID,
    asset_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    asset = db.scalar(select(MachineryAsset.id).where(
        MachineryAsset.id == asset_id, MachineryAsset.company_id == company_id
    ))
    if asset is None:
        raise HTTPException(404, "Machinery asset not found.")
    return db.scalars(select(MachineryOperationalStatusEvent).where(
        MachineryOperationalStatusEvent.company_id == company_id,
        MachineryOperationalStatusEvent.machinery_asset_id == asset_id,
    ).order_by(
        MachineryOperationalStatusEvent.effective_at.desc(),
        MachineryOperationalStatusEvent.created_at.desc(),
        MachineryOperationalStatusEvent.id.desc(),
    ).offset(offset).limit(limit)).all()


@router.get("/overview", response_model=MachineryOperationalOverviewRead)
def machinery_operational_overview(
    company_id: UUID,
    limit: int = Query(default=20, ge=1, le=100),
    due_within_days: int = Query(default=14, ge=0, le=90),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Company-wide workshop dashboard assembled from authoritative operational records."""
    from datetime import datetime, timedelta, timezone

    require_company_permission(db, auth, company_id, "machinery.read")
    now = datetime.now(timezone.utc)
    due_cutoff = now + timedelta(days=due_within_days)

    def count(model, *conditions):
        return db.scalar(
            select(func.count()).select_from(model).where(
                model.company_id == company_id, *conditions
            )
        ) or 0

    active_assets = count(MachineryAsset, MachineryAsset.lifecycle_status == "active")
    active_operator_condition = (
        MachineryOperatorAssignment.start_at <= now,
        (MachineryOperatorAssignment.end_at.is_(None)
         | (MachineryOperatorAssignment.end_at > now)),
    )
    active_operator_count = count(MachineryOperatorAssignment, *active_operator_condition)
    operator_rows = db.execute(
        select(
            MachineryOperatorAssignment,
            MachineryAsset.asset_code,
            MachineryAsset.name,
            Employee.employee_number,
            Employee.first_name,
            Employee.last_name,
        )
        .join(MachineryAsset, MachineryAsset.id == MachineryOperatorAssignment.machinery_asset_id)
        .join(Employee, Employee.id == MachineryOperatorAssignment.employee_id)
        .where(
            MachineryOperatorAssignment.company_id == company_id,
            *active_operator_condition,
        )
        .order_by(
            MachineryAsset.asset_code,
            Employee.last_name,
            Employee.first_name,
            MachineryOperatorAssignment.id,
        )
        .limit(limit + 1)
    ).all()
    active_operator_truncated = len(operator_rows) > limit
    operator_rows = operator_rows[:limit]
    open_breakdown_condition = MachineryBreakdown.status.not_in(("resolved", "cancelled"))
    open_defect_condition = MachineryDefect.status.in_(
        ("open", "assessed", "repair_planned", "in_repair")
    )
    open_repair_condition = MachineryRepair.status.not_in(
        ("returned_to_service", "cancelled", "superseded")
    )

    breakdown_rows = db.execute(
        select(MachineryBreakdown, MachineryAsset.asset_code, MachineryAsset.name)
        .join(MachineryAsset, MachineryAsset.id == MachineryBreakdown.machinery_asset_id)
        .where(
            MachineryBreakdown.company_id == company_id,
            open_breakdown_condition,
        )
        .order_by(MachineryBreakdown.reported_at.desc())
        .limit(limit)
    ).all()
    defect_rows = db.execute(
        select(MachineryDefect, MachineryAsset.asset_code, MachineryAsset.name)
        .join(MachineryAsset, MachineryAsset.id == MachineryDefect.machinery_asset_id)
        .where(
            MachineryDefect.company_id == company_id,
            open_defect_condition,
        )
        .order_by(
            case(
                (MachineryDefect.severity == "critical", 0),
                (MachineryDefect.severity == "high", 1),
                (MachineryDefect.severity == "medium", 2),
                else_=3,
            ),
            MachineryDefect.reported_at.desc(),
        )
        .limit(limit)
    ).all()
    repair_rows = db.execute(
        select(MachineryRepair, MachineryAsset.asset_code, MachineryAsset.name)
        .join(MachineryAsset, MachineryAsset.id == MachineryRepair.machinery_asset_id)
        .where(
            MachineryRepair.company_id == company_id,
            open_repair_condition,
        )
        .order_by(
            case(
                (MachineryRepair.priority == "critical", 0),
                (MachineryRepair.priority == "high", 1),
                (MachineryRepair.priority == "normal", 2),
                else_=3,
            ),
            MachineryRepair.created_at.asc(),
        )
        .limit(limit)
    ).all()
    latest_meter_value = (
        select(MachineryMeterReading.reading_value)
        .where(
            MachineryMeterReading.company_id == MachineryMaintenanceEvent.company_id,
            MachineryMeterReading.machinery_asset_id == MachineryMaintenanceEvent.machinery_asset_id,
            MachineryMeterReading.meter_type == MachineryMaintenanceEvent.due_meter_type,
        )
        .order_by(
            MachineryMeterReading.reading_at.desc(),
            MachineryMeterReading.created_at.desc(),
            MachineryMeterReading.id.desc(),
        )
        .limit(1)
        .scalar_subquery()
    )
    maintenance_candidates = db.execute(
        select(
            MachineryMaintenanceEvent,
            MachineryAsset.asset_code,
            MachineryAsset.name,
            latest_meter_value.label("latest_meter_value"),
        )
        .join(MachineryAsset, MachineryAsset.id == MachineryMaintenanceEvent.machinery_asset_id)
        .where(
            MachineryMaintenanceEvent.company_id == company_id,
            MachineryMaintenanceEvent.status.in_(
                ("scheduled", "due", "overdue", "deferred", "in_progress")
            ),
        )
        .order_by(MachineryMaintenanceEvent.due_at.asc().nulls_last())
    ).all()

    maintenance_rows = []
    maintenance_due_or_overdue = 0
    maintenance_due_within_window = 0
    for event, asset_code, asset_name, meter_value in maintenance_candidates:
        projected_status = event.status
        if event.status in ("scheduled", "due", "overdue", "deferred"):
            if event.status == "deferred" and event.deferred_until and event.deferred_until > now:
                projected_status = "deferred"
            else:
                calendar_overdue = event.due_at is not None and event.due_at < now
                calendar_due = event.due_at is not None and event.due_at <= now
                meter_overdue = (
                    meter_value is not None
                    and event.due_meter_value is not None
                    and meter_value > event.due_meter_value
                )
                meter_due = (
                    meter_value is not None
                    and event.due_meter_value is not None
                    and meter_value >= event.due_meter_value
                )
                if calendar_overdue or meter_overdue:
                    projected_status = "overdue"
                elif calendar_due or meter_due:
                    projected_status = "due"
                else:
                    projected_status = "scheduled"

        if projected_status in ("due", "overdue"):
            maintenance_due_or_overdue += 1
            maintenance_due_within_window += 1
        elif (
            projected_status == "scheduled"
            and event.due_at is not None
            and event.due_at <= due_cutoff
        ):
            maintenance_due_within_window += 1

        if (
            projected_status in ("due", "overdue", "in_progress")
            or (
                projected_status == "scheduled"
                and event.due_at is not None
                and event.due_at <= due_cutoff
            )
        ):
            maintenance_rows.append({
                "id": event.id,
                "asset_id": event.machinery_asset_id,
                "asset_code": asset_code,
                "asset_name": asset_name,
                "status": projected_status,
                "due_at": event.due_at,
                "due_meter_type": event.due_meter_type,
                "due_meter_value": event.due_meter_value,
                "latest_meter_value": meter_value,
                "maintenance_reference": event.maintenance_reference,
            })

    status_order = {"overdue": 0, "due": 1, "scheduled": 2, "in_progress": 3}
    maintenance_rows.sort(
        key=lambda item: (
            status_order.get(item["status"], 4),
            item["due_at"] is None,
            item["due_at"] or due_cutoff,
            str(item["id"]),
        )
    )
    maintenance_truncated = len(maintenance_rows) > limit
    maintenance_rows = maintenance_rows[:limit]

    current_status_ranked = (
        select(
            MachineryOperationalStatusEvent.id.label("event_id"),
            MachineryOperationalStatusEvent.machinery_asset_id.label("asset_id"),
            MachineryOperationalStatusEvent.status.label("status"),
            MachineryOperationalStatusEvent.safety_restriction_id.label("safety_restriction_id"),
            MachineryOperationalStatusEvent.effective_at.label("effective_at"),
            MachineryOperationalStatusEvent.reason.label("reason"),
            func.row_number().over(
                partition_by=MachineryOperationalStatusEvent.machinery_asset_id,
                order_by=(
                    MachineryOperationalStatusEvent.effective_at.desc(),
                    MachineryOperationalStatusEvent.created_at.desc(),
                    MachineryOperationalStatusEvent.id.desc(),
                ),
            ).label("position"),
        )
        .where(
            MachineryOperationalStatusEvent.company_id == company_id,
            MachineryOperationalStatusEvent.effective_at <= now,
        )
        .subquery()
    )
    current_status_counts = dict(db.execute(
        select(current_status_ranked.c.status, func.count())
        .join(MachineryAsset, MachineryAsset.id == current_status_ranked.c.asset_id)
        .where(
            current_status_ranked.c.position == 1,
            MachineryAsset.company_id == company_id,
            MachineryAsset.lifecycle_status == "active",
        )
        .group_by(current_status_ranked.c.status)
    ).all())
    readiness_rows = db.execute(
        select(
            current_status_ranked.c.event_id,
            current_status_ranked.c.asset_id,
            current_status_ranked.c.status,
            current_status_ranked.c.safety_restriction_id,
            current_status_ranked.c.effective_at,
            current_status_ranked.c.reason,
            MachineryAsset.asset_code,
            MachineryAsset.name,
        )
        .join(MachineryAsset, MachineryAsset.id == current_status_ranked.c.asset_id)
        .where(
            current_status_ranked.c.position == 1,
            MachineryAsset.company_id == company_id,
            MachineryAsset.lifecycle_status == "active",
        )
        .order_by(
            case(
                (current_status_ranked.c.status == "out_of_service", 0),
                (current_status_ranked.c.status == "restricted", 1),
                (current_status_ranked.c.status == "breakdown", 2),
                (current_status_ranked.c.status == "awaiting_parts", 3),
                (current_status_ranked.c.status == "under_maintenance", 4),
                (current_status_ranked.c.status == "maintenance_due", 5),
                (current_status_ranked.c.status == "assigned", 6),
                else_=7,
            ),
            current_status_ranked.c.effective_at.desc(),
            MachineryAsset.asset_code,
        )
        .limit(limit + 1)
    ).all()
    readiness_truncated = len(readiness_rows) > limit
    readiness_rows = readiness_rows[:limit]

    restricted_asset_ids = set(db.scalars(
        select(MachineryDefect.machinery_asset_id).where(
            MachineryDefect.company_id == company_id,
            open_defect_condition,
            MachineryDefect.operation_restricted.is_(True),
        )
    ).all())
    stopped_asset_ids = set(db.scalars(
        select(MachineryBreakdown.machinery_asset_id).where(
            MachineryBreakdown.company_id == company_id,
            open_breakdown_condition,
            MachineryBreakdown.machine_stopped.is_(True),
        )
    ).all())
    restricted_asset_ids.update(stopped_asset_ids)

    return {
        "generated_at": now,
        "due_within_days": due_within_days,
        "summary": {
            "active_assets": active_assets,
            "current_operator_assignments": active_operator_count,
            "current_operational_statuses": current_status_counts,
            "assets_with_recorded_operational_restrictions": len(restricted_asset_ids),
            "open_breakdowns": count(MachineryBreakdown, open_breakdown_condition),
            "open_defects": count(MachineryDefect, open_defect_condition),
            "critical_safety_defects": count(
                MachineryDefect, open_defect_condition,
                MachineryDefect.safety_related.is_(True),
                MachineryDefect.severity == "critical",
            ),
            "open_repairs": count(MachineryRepair, open_repair_condition),
            "repairs_awaiting_parts": count(
                MachineryRepair, MachineryRepair.status == "awaiting_parts"
            ),
            "maintenance_due_or_overdue": maintenance_due_or_overdue,
            "maintenance_due_within_window": maintenance_due_within_window,
        },
        "breakdowns": [
            {
                "id": row.id, "asset_id": row.machinery_asset_id,
                "asset_code": code, "asset_name": name,
                "reported_at": row.reported_at, "status": row.status,
                "description": row.description, "machine_stopped": row.machine_stopped,
                "safety_concern": row.safety_concern,
            }
            for row, code, name in breakdown_rows
        ],
        "defects": [
            {
                "id": row.id, "asset_id": row.machinery_asset_id,
                "asset_code": code, "asset_name": name,
                "reported_at": row.reported_at, "status": row.status,
                "severity": row.severity, "category": row.category,
                "safety_related": row.safety_related,
                "operation_restricted": row.operation_restricted,
                "description": row.description,
            }
            for row, code, name in defect_rows
        ],
        "repairs": [
            {
                "id": row.id, "asset_id": row.machinery_asset_id,
                "asset_code": code, "asset_name": name,
                "repair_code": row.repair_code, "status": row.status,
                "priority": row.priority, "created_at": row.created_at,
                "time_spent_minutes": row.time_spent_minutes,
            }
            for row, code, name in repair_rows
        ],
        "readiness": [
            {
                "event_id": event_id,
                "asset_id": asset_id,
                "asset_code": asset_code,
                "asset_name": asset_name,
                "status": status,
                "safety_restriction_id": restriction_id,
                "effective_at": effective_at,
                "reason": reason,
            }
            for event_id, asset_id, status, restriction_id, effective_at, reason,
                asset_code, asset_name in readiness_rows
        ],
        "active_operators": [
            {
                "assignment_id": assignment.id,
                "asset_id": assignment.machinery_asset_id,
                "asset_code": asset_code,
                "asset_name": asset_name,
                "employee_id": assignment.employee_id,
                "employee_number": employee_number,
                "employee_name": " ".join(
                    part for part in (first_name, last_name) if part
                ),
                "assignment_type": assignment.assignment_type,
                "supervisor_employee_id": assignment.supervisor_employee_id,
                "start_at": assignment.start_at,
            }
            for assignment, asset_code, asset_name, employee_number,
                first_name, last_name in operator_rows
        ],
        "maintenance": maintenance_rows,
        "truncated": {
            "breakdowns": len(breakdown_rows) == limit,
            "defects": len(defect_rows) == limit,
            "repairs": len(repair_rows) == limit,
            "maintenance": maintenance_truncated,
            "active_operators": active_operator_truncated,
            "readiness": readiness_truncated,
        },
    }



@router.post(
    "/assets/{asset_id}/operational-status",
    response_model=MachineryOperationalStatusRead,
    status_code=201,
)
def record_operational_status(
    company_id: UUID, asset_id: UUID, payload: MachineryOperationalStatusCreate,
    request: Request, db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    _asset(db, company_id, asset_id, for_update=True)

    restrictions_at_event = _active_machine_restrictions(
        db, company_id, asset_id, payload.effective_at
    )
    restrictions_now = _active_machine_restrictions(
        db, company_id, asset_id, datetime.now(timezone.utc)
    )
    restriction = None
    if payload.status == "restricted":
        restriction_at_event = next(
            (item for item in restrictions_at_event if item.id == payload.safety_restriction_id),
            None,
        )
        restriction_now = next(
            (item for item in restrictions_now if item.id == payload.safety_restriction_id),
            None,
        )
        if restriction_at_event is None or restriction_now is None:
            raise HTTPException(
                422,
                "The linked safety restriction must target this machine and remain active at the event time and when status is recorded.",
            )
        restriction = restriction_at_event
    elif payload.status == "available" and (restrictions_at_event or restrictions_now):
        raise HTTPException(
            409,
            "An active formal safety restriction prevents the machine from being marked available.",
        )

    event = MachineryOperationalStatusEvent(
        company_id=company_id,
        machinery_asset_id=asset_id,
        status=payload.status,
        safety_restriction_id=payload.safety_restriction_id,
        effective_at=payload.effective_at,
        reason=payload.reason,
        notes=payload.notes,
        recorded_by_user_id=auth.user.id,
    )
    db.add(event)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "machinery_operational_status_event", event.id,
            "machinery.operational_status.recorded",
            {
                "asset_id": str(asset_id),
                "status": event.status,
                "effective_at": event.effective_at.isoformat(),
                "safety_restriction_id": (
                    str(event.safety_restriction_id)
                    if event.safety_restriction_id else None
                ),
            },
        )
        db.commit()
        db.refresh(event)
        return event
    except IntegrityError:
        _integrity_conflict(db, "Operational status references invalid company data.")
    except Exception:
        db.rollback()
        raise


@router.get(
    "/assets/{asset_id}/operational-status",
    response_model=MachineryOperationalStatusRead | None,
)
def get_operational_status(
    company_id: UUID, asset_id: UUID, db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    _asset(db, company_id, asset_id, active=False)
    from datetime import datetime, timezone

    return db.scalar(
        select(MachineryOperationalStatusEvent)
        .where(
            MachineryOperationalStatusEvent.company_id == company_id,
            MachineryOperationalStatusEvent.machinery_asset_id == asset_id,
            MachineryOperationalStatusEvent.effective_at <= datetime.now(timezone.utc),
        )
        .order_by(
            MachineryOperationalStatusEvent.effective_at.desc(),
            MachineryOperationalStatusEvent.created_at.desc(),
            MachineryOperationalStatusEvent.id.desc(),
        )
        .limit(1)
    )


@router.get(
    "/assets/{asset_id}/operational-status/history",
    response_model=list[MachineryOperationalStatusRead],
)
def list_operational_status_history(
    company_id: UUID, asset_id: UUID,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    _asset(db, company_id, asset_id, active=False)
    return db.scalars(
        select(MachineryOperationalStatusEvent)
        .where(
            MachineryOperationalStatusEvent.company_id == company_id,
            MachineryOperationalStatusEvent.machinery_asset_id == asset_id,
        )
        .order_by(
            MachineryOperationalStatusEvent.effective_at.desc(),
            MachineryOperationalStatusEvent.created_at.desc(),
            MachineryOperationalStatusEvent.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    ).all()


@router.post(
    "/assets/{asset_id}/external-services",
    response_model=MachineryExternalServiceRecordRead,
    status_code=201,
)
def create_external_service_record(
    company_id: UUID, asset_id: UUID, payload: MachineryExternalServiceRecordCreate,
    request: Request, db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    _asset(db, company_id, asset_id)
    record = MachineryExternalServiceRecord(
        company_id=company_id,
        machinery_asset_id=asset_id,
        created_by_user_id=auth.user.id,
        meter_unit=(
            "hours" if payload.meter_type == "hour_meter"
            else "km" if payload.meter_type == "odometer" else None
        ),
        **payload.model_dump(),
    )
    db.add(record)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "machinery_external_service_record", record.id,
            "machinery.external_service.recorded",
            {
                "asset_id": str(asset_id),
                "service_type": record.service_type,
                "provider_type": record.provider_type,
                "provider_name": record.provider_name,
                "service_date": record.service_date.isoformat(),
                "service_reference": record.service_reference,
                "invoice_reference": record.invoice_reference,
                "service_cost": str(record.service_cost) if record.service_cost is not None else None,
                "currency_code": record.currency_code,
            },
        )
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError:
        _integrity_conflict(db, "External service record conflicts with invalid company or asset data.")
    except Exception:
        db.rollback()
        raise


@router.get(
    "/assets/{asset_id}/external-services",
    response_model=list[MachineryExternalServiceRecordRead],
)
def list_external_service_records(
    company_id: UUID, asset_id: UUID,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    _asset(db, company_id, asset_id, active=False)
    return db.scalars(
        select(MachineryExternalServiceRecord).where(
            MachineryExternalServiceRecord.company_id == company_id,
            MachineryExternalServiceRecord.machinery_asset_id == asset_id,
        ).order_by(
            MachineryExternalServiceRecord.service_date.desc(),
            MachineryExternalServiceRecord.created_at.desc(),
            MachineryExternalServiceRecord.id.desc(),
        ).offset(offset).limit(limit)
    ).all()


@router.get("/assets/{asset_id}/service-history", response_model=list[dict])
def list_combined_service_history(
    company_id: UUID, asset_id: UUID,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Return completed internal maintenance and external provider work in one timeline."""
    require_company_permission(db, auth, company_id, "machinery.read")
    _asset(db, company_id, asset_id, active=False)
    internal = db.scalars(
        select(MachineryMaintenanceEvent).where(
            MachineryMaintenanceEvent.company_id == company_id,
            MachineryMaintenanceEvent.machinery_asset_id == asset_id,
            MachineryMaintenanceEvent.status == "completed",
        )
    ).all()
    external = db.scalars(
        select(MachineryExternalServiceRecord).where(
            MachineryExternalServiceRecord.company_id == company_id,
            MachineryExternalServiceRecord.machinery_asset_id == asset_id,
        )
    ).all()
    entries = [
        {
            "record_id": str(event.id), "source": "internal",
            "service_date": (event.performed_at or event.started_at or event.created_at).date().isoformat(),
            "service_type": "scheduled_service",
            "provider_name": "Internal workshop",
            "work_performed": event.notes,
            "reference": event.maintenance_reference,
            "meter_type": event.due_meter_type,
            "meter_reading_value": str(event.performed_meter_value) if event.performed_meter_value is not None else None,
            "service_cost": None, "currency_code": None,
        }
        for event in internal
    ]
    entries.extend(
        {
            "record_id": str(record.id), "source": "external",
            "service_date": record.service_date.isoformat(),
            "service_type": record.service_type,
            "provider_name": record.provider_name,
            "work_performed": record.work_performed,
            "reference": record.service_reference,
            "meter_type": record.meter_type,
            "meter_reading_value": str(record.meter_reading_value) if record.meter_reading_value is not None else None,
            "service_cost": str(record.service_cost) if record.service_cost is not None else None,
            "currency_code": record.currency_code,
        }
        for record in external
    )
    entries.sort(key=lambda item: (item["service_date"], item["record_id"]), reverse=True)
    return entries[offset:offset + limit]


@router.post(
    "/assets/{asset_id}/fuel-issues",
    response_model=MachineryFuelIssueRead,
    status_code=201,
)
def create_machinery_fuel_issue(
    company_id: UUID, asset_id: UUID, payload: MachineryFuelIssueCreate,
    request: Request, db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    require_company_permission(db, auth, company_id, "inventory.issues.read")
    _asset(db, company_id, asset_id)
    movement = db.execute(
        select(
            InventoryStockTransactionLine,
            InventoryStockTransaction,
            InventoryStockIssue,
            InventoryItem,
            InventoryLocation,
            InventoryStockRequest,
        )
        .join(
            InventoryStockTransaction,
            (InventoryStockTransaction.id == InventoryStockTransactionLine.transaction_id)
            & (InventoryStockTransaction.company_id == InventoryStockTransactionLine.company_id),
        )
        .join(
            InventoryStockIssue,
            (InventoryStockIssue.stock_transaction_id == InventoryStockTransaction.id)
            & (InventoryStockIssue.company_id == InventoryStockTransaction.company_id),
        )
        .join(
            InventoryItem,
            (InventoryItem.id == InventoryStockTransactionLine.item_id)
            & (InventoryItem.company_id == InventoryStockTransactionLine.company_id),
        )
        .join(
            InventoryLocation,
            (InventoryLocation.id == InventoryStockIssue.location_id)
            & (InventoryLocation.company_id == InventoryStockIssue.company_id),
        )
        .join(
            InventoryStockRequest,
            (InventoryStockRequest.id == InventoryStockIssue.request_id)
            & (InventoryStockRequest.company_id == InventoryStockIssue.company_id),
        )
        .where(
            InventoryStockTransactionLine.id == payload.stock_transaction_line_id,
            InventoryStockTransactionLine.company_id == company_id,
            InventoryStockTransactionLine.movement_type == "issue",
            InventoryStockTransaction.status == "posted",
            InventoryStockTransaction.transaction_type == "issue",
            InventoryStockIssue.status.in_(("posted", "acknowledged")),
        )
        .with_for_update(of=InventoryStockTransactionLine)
    ).first()
    if movement is None:
        raise HTTPException(404, "Posted inventory stock issue line not found.")
    line, transaction, stock_issue, item, location, stock_request = movement
    employee = _employee(
        db,
        company_id,
        payload.operator_employee_id,
        effective_date=stock_issue.issued_at.date(),
    )
    if stock_issue.issued_to_employee_id != employee.id:
        raise HTTPException(422, "The recorded machinery operator must be the employee receiving this fuel issue.")
    if item.category.strip().casefold() != "fuel" or item.base_unit.strip().casefold() != "litre" or line.unit.strip().casefold() != "litre":
        raise HTTPException(422, "The linked inventory item must be categorised as Fuel and issued in litres.")
    if line.from_location_id != stock_issue.location_id or line.quantity <= 0:
        raise HTTPException(409, "The inventory movement does not match its stock issue source location.")
    if db.scalar(select(MachineryFuelIssue.id).where(
        MachineryFuelIssue.company_id == company_id,
        MachineryFuelIssue.stock_transaction_line_id == line.id,
    )) is not None:
        raise HTTPException(409, "This inventory issue line is already attributed to a machinery fuel issue.")

    record = MachineryFuelIssue(
        company_id=company_id,
        machinery_asset_id=asset_id,
        stock_issue_id=stock_issue.id,
        stock_transaction_line_id=line.id,
        item_id=item.id,
        source_location_id=location.id,
        camp_id=location.site_id,
        project_id=stock_request.project_id,
        operator_employee_id=employee.id,
        issued_by_user_id=stock_issue.issued_by_user_id,
        issued_at=stock_issue.issued_at,
        quantity_litres=line.quantity,
        meter_type=payload.meter_type,
        meter_reading_value=payload.meter_reading_value,
        measurement_method=payload.measurement_method,
        notes=payload.notes,
        created_by_user_id=auth.user.id,
    )
    db.add(record)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "machinery_fuel_issue", record.id,
            "machinery.fuel.issue_recorded",
            {
                "asset_id": str(asset_id),
                "stock_issue_id": str(stock_issue.id),
                "stock_transaction_line_id": str(line.id),
                "item_id": str(item.id),
                "quantity_litres": str(line.quantity),
                "operator_employee_id": str(employee.id),
                "camp_id": str(location.site_id) if location.site_id else None,
                "project_id": str(stock_request.project_id) if stock_request.project_id else None,
                "measurement_method": record.measurement_method,
            },
        )
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "The fuel issue attribution conflicts with an existing record or company relationship.") from exc
    except Exception:
        db.rollback()
        raise


@router.get(
    "/assets/{asset_id}/fuel-issues",
    response_model=list[MachineryFuelIssueRead],
)
def list_machinery_fuel_issues(
    company_id: UUID, asset_id: UUID,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    require_company_permission(db, auth, company_id, "inventory.issues.read")
    _asset(db, company_id, asset_id, active=False)
    return db.scalars(
        select(MachineryFuelIssue).where(
            MachineryFuelIssue.company_id == company_id,
            MachineryFuelIssue.machinery_asset_id == asset_id,
        ).order_by(
            MachineryFuelIssue.issued_at.desc(),
            MachineryFuelIssue.created_at.desc(),
            MachineryFuelIssue.id.desc(),
        ).offset(offset).limit(limit)
    ).all()


@router.post(
    "/repairs/{repair_id}/parts-issues",
    response_model=MachineryRepairPartIssueRead,
    status_code=201,
)
def record_repair_parts_issue(
    company_id: UUID, repair_id: UUID, payload: MachineryRepairPartIssueCreate,
    request: Request, db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    require_company_permission(db, auth, company_id, "inventory.issues.read")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id,
        MachineryRepair.company_id == company_id,
    ).with_for_update())
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    _ensure_repair_has_no_closed_linked_defects(db, company_id, repair.id)
    if repair.status in ("completed", "returned_to_service", "cancelled", "superseded"):
        raise HTTPException(409, "A completed or closed repair cannot receive new parts issue records.")

    movement = db.execute(
        select(
            InventoryStockTransactionLine,
            InventoryStockIssue,
            InventoryItem,
            InventoryLocation,
            InventoryStockRequest,
        )
        .join(
            InventoryStockTransaction,
            (InventoryStockTransaction.id == InventoryStockTransactionLine.transaction_id)
            & (InventoryStockTransaction.company_id == InventoryStockTransactionLine.company_id),
        )
        .join(
            InventoryStockIssue,
            (InventoryStockIssue.stock_transaction_id == InventoryStockTransaction.id)
            & (InventoryStockIssue.company_id == InventoryStockTransaction.company_id),
        )
        .join(
            InventoryItem,
            (InventoryItem.id == InventoryStockTransactionLine.item_id)
            & (InventoryItem.company_id == InventoryStockTransactionLine.company_id),
        )
        .join(
            InventoryLocation,
            (InventoryLocation.id == InventoryStockIssue.location_id)
            & (InventoryLocation.company_id == InventoryStockIssue.company_id),
        )
        .join(
            InventoryStockRequest,
            (InventoryStockRequest.id == InventoryStockIssue.request_id)
            & (InventoryStockRequest.company_id == InventoryStockIssue.company_id),
        )
        .where(
            InventoryStockTransactionLine.id == payload.stock_transaction_line_id,
            InventoryStockTransactionLine.company_id == company_id,
            InventoryStockTransactionLine.movement_type == "issue",
            InventoryStockTransaction.status == "posted",
            InventoryStockTransaction.transaction_type == "issue",
            InventoryStockIssue.status.in_(("posted", "acknowledged")),
        )
        .with_for_update(of=InventoryStockTransactionLine)
    ).first()
    if movement is None:
        raise HTTPException(404, "Posted inventory stock issue line not found.")
    line, stock_issue, item, location, stock_request = movement
    if item.category.strip().casefold() == "fuel":
        raise HTTPException(422, "Fuel issues must be attributed through the machinery fuel issue workflow.")
    if item.base_unit.strip().casefold() != line.unit.strip().casefold():
        raise HTTPException(422, "The inventory issue unit must match the item's base unit.")
    if line.from_location_id != stock_issue.location_id or line.quantity <= 0:
        raise HTTPException(409, "The inventory movement does not match its stock issue source location.")
    if db.scalar(select(MachineryRepairPartIssue.id).where(
        MachineryRepairPartIssue.company_id == company_id,
        MachineryRepairPartIssue.stock_transaction_line_id == line.id,
    )) is not None:
        raise HTTPException(409, "This inventory issue line is already attributed to a machinery repair.")
    if db.scalar(select(MachineryMaintenancePartIssue.id).where(
        MachineryMaintenancePartIssue.company_id == company_id,
        MachineryMaintenancePartIssue.stock_transaction_line_id == line.id,
    )) is not None:
        raise HTTPException(409, "This inventory issue line is already attributed to a maintenance event.")

    record = MachineryRepairPartIssue(
        company_id=company_id,
        repair_id=repair.id,
        machinery_asset_id=repair.machinery_asset_id,
        stock_issue_id=stock_issue.id,
        stock_transaction_line_id=line.id,
        item_id=item.id,
        source_location_id=location.id,
        project_id=stock_request.project_id,
        issued_to_employee_id=stock_issue.issued_to_employee_id,
        issued_by_user_id=stock_issue.issued_by_user_id,
        issued_at=stock_issue.issued_at,
        quantity=line.quantity,
        unit=line.unit,
        notes=payload.notes,
        created_by_user_id=auth.user.id,
    )
    db.add(record)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "machinery_repair_part_issue", record.id,
            "machinery_repair.parts_issued",
            {
                "repair_id": str(repair.id),
                "machinery_asset_id": str(repair.machinery_asset_id),
                "stock_issue_id": str(stock_issue.id),
                "stock_transaction_line_id": str(line.id),
                "item_id": str(item.id),
                "quantity": str(line.quantity),
                "unit": line.unit,
                "issued_to_employee_id": str(stock_issue.issued_to_employee_id),
                "project_id": str(stock_request.project_id) if stock_request.project_id else None,
            },
        )
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "The repair parts attribution conflicts with an existing record or company relationship.") from exc
    except Exception:
        db.rollback()
        raise


@router.get(
    "/repairs/{repair_id}/parts-issues",
    response_model=list[MachineryRepairPartIssueRead],
)
def list_repair_parts_issues(
    company_id: UUID, repair_id: UUID,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    require_company_permission(db, auth, company_id, "inventory.issues.read")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id,
        MachineryRepair.company_id == company_id,
    ))
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    return db.scalars(
        select(MachineryRepairPartIssue).where(
            MachineryRepairPartIssue.company_id == company_id,
            MachineryRepairPartIssue.repair_id == repair.id,
        ).order_by(
            MachineryRepairPartIssue.issued_at.desc(),
            MachineryRepairPartIssue.created_at.desc(),
            MachineryRepairPartIssue.id.desc(),
        ).offset(offset).limit(limit)
    ).all()



@router.post(
    "/repairs/{repair_id}/parts-issues/{part_issue_id}/disposition",
    response_model=MachineryRepairPartDispositionRead,
    status_code=201,
)
def record_repair_part_disposition(
    company_id: UUID, repair_id: UUID, part_issue_id: UUID,
    payload: MachineryRepairPartDispositionCreate, request: Request,
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    """Record a one-time, attributable accounting of every non-returned issued part."""
    require_company_permission(db, auth, company_id, "machinery.manage")
    require_company_permission(db, auth, company_id, "inventory.issues.read")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id,
        MachineryRepair.company_id == company_id,
    ).with_for_update())
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    _ensure_repair_has_no_closed_linked_defects(db, company_id, repair.id)
    if repair.status in ("completed", "returned_to_service", "cancelled", "superseded"):
        raise HTTPException(409, "A completed or closed repair cannot receive new parts disposition records.")
    part_issue = db.scalar(select(MachineryRepairPartIssue).where(
        MachineryRepairPartIssue.id == part_issue_id,
        MachineryRepairPartIssue.repair_id == repair.id,
        MachineryRepairPartIssue.company_id == company_id,
    ).with_for_update())
    if part_issue is None:
        raise HTTPException(404, "Repair parts issue record not found.")
    if db.scalar(select(MachineryRepairPartDisposition.id).where(
        MachineryRepairPartDisposition.company_id == company_id,
        MachineryRepairPartDisposition.part_issue_id == part_issue.id,
    )) is not None:
        raise HTTPException(409, "This repair parts issue already has a disposition record.")
    employee = _employee(
        db, company_id, payload.recorded_by_employee_id,
        effective_date=payload.recorded_at.date(),
    )
    if payload.recorded_at < part_issue.issued_at:
        raise HTTPException(422, "Parts disposition cannot predate the original stock issue.")

    returned_quantity = db.scalar(
        select(func.coalesce(func.sum(InventoryStockReturnLine.quantity_returned), 0))
        .join(
            InventoryStockReturn,
            (InventoryStockReturn.id == InventoryStockReturnLine.return_id)
            & (InventoryStockReturn.company_id == InventoryStockReturnLine.company_id),
        )
        .where(
            InventoryStockReturnLine.company_id == company_id,
            InventoryStockReturnLine.original_issue_transaction_line_id == part_issue.stock_transaction_line_id,
            InventoryStockReturn.status.in_(("posted", "acknowledged")),
        )
    ) or Decimal("0")
    outstanding = part_issue.quantity - returned_quantity
    disposition_total = (
        payload.installed_quantity + payload.scrapped_quantity + payload.retained_quantity
    )
    if outstanding <= 0:
        raise HTTPException(409, "All issued parts have already been returned; no disposition is required.")
    if disposition_total != outstanding:
        raise HTTPException(
            409,
            f"Disposition quantities must account for the full outstanding issue quantity ({outstanding} {part_issue.unit}).",
        )

    record = MachineryRepairPartDisposition(
        company_id=company_id,
        part_issue_id=part_issue.id,
        recorded_by_employee_id=employee.id,
        recorded_by_user_id=auth.user.id,
        recorded_at=payload.recorded_at,
        installed_quantity=payload.installed_quantity,
        scrapped_quantity=payload.scrapped_quantity,
        retained_quantity=payload.retained_quantity,
        notes=payload.notes,
    )
    db.add(record)
    try:
        db.flush()
        _audit(
            db, auth, request, company_id,
            "machinery_repair_part_disposition", record.id,
            "machinery_repair.parts_disposition_recorded",
            {
                "repair_id": str(repair.id),
                "part_issue_id": str(part_issue.id),
                "recorded_by_employee_id": str(employee.id),
                "recorded_at": payload.recorded_at.isoformat(),
                "installed_quantity": str(payload.installed_quantity),
                "scrapped_quantity": str(payload.scrapped_quantity),
                "retained_quantity": str(payload.retained_quantity),
                "returned_quantity": str(returned_quantity),
                "unit": part_issue.unit,
            },
        )
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "The parts disposition conflicts with an existing record or company relationship.") from exc
    except Exception:
        db.rollback()
        raise


@router.get(
    "/repairs/{repair_id}/parts-dispositions",
    response_model=list[MachineryRepairPartDispositionRead],
)
def list_repair_part_dispositions(
    company_id: UUID, repair_id: UUID,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    require_company_permission(db, auth, company_id, "inventory.issues.read")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id,
        MachineryRepair.company_id == company_id,
    ))
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    return db.scalars(
        select(MachineryRepairPartDisposition)
        .join(
            MachineryRepairPartIssue,
            (MachineryRepairPartIssue.id == MachineryRepairPartDisposition.part_issue_id)
            & (MachineryRepairPartIssue.company_id == MachineryRepairPartDisposition.company_id),
        )
        .where(
            MachineryRepairPartDisposition.company_id == company_id,
            MachineryRepairPartIssue.repair_id == repair.id,
        )
        .order_by(
            MachineryRepairPartDisposition.recorded_at.desc(),
            MachineryRepairPartDisposition.created_at.desc(),
            MachineryRepairPartDisposition.id.desc(),
        ).offset(offset).limit(limit)
    ).all()


@router.post(
    "/repairs/{repair_id}/fuel-issues",
    response_model=MachineryFuelIssueRead,
    status_code=201,
)
def record_repair_fuel_issue(
    company_id: UUID, repair_id: UUID, payload: MachineryRepairFuelIssueCreate,
    request: Request, db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Link an existing posted machine fuel issue to one repair work order."""
    require_company_permission(db, auth, company_id, "machinery.manage")
    require_company_permission(db, auth, company_id, "inventory.issues.read")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id,
        MachineryRepair.company_id == company_id,
    ).with_for_update())
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    _ensure_repair_has_no_closed_linked_defects(db, company_id, repair.id)
    if repair.status in ("completed", "returned_to_service", "cancelled", "superseded"):
        raise HTTPException(409, "A completed or closed repair cannot receive new fuel issue records.")
    fuel_issue = db.scalar(select(MachineryFuelIssue).where(
        MachineryFuelIssue.id == payload.fuel_issue_id,
        MachineryFuelIssue.company_id == company_id,
    ).with_for_update())
    if fuel_issue is None:
        raise HTTPException(404, "Machinery fuel issue not found.")
    if fuel_issue.machinery_asset_id != repair.machinery_asset_id:
        raise HTTPException(422, "The fuel issue and repair must belong to the same machinery asset.")
    if fuel_issue.repair_id is not None:
        raise HTTPException(409, "This fuel issue is already attributed to a repair work order.")
    fuel_issue.repair_id = repair.id
    try:
        _audit(
            db, auth, request, company_id,
            "machinery_fuel_issue", fuel_issue.id,
            "machinery.repair.fuel_issue_linked",
            {"repair_id": str(repair.id), "machinery_asset_id": str(repair.machinery_asset_id),
             "quantity_litres": str(fuel_issue.quantity_litres)},
        )
        db.commit()
        db.refresh(fuel_issue)
        return fuel_issue
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "The fuel issue could not be linked to this repair.") from exc
    except Exception:
        db.rollback()
        raise


@router.get(
    "/repairs/{repair_id}/fuel-issues",
    response_model=list[MachineryFuelIssueRead],
)
def list_repair_fuel_issues(
    company_id: UUID, repair_id: UUID,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    require_company_permission(db, auth, company_id, "inventory.issues.read")
    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id, MachineryRepair.company_id == company_id,
    ))
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")
    return db.scalars(select(MachineryFuelIssue).where(
        MachineryFuelIssue.company_id == company_id,
        MachineryFuelIssue.repair_id == repair.id,
    ).order_by(
        MachineryFuelIssue.issued_at.desc(),
        MachineryFuelIssue.created_at.desc(),
        MachineryFuelIssue.id.desc(),
    ).offset(offset).limit(limit)).all()


@router.get(
    "/repairs/{repair_id}/execution-summary",
    response_model=MachineryRepairExecutionSummaryRead,
)
def get_machinery_repair_execution_summary(
    company_id: UUID,
    repair_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Read-only roll-up of repair labour, issued parts, returns and fuel issues."""
    require_company_permission(db, auth, company_id, "machinery.read")
    require_company_permission(db, auth, company_id, "inventory.issues.read")

    repair = db.scalar(select(MachineryRepair).where(
        MachineryRepair.id == repair_id,
        MachineryRepair.company_id == company_id,
    ))
    if repair is None:
        raise HTTPException(404, "Repair work order not found.")

    labour_rows = db.execute(
        select(
            Employee.id,
            Employee.employee_number,
            Employee.first_name,
            Employee.last_name,
            func.count(MachineryRepairLabourEntry.id),
            func.coalesce(func.sum(MachineryRepairLabourEntry.minutes_spent), 0),
        )
        .join(
            MachineryRepairLabourEntry,
            (MachineryRepairLabourEntry.employee_id == Employee.id)
            & (MachineryRepairLabourEntry.company_id == Employee.company_id),
        )
        .where(
            MachineryRepairLabourEntry.company_id == company_id,
            MachineryRepairLabourEntry.repair_id == repair.id,
        )
        .group_by(Employee.id, Employee.employee_number, Employee.first_name, Employee.last_name)
        .order_by(Employee.employee_number, Employee.id)
    ).all()

    returned_quantity = (
        select(func.coalesce(func.sum(InventoryStockReturnLine.quantity_returned), 0))
        .join(
            InventoryStockReturn,
            (InventoryStockReturn.id == InventoryStockReturnLine.return_id)
            & (InventoryStockReturn.company_id == InventoryStockReturnLine.company_id),
        )
        .where(
            InventoryStockReturnLine.company_id == company_id,
            InventoryStockReturnLine.original_issue_transaction_line_id == MachineryRepairPartIssue.stock_transaction_line_id,
            InventoryStockReturn.status.in_(("posted", "acknowledged")),
        )
        .correlate(MachineryRepairPartIssue)
        .scalar_subquery()
    )

    parts_rows = db.execute(
        select(
            InventoryItem.id,
            InventoryItem.item_code,
            InventoryItem.name,
            MachineryRepairPartIssue.unit,
            func.count(MachineryRepairPartIssue.id),
            func.sum(MachineryRepairPartIssue.quantity),
            func.sum(returned_quantity),
        )
        .join(
            MachineryRepairPartIssue,
            (MachineryRepairPartIssue.item_id == InventoryItem.id)
            & (MachineryRepairPartIssue.company_id == InventoryItem.company_id),
        )
        .where(
            MachineryRepairPartIssue.company_id == company_id,
            MachineryRepairPartIssue.repair_id == repair.id,
        )
        .group_by(
            InventoryItem.id, InventoryItem.item_code, InventoryItem.name,
            MachineryRepairPartIssue.unit,
        )
        .order_by(InventoryItem.item_code, MachineryRepairPartIssue.unit, InventoryItem.id)
    ).all()

    labour = [
        {
            "employee_id": row[0],
            "employee_number": row[1],
            "first_name": row[2],
            "last_name": row[3],
            "entry_count": row[4],
            "total_minutes": row[5],
        }
        for row in labour_rows
    ]
    fuel_rows = db.execute(
        select(
            InventoryItem.id,
            InventoryItem.item_code,
            InventoryItem.name,
            func.count(MachineryFuelIssue.id),
            func.sum(MachineryFuelIssue.quantity_litres),
        )
        .join(
            MachineryFuelIssue,
            (MachineryFuelIssue.item_id == InventoryItem.id)
            & (MachineryFuelIssue.company_id == InventoryItem.company_id),
        )
        .where(
            MachineryFuelIssue.company_id == company_id,
            MachineryFuelIssue.repair_id == repair.id,
        )
        .group_by(InventoryItem.id, InventoryItem.item_code, InventoryItem.name)
        .order_by(InventoryItem.item_code, InventoryItem.id)
    ).all()

    parts = [
        {
            "item_id": row[0],
            "item_code": row[1],
            "item_name": row[2],
            "unit": row[3],
            "issue_count": row[4],
            "quantity_issued": row[5],
            "quantity_returned": row[6],
            "quantity_outstanding": row[5] - row[6],
        }
        for row in parts_rows
    ]
    return {
        "repair_id": repair.id,
        "machinery_asset_id": repair.machinery_asset_id,
        "status": repair.status,
        "started_at": repair.started_at,
        "completed_at": repair.completed_at,
        "returned_to_service_at": repair.returned_to_service_at,
        "labour_entry_count": sum(item["entry_count"] for item in labour),
        "total_labour_minutes": sum(item["total_minutes"] for item in labour),
        "labour_by_employee": labour,
        "parts_issue_count": sum(item["issue_count"] for item in parts),
        "parts_issued": parts,
        "fuel_issue_count": sum(row[3] for row in fuel_rows),
        "total_fuel_litres_issued": sum((row[4] for row in fuel_rows), Decimal("0")),
        "fuel_issued": [
            {"item_id": row[0], "item_code": row[1], "item_name": row[2],
             "issue_count": row[3], "total_litres_issued": row[4]}
            for row in fuel_rows
        ],
        "measure": "issued_quantity_not_consumption",
    }


@router.get(
    "/assets/{asset_id}/fuel-issues/summary",
    response_model=MachineryFuelIssueSummaryRead,
)
def get_machinery_fuel_issue_summary(
    company_id: UUID, asset_id: UUID,
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Summarise fuel issued to a machine, without treating issues as measured consumption."""
    require_company_permission(db, auth, company_id, "machinery.read")
    require_company_permission(db, auth, company_id, "inventory.issues.read")
    _asset(db, company_id, asset_id, active=False)
    if from_date is not None and to_date is not None and from_date > to_date:
        raise HTTPException(422, "from_date must be on or before to_date.")

    filters = [
        MachineryFuelIssue.company_id == company_id,
        MachineryFuelIssue.machinery_asset_id == asset_id,
    ]
    if from_date is not None:
        filters.append(
            MachineryFuelIssue.issued_at >= datetime.combine(
                from_date, time.min, tzinfo=timezone.utc
            )
        )
    if to_date is not None:
        filters.append(
            MachineryFuelIssue.issued_at < datetime.combine(
                to_date + timedelta(days=1),
                time.min, tzinfo=timezone.utc,
            )
        )

    row = db.execute(
        select(
            func.count(MachineryFuelIssue.id),
            func.coalesce(func.sum(MachineryFuelIssue.quantity_litres), 0),
            func.coalesce(func.sum(case(
                (MachineryFuelIssue.measurement_method == "metered", 1), else_=0
            )), 0),
            func.coalesce(func.sum(case(
                (MachineryFuelIssue.measurement_method == "manual", 1), else_=0
            )), 0),
        ).where(*filters)
    ).one()
    return {
        "machinery_asset_id": asset_id,
        "from_date": from_date,
        "to_date": to_date,
        "issue_count": row[0],
        "total_litres_issued": row[1],
        "metered_issue_count": row[2],
        "manual_issue_count": row[3],
        "measure": "issued_quantity_not_consumption",
    }


@router.get(
    "/assets/{asset_id}/fuel-issues/operators/summary",
    response_model=MachineryFuelIssueOperatorSummaryRead,
)
def get_machinery_fuel_issue_operator_summary(
    company_id: UUID, asset_id: UUID,
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Summarise recorded fuel issues by receiving operator, not fuel consumption."""
    require_company_permission(db, auth, company_id, "machinery.read")
    require_company_permission(db, auth, company_id, "inventory.issues.read")
    _asset(db, company_id, asset_id, active=False)
    if from_date is not None and to_date is not None and from_date > to_date:
        raise HTTPException(422, "from_date must be on or before to_date.")

    filters = [
        MachineryFuelIssue.company_id == company_id,
        MachineryFuelIssue.machinery_asset_id == asset_id,
    ]
    if from_date is not None:
        filters.append(MachineryFuelIssue.issued_at >= datetime.combine(
            from_date, time.min, tzinfo=timezone.utc
        ))
    if to_date is not None:
        filters.append(MachineryFuelIssue.issued_at < datetime.combine(
            to_date + timedelta(days=1), time.min, tzinfo=timezone.utc
        ))

    totals = db.execute(select(
        func.count(MachineryFuelIssue.id),
        func.coalesce(func.sum(MachineryFuelIssue.quantity_litres), 0),
        func.count(func.distinct(MachineryFuelIssue.operator_employee_id)),
    ).where(*filters)).one()

    rows = db.execute(
        select(
            Employee.id,
            Employee.employee_number,
            Employee.first_name,
            Employee.last_name,
            func.count(MachineryFuelIssue.id),
            func.coalesce(func.sum(MachineryFuelIssue.quantity_litres), 0),
            func.coalesce(func.sum(case(
                (MachineryFuelIssue.measurement_method == "metered", 1), else_=0
            )), 0),
            func.coalesce(func.sum(case(
                (MachineryFuelIssue.measurement_method == "manual", 1), else_=0
            )), 0),
        )
        .join(Employee, (Employee.id == MachineryFuelIssue.operator_employee_id)
              & (Employee.company_id == MachineryFuelIssue.company_id))
        .where(*filters)
        .group_by(Employee.id, Employee.employee_number, Employee.first_name, Employee.last_name)
        .order_by(func.sum(MachineryFuelIssue.quantity_litres).desc(), Employee.employee_number.asc())
        .offset(offset).limit(limit)
    ).all()

    return {
        "machinery_asset_id": asset_id,
        "from_date": from_date,
        "to_date": to_date,
        "issue_count": totals[0],
        "total_litres_issued": totals[1],
        "operator_count": totals[2],
        "operators": [
            {
                "operator_employee_id": row[0],
                "employee_number": row[1],
                "first_name": row[2],
                "last_name": row[3],
                "issue_count": row[4],
                "total_litres_issued": row[5],
                "metered_issue_count": row[6],
                "manual_issue_count": row[7],
            }
            for row in rows
        ],
        "limit": limit,
        "offset": offset,
        "measure": "issued_quantity_not_consumption",
    }




@router.get(
    "/assets/{asset_id}/fuel-issues/meter-intervals",
    response_model=list[MachineryFuelIssueMeterIntervalRead],
)
def list_machinery_fuel_issue_meter_intervals(
    company_id: UUID,
    asset_id: UUID,
    meter_type: str | None = Query(default=None, pattern="^(hour_meter|odometer)$"),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Report fuel issued between successive metered fuel issues, not measured consumption."""
    require_company_permission(db, auth, company_id, "machinery.read")
    require_company_permission(db, auth, company_id, "inventory.issues.read")
    _asset(db, company_id, asset_id, active=False)
    if from_date is not None and to_date is not None and from_date > to_date:
        raise HTTPException(422, "from_date must be on or before to_date.")

    issues = db.scalars(
        select(MachineryFuelIssue).where(
            MachineryFuelIssue.company_id == company_id,
            MachineryFuelIssue.machinery_asset_id == asset_id,
        ).order_by(
            MachineryFuelIssue.issued_at.asc(),
            MachineryFuelIssue.id.asc(),
        )
    ).all()

    intervals = []
    anchors_by_type = {}
    for index, issue in enumerate(issues):
        if issue.meter_type is None or issue.meter_reading_value is None:
            continue
        if meter_type is not None and issue.meter_type != meter_type:
            continue
        anchors_by_type.setdefault(issue.meter_type, []).append((index, issue))

    for kind, anchors in anchors_by_type.items():
        unit = "hours" if kind == "hour_meter" else "km"
        for (start_index, previous), (end_index, current) in zip(anchors, anchors[1:]):
            # Date filters follow the UTC reporting-day convention used by the
            # other fuel issue reports, independent of the database session timezone.
            interval_date = current.issued_at.astimezone(timezone.utc).date()
            if from_date is not None and interval_date < from_date:
                continue
            if to_date is not None and interval_date > to_date:
                continue
            meter_delta = current.meter_reading_value - previous.meter_reading_value
            litres_issued = sum(
                (entry.quantity_litres for entry in issues[start_index + 1:end_index + 1]),
                start=0,
            )
            increasing = meter_delta > 0
            intervals.append({
                "meter_type": kind,
                "previous_issue_id": previous.id,
                "issue_id": current.id,
                "interval_start_at": previous.issued_at,
                "interval_end_at": current.issued_at,
                "start_meter_reading": previous.meter_reading_value,
                "end_meter_reading": current.meter_reading_value,
                "meter_delta": meter_delta if increasing else None,
                "unit": unit,
                "litres_issued": litres_issued,
                "litres_issued_per_meter_unit": (
                    round(litres_issued / meter_delta, 3) if increasing else None
                ),
                "interval_status": "valid" if increasing else "non_increasing_meter",
                "measure": "issued_quantity_per_meter_interval_not_consumption",
            })

    intervals.sort(key=lambda row: (row["interval_end_at"], row["meter_type"], str(row["issue_id"])))
    return intervals[offset:offset + limit]

@router.get(
    "/assets/{asset_id}/fuel-issues/projects/summary",
    response_model=MachineryFuelIssueProjectSummaryRead,
)
def get_machinery_fuel_issue_project_summary(
    company_id: UUID, asset_id: UUID,
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Summarise recorded fuel issues by their inventory-request project attribution."""
    require_company_permission(db, auth, company_id, "machinery.read")
    require_company_permission(db, auth, company_id, "inventory.issues.read")
    _asset(db, company_id, asset_id, active=False)
    if from_date is not None and to_date is not None and from_date > to_date:
        raise HTTPException(422, "from_date must be on or before to_date.")

    filters = [
        MachineryFuelIssue.company_id == company_id,
        MachineryFuelIssue.machinery_asset_id == asset_id,
    ]
    if from_date is not None:
        filters.append(MachineryFuelIssue.issued_at >= datetime.combine(
            from_date, time.min, tzinfo=timezone.utc
        ))
    if to_date is not None:
        filters.append(MachineryFuelIssue.issued_at < datetime.combine(
            to_date + timedelta(days=1), time.min, tzinfo=timezone.utc
        ))

    totals = db.execute(select(
        func.count(MachineryFuelIssue.id),
        func.coalesce(func.sum(MachineryFuelIssue.quantity_litres), 0),
        func.count(func.distinct(MachineryFuelIssue.project_id)),
        func.coalesce(func.sum(case(
            (MachineryFuelIssue.project_id.is_(None), 1), else_=0
        )), 0),
        func.coalesce(func.sum(case(
            (MachineryFuelIssue.project_id.is_(None), MachineryFuelIssue.quantity_litres), else_=0
        )), 0),
    ).where(*filters)).one()

    rows = db.execute(
        select(
            Project.id, Project.code, Project.name,
            func.count(MachineryFuelIssue.id),
            func.coalesce(func.sum(MachineryFuelIssue.quantity_litres), 0),
            func.coalesce(func.sum(case(
                (MachineryFuelIssue.measurement_method == "metered", 1), else_=0
            )), 0),
            func.coalesce(func.sum(case(
                (MachineryFuelIssue.measurement_method == "manual", 1), else_=0
            )), 0),
        )
        .outerjoin(Project, (Project.id == MachineryFuelIssue.project_id)
                   & (Project.company_id == MachineryFuelIssue.company_id))
        .where(*filters)
        .group_by(Project.id, Project.code, Project.name)
        .order_by(
            func.sum(MachineryFuelIssue.quantity_litres).desc(),
            Project.code.asc().nulls_last(),
        )
        .offset(offset).limit(limit)
    ).all()

    return {
        "machinery_asset_id": asset_id,
        "from_date": from_date,
        "to_date": to_date,
        "issue_count": totals[0],
        "total_litres_issued": totals[1],
        "project_count": totals[2],
        "unassigned_issue_count": totals[3],
        "unassigned_litres_issued": totals[4],
        "projects": [
            {
                "project_id": row[0],
                "project_code": row[1],
                "project_name": row[2],
                "assignment_status": "assigned" if row[0] is not None else "unassigned",
                "issue_count": row[3],
                "total_litres_issued": row[4],
                "metered_issue_count": row[5],
                "manual_issue_count": row[6],
            }
            for row in rows
        ],
        "limit": limit,
        "offset": offset,
        "measure": "issued_quantity_not_consumption",
    }
