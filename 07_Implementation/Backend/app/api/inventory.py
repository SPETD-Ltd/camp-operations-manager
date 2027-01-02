from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import and_, exists, func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission, require_project_permission
from app.database import get_db
from app.models import (
    InventoryItem,
    InventoryLocation,
    InventoryGoodsReceipt,
    InventoryGoodsReceiptLine,
    InventoryStockRequest,
    InventoryStockRequestLine,
    InventoryStockIssue,
    InventoryStockReturn,
    InventoryStockReturnLine,
    InventoryStockTransfer,
    InventoryStockTransferLine,
    InventoryStockTransferReceipt,
    InventoryStockTransferReceiptLine,
    InventoryStockTransferDiscrepancy,
    InventoryStockTransferDiscrepancyLine,
    InventoryStockReservation,
    CompanyMembership, MembershipRole, Role, RolePermission, Permission,
    InventoryStockTransaction,
    InventoryStockTransactionLine,
    InventoryStockCount,
    InventoryStockCountLine,
    InventoryStockAdjustment,
    InventoryStockAdjustmentLine,
    InventoryContainerReclassification,
    InventoryContainerReclassificationLine,
    InventoryReorderAlert,
    InventoryReorderAlertEvent,
    InventoryReorderThreshold,
    InventoryToolAsset,
    InventoryToolEvent,
    InventoryToolCustodyHandover,
    InventoryToolCustodyHandoverLine,
    InventoryToolMissingInvestigation,
    InventoryToolMissingInvestigationNote,
    Employee,
    Project,
    ProjectTeamAppointment,
)
from app.request_context import get_client_ip
from app.services.sync_events import (
    record_inventory_item_sync_event,
    record_inventory_location_sync_event,
    record_inventory_stock_transaction_sync_event,
    record_inventory_reorder_threshold_sync_event,
    record_inventory_reorder_alert_ack_sync_event,
    record_inventory_goods_receipt_sync_event,
    record_inventory_stock_count_sync_event,
    record_inventory_stock_adjustment_sync_event,
    record_inventory_container_reclassification_sync_event,
    record_inventory_stock_request_sync_event,
    record_inventory_stock_reservation_sync_event,
    record_inventory_stock_issue_sync_event,
    record_inventory_stock_return_sync_event,
    record_inventory_stock_transfer_sync_event,
    record_inventory_stock_transfer_receipt_sync_event,
    record_inventory_stock_transfer_discrepancy_sync_event,
    record_inventory_tool_event_sync_events,
    record_inventory_tool_custody_handover_sync_event,
    record_inventory_tool_missing_investigation_sync_event,
)
from app.schemas.inventory import (
    InventoryAvailabilityRead,
    InventoryGoodsReceiptCreate,
    InventoryGoodsReceiptRead,
    InventoryItemCreate,
    InventoryItemRead,
    InventoryToolAssetCreate,
    InventoryToolAssetRead,
    InventoryToolEventRead,
    InventoryToolCustodyHandoverCreate,
    InventoryToolCustodyHandoverAcknowledge,
    InventoryToolCustodyHandoverCancel,
    InventoryToolCustodyHandoverRead,
    InventoryToolCustodyHandoverLineRead,
    InventoryToolMissingInvestigationCreate,
    InventoryToolMissingInvestigationNoteCreate,
    InventoryToolMissingInvestigationResolve,
    InventoryToolMissingInvestigationRead,
    InventoryToolMissingInvestigationNoteRead,
    InventoryLocationCreate,
    InventoryLocationRead,
    InventoryReorderAlertEventRead,
    InventoryReorderAlertRead,
    InventoryReorderThresholdCreate,
    InventoryReorderThresholdRead,
    InventoryStockRequestCreate,
    InventoryStockRequestDecision,
    InventoryStockRequestRead,
    InventoryStockIssueCreate,
    InventoryStockIssueRead,
    InventoryStockIssueAcknowledge,
    InventoryStockReservationCreate,
    InventoryStockReservationRead,
    InventoryStockReservationRelease,
    InventoryStockReturnCreate,
    InventoryStockReturnRead,
    InventoryStockReturnAcknowledge,
    InventoryStockTransferCreate,
    InventoryStockTransferRead,
    InventoryStockTransferLineRead,
    InventoryStockTransferDispatch,
    InventoryStockTransferReceiptCreate,
    InventoryStockTransferReceiptRead,
    InventoryStockTransferReceiptLineRead,
    InventoryStockTransferDiscrepancyCreate,
    InventoryStockTransferDiscrepancyRead,
    InventoryStockTransferDiscrepancyLineRead,
    InventoryStockTransferDiscrepancyCancel,
    InventoryStockCountCreate,
    InventoryStockCountRead,
    InventoryStockCountLineRead,
    InventoryStockCountLineUpdate,
    InventoryStockCountCancel,
    InventoryStockAdjustmentCreate,
    InventoryStockAdjustmentRead,
    InventoryStockAdjustmentLineRead,
    InventoryStockAdjustmentCancel,
    InventoryContainerReclassificationCreate,
    InventoryContainerReclassificationRead,
    InventoryContainerReclassificationLineRead,
    InventoryContainerReclassificationCancel,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.employment_eligibility import require_employee_employment_on


router = APIRouter(tags=["Inventory"])


def _require_inventory_employee_on_date(
    db: Session,
    company_id: UUID,
    employee_id: UUID,
    effective_date: date,
    *,
    detail: str,
) -> Employee:
    employee = db.scalar(
        select(Employee).where(
            Employee.id == employee_id,
            Employee.company_id == company_id,
        ).with_for_update()
    )
    if employee is None:
        raise HTTPException(status_code=422, detail=detail)
    require_employee_employment_on(
        db, employee, effective_date, detail=detail
    )
    return employee


def _require_inventory_employees_on_date(
    db: Session,
    company_id: UUID,
    employee_ids: list[UUID],
    effective_date: date,
    *,
    detail: str,
) -> dict[UUID, Employee]:
    unique_ids = set(employee_ids)
    employees = db.scalars(
        select(Employee)
        .where(
            Employee.company_id == company_id,
            Employee.id.in_(unique_ids),
        )
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    employees_by_id = {employee.id: employee for employee in employees}
    if len(employees_by_id) != len(unique_ids):
        raise HTTPException(status_code=422, detail=detail)
    for employee in employees_by_id.values():
        require_employee_employment_on(
            db, employee, effective_date, detail=detail
        )
    return employees_by_id


def _audit(db, auth, request, company_id, action, entity_type, entity_id, details):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )



def _require_inventory_location_permission(db, auth, company_id, location, permission_code):
    """Allow company-wide, exact-site or exact-project inventory authority."""
    membership = db.scalar(
        select(CompanyMembership).where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
        )
    )
    if membership is None:
        raise HTTPException(status_code=404, detail="Company not found.")

    scope_conditions = [MembershipRole.scope_type == "company"]
    if location.site_id is not None:
        scope_conditions.append(
            and_(
                MembershipRole.scope_type == "site",
                MembershipRole.site_id == location.site_id,
            )
        )
    if location.project_id is not None:
        scope_conditions.append(
            and_(
                MembershipRole.scope_type == "project",
                MembershipRole.project_id == location.project_id,
            )
        )

    allowed = db.scalar(
        select(Permission.id)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(Role, Role.id == RolePermission.role_id)
        .join(MembershipRole, MembershipRole.role_id == Role.id)
        .where(
            MembershipRole.membership_id == membership.id,
            MembershipRole.company_id == company_id,
            MembershipRole.is_active.is_(True),
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
            Permission.code == permission_code,
            or_(*scope_conditions),
        )
        .limit(1)
    )
    if allowed is None:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to perform this inventory action at this location.",
        )
    return membership


def _require_inventory_location_permission_or_404(
    db, auth, company_id, location, permission_code, not_found_detail
):
    try:
        return _require_inventory_location_permission(
            db, auth, company_id, location, permission_code
        )
    except HTTPException as exc:
        if exc.status_code == 403:
            raise HTTPException(status_code=404, detail=not_found_detail) from exc
        raise


def _filter_inventory_records_by_location(
    db, auth, company_id, statement, location_id_column,
    permission_code, limit, offset,
):
    """Apply physical-inventory grants in SQL before loading and paginating rows."""
    membership = db.scalar(
        select(CompanyMembership).where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
        )
    )
    if membership is None:
        raise HTTPException(status_code=404, detail="Company not found.")

    grants = db.execute(
        select(MembershipRole.scope_type, MembershipRole.site_id, MembershipRole.project_id)
        .join(RolePermission, RolePermission.role_id == MembershipRole.role_id)
        .join(Role, Role.id == MembershipRole.role_id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(
            MembershipRole.membership_id == membership.id,
            MembershipRole.company_id == company_id,
            MembershipRole.is_active.is_(True),
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
            Permission.code == permission_code,
        )
    ).all()

    if any(scope_type == "company" for scope_type, _, _ in grants):
        return db.scalars(statement.offset(offset).limit(limit)).all()

    site_ids = {site_id for scope_type, site_id, _ in grants if scope_type == "site" and site_id is not None}
    project_ids = {project_id for scope_type, _, project_id in grants if scope_type == "project" and project_id is not None}
    scope_conditions = []
    if site_ids:
        scope_conditions.append(InventoryLocation.site_id.in_(site_ids))
    if project_ids:
        scope_conditions.append(InventoryLocation.project_id.in_(project_ids))
    if not scope_conditions:
        return []

    if getattr(location_id_column, "table", None) is InventoryLocation.__table__:
        # The locations endpoint is already querying InventoryLocation itself.
        # Avoid a self-correlated EXISTS that would turn into an uncorrelated
        # table scan and leak locations from other sites.
        statement = statement.where(or_(*scope_conditions))
    else:
        location_is_in_scope = exists(
            select(1)
            .select_from(InventoryLocation)
            .where(
                InventoryLocation.id == location_id_column,
                InventoryLocation.company_id == company_id,
                or_(*scope_conditions),
            )
        )
        statement = statement.where(location_is_in_scope)
    return db.scalars(statement.offset(offset).limit(limit)).all()


def _require_inventory_request_permission(db, auth, company_id, stock_request, permission_code):
    if stock_request.project_id is not None:
        return require_project_permission(
            db, auth, company_id, stock_request.project_id, permission_code
        )
    return require_company_permission(db, auth, company_id, permission_code)


@router.get("/companies/{company_id}/inventory/items", response_model=list[InventoryItemRead])
def list_inventory_items(
    company_id: UUID,
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "inventory.items.read")
    statement = select(InventoryItem).where(InventoryItem.company_id == company_id)
    if active_only:
        statement = statement.where(InventoryItem.is_active.is_(True))
    return db.scalars(statement.order_by(InventoryItem.item_code)).all()


@router.post("/companies/{company_id}/inventory/items", response_model=InventoryItemRead, status_code=201)
def create_inventory_item(
    company_id: UUID,
    payload: InventoryItemCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "inventory.items.manage")
    item = InventoryItem(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        **payload.model_dump(),
    )
    db.add(item)
    try:
        db.flush()
        record_inventory_item_sync_event(
            db, item=item, actor_user_id=auth.user.id
        )
        _audit(db, auth, request, company_id, "inventory.item_created", "inventory_item", item.id,
               {"item_code": item.item_code, "name": item.name, "stock_method": item.stock_method})
        db.commit()
        db.refresh(item)
        return item
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Item code, barcode or manufacturer part number already exists, or item setup conflicts with stock history.") from exc
    except Exception:
        db.rollback()
        raise


@router.get(
    "/companies/{company_id}/inventory/tool-assets",
    response_model=list[InventoryToolAssetRead],
)
def list_inventory_tool_assets(
    company_id: UUID,
    item_id: UUID | None = None,
    location_id: UUID | None = None,
    project_id: UUID | None = None,
    status_filter: str | None = Query(default=None, alias="status", pattern="^(in_stock|issued|missing|under_repair|retired)$"),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    statement = select(InventoryToolAsset).where(
        InventoryToolAsset.company_id == company_id
    )
    if item_id is not None:
        statement = statement.where(InventoryToolAsset.item_id == item_id)
    if location_id is not None:
        statement = statement.where(InventoryToolAsset.current_location_id == location_id)
    if project_id is not None:
        statement = statement.where(InventoryToolAsset.current_project_id == project_id)
    if status_filter is not None:
        statement = statement.where(InventoryToolAsset.status == status_filter)
    records = db.scalars(
        statement.order_by(InventoryToolAsset.asset_tag)
    ).all()
    visible = []
    for asset in records:
        try:
            if asset.current_location_id is not None:
                location = db.get(InventoryLocation, asset.current_location_id)
                if location is None:
                    continue
                _require_inventory_location_permission(
                    db, auth, company_id, location, "inventory.tools.read"
                )
            elif asset.current_project_id is not None:
                require_project_permission(
                    db, auth, company_id, asset.current_project_id, "inventory.tools.read"
                )
            else:
                require_company_permission(db, auth, company_id, "inventory.tools.read")
            visible.append(asset)
        except HTTPException as exc:
            if exc.status_code not in (403, 404):
                raise
    return visible


@router.post(
    "/companies/{company_id}/inventory/tool-assets",
    response_model=InventoryToolAssetRead,
    status_code=201,
)
def register_inventory_tool_asset(
    company_id: UUID,
    payload: InventoryToolAssetCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    item = db.scalar(
        select(InventoryItem).where(
            InventoryItem.id == payload.item_id,
            InventoryItem.company_id == company_id,
            InventoryItem.is_active.is_(True),
        )
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Active inventory item not found.")
    if item.stock_method != "individual_asset":
        raise HTTPException(status_code=422, detail="Only items configured for individual-asset tracking can be registered as tools.")

    location = db.scalar(
        select(InventoryLocation).where(
            InventoryLocation.id == payload.location_id,
            InventoryLocation.company_id == company_id,
            InventoryLocation.is_active.is_(True),
        )
    )
    if location is None:
        raise HTTPException(status_code=404, detail="Active tool storage location not found.")
    _require_inventory_location_permission(
        db, auth, company_id, location, "inventory.tools.register"
    )

    try:
        # Serialize registration against stock movements and other registrations
        # at this physical location, using the same lock as stock-count posting.
        db.execute(
            text("""
                SELECT pg_advisory_xact_lock(hashtextextended(
                    'inventory-location:' || :company_id || ':' || :location_id, 0
                ))
            """),
            {"company_id": str(company_id), "location_id": str(location.id)},
        )
        on_hand = db.execute(
            text("""
                SELECT coalesce(sum(quantity_on_hand), 0)
                FROM inventory_stock_balances
                WHERE company_id=:company_id
                  AND item_id=:item_id
                  AND location_id=:location_id
                  AND stock_condition=:stock_condition
                  AND container_state IS NULL
                  AND unit=:unit
            """),
            {
                "company_id": company_id,
                "item_id": item.id,
                "location_id": location.id,
                "stock_condition": payload.stock_condition,
                "unit": item.base_unit,
            },
        ).scalar_one()
        registered = db.scalar(
            select(func.count()).select_from(InventoryToolAsset).where(
                InventoryToolAsset.company_id == company_id,
                InventoryToolAsset.item_id == item.id,
                InventoryToolAsset.current_location_id == location.id,
                InventoryToolAsset.stock_condition == payload.stock_condition,
                InventoryToolAsset.status.in_(("in_stock", "under_repair")),
            )
        ) or 0
        if registered >= on_hand:
            raise HTTPException(
                status_code=409,
                detail="There is no unregistered stock on hand for this item, location and condition.",
            )

        asset = InventoryToolAsset(
            company_id=company_id,
            item_id=item.id,
            asset_tag=payload.asset_tag,
            serial_number=payload.serial_number,
            current_location_id=location.id,
            stock_condition=payload.stock_condition,
            status="in_stock" if payload.stock_condition == "available" else "under_repair",
            registered_at=payload.registered_at or datetime.now(timezone.utc),
            registered_by_user_id=auth.user.id,
            notes=payload.notes,
        )
        db.add(asset)
        db.flush()
        registration_event = db.scalar(
            select(InventoryToolEvent).where(
                InventoryToolEvent.company_id == company_id,
                InventoryToolEvent.tool_asset_id == asset.id,
                InventoryToolEvent.event_type == "registered",
            )
        )
        if registration_event is None:
            raise RuntimeError("The database did not create the required tool registration event.")
        record_inventory_tool_event_sync_events(db, event=registration_event)
        _audit(
            db, auth, request, company_id, "inventory.tool_asset_registered",
            "inventory_tool_asset", asset.id,
            {
                "asset_tag": asset.asset_tag,
                "item_id": str(item.id),
                "location_id": str(location.id),
                "stock_condition": asset.stock_condition,
                "stock_quantity_created": "0",
            },
        )
        db.commit()
        db.refresh(asset)
        return asset
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Tool asset tag or manufacturer serial number already exists, or registration conflicts with verified stock.") from exc
    except Exception:
        db.rollback()
        raise


@router.get(
    "/companies/{company_id}/inventory/tool-assets/{asset_id}/events",
    response_model=list[InventoryToolEventRead],
)
def list_inventory_tool_asset_events(
    company_id: UUID,
    asset_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    asset = db.scalar(
        select(InventoryToolAsset).where(
            InventoryToolAsset.id == asset_id,
            InventoryToolAsset.company_id == company_id,
        )
    )
    if asset is None:
        raise HTTPException(status_code=404, detail="Tool asset not found.")
    if asset.current_location_id is not None:
        location = db.get(InventoryLocation, asset.current_location_id)
        if location is None:
            raise HTTPException(status_code=404, detail="Tool asset location not found.")
        _require_inventory_location_permission(
            db, auth, company_id, location, "inventory.tools.read"
        )
    elif asset.current_project_id is not None:
        require_project_permission(
            db, auth, company_id, asset.current_project_id, "inventory.tools.read"
        )
    else:
        require_company_permission(db, auth, company_id, "inventory.tools.read")
    return db.scalars(
        select(InventoryToolEvent).where(
            InventoryToolEvent.company_id == company_id,
            InventoryToolEvent.tool_asset_id == asset.id,
        ).order_by(InventoryToolEvent.occurred_at, InventoryToolEvent.id)
    ).all()




@router.get(
    "/companies/{company_id}/inventory/tool-custody-handovers",
    response_model=list[InventoryToolCustodyHandoverRead],
)
def list_inventory_tool_custody_handovers(
    company_id: UUID,
    project_id: UUID,
    status_filter: str | None = Query(default=None, alias="status", pattern="^(pending|acknowledged|cancelled)$"),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "inventory.tools.read")
    statement = select(InventoryToolCustodyHandover).where(
        InventoryToolCustodyHandover.company_id == company_id,
        InventoryToolCustodyHandover.project_id == project_id,
    )
    if status_filter is not None:
        statement = statement.where(InventoryToolCustodyHandover.status == status_filter)
    return db.scalars(
        statement.order_by(InventoryToolCustodyHandover.created_at.desc(), InventoryToolCustodyHandover.id)
    ).all()


@router.get(
    "/companies/{company_id}/inventory/tool-custody-handovers/{handover_id}/lines",
    response_model=list[InventoryToolCustodyHandoverLineRead],
)
def list_inventory_tool_custody_handover_lines(
    company_id: UUID,
    handover_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    handover = db.scalar(select(InventoryToolCustodyHandover).where(
        InventoryToolCustodyHandover.id == handover_id,
        InventoryToolCustodyHandover.company_id == company_id,
    ))
    if handover is None:
        raise HTTPException(status_code=404, detail="Tool custody handover not found.")
    require_project_permission(db, auth, company_id, handover.project_id, "inventory.tools.read")
    return db.scalars(
        select(InventoryToolCustodyHandoverLine).where(
            InventoryToolCustodyHandoverLine.company_id == company_id,
            InventoryToolCustodyHandoverLine.handover_id == handover.id,
        ).order_by(InventoryToolCustodyHandoverLine.asset_tag)
    ).all()


@router.post(
    "/companies/{company_id}/inventory/tool-custody-handovers",
    response_model=InventoryToolCustodyHandoverRead,
    status_code=201,
)
def create_inventory_tool_custody_handover(
    company_id: UUID,
    payload: InventoryToolCustodyHandoverCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, payload.project_id, "inventory.tools.handover")
    project = db.scalar(select(Project).where(
        Project.id == payload.project_id,
        Project.company_id == company_id,
    ))
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")

    db.execute(
        text("""
            SELECT pg_advisory_xact_lock(hashtextextended(
                'inventory-tool-project:' || :company_id || ':' || :project_id, 0
            ))
        """),
        {"company_id": str(company_id), "project_id": str(payload.project_id)},
    )

    people = db.scalars(
        select(Employee)
        .where(
            Employee.company_id == company_id,
            Employee.id.in_((payload.outgoing_employee_id, payload.incoming_employee_id)),
            Employee.is_active.is_(True),
        )
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    if len(people) != 2:
        raise HTTPException(status_code=422, detail="Both outgoing and incoming custodians must be active employees of this company.")

    today = date.today()
    for person in people:
        require_employee_employment_on(
            db, person, today,
            detail="Both custodians must be employed today for a tool custody handover.",
        )
    outgoing_team_clerk_appointment = db.scalar(
        select(ProjectTeamAppointment.id)
        .where(
            ProjectTeamAppointment.company_id == company_id,
            ProjectTeamAppointment.project_id == payload.project_id,
            ProjectTeamAppointment.employee_id == payload.outgoing_employee_id,
            ProjectTeamAppointment.responsibility == "team_clerk",
            ProjectTeamAppointment.start_date <= today,
        )
        .order_by(ProjectTeamAppointment.start_date.desc())
        .limit(1)
    )
    incoming_team_clerk_appointment = db.scalar(
        select(ProjectTeamAppointment.id)
        .where(
            ProjectTeamAppointment.company_id == company_id,
            ProjectTeamAppointment.project_id == payload.project_id,
            ProjectTeamAppointment.employee_id == payload.incoming_employee_id,
            ProjectTeamAppointment.responsibility == "team_clerk",
            or_(
                ProjectTeamAppointment.end_date.is_(None),
                ProjectTeamAppointment.end_date >= today,
            ),
        )
        .order_by(ProjectTeamAppointment.start_date.desc())
        .limit(1)
    )
    if outgoing_team_clerk_appointment is None:
        raise HTTPException(status_code=422, detail="The outgoing custodian must have held a Team Clerk appointment on this project.")
    if incoming_team_clerk_appointment is None:
        raise HTTPException(status_code=422, detail="The incoming custodian must have a current or future Team Clerk appointment on this project.")

    try:
        # Lock the project's currently issued tools in stable order. The same
        # row locks are used by the acknowledgement path and stock return path.
        assets = db.scalars(
            select(InventoryToolAsset)
            .where(
                InventoryToolAsset.company_id == company_id,
                InventoryToolAsset.current_project_id == payload.project_id,
                InventoryToolAsset.status == "issued",
            )
            .order_by(InventoryToolAsset.id)
            .with_for_update()
        ).all()
        if not assets:
            raise HTTPException(status_code=409, detail="There are no outstanding individually tracked company tools to hand over for this project.")
        if any(asset.current_custodian_employee_id != payload.outgoing_employee_id for asset in assets):
            raise HTTPException(status_code=409, detail="Not every outstanding project tool is recorded under the outgoing custodian. Reconcile custody before creating the handover.")

        handover = InventoryToolCustodyHandover(
            company_id=company_id,
            handover_code=payload.handover_code,
            project_id=payload.project_id,
            outgoing_employee_id=payload.outgoing_employee_id,
            incoming_employee_id=payload.incoming_employee_id,
            status="pending",
            created_by_user_id=auth.user.id,
            notes=payload.notes,
        )
        db.add(handover)
        db.flush()
        for asset in assets:
            db.add(InventoryToolCustodyHandoverLine(
                company_id=company_id,
                handover_id=handover.id,
                tool_asset_id=asset.id,
                asset_tag=asset.asset_tag,
                from_employee_id=payload.outgoing_employee_id,
                to_employee_id=payload.incoming_employee_id,
            ))
        db.flush()
        record_inventory_tool_custody_handover_sync_event(
            db, handover=handover, operation_type="create",
            actor_user_id=auth.user.id,
        )
        _audit(
            db, auth, request, company_id, "inventory.tool_custody_handover_created",
            "inventory_tool_custody_handover", handover.id,
            {
                "handover_code": handover.handover_code,
                "project_id": str(handover.project_id),
                "outgoing_employee_id": str(handover.outgoing_employee_id),
                "incoming_employee_id": str(handover.incoming_employee_id),
                "tool_count": len(assets),
            },
        )
        db.commit()
        db.refresh(handover)
        return handover
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Handover code is already used, another handover is pending, or project tool custody changed concurrently.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/tool-custody-handovers/{handover_id}/acknowledge",
    response_model=InventoryToolCustodyHandoverRead,
)
def acknowledge_inventory_tool_custody_handover(
    company_id: UUID,
    handover_id: UUID,
    payload: InventoryToolCustodyHandoverAcknowledge,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    handover = db.scalar(
        select(InventoryToolCustodyHandover)
        .where(
            InventoryToolCustodyHandover.id == handover_id,
            InventoryToolCustodyHandover.company_id == company_id,
        )
        .with_for_update()
    )
    if handover is None:
        raise HTTPException(status_code=404, detail="Tool custody handover not found.")
    require_project_permission(
        db, auth, company_id, handover.project_id, "inventory.tools.handover.acknowledge"
    )
    if handover.status != "pending":
        raise HTTPException(status_code=409, detail="Only a pending tool custody handover can be acknowledged.")
    custodians = db.scalars(
        select(Employee)
        .where(
            Employee.company_id == company_id,
            Employee.id.in_((handover.outgoing_employee_id, handover.incoming_employee_id)),
        )
        .order_by(Employee.id)
        .with_for_update()
    ).all()
    custodians_by_id = {employee.id: employee for employee in custodians}
    if (
        len(custodians_by_id) != 2
        or not custodians_by_id[handover.outgoing_employee_id].is_active
        or not custodians_by_id[handover.incoming_employee_id].is_active
    ):
        raise HTTPException(status_code=409, detail="Both outgoing and incoming custodians must remain active employees until the handover is acknowledged.")
    for person in custodians_by_id.values():
        require_employee_employment_on(
            db, person, date.today(),
            detail="Both custodians must be employed today to acknowledge a tool custody handover.",
        )
    if handover.created_by_user_id == auth.user.id:
        raise HTTPException(status_code=403, detail="The user who prepared the handover cannot acknowledge acceptance of the same handover.")
    incoming_team_clerk_appointment = db.scalar(
        select(ProjectTeamAppointment.id)
        .where(
            ProjectTeamAppointment.company_id == company_id,
            ProjectTeamAppointment.project_id == handover.project_id,
            ProjectTeamAppointment.employee_id == handover.incoming_employee_id,
            ProjectTeamAppointment.responsibility == "team_clerk",
            or_(
                ProjectTeamAppointment.end_date.is_(None),
                ProjectTeamAppointment.end_date >= date.today(),
            ),
        )
        .order_by(ProjectTeamAppointment.start_date.desc())
        .limit(1)
    )
    if incoming_team_clerk_appointment is None:
        raise HTTPException(status_code=409, detail="The incoming custodian no longer has a current or future Team Clerk appointment on this project.")

    db.execute(
        text("""
            SELECT pg_advisory_xact_lock(hashtextextended(
                'inventory-tool-project:' || :company_id || ':' || :project_id, 0
            ))
        """),
        {"company_id": str(company_id), "project_id": str(handover.project_id)},
    )

    lines = db.scalars(
        select(InventoryToolCustodyHandoverLine)
        .where(
            InventoryToolCustodyHandoverLine.company_id == company_id,
            InventoryToolCustodyHandoverLine.handover_id == handover.id,
        )
        .order_by(InventoryToolCustodyHandoverLine.tool_asset_id)
    ).all()
    if not lines:
        raise HTTPException(status_code=409, detail="The pending handover contains no tool assets.")

    assets = db.scalars(
        select(InventoryToolAsset)
        .where(
            InventoryToolAsset.company_id == company_id,
            InventoryToolAsset.id.in_([line.tool_asset_id for line in lines]),
        )
        .order_by(InventoryToolAsset.id)
        .with_for_update()
    ).all()
    if len(assets) != len(lines):
        raise HTTPException(status_code=409, detail="One or more handover tools no longer exist.")
    if {
        asset.id for asset in assets
        if asset.status == "issued"
        and asset.current_project_id == handover.project_id
        and asset.current_custodian_employee_id == handover.outgoing_employee_id
    } != {line.tool_asset_id for line in lines}:
        raise HTTPException(status_code=409, detail="One or more tools have changed custody since the handover was prepared.")

    current_project_assets = set(db.scalars(
        select(InventoryToolAsset.id).where(
            InventoryToolAsset.company_id == company_id,
            InventoryToolAsset.current_project_id == handover.project_id,
            InventoryToolAsset.status == "issued",
        )
    ).all())
    if current_project_assets != {line.tool_asset_id for line in lines}:
        raise HTTPException(status_code=409, detail="The project's outstanding tool list changed after preparation. Cancel and prepare a fresh handover.")

    now = datetime.now(timezone.utc)
    handover.status = "acknowledged"
    handover.acknowledged_at = now
    handover.acknowledged_by_user_id = auth.user.id
    handover.acknowledgement_notes = payload.acknowledgement_notes
    try:
        db.flush()
        record_inventory_tool_custody_handover_sync_event(
            db, handover=handover, operation_type="update",
            actor_user_id=auth.user.id,
        )
        handover_tool_events = db.scalars(
            select(InventoryToolEvent).where(
                InventoryToolEvent.company_id == company_id,
                InventoryToolEvent.custody_handover_line_id.in_([line.id for line in lines]),
            ).order_by(InventoryToolEvent.id)
        ).all()
        for tool_event in handover_tool_events:
            record_inventory_tool_event_sync_events(db, event=tool_event)
        _audit(
            db, auth, request, company_id, "inventory.tool_custody_handover_acknowledged",
            "inventory_tool_custody_handover", handover.id,
            {
                "handover_code": handover.handover_code,
                "project_id": str(handover.project_id),
                "tool_count": len(lines),
                "outgoing_employee_id": str(handover.outgoing_employee_id),
                "incoming_employee_id": str(handover.incoming_employee_id),
            },
        )
        db.commit()
        db.refresh(handover)
        return handover
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Handover acknowledgement conflicts with current tool custody or lifecycle evidence.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/tool-custody-handovers/{handover_id}/cancel",
    response_model=InventoryToolCustodyHandoverRead,
)
def cancel_inventory_tool_custody_handover(
    company_id: UUID,
    handover_id: UUID,
    payload: InventoryToolCustodyHandoverCancel,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    handover = db.scalar(
        select(InventoryToolCustodyHandover)
        .where(
            InventoryToolCustodyHandover.id == handover_id,
            InventoryToolCustodyHandover.company_id == company_id,
        )
        .with_for_update()
    )
    if handover is None:
        raise HTTPException(status_code=404, detail="Tool custody handover not found.")
    require_project_permission(db, auth, company_id, handover.project_id, "inventory.tools.handover")
    if handover.status != "pending":
        raise HTTPException(status_code=409, detail="Only a pending tool custody handover can be cancelled.")
    if handover.created_by_user_id != auth.user.id:
        raise HTTPException(status_code=403, detail="Only the user who prepared this handover may cancel it.")

    handover.status = "cancelled"
    handover.cancelled_at = datetime.now(timezone.utc)
    handover.cancelled_by_user_id = auth.user.id
    handover.cancellation_reason = payload.cancellation_reason
    try:
        db.flush()
        record_inventory_tool_custody_handover_sync_event(
            db, handover=handover, operation_type="update",
            actor_user_id=auth.user.id,
        )
        _audit(
            db, auth, request, company_id, "inventory.tool_custody_handover_cancelled",
            "inventory_tool_custody_handover", handover.id,
            {"handover_code": handover.handover_code, "cancellation_reason": handover.cancellation_reason},
        )
        db.commit()
        db.refresh(handover)
        return handover
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Handover cancellation conflicts with its current lifecycle state.") from exc
    except Exception:
        db.rollback()
        raise




@router.get(
    "/companies/{company_id}/inventory/tool-missing-investigations",
    response_model=list[InventoryToolMissingInvestigationRead],
)
def list_inventory_tool_missing_investigations(
    company_id: UUID,
    project_id: UUID,
    status_filter: str | None = Query(default=None, alias="status", pattern="^(open|recovered|confirmed_lost)$"),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_project_permission(db, auth, company_id, project_id, "inventory.tools.read")
    statement = select(InventoryToolMissingInvestigation).where(
        InventoryToolMissingInvestigation.company_id == company_id,
        InventoryToolMissingInvestigation.project_id == project_id,
    )
    if status_filter is not None:
        statement = statement.where(InventoryToolMissingInvestigation.status == status_filter)
    return db.scalars(
        statement.order_by(InventoryToolMissingInvestigation.reported_at.desc(), InventoryToolMissingInvestigation.id)
    ).all()


@router.post(
    "/companies/{company_id}/inventory/tool-assets/{tool_asset_id}/missing-investigations",
    response_model=InventoryToolMissingInvestigationRead,
    status_code=201,
)
def report_inventory_tool_missing(
    company_id: UUID,
    tool_asset_id: UUID,
    payload: InventoryToolMissingInvestigationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    asset = db.scalar(
        select(InventoryToolAsset)
        .where(
            InventoryToolAsset.id == tool_asset_id,
            InventoryToolAsset.company_id == company_id,
        )
        .with_for_update()
    )
    if asset is None:
        raise HTTPException(status_code=404, detail="Tool asset not found.")
    if asset.status != "issued" or asset.current_project_id is None or asset.current_custodian_employee_id is None:
        raise HTTPException(status_code=409, detail="Only an issued tool with a recorded project and custodian can open a project missing-tool investigation.")
    require_project_permission(db, auth, company_id, asset.current_project_id, "inventory.tools.missing.report")

    last_issue_event = db.scalar(
        select(InventoryToolEvent)
        .where(
            InventoryToolEvent.company_id == company_id,
            InventoryToolEvent.tool_asset_id == asset.id,
            InventoryToolEvent.event_type == "issued",
        )
        .order_by(InventoryToolEvent.occurred_at.desc(), InventoryToolEvent.created_at.desc())
        .limit(1)
    )
    if last_issue_event is None or last_issue_event.stock_transaction_line_id is None:
        raise HTTPException(status_code=409, detail="The issued tool has no verifiable stock issue event to anchor the investigation.")

    investigation = InventoryToolMissingInvestigation(
        company_id=company_id,
        investigation_code=payload.investigation_code,
        tool_asset_id=asset.id,
        project_id=asset.current_project_id,
        last_issue_transaction_line_id=last_issue_event.stock_transaction_line_id,
        last_known_custodian_employee_id=asset.current_custodian_employee_id,
        reported_at=datetime.now(timezone.utc),
        reported_by_user_id=auth.user.id,
        report_reason=payload.report_reason,
        report_notes=payload.report_notes,
        status="open",
    )
    try:
        db.add(investigation)
        db.flush()  # PostgreSQL records the missing_reported event and marks the asset missing.
        missing_event = db.scalar(
            select(InventoryToolEvent).where(
                InventoryToolEvent.company_id == company_id,
                InventoryToolEvent.missing_investigation_id == investigation.id,
                InventoryToolEvent.event_type == "missing_reported",
            )
        )
        if missing_event is None:
            raise RuntimeError("The database did not create the required missing-tool event.")
        record_inventory_tool_missing_investigation_sync_event(
            db, investigation=investigation, operation_type="create",
            actor_user_id=auth.user.id,
        )
        record_inventory_tool_event_sync_events(db, event=missing_event)
        _audit(
            db, auth, request, company_id, "inventory.tool_missing_reported",
            "inventory_tool_missing_investigation", investigation.id,
            {
                "investigation_code": investigation.investigation_code,
                "tool_asset_id": str(asset.id),
                "project_id": str(asset.current_project_id),
                "last_known_custodian_employee_id": str(asset.current_custodian_employee_id),
                "last_issue_transaction_line_id": str(last_issue_event.stock_transaction_line_id),
                "stock_movement_created": False,
            },
        )
        db.commit()
        db.refresh(investigation)
        return investigation
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="An investigation is already open for this tool, or the investigation code is already in use.") from exc
    except Exception:
        db.rollback()
        raise


@router.get(
    "/companies/{company_id}/inventory/tool-missing-investigations/{investigation_id}/notes",
    response_model=list[InventoryToolMissingInvestigationNoteRead],
)
def list_inventory_tool_missing_investigation_notes(
    company_id: UUID,
    investigation_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    investigation = db.scalar(select(InventoryToolMissingInvestigation).where(
        InventoryToolMissingInvestigation.id == investigation_id,
        InventoryToolMissingInvestigation.company_id == company_id,
    ))
    if investigation is None:
        raise HTTPException(status_code=404, detail="Missing-tool investigation not found.")
    require_project_permission(db, auth, company_id, investigation.project_id, "inventory.tools.read")
    return db.scalars(
        select(InventoryToolMissingInvestigationNote).where(
            InventoryToolMissingInvestigationNote.company_id == company_id,
            InventoryToolMissingInvestigationNote.investigation_id == investigation.id,
        ).order_by(InventoryToolMissingInvestigationNote.created_at, InventoryToolMissingInvestigationNote.id)
    ).all()


@router.post(
    "/companies/{company_id}/inventory/tool-missing-investigations/{investigation_id}/notes",
    response_model=InventoryToolMissingInvestigationNoteRead,
    status_code=201,
)
def add_inventory_tool_missing_investigation_note(
    company_id: UUID,
    investigation_id: UUID,
    payload: InventoryToolMissingInvestigationNoteCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    investigation = db.scalar(
        select(InventoryToolMissingInvestigation)
        .where(
            InventoryToolMissingInvestigation.id == investigation_id,
            InventoryToolMissingInvestigation.company_id == company_id,
        )
        .with_for_update()
    )
    if investigation is None:
        raise HTTPException(status_code=404, detail="Missing-tool investigation not found.")
    require_project_permission(db, auth, company_id, investigation.project_id, "inventory.tools.missing.investigate")
    if investigation.status != "open":
        raise HTTPException(status_code=409, detail="Investigation notes can only be added while the case is open.")

    note = InventoryToolMissingInvestigationNote(
        company_id=company_id,
        investigation_id=investigation.id,
        note_text=payload.note_text,
        created_by_user_id=auth.user.id,
    )
    try:
        db.add(note)
        db.flush()
        _audit(
            db, auth, request, company_id, "inventory.tool_missing_investigation_note_added",
            "inventory_tool_missing_investigation", investigation.id,
            {"note_id": str(note.id)},
        )
        db.commit()
        db.refresh(note)
        return note
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="The investigation was closed before the note could be saved.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/tool-missing-investigations/{investigation_id}/resolve",
    response_model=InventoryToolMissingInvestigationRead,
)
def resolve_inventory_tool_missing_investigation(
    company_id: UUID,
    investigation_id: UUID,
    payload: InventoryToolMissingInvestigationResolve,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    investigation = db.scalar(
        select(InventoryToolMissingInvestigation)
        .where(
            InventoryToolMissingInvestigation.id == investigation_id,
            InventoryToolMissingInvestigation.company_id == company_id,
        )
        .with_for_update()
    )
    if investigation is None:
        raise HTTPException(status_code=404, detail="Missing-tool investigation not found.")
    require_project_permission(db, auth, company_id, investigation.project_id, "inventory.tools.missing.resolve")
    if investigation.status != "open":
        raise HTTPException(status_code=409, detail="Only an open missing-tool investigation can be resolved.")
    if investigation.reported_by_user_id == auth.user.id:
        raise HTTPException(status_code=403, detail="The user who reported the tool missing cannot independently resolve the investigation.")

    asset = db.scalar(
        select(InventoryToolAsset)
        .where(
            InventoryToolAsset.id == investigation.tool_asset_id,
            InventoryToolAsset.company_id == company_id,
        )
        .with_for_update()
    )
    if asset is None or asset.status != "missing":
        raise HTTPException(status_code=409, detail="The tool is no longer in the missing state recorded by this investigation.")
    if (
        asset.current_project_id != investigation.project_id
        or asset.current_custodian_employee_id != investigation.last_known_custodian_employee_id
    ):
        raise HTTPException(status_code=409, detail="The tool's last-known project custody changed; this investigation cannot resolve against a different custody record.")

    if payload.outcome == "recovered":
        now = datetime.now(timezone.utc)
        found_by = _require_inventory_employee_on_date(
            db, company_id, payload.found_by_employee_id, now.date(),
            detail="The employee who found the tool must be employed on the investigation resolution date.",
        )
    else:
        now = datetime.now(timezone.utc)
    investigation.status = payload.outcome
    investigation.resolved_at = now
    investigation.resolved_by_user_id = auth.user.id
    investigation.resolution_notes = payload.resolution_notes
    investigation.found_by_employee_id = payload.found_by_employee_id
    try:
        db.flush()  # PostgreSQL records recovered / missing_confirmed_lost and projects custody state.
        resolved_event_type = (
            "recovered" if payload.outcome == "recovered"
            else "missing_confirmed_lost"
        )
        resolved_tool_event = db.scalar(
            select(InventoryToolEvent).where(
                InventoryToolEvent.company_id == company_id,
                InventoryToolEvent.missing_investigation_id == investigation.id,
                InventoryToolEvent.event_type == resolved_event_type,
            )
        )
        if resolved_tool_event is None:
            raise RuntimeError("The database did not create the required tool investigation resolution event.")
        record_inventory_tool_missing_investigation_sync_event(
            db, investigation=investigation, operation_type="update",
            actor_user_id=auth.user.id,
        )
        record_inventory_tool_event_sync_events(db, event=resolved_tool_event)
        _audit(
            db, auth, request, company_id,
            "inventory.tool_missing_recovered" if payload.outcome == "recovered" else "inventory.tool_missing_confirmed_lost",
            "inventory_tool_missing_investigation", investigation.id,
            {
                "investigation_code": investigation.investigation_code,
                "tool_asset_id": str(investigation.tool_asset_id),
                "project_id": str(investigation.project_id),
                "outcome": payload.outcome,
                "found_by_employee_id": str(payload.found_by_employee_id) if payload.found_by_employee_id else None,
                "stock_movement_created": False,
                "payroll_or_deduction_action": False,
            },
        )
        db.commit()
        db.refresh(investigation)
        return investigation
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="The investigation resolution conflicts with the current tool custody or lifecycle evidence.") from exc
    except Exception:
        db.rollback()
        raise


@router.get("/companies/{company_id}/inventory/locations", response_model=list[InventoryLocationRead])
def list_inventory_locations(
    company_id: UUID,
    active_only: bool = Query(default=True),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    statement = select(InventoryLocation).where(InventoryLocation.company_id == company_id)
    if active_only:
        statement = statement.where(InventoryLocation.is_active.is_(True))
    statement = statement.order_by(InventoryLocation.location_code)
    return _filter_inventory_records_by_location(
        db, auth, company_id, statement, InventoryLocation.id,
        "inventory.locations.read", limit, offset,
    )


@router.post("/companies/{company_id}/inventory/locations", response_model=InventoryLocationRead, status_code=201)
def create_inventory_location(
    company_id: UUID,
    payload: InventoryLocationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "inventory.locations.manage")
    location = InventoryLocation(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        **payload.model_dump(),
    )
    db.add(location)
    try:
        db.flush()
        record_inventory_location_sync_event(
            db, location=location, actor_user_id=auth.user.id
        )
        _audit(db, auth, request, company_id, "inventory.location_created", "inventory_location", location.id,
               {"location_code": location.location_code, "name": location.name, "location_type": location.location_type})
        db.commit()
        db.refresh(location)
        return location
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Location code already exists or a linked parent/site/project is invalid for this company.") from exc
    except Exception:
        db.rollback()
        raise


@router.get("/companies/{company_id}/inventory/availability", response_model=list[InventoryAvailabilityRead])
def list_inventory_availability(
    company_id: UUID,
    location_id: UUID | None = None,
    item_id: UUID | None = None,
    below_minimum_only: bool = False,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    if location_id is not None:
        requested_location = db.scalar(select(InventoryLocation).where(
            InventoryLocation.id == location_id,
            InventoryLocation.company_id == company_id,
        ))
        if requested_location is None:
            raise HTTPException(status_code=404, detail="Inventory location not found.")
        _require_inventory_location_permission(db, auth, company_id, requested_location, "inventory.stock.read")
    statement = text("""
        SELECT a.item_id, i.item_code, i.name AS item_name,
               a.location_id, l.location_code, l.name AS location_name,
               a.stock_condition, a.container_state, a.unit,
               a.quantity_on_hand, a.quantity_reserved, a.quantity_available,
               a.minimum_quantity, a.is_below_minimum, a.full_container_litres
        FROM inventory_stock_availability a
        JOIN inventory_items i ON i.id=a.item_id AND i.company_id=a.company_id
        JOIN inventory_locations l ON l.id=a.location_id AND l.company_id=a.company_id
        WHERE a.company_id=:company_id
          AND (CAST(:location_id AS uuid) IS NULL OR a.location_id=CAST(:location_id AS uuid))
          AND (CAST(:item_id AS uuid) IS NULL OR a.item_id=CAST(:item_id AS uuid))
          AND (:below_minimum_only IS FALSE OR a.is_below_minimum IS TRUE)
        ORDER BY i.item_code, l.location_code, a.stock_condition, a.container_state
    """)
    rows = db.execute(statement, {
        "company_id": company_id,
        "location_id": location_id,
        "item_id": item_id,
        "below_minimum_only": below_minimum_only,
    }).mappings().all()
    visible = []
    for row in rows:
        if location_id is not None:
            visible.append(dict(row))
            continue
        location = db.get(InventoryLocation, row["location_id"])
        if location is None:
            continue
        try:
            _require_inventory_location_permission(db, auth, company_id, location, "inventory.stock.read")
        except HTTPException as exc:
            if exc.status_code == 403:
                continue
            raise
        visible.append(dict(row))
    return visible


@router.post("/companies/{company_id}/inventory/reorder-thresholds", response_model=InventoryReorderThresholdRead, status_code=201)
def create_inventory_reorder_threshold(
    company_id: UUID,
    payload: InventoryReorderThresholdCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    location = db.scalar(select(InventoryLocation).where(
        InventoryLocation.id == payload.location_id,
        InventoryLocation.company_id == company_id,
        InventoryLocation.is_active.is_(True),
    ))
    if location is None:
        raise HTTPException(status_code=404, detail="Active inventory location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.thresholds.manage")
    threshold = InventoryReorderThreshold(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        **payload.model_dump(),
    )
    db.add(threshold)
    try:
        db.flush()
        record_inventory_reorder_threshold_sync_event(
            db, threshold=threshold, actor_user_id=auth.user.id
        )
        _audit(db, auth, request, company_id, "inventory.reorder_threshold_created", "inventory_reorder_threshold", threshold.id,
               {"item_id": str(threshold.item_id), "location_id": str(threshold.location_id),
                "minimum_quantity": str(threshold.minimum_quantity), "unit": threshold.unit})
        db.commit()
        db.refresh(threshold)
        return threshold
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Threshold conflicts with an existing threshold or its item/location/unit/container state is invalid.") from exc
    except Exception:
        db.rollback()
        raise


@router.get("/companies/{company_id}/inventory/reorder-alerts", response_model=list[InventoryReorderAlertRead])
def list_inventory_reorder_alerts(
    company_id: UUID,
    status_filter: str | None = Query(default=None, alias="status", pattern="^(open|acknowledged|resolved)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    statement = select(InventoryReorderAlert).where(InventoryReorderAlert.company_id == company_id)
    if status_filter:
        statement = statement.where(InventoryReorderAlert.status == status_filter)
    statement = statement.order_by(InventoryReorderAlert.last_detected_at.desc(), InventoryReorderAlert.id)
    return _filter_inventory_records_by_location(
        db, auth, company_id, statement, InventoryReorderAlert.location_id,
        "inventory.alerts.read", limit, offset,
    )


@router.get("/companies/{company_id}/inventory/reorder-alerts/{alert_id}/events", response_model=list[InventoryReorderAlertEventRead])
def list_inventory_reorder_alert_events(
    company_id: UUID,
    alert_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    alert = db.scalar(select(InventoryReorderAlert).where(
        InventoryReorderAlert.id == alert_id,
        InventoryReorderAlert.company_id == company_id,
    ))
    if alert is None:
        raise HTTPException(status_code=404, detail="Reorder alert not found.")
    location = db.get(InventoryLocation, alert.location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Reorder alert location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.alerts.read")
    statement = select(InventoryReorderAlertEvent).where(
        InventoryReorderAlertEvent.company_id == company_id,
        InventoryReorderAlertEvent.alert_id == alert_id,
    ).order_by(InventoryReorderAlertEvent.occurred_at, InventoryReorderAlertEvent.id)
    return db.scalars(statement).all()


@router.post("/companies/{company_id}/inventory/reorder-alerts/{alert_id}/acknowledge", response_model=InventoryReorderAlertRead)
def acknowledge_inventory_reorder_alert(
    company_id: UUID,
    alert_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    alert = db.scalar(select(InventoryReorderAlert).where(
        InventoryReorderAlert.id == alert_id,
        InventoryReorderAlert.company_id == company_id,
    ).with_for_update())
    if alert is None:
        raise HTTPException(status_code=404, detail="Reorder alert not found.")
    location = db.get(InventoryLocation, alert.location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Reorder alert location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.alerts.acknowledge")
    if alert.status != "open":
        raise HTTPException(status_code=409, detail="Only an open reorder alert can be acknowledged.")
    alert.status = "acknowledged"
    alert.acknowledged_at = datetime.now(timezone.utc)
    alert.acknowledged_by_user_id = auth.user.id
    try:
        db.flush()
        record_inventory_reorder_alert_ack_sync_event(
            db, alert=alert, actor_user_id=auth.user.id
        )
        _audit(db, auth, request, company_id, "inventory.reorder_alert_acknowledged", "inventory_reorder_alert", alert.id,
               {"threshold_id": str(alert.threshold_id), "quantity_available": str(alert.quantity_available_at_last_detection),
                "minimum_quantity": str(alert.minimum_quantity)})
        db.commit()
        db.refresh(alert)
        return alert
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="The reorder alert changed concurrently. Refresh and try again.") from exc
    except Exception:
        db.rollback()
        raise


@router.get("/companies/{company_id}/inventory/goods-receipts", response_model=list[InventoryGoodsReceiptRead])
def list_inventory_goods_receipts(
    company_id: UUID,
    status_filter: str | None = Query(default=None, alias="status", pattern="^(draft|posted|rejected|cancelled)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    statement = select(InventoryGoodsReceipt).where(InventoryGoodsReceipt.company_id == company_id)
    if status_filter:
        statement = statement.where(InventoryGoodsReceipt.status == status_filter)
    statement = statement.order_by(InventoryGoodsReceipt.received_at.desc(), InventoryGoodsReceipt.id)
    return _filter_inventory_records_by_location(
        db, auth, company_id, statement, InventoryGoodsReceipt.location_id,
        "inventory.receipts.read", limit, offset,
    )


@router.post("/companies/{company_id}/inventory/goods-receipts", response_model=InventoryGoodsReceiptRead, status_code=201)
def create_inventory_goods_receipt(
    company_id: UUID,
    payload: InventoryGoodsReceiptCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    location = db.scalar(select(InventoryLocation).where(
        InventoryLocation.id == payload.location_id,
        InventoryLocation.company_id == company_id,
        InventoryLocation.is_active.is_(True),
    ))
    if location is None:
        raise HTTPException(status_code=404, detail="Active stock location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.receipts.receive")
    _require_inventory_employee_on_date(
        db, company_id, payload.received_by_employee_id, payload.received_at.date(),
        detail="The receiving employee must be employed on the goods receipt date.",
    )
    receipt = InventoryGoodsReceipt(
        company_id=company_id,
        receipt_code=payload.receipt_code,
        location_id=payload.location_id,
        received_at=payload.received_at,
        received_by_employee_id=payload.received_by_employee_id,
        supplier_name=payload.supplier_name,
        supplier_delivery_reference=payload.supplier_delivery_reference,
        purchase_order_reference=payload.purchase_order_reference,
        notes=payload.notes,
        status="draft",
        created_by_user_id=auth.user.id,
    )
    db.add(receipt)
    try:
        db.flush()
        for index, line in enumerate(payload.lines, start=1):
            db.add(InventoryGoodsReceiptLine(
                company_id=company_id,
                goods_receipt_id=receipt.id,
                line_number=index,
                **line.model_dump(),
            ))
        db.flush()
        record_inventory_goods_receipt_sync_event(
            db, receipt=receipt, operation_type="create", actor_user_id=auth.user.id
        )
        _audit(db, auth, request, company_id, "inventory.goods_receipt_created", "inventory_goods_receipt", receipt.id,
               {"receipt_code": receipt.receipt_code, "line_count": len(payload.lines),
                "received_by_employee_id": str(receipt.received_by_employee_id)})
        db.commit()
        db.refresh(receipt)
        return receipt
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Goods receipt conflicts with an existing receipt or contains an invalid item, employee, location, unit or container state.") from exc
    except Exception:
        db.rollback()
        raise


@router.post("/companies/{company_id}/inventory/goods-receipts/{receipt_id}/post", response_model=InventoryGoodsReceiptRead)
def post_inventory_goods_receipt(
    company_id: UUID,
    receipt_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    receipt = db.scalar(select(InventoryGoodsReceipt).where(
        InventoryGoodsReceipt.id == receipt_id,
        InventoryGoodsReceipt.company_id == company_id,
    ))
    if receipt is None:
        raise HTTPException(status_code=404, detail="Goods receipt not found.")
    location = db.scalar(select(InventoryLocation).where(
        InventoryLocation.id == receipt.location_id,
        InventoryLocation.company_id == company_id,
    ))
    if location is None:
        raise HTTPException(status_code=404, detail="Goods receipt not found.")
    _require_inventory_location_permission_or_404(
        db, auth, company_id, location, "inventory.receipts.receive",
        "Goods receipt not found.",
    )

    receipt = db.scalar(select(InventoryGoodsReceipt).where(
        InventoryGoodsReceipt.id == receipt_id,
        InventoryGoodsReceipt.company_id == company_id,
    ).with_for_update())
    if receipt is None:
        raise HTTPException(status_code=404, detail="Goods receipt not found.")
    location = db.scalar(select(InventoryLocation).where(
        InventoryLocation.id == receipt.location_id,
        InventoryLocation.company_id == company_id,
    ))
    if location is None:
        raise HTTPException(status_code=404, detail="Goods receipt not found.")
    _require_inventory_location_permission_or_404(
        db, auth, company_id, location, "inventory.receipts.receive",
        "Goods receipt not found.",
    )
    if receipt.status != "draft":
        raise HTTPException(status_code=409, detail="Only a draft goods receipt can be posted.")
    lines = db.scalars(select(InventoryGoodsReceiptLine).where(
        InventoryGoodsReceiptLine.company_id == company_id,
        InventoryGoodsReceiptLine.goods_receipt_id == receipt_id,
    ).order_by(InventoryGoodsReceiptLine.line_number).with_for_update()).all()
    if not lines:
        raise HTTPException(status_code=409, detail="Goods receipt has no delivery lines.")
    accepted_total = sum((line.quantity_accepted for line in lines), start=0)
    now = datetime.now(timezone.utc)
    try:
        if accepted_total == 0:
            receipt.status = "rejected"
            receipt.rejection_reason = "All delivered quantities were rejected during inspection."
            db.flush()
            record_inventory_goods_receipt_sync_event(
                db, receipt=receipt, operation_type="update", actor_user_id=auth.user.id,
                changed_fields={"status", "updated_at"},
            )
            _audit(db, auth, request, company_id, "inventory.goods_receipt_rejected", "inventory_goods_receipt", receipt.id,
                   {"receipt_code": receipt.receipt_code, "reason": receipt.rejection_reason})
            db.commit()
            db.refresh(receipt)
            return receipt

        transaction = InventoryStockTransaction(
            company_id=company_id,
            transaction_code=f"RCV-{receipt.id.hex.upper()}",
            transaction_type="receipt",
            status="draft",
            occurred_at=receipt.received_at,
            source_reference=receipt.supplier_delivery_reference,
            notes=f"Goods receipt {receipt.receipt_code}",
            created_by_user_id=auth.user.id,
        )
        db.add(transaction)
        db.flush()
        # The database posting guard requires the draft receipt to point at its
        # receipt transaction before that transaction can be posted.
        receipt.stock_transaction_id = transaction.id
        db.flush()
        for line in lines:
            if line.quantity_accepted <= 0:
                continue
            db.add(InventoryStockTransactionLine(
                company_id=company_id,
                transaction_id=transaction.id,
                line_number=line.line_number,
                item_id=line.item_id,
                movement_type="receipt",
                to_location_id=receipt.location_id,
                quantity=line.quantity_accepted,
                unit=line.unit,
                stock_condition=line.stock_condition,
                to_container_state=line.container_state,
                goods_receipt_line_id=line.id,
            ))
        db.flush()
        transaction.status = "posted"
        transaction.posted_at = now
        transaction.posted_by_user_id = auth.user.id
        db.flush()
        receipt.stock_transaction_id = transaction.id
        receipt.status = "posted"
        receipt.posted_at = now
        receipt.posted_by_user_id = auth.user.id
        db.flush()
        record_inventory_stock_transaction_sync_event(
            db, transaction=transaction, actor_user_id=auth.user.id
        )
        record_inventory_goods_receipt_sync_event(
            db, receipt=receipt, operation_type="update", actor_user_id=auth.user.id,
            changed_fields={"status", "stock_transaction_id", "posted_at", "updated_at"},
        )
        _audit(db, auth, request, company_id, "inventory.goods_receipt_posted", "inventory_goods_receipt", receipt.id,
               {"receipt_code": receipt.receipt_code, "stock_transaction_id": str(transaction.id),
                "accepted_quantity_total": str(accepted_total), "line_count": len(lines)})
        db.commit()
        db.refresh(receipt)
        return receipt
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Goods receipt could not be posted because its accepted quantities or stock transaction conflict with inventory controls.") from exc
    except Exception:
        db.rollback()
        raise


@router.get("/companies/{company_id}/inventory/stock-requests", response_model=list[InventoryStockRequestRead])
def list_inventory_stock_requests(
    company_id: UUID,
    status_filter: str | None = Query(default=None, alias="status", pattern="^(draft|submitted|approved|partially_approved|rejected|cancelled|fulfilled)$"),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    statement = select(InventoryStockRequest).where(InventoryStockRequest.company_id == company_id)
    if status_filter:
        statement = statement.where(InventoryStockRequest.status == status_filter)
    requests = db.scalars(statement.order_by(InventoryStockRequest.requested_at.desc())).all()
    visible = []
    for stock_request in requests:
        try:
            _require_inventory_request_permission(db, auth, company_id, stock_request, "inventory.requests.read")
        except HTTPException as exc:
            if exc.status_code == 403:
                continue
            raise
        visible.append(stock_request)
    return visible


@router.post("/companies/{company_id}/inventory/stock-requests", response_model=InventoryStockRequestRead, status_code=201)
def create_inventory_stock_request(
    company_id: UUID,
    payload: InventoryStockRequestCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    if payload.project_id is not None:
        require_project_permission(db, auth, company_id, payload.project_id, "inventory.requests.create")
    else:
        require_company_permission(db, auth, company_id, "inventory.requests.create")
    _require_inventory_employee_on_date(
        db, company_id, payload.requested_by_employee_id, payload.requested_at.date(),
        detail="The requesting employee must be employed on the stock request date.",
    )
    stock_request = InventoryStockRequest(
        company_id=company_id,
        request_code=payload.request_code,
        requested_by_employee_id=payload.requested_by_employee_id,
        project_id=payload.project_id,
        project_location_id=payload.project_location_id,
        requested_at=payload.requested_at,
        needed_by=payload.needed_by,
        purpose=payload.purpose,
        status="draft",
        created_by_user_id=auth.user.id,
    )
    db.add(stock_request)
    try:
        db.flush()
        for index, line in enumerate(payload.lines, start=1):
            db.add(InventoryStockRequestLine(
                company_id=company_id,
                request_id=stock_request.id,
                line_number=index,
                **line.model_dump(),
            ))
        db.flush()
        record_inventory_stock_request_sync_event(
            db, stock_request=stock_request, operation_type="create",
            actor_user_id=auth.user.id,
        )
        _audit(db, auth, request, company_id, "inventory.stock_request_created", "inventory_stock_request", stock_request.id,
               {"request_code": stock_request.request_code, "line_count": len(payload.lines),
                "requested_by_employee_id": str(stock_request.requested_by_employee_id)})
        db.commit()
        db.refresh(stock_request)
        return stock_request
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stock request conflicts with an existing request or contains an invalid employee, project, item, unit or container state.") from exc
    except Exception:
        db.rollback()
        raise


@router.post("/companies/{company_id}/inventory/stock-requests/{request_id}/submit", response_model=InventoryStockRequestRead)
def submit_inventory_stock_request(
    company_id: UUID,
    request_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    stock_request = db.scalar(select(InventoryStockRequest).where(
        InventoryStockRequest.id == request_id,
        InventoryStockRequest.company_id == company_id,
    ).with_for_update())
    if stock_request is None:
        raise HTTPException(status_code=404, detail="Stock request not found.")
    _require_inventory_request_permission(db, auth, company_id, stock_request, "inventory.requests.submit")
    if stock_request.status != "draft":
        raise HTTPException(status_code=409, detail="Only a draft stock request can be submitted.")
    stock_request.status = "submitted"
    try:
        db.flush()
        record_inventory_stock_request_sync_event(
            db, stock_request=stock_request, operation_type="update",
            actor_user_id=auth.user.id, changed_fields={"status"},
        )
        _audit(db, auth, request, company_id, "inventory.stock_request_submitted", "inventory_stock_request", stock_request.id,
               {"request_code": stock_request.request_code})
        db.commit()
        db.refresh(stock_request)
        return stock_request
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stock request cannot be submitted until it contains valid request lines.") from exc
    except Exception:
        db.rollback()
        raise


@router.post("/companies/{company_id}/inventory/stock-requests/{request_id}/decision", response_model=InventoryStockRequestRead)
def decide_inventory_stock_request(
    company_id: UUID,
    request_id: UUID,
    payload: InventoryStockRequestDecision,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    stock_request = db.scalar(select(InventoryStockRequest).where(
        InventoryStockRequest.id == request_id,
        InventoryStockRequest.company_id == company_id,
    ).with_for_update())
    if stock_request is None:
        raise HTTPException(status_code=404, detail="Stock request not found.")
    _require_inventory_request_permission(db, auth, company_id, stock_request, "inventory.requests.approve")
    if stock_request.status != "submitted":
        raise HTTPException(status_code=409, detail="Only a submitted stock request can receive a decision.")
    lines = db.scalars(select(InventoryStockRequestLine).where(
        InventoryStockRequestLine.company_id == company_id,
        InventoryStockRequestLine.request_id == request_id,
    ).order_by(InventoryStockRequestLine.line_number).with_for_update()).all()
    now = datetime.now(timezone.utc)
    if payload.decision != "rejected":
        supplied = {entry.request_line_id: entry.quantity_approved for entry in payload.line_approvals}
        expected_ids = {line.id for line in lines}
        if len(supplied) != len(payload.line_approvals) or set(supplied) != expected_ids:
            raise HTTPException(status_code=422, detail="Approval must include exactly one quantity for every request line.")
        for line in lines:
            quantity = supplied[line.id]
            if quantity > line.quantity_requested:
                raise HTTPException(status_code=422, detail="Approved quantity cannot exceed the requested quantity.")
            line.quantity_approved = quantity
        is_partial = any(supplied[line.id] < line.quantity_requested for line in lines)
        expected_decision = "partially_approved" if is_partial else "approved"
        if payload.decision != expected_decision:
            raise HTTPException(status_code=422, detail=f"The line quantities require decision status '{expected_decision}'.")
        # Persist line decisions before changing the header; the database header
        # guard verifies that every line already has its approved quantity.
        db.flush()
    stock_request.status = payload.decision
    stock_request.approved_by_user_id = auth.user.id
    stock_request.approved_at = now
    stock_request.approval_notes = payload.approval_notes.strip() if payload.approval_notes else None
    try:
        db.flush()
        record_inventory_stock_request_sync_event(
            db, stock_request=stock_request, operation_type="update",
            actor_user_id=auth.user.id,
            changed_fields={"status", "approved_at", "lines"},
        )
        _audit(db, auth, request, company_id, f"inventory.stock_request_{payload.decision}", "inventory_stock_request", stock_request.id,
               {"request_code": stock_request.request_code, "line_count": len(lines),
                "decision": payload.decision, "approval_notes": stock_request.approval_notes})
        db.commit()
        db.refresh(stock_request)
        return stock_request
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stock request decision conflicts with the request lifecycle or approved quantities.") from exc
    except Exception:
        db.rollback()
        raise


@router.get(
    "/companies/{company_id}/inventory/stock-issues",
    response_model=list[InventoryStockIssueRead],
)
def list_inventory_stock_issues(
    company_id: UUID,
    request_id: UUID | None = None,
    status_filter: str | None = Query(default=None, alias="status", pattern="^(posted|acknowledged)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    statement = select(InventoryStockIssue).where(
        InventoryStockIssue.company_id == company_id
    )
    if request_id is not None:
        statement = statement.where(InventoryStockIssue.request_id == request_id)
    if status_filter:
        statement = statement.where(InventoryStockIssue.status == status_filter)
    statement = statement.order_by(InventoryStockIssue.issued_at.desc(), InventoryStockIssue.id)
    return _filter_inventory_records_by_location(
        db, auth, company_id, statement, InventoryStockIssue.location_id,
        "inventory.issues.read", limit, offset,
    )


@router.post(
    "/companies/{company_id}/inventory/stock-issues",
    response_model=InventoryStockIssueRead,
    status_code=201,
)
def create_inventory_stock_issue(
    company_id: UUID,
    payload: InventoryStockIssueCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    stock_request = db.scalar(
        select(InventoryStockRequest)
        .where(
            InventoryStockRequest.id == payload.request_id,
            InventoryStockRequest.company_id == company_id,
        )
        .with_for_update()
    )
    if stock_request is None:
        raise HTTPException(status_code=404, detail="Stock request not found.")
    if stock_request.project_id is not None:
        db.execute(
            text("""
                SELECT pg_advisory_xact_lock(hashtextextended(
                    'inventory-tool-project:' || :company_id || ':' || :project_id, 0
                ))
            """),
            {"company_id": str(company_id), "project_id": str(stock_request.project_id)},
        )
    if stock_request.status not in ("approved", "partially_approved"):
        raise HTTPException(status_code=409, detail="Only an approved stock request can be issued.")
    if stock_request.approved_by_user_id == auth.user.id:
        raise HTTPException(status_code=403, detail="The user who approved a stock request cannot physically issue that request.")

    location = db.scalar(
        select(InventoryLocation).where(
            InventoryLocation.id == payload.location_id,
            InventoryLocation.company_id == company_id,
            InventoryLocation.is_active.is_(True),
        )
    )
    if location is None:
        raise HTTPException(status_code=404, detail="Active stock location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.stock.issue")

    request_lines = db.scalars(
        select(InventoryStockRequestLine)
        .where(
            InventoryStockRequestLine.company_id == company_id,
            InventoryStockRequestLine.request_id == stock_request.id,
            InventoryStockRequestLine.id.in_([line.request_line_id for line in payload.lines]),
        )
        .with_for_update()
    ).all()
    request_lines_by_id = {line.id: line for line in request_lines}
    if len(request_lines_by_id) != len(payload.lines):
        raise HTTPException(status_code=422, detail="Every issue line must refer to a line on this approved request.")

    employee = _require_inventory_employee_on_date(
        db, company_id, payload.issued_to_employee_id, payload.issued_at.date(),
        detail="The receiving employee must be employed on the stock issue date.",
    )

    now = datetime.now(timezone.utc)
    issue_id = uuid4()
    transaction = InventoryStockTransaction(
        company_id=company_id,
        transaction_code=f"ISS-{issue_id.hex[:24].upper()}",
        transaction_type="issue",
        status="draft",
        occurred_at=payload.issued_at,
        source_reference=payload.issue_code,
        notes=payload.notes,
        created_by_user_id=auth.user.id,
    )
    db.add(transaction)
    try:
        db.flush()
        issued_reservation_ids = []
        movement_line_number = 1
        for issue_line in payload.lines:
            request_line = request_lines_by_id[issue_line.request_line_id]
            item = db.scalar(
                select(InventoryItem).where(
                    InventoryItem.id == request_line.item_id,
                    InventoryItem.company_id == company_id,
                )
            )
            if item is None:
                raise HTTPException(status_code=404, detail="Inventory item on the approved request no longer exists.")
            if request_line.quantity_approved is None or request_line.quantity_approved <= 0:
                raise HTTPException(status_code=409, detail="A stock request line without an approved quantity cannot be issued.")
            if issue_line.unit.lower() != request_line.unit.lower():
                raise HTTPException(status_code=422, detail="Issue unit must match the approved request line unit.")
            if issue_line.container_state != request_line.container_state:
                raise HTTPException(status_code=422, detail="Issue container state must match the approved request line.")
            reservation = None
            if issue_line.reservation_id is not None:
                reservation = db.scalar(
                    select(InventoryStockReservation)
                    .where(
                        InventoryStockReservation.id == issue_line.reservation_id,
                        InventoryStockReservation.company_id == company_id,
                        InventoryStockReservation.request_line_id == request_line.id,
                        InventoryStockReservation.item_id == request_line.item_id,
                        InventoryStockReservation.location_id == payload.location_id,
                        InventoryStockReservation.status == "active",
                    )
                    .with_for_update()
                )
                if reservation is None:
                    raise HTTPException(status_code=409, detail="Reservation is not active or does not match this request line and issue location.")
                if (
                    reservation.unit.lower() != request_line.unit.lower()
                    or reservation.container_state != request_line.container_state
                ):
                    raise HTTPException(status_code=409, detail="Reservation unit or container state does not match the approved request line.")
                reservation_outstanding = db.execute(
                    text("""
                        SELECT quantity_outstanding
                        FROM inventory_stock_reservation_fulfilment
                        WHERE company_id=:company_id AND reservation_id=:reservation_id
                    """),
                    {"company_id": company_id, "reservation_id": reservation.id},
                ).scalar_one_or_none()
                if reservation_outstanding is None or issue_line.quantity > reservation_outstanding:
                    raise HTTPException(status_code=409, detail="Issue quantity exceeds the reserved quantity still outstanding.")
            outstanding = db.execute(
                text("""
                    SELECT quantity_outstanding
                    FROM inventory_stock_request_fulfilment
                    WHERE company_id=:company_id AND request_line_id=:line_id
                """),
                {"company_id": company_id, "line_id": request_line.id},
            ).scalar_one_or_none()
            if outstanding is None or issue_line.quantity > outstanding:
                raise HTTPException(status_code=409, detail="Issue quantity exceeds the approved quantity still outstanding.")

            if item.stock_method == "individual_asset":
                if issue_line.quantity != issue_line.quantity.to_integral_value():
                    raise HTTPException(status_code=422, detail="Individually tracked tools must be issued as whole assets.")
                if len(issue_line.tool_asset_ids) != int(issue_line.quantity):
                    raise HTTPException(status_code=422, detail="Select exactly one registered tool asset for each individually tracked unit issued.")
                tool_assets = db.scalars(
                    select(InventoryToolAsset)
                    .where(
                        InventoryToolAsset.company_id == company_id,
                        InventoryToolAsset.id.in_(issue_line.tool_asset_ids),
                    )
                    # Acquire overlapping asset locks in a stable primary-key order;
                    # movement lines are rebuilt in the clerk's submitted order below.
                    .order_by(InventoryToolAsset.id)
                    .with_for_update()
                ).all()
                if len(tool_assets) != len(issue_line.tool_asset_ids):
                    raise HTTPException(status_code=422, detail="One or more selected tool assets do not exist in this company.")
                # SQL IN does not preserve the caller's selection order. Rebuild
                # the list in that order so issue movement line numbers retain
                # the exact asset-to-line mapping supplied by the storekeeper.
                assets_by_id = {asset.id: asset for asset in tool_assets}
                ordered_tool_assets = [
                    assets_by_id[asset_id] for asset_id in issue_line.tool_asset_ids
                ]
                for asset in ordered_tool_assets:
                    if (
                        asset.item_id != item.id
                        or asset.status != "in_stock"
                        or asset.current_location_id != payload.location_id
                        or asset.stock_condition != "available"
                    ):
                        raise HTTPException(status_code=409, detail="Every selected tool must be an available registered asset of this item at the issue location.")
                    db.add(InventoryStockTransactionLine(
                        company_id=company_id,
                        transaction_id=transaction.id,
                        line_number=movement_line_number,
                        item_id=request_line.item_id,
                        movement_type="issue",
                        from_location_id=payload.location_id,
                        quantity=Decimal("1"),
                        unit=request_line.unit,
                        stock_condition="available",
                        from_container_state=request_line.container_state,
                        stock_request_line_id=request_line.id,
                        reservation_id=reservation.id if reservation is not None else None,
                        tool_asset_id=asset.id,
                    ))
                    movement_line_number += 1
            else:
                if issue_line.tool_asset_ids:
                    raise HTTPException(status_code=422, detail="Tool asset IDs may only be supplied for items configured for individual-asset tracking.")
                db.add(InventoryStockTransactionLine(
                    company_id=company_id,
                    transaction_id=transaction.id,
                    line_number=movement_line_number,
                    item_id=request_line.item_id,
                    movement_type="issue",
                    from_location_id=payload.location_id,
                    quantity=issue_line.quantity,
                    unit=request_line.unit,
                    stock_condition="available",
                    from_container_state=request_line.container_state,
                    stock_request_line_id=request_line.id,
                    reservation_id=reservation.id if reservation is not None else None,
                ))
                movement_line_number += 1
            if reservation is not None:
                issued_reservation_ids.append(reservation.id)

        db.flush()
        transaction.status = "posted"
        transaction.posted_at = now
        transaction.posted_by_user_id = auth.user.id
        db.flush()

        fulfilled_reservations = []
        for reservation_id in issued_reservation_ids:
            reservation = db.scalar(
                select(InventoryStockReservation)
                .where(
                    InventoryStockReservation.id == reservation_id,
                    InventoryStockReservation.company_id == company_id,
                )
                .with_for_update()
            )
            reservation_outstanding = db.execute(
                text("""
                    SELECT quantity_outstanding
                    FROM inventory_stock_reservation_fulfilment
                    WHERE company_id=:company_id AND reservation_id=:reservation_id
                """),
                {"company_id": company_id, "reservation_id": reservation_id},
            ).scalar_one()
            if reservation_outstanding == 0 and reservation.status == "active":
                reservation.status = "fulfilled"
                db.flush()
                fulfilled_reservations.append(reservation)

        remaining_request_quantity = db.execute(
            text("""
                SELECT coalesce(sum(quantity_outstanding), 0)
                FROM inventory_stock_request_fulfilment
                WHERE company_id=:company_id AND request_id=:request_id
            """),
            {"company_id": company_id, "request_id": stock_request.id},
        ).scalar_one()
        if remaining_request_quantity == 0:
            stock_request.status = "fulfilled"
            db.flush()

        issue = InventoryStockIssue(
            id=issue_id,
            company_id=company_id,
            issue_code=payload.issue_code,
            request_id=stock_request.id,
            location_id=payload.location_id,
            issued_at=payload.issued_at,
            issued_to_employee_id=payload.issued_to_employee_id,
            stock_transaction_id=transaction.id,
            status="posted",
            notes=payload.notes,
            created_by_user_id=auth.user.id,
            issued_by_user_id=auth.user.id,
        )
        db.add(issue)
        db.flush()
        record_inventory_stock_transaction_sync_event(
            db, transaction=transaction, actor_user_id=auth.user.id
        )
        for reservation in fulfilled_reservations:
            record_inventory_stock_reservation_sync_event(
                db, reservation=reservation, operation_type="update",
                actor_user_id=auth.user.id, changed_fields={"status", "updated_at"},
            )
        issue_tool_events = db.scalars(
            select(InventoryToolEvent).where(
                InventoryToolEvent.company_id == company_id,
                InventoryToolEvent.stock_transaction_line_id.in_(
                    select(InventoryStockTransactionLine.id).where(
                        InventoryStockTransactionLine.company_id == company_id,
                        InventoryStockTransactionLine.transaction_id == transaction.id,
                        InventoryStockTransactionLine.tool_asset_id.is_not(None),
                    )
                ),
            ).order_by(InventoryToolEvent.id)
        ).all()
        for tool_event in issue_tool_events:
            record_inventory_tool_event_sync_events(db, event=tool_event)
        if stock_request.status == "fulfilled":
            record_inventory_stock_request_sync_event(
                db, stock_request=stock_request, operation_type="update",
                actor_user_id=auth.user.id, changed_fields={"status"},
            )
        record_inventory_stock_issue_sync_event(
            db, issue=issue, operation_type="create", actor_user_id=auth.user.id
        )
        _audit(
            db, auth, request, company_id, "inventory.stock_issued",
            "inventory_stock_issue", issue.id,
            {
                "issue_code": issue.issue_code,
                "request_id": str(stock_request.id),
                "location_id": str(location.id),
                "issued_to_employee_id": str(issue.issued_to_employee_id),
                "stock_transaction_id": str(transaction.id),
                "line_count": movement_line_number - 1,
            },
        )
        db.commit()
        db.refresh(issue)
        return issue
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stock issue conflicts with the request, available stock or an existing issue code.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/stock-issues/{issue_id}/acknowledge",
    response_model=InventoryStockIssueRead,
)
def acknowledge_inventory_stock_issue(
    company_id: UUID,
    issue_id: UUID,
    payload: InventoryStockIssueAcknowledge,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    issue = db.scalar(
        select(InventoryStockIssue)
        .where(
            InventoryStockIssue.id == issue_id,
            InventoryStockIssue.company_id == company_id,
        )
        .with_for_update()
    )
    if issue is None:
        raise HTTPException(status_code=404, detail="Stock issue not found.")
    stock_request = db.scalar(select(InventoryStockRequest).where(
        InventoryStockRequest.id == issue.request_id,
        InventoryStockRequest.company_id == company_id,
    ))
    if stock_request is None:
        raise HTTPException(status_code=404, detail="Stock request not found.")
    _require_inventory_request_permission(
        db, auth, company_id, stock_request, "inventory.issues.acknowledge"
    )
    if issue.issued_by_user_id == auth.user.id:
        raise HTTPException(status_code=403, detail="The user who physically issued stock cannot acknowledge receipt of that same issue.")
    if issue.status != "posted":
        raise HTTPException(status_code=409, detail="Only an unacknowledged posted issue can be acknowledged.")
    issue.status = "acknowledged"
    issue.acknowledged_at = datetime.now(timezone.utc)
    issue.acknowledged_by_user_id = auth.user.id
    issue.acknowledgement_notes = (
        payload.acknowledgement_notes.strip()
        if payload.acknowledgement_notes else None
    )
    try:
        db.flush()
        record_inventory_stock_issue_sync_event(
            db, issue=issue, operation_type="update", actor_user_id=auth.user.id,
            changed_fields={"status", "acknowledged_at", "updated_at"},
        )
        _audit(
            db, auth, request, company_id, "inventory.stock_issue_acknowledged",
            "inventory_stock_issue", issue.id,
            {"issue_code": issue.issue_code, "stock_transaction_id": str(issue.stock_transaction_id)},
        )
        db.commit()
        db.refresh(issue)
        return issue
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stock issue acknowledgement conflicts with its current state.") from exc
    except Exception:
        db.rollback()
        raise


@router.get(
    "/companies/{company_id}/inventory/stock-reservations",
    response_model=list[InventoryStockReservationRead],
)
def list_inventory_stock_reservations(
    company_id: UUID,
    request_line_id: UUID | None = None,
    location_id: UUID | None = None,
    status_filter: str | None = Query(default=None, alias="status", pattern="^(active|fulfilled|released|cancelled)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    if location_id is not None:
        requested_location = db.scalar(select(InventoryLocation).where(
            InventoryLocation.id == location_id,
            InventoryLocation.company_id == company_id,
        ))
        if requested_location is None:
            raise HTTPException(status_code=404, detail="Inventory location not found.")
        _require_inventory_location_permission(db, auth, company_id, requested_location, "inventory.reservations.read")
    statement = select(InventoryStockReservation).where(
        InventoryStockReservation.company_id == company_id
    )
    if request_line_id is not None:
        statement = statement.where(InventoryStockReservation.request_line_id == request_line_id)
    if location_id is not None:
        statement = statement.where(InventoryStockReservation.location_id == location_id)
    if status_filter:
        statement = statement.where(InventoryStockReservation.status == status_filter)
    statement = statement.order_by(InventoryStockReservation.reserved_at.desc(), InventoryStockReservation.id)
    return _filter_inventory_records_by_location(
        db, auth, company_id, statement, InventoryStockReservation.location_id,
        "inventory.reservations.read", limit, offset,
    )


@router.post(
    "/companies/{company_id}/inventory/stock-reservations",
    response_model=InventoryStockReservationRead,
    status_code=201,
)
def create_inventory_stock_reservation(
    company_id: UUID,
    payload: InventoryStockReservationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    # Keep parent/child row locks in the same order as issue and approval:
    # lock the request header first, then its line. The join identifies the
    # parent without first taking a lock on the child row.
    stock_request = db.scalar(
        select(InventoryStockRequest)
        .join(
            InventoryStockRequestLine,
            and_(
                InventoryStockRequestLine.request_id == InventoryStockRequest.id,
                InventoryStockRequestLine.company_id == InventoryStockRequest.company_id,
            ),
        )
        .where(
            InventoryStockRequestLine.id == payload.request_line_id,
            InventoryStockRequest.company_id == company_id,
        )
        .with_for_update(of=InventoryStockRequest)
    )
    if stock_request is None:
        raise HTTPException(status_code=404, detail="Stock request or line not found.")
    request_line = db.scalar(
        select(InventoryStockRequestLine)
        .where(
            InventoryStockRequestLine.id == payload.request_line_id,
            InventoryStockRequestLine.company_id == company_id,
        )
        .with_for_update()
    )
    if request_line is None:
        raise HTTPException(status_code=404, detail="Stock request line not found.")
    if request_line.request_id != stock_request.id:
        raise HTTPException(status_code=409, detail="Stock request line changed while being reserved. Retry the operation.")
    if stock_request.status not in ("approved", "partially_approved"):
        raise HTTPException(status_code=409, detail="Only an approved stock request can have stock reserved.")
    if request_line.quantity_approved is None or request_line.quantity_approved <= 0:
        raise HTTPException(status_code=409, detail="The request line has no approved quantity.")
    if payload.unit.lower() != request_line.unit.lower():
        raise HTTPException(status_code=422, detail="Reservation unit must match the approved request line.")
    if payload.container_state != request_line.container_state:
        raise HTTPException(status_code=422, detail="Reservation container state must match the approved request line.")

    location = db.scalar(
        select(InventoryLocation).where(
            InventoryLocation.id == payload.location_id,
            InventoryLocation.company_id == company_id,
            InventoryLocation.is_active.is_(True),
        )
    )
    if location is None:
        raise HTTPException(status_code=404, detail="Active stock location not found.")
    _require_inventory_location_permission(
        db, auth, company_id, location, "inventory.reservations.create"
    )

    reservation = InventoryStockReservation(
        company_id=company_id,
        reservation_code=payload.reservation_code,
        request_line_id=request_line.id,
        item_id=request_line.item_id,
        location_id=location.id,
        project_id=stock_request.project_id,
        quantity_reserved=payload.quantity_reserved,
        unit=request_line.unit,
        stock_condition="available",
        container_state=request_line.container_state,
        status="active",
        reserved_at=payload.reserved_at,
        created_by_user_id=auth.user.id,
    )
    db.add(reservation)
    try:
        db.flush()
        record_inventory_stock_reservation_sync_event(
            db, reservation=reservation, operation_type="create",
            actor_user_id=auth.user.id,
        )
        _audit(
            db, auth, request, company_id, "inventory.stock_reserved",
            "inventory_stock_reservation", reservation.id,
            {
                "reservation_code": reservation.reservation_code,
                "request_id": str(stock_request.id),
                "request_line_id": str(request_line.id),
                "item_id": str(request_line.item_id),
                "location_id": str(location.id),
                "quantity_reserved": str(reservation.quantity_reserved),
            },
        )
        db.commit()
        db.refresh(reservation)
        return reservation
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Reservation exceeds available stock or approved request quantity, duplicates an active reservation, or conflicts with its request/location.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/stock-reservations/{reservation_id}/release",
    response_model=InventoryStockReservationRead,
)
def release_inventory_stock_reservation(
    company_id: UUID,
    reservation_id: UUID,
    payload: InventoryStockReservationRelease,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    reservation = db.scalar(
        select(InventoryStockReservation)
        .where(
            InventoryStockReservation.id == reservation_id,
            InventoryStockReservation.company_id == company_id,
        )
        .with_for_update()
    )
    if reservation is None:
        raise HTTPException(status_code=404, detail="Stock reservation not found.")
    location = db.scalar(
        select(InventoryLocation).where(
            InventoryLocation.id == reservation.location_id,
            InventoryLocation.company_id == company_id,
        )
    )
    if location is None:
        raise HTTPException(status_code=404, detail="Reservation location not found.")
    _require_inventory_location_permission(
        db, auth, company_id, location, "inventory.reservations.release"
    )
    if reservation.status != "active":
        raise HTTPException(status_code=409, detail="Only an active stock reservation can be released.")
    reservation.status = "released"
    reservation.released_at = datetime.now(timezone.utc)
    reservation.released_by_user_id = auth.user.id
    reservation.release_reason = payload.release_reason
    try:
        db.flush()
        record_inventory_stock_reservation_sync_event(
            db, reservation=reservation, operation_type="update",
            actor_user_id=auth.user.id,
            changed_fields={"status", "released_at", "updated_at"},
        )
        _audit(
            db, auth, request, company_id, "inventory.stock_reservation_released",
            "inventory_stock_reservation", reservation.id,
            {
                "reservation_code": reservation.reservation_code,
                "request_line_id": str(reservation.request_line_id),
                "location_id": str(reservation.location_id),
                "release_reason": reservation.release_reason,
            },
        )
        db.commit()
        db.refresh(reservation)
        return reservation
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Reservation release conflicts with its current fulfilment state.") from exc
    except Exception:
        db.rollback()
        raise


@router.get(
    "/companies/{company_id}/inventory/stock-returns",
    response_model=list[InventoryStockReturnRead],
)
def list_inventory_stock_returns(
    company_id: UUID,
    original_issue_id: UUID | None = None,
    status_filter: str | None = Query(default=None, alias="status", pattern="^(draft|posted|acknowledged)$"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    statement = select(InventoryStockReturn).where(
        InventoryStockReturn.company_id == company_id
    )
    if original_issue_id is not None:
        statement = statement.where(InventoryStockReturn.original_issue_id == original_issue_id)
    if status_filter:
        statement = statement.where(InventoryStockReturn.status == status_filter)
    statement = statement.order_by(InventoryStockReturn.returned_at.desc(), InventoryStockReturn.id)
    return _filter_inventory_records_by_location(
        db, auth, company_id, statement, InventoryStockReturn.location_id,
        "inventory.returns.read", limit, offset,
    )


@router.post(
    "/companies/{company_id}/inventory/stock-returns",
    response_model=InventoryStockReturnRead,
    status_code=201,
)
def create_inventory_stock_return(
    company_id: UUID,
    payload: InventoryStockReturnCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    original_issue = db.scalar(
        select(InventoryStockIssue).where(
            InventoryStockIssue.id == payload.original_issue_id,
            InventoryStockIssue.company_id == company_id,
        )
    )
    if original_issue is None:
        raise HTTPException(status_code=404, detail="Original stock issue not found.")
    if original_issue.status not in ("posted", "acknowledged"):
        raise HTTPException(status_code=409, detail="Only a posted stock issue can be returned.")
    original_request = db.scalar(select(InventoryStockRequest).where(
        InventoryStockRequest.id == original_issue.request_id,
        InventoryStockRequest.company_id == company_id,
    ))
    if original_request is not None and original_request.project_id is not None:
        db.execute(
            text("""
                SELECT pg_advisory_xact_lock(hashtextextended(
                    'inventory-tool-project:' || :company_id || ':' || :project_id, 0
                ))
            """),
            {"company_id": str(company_id), "project_id": str(original_request.project_id)},
        )

    location = db.scalar(
        select(InventoryLocation).where(
            InventoryLocation.id == payload.location_id,
            InventoryLocation.company_id == company_id,
            InventoryLocation.is_active.is_(True),
        )
    )
    if location is None:
        raise HTTPException(status_code=404, detail="Active return location not found.")
    _require_inventory_location_permission(
        db, auth, company_id, location, "inventory.returns.receive"
    )

    if payload.returned_by_employee_id == payload.received_by_employee_id:
        raise HTTPException(
            status_code=422,
            detail="The returning and receiving employees must be different people.",
        )
    requested_issue_line_ids = [
        line.original_issue_transaction_line_id for line in payload.lines
    ]
    if len(set(requested_issue_line_ids)) != len(requested_issue_line_ids):
        raise HTTPException(
            status_code=422,
            detail="Each original issue movement may only be returned once per return document.",
        )
    original_issue_lines = db.scalars(
        select(InventoryStockTransactionLine)
        .where(
            InventoryStockTransactionLine.id.in_(requested_issue_line_ids),
            InventoryStockTransactionLine.transaction_id == original_issue.stock_transaction_id,
            InventoryStockTransactionLine.company_id == company_id,
            InventoryStockTransactionLine.movement_type == "issue",
        )
        .order_by(InventoryStockTransactionLine.id)
        .with_for_update()
    ).all()
    original_lines_by_id = {line.id: line for line in original_issue_lines}
    if len(original_lines_by_id) != len(requested_issue_line_ids):
        raise HTTPException(
            status_code=422,
            detail="Every return line must refer to a distinct issue movement on the selected original issue.",
        )

    # Lock original issue lines before employee rows. Machinery fuel attribution
    # follows the same stock-line-then-employee order, avoiding a cross-workflow
    # deadlock when a fuel issue is returned while its usage is being recorded.
    _require_inventory_employees_on_date(
        db,
        company_id,
        [payload.returned_by_employee_id, payload.received_by_employee_id],
        payload.returned_at.date(),
        detail="Returning and receiving employees must both be employed on the stock return date.",
    )

    return_id = uuid4()
    transaction = InventoryStockTransaction(
        company_id=company_id,
        transaction_code=f"RET-{return_id.hex[:24].upper()}",
        transaction_type="return",
        status="draft",
        occurred_at=payload.returned_at,
        source_reference=payload.return_code,
        notes=payload.notes,
        created_by_user_id=auth.user.id,
    )
    db.add(transaction)
    try:
        db.flush()
        stock_return = InventoryStockReturn(
            id=return_id,
            company_id=company_id,
            return_code=payload.return_code,
            original_issue_id=original_issue.id,
            location_id=location.id,
            returned_by_employee_id=payload.returned_by_employee_id,
            received_by_employee_id=payload.received_by_employee_id,
            returned_at=payload.returned_at,
            stock_transaction_id=transaction.id,
            status="draft",
            notes=payload.notes,
            created_by_user_id=auth.user.id,
            received_by_user_id=auth.user.id,
        )
        db.add(stock_return)
        db.flush()

        condition_map = {
            "usable": "available",
            "damaged": "damaged",
            "incomplete": "quarantined",
            "requires_inspection": "quarantined",
            "unusable": "damaged",
        }
        for index, return_line_payload in enumerate(payload.lines, start=1):
            original_line = original_lines_by_id.get(
                return_line_payload.original_issue_transaction_line_id
            )
            if original_line is None:
                raise HTTPException(
                    status_code=422,
                    detail="Every return line must refer to an issue movement on the selected original issue.",
                )
            if return_line_payload.unit.lower() != original_line.unit.lower():
                raise HTTPException(status_code=422, detail="Return unit must match the original issue movement.")

            outstanding = db.execute(
                text("""
                    SELECT l.quantity - coalesce((
                        SELECT sum(rl.quantity_returned)
                        FROM inventory_stock_return_lines rl
                        JOIN inventory_stock_returns r
                          ON r.id=rl.return_id AND r.company_id=rl.company_id
                        JOIN inventory_stock_transactions rt
                          ON rt.id=r.stock_transaction_id AND rt.company_id=r.company_id
                        WHERE rl.original_issue_transaction_line_id=l.id
                          AND rl.company_id=l.company_id
                          AND r.status IN ('posted','acknowledged') AND rt.status='posted'
                    ), 0)
                    FROM inventory_stock_transaction_lines l
                    WHERE l.id=:issue_line_id
                      AND l.transaction_id=:issue_transaction_id
                      AND l.company_id=:company_id
                """),
                {
                    "issue_line_id": original_line.id,
                    "issue_transaction_id": original_issue.stock_transaction_id,
                    "company_id": company_id,
                },
            ).scalar_one()
            item = db.scalar(
                select(InventoryItem).where(
                    InventoryItem.id == original_line.item_id,
                    InventoryItem.company_id == company_id,
                )
            )
            if item is None:
                raise HTTPException(status_code=404, detail="Inventory item on the original issue no longer exists.")
            if item.stock_method == "individual_asset":
                if original_line.tool_asset_id is None:
                    raise HTTPException(status_code=409, detail="The original individual-asset issue has no registered tool identity and cannot be returned through an anonymous quantity workflow.")
                if return_line_payload.quantity_returned != Decimal("1"):
                    raise HTTPException(status_code=422, detail="An individually tracked tool must be returned as one complete asset.")
            elif original_line.tool_asset_id is not None:
                raise HTTPException(status_code=409, detail="The original issue line has an unexpected tool identity for this stock method.")
            if return_line_payload.quantity_returned > outstanding:
                raise HTTPException(status_code=409, detail="Return quantity exceeds the quantity still outstanding from the original issue.")

            return_line_id = uuid4()
            stock_condition = condition_map[return_line_payload.return_condition]
            return_line = InventoryStockReturnLine(
                id=return_line_id,
                company_id=company_id,
                return_id=stock_return.id,
                original_issue_transaction_line_id=original_line.id,
                item_id=original_line.item_id,
                quantity_returned=return_line_payload.quantity_returned,
                unit=original_line.unit,
                return_condition=return_line_payload.return_condition,
                stock_condition=stock_condition,
                container_state=return_line_payload.container_state,
                notes=return_line_payload.notes,
            )
            db.add(return_line)
            db.flush()
            db.add(InventoryStockTransactionLine(
                company_id=company_id,
                transaction_id=transaction.id,
                line_number=index,
                item_id=original_line.item_id,
                movement_type="return",
                to_location_id=location.id,
                quantity=return_line.quantity_returned,
                unit=return_line.unit,
                stock_condition=stock_condition,
                to_container_state=return_line.container_state,
                return_line_id=return_line.id,
                tool_asset_id=original_line.tool_asset_id,
            ))

        db.flush()
        record_inventory_stock_return_sync_event(
            db, stock_return=stock_return, operation_type="create",
            actor_user_id=auth.user.id,
        )
        _audit(
            db, auth, request, company_id, "inventory.stock_return_created",
            "inventory_stock_return", stock_return.id,
            {
                "return_code": stock_return.return_code,
                "original_issue_id": str(original_issue.id),
                "location_id": str(location.id),
                "returned_by_employee_id": str(stock_return.returned_by_employee_id),
                "received_by_employee_id": str(stock_return.received_by_employee_id),
                "line_count": len(payload.lines),
            },
        )
        db.commit()
        db.refresh(stock_return)
        return stock_return
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Return exceeds the unreturned original issue quantity or conflicts with its original issue, condition or location.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/stock-returns/{return_id}/post",
    response_model=InventoryStockReturnRead,
)
def post_inventory_stock_return(
    company_id: UUID,
    return_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    stock_return = db.scalar(
        select(InventoryStockReturn)
        .where(
            InventoryStockReturn.id == return_id,
            InventoryStockReturn.company_id == company_id,
        )
        .with_for_update()
    )
    if stock_return is None:
        raise HTTPException(status_code=404, detail="Stock return not found.")
    location = db.scalar(
        select(InventoryLocation).where(
            InventoryLocation.id == stock_return.location_id,
            InventoryLocation.company_id == company_id,
        )
    )
    if location is None:
        raise HTTPException(status_code=404, detail="Stock return location not found.")
    _require_inventory_location_permission(
        db, auth, company_id, location, "inventory.returns.receive"
    )
    if stock_return.status != "draft":
        raise HTTPException(status_code=409, detail="Only a draft stock return can be posted.")

    transaction = db.scalar(
        select(InventoryStockTransaction)
        .where(
            InventoryStockTransaction.id == stock_return.stock_transaction_id,
            InventoryStockTransaction.company_id == company_id,
        )
        .with_for_update()
    )
    if transaction is None or transaction.status != "draft" or transaction.transaction_type != "return":
        raise HTTPException(status_code=409, detail="The linked draft return transaction is missing or invalid.")

    now = datetime.now(timezone.utc)
    try:
        transaction.status = "posted"
        transaction.posted_at = now
        transaction.posted_by_user_id = auth.user.id
        db.flush()
        stock_return.status = "posted"
        stock_return.posted_at = now
        stock_return.posted_by_user_id = auth.user.id
        db.flush()
        record_inventory_stock_transaction_sync_event(
            db, transaction=transaction, actor_user_id=auth.user.id
        )
        return_tool_events = db.scalars(
            select(InventoryToolEvent).where(
                InventoryToolEvent.company_id == company_id,
                InventoryToolEvent.stock_transaction_line_id.in_(
                    select(InventoryStockTransactionLine.id).where(
                        InventoryStockTransactionLine.company_id == company_id,
                        InventoryStockTransactionLine.transaction_id == transaction.id,
                        InventoryStockTransactionLine.tool_asset_id.is_not(None),
                    )
                ),
            ).order_by(InventoryToolEvent.id)
        ).all()
        for tool_event in return_tool_events:
            record_inventory_tool_event_sync_events(db, event=tool_event)
        record_inventory_stock_return_sync_event(
            db, stock_return=stock_return, operation_type="update",
            actor_user_id=auth.user.id,
            changed_fields={"status", "posted_at", "updated_at"},
        )
        _audit(
            db, auth, request, company_id, "inventory.stock_return_posted",
            "inventory_stock_return", stock_return.id,
            {
                "return_code": stock_return.return_code,
                "original_issue_id": str(stock_return.original_issue_id),
                "stock_transaction_id": str(transaction.id),
                "line_count": db.scalar(select(func.count()).select_from(InventoryStockReturnLine).where(
                    InventoryStockReturnLine.company_id == company_id,
                    InventoryStockReturnLine.return_id == stock_return.id,
                )),
            },
        )
        db.commit()
        db.refresh(stock_return)
        return stock_return
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stock return cannot be posted because its issue quantity, condition or linked transaction is invalid.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/stock-returns/{return_id}/acknowledge",
    response_model=InventoryStockReturnRead,
)
def acknowledge_inventory_stock_return(
    company_id: UUID,
    return_id: UUID,
    payload: InventoryStockReturnAcknowledge,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    stock_return = db.scalar(
        select(InventoryStockReturn)
        .where(
            InventoryStockReturn.id == return_id,
            InventoryStockReturn.company_id == company_id,
        )
        .with_for_update()
    )
    if stock_return is None:
        raise HTTPException(status_code=404, detail="Stock return not found.")
    if stock_return.status != "posted":
        raise HTTPException(status_code=409, detail="Only a posted stock return can be acknowledged.")
    if auth.user.id in (stock_return.received_by_user_id, stock_return.posted_by_user_id):
        raise HTTPException(status_code=403, detail="The user who received or posted a stock return cannot acknowledge it.")
    original_issue = db.scalar(
        select(InventoryStockIssue).where(
            InventoryStockIssue.id == stock_return.original_issue_id,
            InventoryStockIssue.company_id == company_id,
        )
    )
    if original_issue is None:
        raise HTTPException(status_code=404, detail="Original stock issue not found.")
    stock_request = db.scalar(
        select(InventoryStockRequest).where(
            InventoryStockRequest.id == original_issue.request_id,
            InventoryStockRequest.company_id == company_id,
        )
    )
    if stock_request is None:
        raise HTTPException(status_code=404, detail="Original stock request not found.")
    if stock_request.project_id is not None:
        _require_inventory_request_permission(
            db, auth, company_id, stock_request, "inventory.returns.acknowledge"
        )
    else:
        location = db.scalar(
            select(InventoryLocation).where(
                InventoryLocation.id == stock_return.location_id,
                InventoryLocation.company_id == company_id,
            )
        )
        if location is None:
            raise HTTPException(status_code=404, detail="Stock return location not found.")
        _require_inventory_location_permission(
            db, auth, company_id, location, "inventory.returns.acknowledge"
        )

    stock_return.status = "acknowledged"
    stock_return.acknowledged_at = datetime.now(timezone.utc)
    stock_return.acknowledged_by_user_id = auth.user.id
    stock_return.acknowledgement_notes = payload.acknowledgement_notes.strip() if payload.acknowledgement_notes else None
    try:
        db.flush()
        record_inventory_stock_return_sync_event(
            db, stock_return=stock_return, operation_type="update",
            actor_user_id=auth.user.id,
            changed_fields={"status", "acknowledged_at", "updated_at"},
        )
        _audit(
            db, auth, request, company_id, "inventory.stock_return_acknowledged",
            "inventory_stock_return", stock_return.id,
            {
                "return_code": stock_return.return_code,
                "original_issue_id": str(stock_return.original_issue_id),
                "acknowledgement_notes": stock_return.acknowledgement_notes,
            },
        )
        db.commit()
        db.refresh(stock_return)
        return stock_return
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Return acknowledgement conflicts with its lifecycle or independent-review requirements.") from exc
    except Exception:
        db.rollback()
        raise


@router.get(
    "/companies/{company_id}/inventory/transfers",
    response_model=list[InventoryStockTransferRead],
)
def list_inventory_stock_transfers(
    company_id: UUID,
    status_filter: str | None = Query(default=None, alias="status", pattern="^(draft|in_transit|partially_received|received|closed_with_discrepancy|cancelled)$"),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    membership_id = db.scalar(select(CompanyMembership.id).where(
        CompanyMembership.user_id == auth.user.id,
        CompanyMembership.company_id == company_id,
        CompanyMembership.is_active.is_(True),
    ))
    if membership_id is None:
        raise HTTPException(status_code=404, detail="Company not found.")
    statement = select(InventoryStockTransfer).where(
        InventoryStockTransfer.company_id == company_id
    )
    if status_filter:
        statement = statement.where(InventoryStockTransfer.status == status_filter)
    transfers = db.scalars(
        statement.order_by(InventoryStockTransfer.created_at.desc(), InventoryStockTransfer.id)
    ).all()
    visible = []
    for transfer in transfers:
        source = db.get(InventoryLocation, transfer.source_location_id)
        destination = db.get(InventoryLocation, transfer.destination_location_id)
        if source is None or destination is None:
            continue
        try:
            _require_inventory_location_permission(db, auth, company_id, source, "inventory.transfers.read")
            _require_inventory_location_permission(db, auth, company_id, destination, "inventory.transfers.read")
        except HTTPException:
            continue
        visible.append(transfer)
    return visible


@router.get(
    "/companies/{company_id}/inventory/transfers/in-transit",
)
def list_inventory_stock_in_transit(
    company_id: UUID,
    transfer_id: UUID | None = None,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    membership_id = db.scalar(select(CompanyMembership.id).where(
        CompanyMembership.user_id == auth.user.id,
        CompanyMembership.company_id == company_id,
        CompanyMembership.is_active.is_(True),
    ))
    if membership_id is None:
        raise HTTPException(status_code=404, detail="Company not found.")
    rows = db.execute(text("""
        WITH received AS (
            SELECT rl.company_id, rl.transfer_line_id, sum(rl.quantity_received) AS quantity_received
              FROM inventory_stock_transfer_receipt_lines rl
              JOIN inventory_stock_transfer_receipts r
                ON r.id=rl.receipt_id AND r.company_id=rl.company_id
             WHERE r.status='posted'
             GROUP BY rl.company_id, rl.transfer_line_id
        ), closed_losses AS (
            SELECT dl.company_id, dl.transfer_line_id, sum(dl.quantity_lost) AS quantity_closed_lost
              FROM inventory_stock_transfer_discrepancy_lines dl
              JOIN inventory_stock_transfer_discrepancies d
                ON d.id=dl.discrepancy_id AND d.company_id=dl.company_id
             WHERE d.status='posted'
             GROUP BY dl.company_id, dl.transfer_line_id
        )
        SELECT t.id AS transfer_id, t.transfer_code, t.status,
               t.source_location_id, src.location_code AS source_location_code,
               src.name AS source_location_name,
               t.destination_location_id, dst.location_code AS destination_location_code,
               dst.name AS destination_location_name,
               tl.id AS transfer_line_id, tl.item_id, i.item_code, i.name AS item_name,
               tl.unit, tl.stock_condition, tl.container_state,
               tl.quantity_dispatched,
               coalesce(r.quantity_received,0) AS quantity_received,
               coalesce(l.quantity_closed_lost,0) AS quantity_closed_lost,
               tl.quantity_dispatched-coalesce(r.quantity_received,0)-coalesce(l.quantity_closed_lost,0) AS quantity_in_transit
          FROM inventory_stock_transfers t
          JOIN inventory_stock_transfer_lines tl ON tl.transfer_id=t.id AND tl.company_id=t.company_id
          JOIN inventory_items i ON i.id=tl.item_id AND i.company_id=tl.company_id
          JOIN inventory_locations src ON src.id=t.source_location_id AND src.company_id=t.company_id
          JOIN inventory_locations dst ON dst.id=t.destination_location_id AND dst.company_id=t.company_id
          LEFT JOIN received r ON r.transfer_line_id=tl.id AND r.company_id=tl.company_id
          LEFT JOIN closed_losses l ON l.transfer_line_id=tl.id AND l.company_id=tl.company_id
         WHERE t.company_id=:company_id
           AND t.status IN ('in_transit','partially_received')
           AND (CAST(:transfer_id AS uuid) IS NULL OR t.id=CAST(:transfer_id AS uuid))
           AND tl.quantity_dispatched-coalesce(r.quantity_received,0)-coalesce(l.quantity_closed_lost,0)>0
         ORDER BY t.transfer_code, tl.line_number
    """), {"company_id": company_id, "transfer_id": transfer_id}).mappings().all()
    visible = []
    for row in rows:
        source = db.get(InventoryLocation, row["source_location_id"])
        destination = db.get(InventoryLocation, row["destination_location_id"])
        if source is None or destination is None:
            continue
        try:
            _require_inventory_location_permission(db, auth, company_id, source, "inventory.transfers.read")
            _require_inventory_location_permission(db, auth, company_id, destination, "inventory.transfers.read")
        except HTTPException:
            continue
        visible.append(dict(row))
    return visible


@router.get(
    "/companies/{company_id}/inventory/transfers/{transfer_id}/lines",
    response_model=list[InventoryStockTransferLineRead],
)
def list_inventory_stock_transfer_lines(
    company_id: UUID,
    transfer_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    membership_id = db.scalar(select(CompanyMembership.id).where(
        CompanyMembership.user_id == auth.user.id,
        CompanyMembership.company_id == company_id,
        CompanyMembership.is_active.is_(True),
    ))
    if membership_id is None:
        raise HTTPException(status_code=404, detail="Company not found.")
    transfer = db.scalar(select(InventoryStockTransfer).where(
        InventoryStockTransfer.id == transfer_id,
        InventoryStockTransfer.company_id == company_id,
    ))
    if transfer is None:
        raise HTTPException(status_code=404, detail="Stock transfer not found.")
    source = db.get(InventoryLocation, transfer.source_location_id)
    destination = db.get(InventoryLocation, transfer.destination_location_id)
    if source is None or destination is None:
        raise HTTPException(status_code=404, detail="Stock transfer locations not found.")
    _require_inventory_location_permission(db, auth, company_id, source, "inventory.transfers.read")
    _require_inventory_location_permission(db, auth, company_id, destination, "inventory.transfers.read")
    return db.scalars(select(InventoryStockTransferLine).where(
        InventoryStockTransferLine.company_id == company_id,
        InventoryStockTransferLine.transfer_id == transfer_id,
    ).order_by(InventoryStockTransferLine.line_number)).all()


@router.get(
    "/companies/{company_id}/inventory/transfers/{transfer_id}/receipts",
    response_model=list[InventoryStockTransferReceiptRead],
)
def list_inventory_stock_transfer_receipts(
    company_id: UUID,
    transfer_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    membership_id = db.scalar(select(CompanyMembership.id).where(
        CompanyMembership.user_id == auth.user.id,
        CompanyMembership.company_id == company_id,
        CompanyMembership.is_active.is_(True),
    ))
    if membership_id is None:
        raise HTTPException(status_code=404, detail="Company not found.")
    transfer = db.scalar(select(InventoryStockTransfer).where(
        InventoryStockTransfer.id == transfer_id,
        InventoryStockTransfer.company_id == company_id,
    ))
    if transfer is None:
        raise HTTPException(status_code=404, detail="Stock transfer not found.")
    source = db.get(InventoryLocation, transfer.source_location_id)
    destination = db.get(InventoryLocation, transfer.destination_location_id)
    if source is None or destination is None:
        raise HTTPException(status_code=404, detail="Stock transfer locations not found.")
    _require_inventory_location_permission(db, auth, company_id, source, "inventory.transfers.read")
    _require_inventory_location_permission(db, auth, company_id, destination, "inventory.transfers.read")
    return db.scalars(select(InventoryStockTransferReceipt).where(
        InventoryStockTransferReceipt.company_id == company_id,
        InventoryStockTransferReceipt.transfer_id == transfer_id,
    ).order_by(InventoryStockTransferReceipt.received_at, InventoryStockTransferReceipt.receipt_code)).all()


@router.get(
    "/companies/{company_id}/inventory/transfers/{transfer_id}/receipts/{receipt_id}/lines",
    response_model=list[InventoryStockTransferReceiptLineRead],
)
def list_inventory_stock_transfer_receipt_lines(
    company_id: UUID,
    transfer_id: UUID,
    receipt_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    membership_id = db.scalar(select(CompanyMembership.id).where(
        CompanyMembership.user_id == auth.user.id,
        CompanyMembership.company_id == company_id,
        CompanyMembership.is_active.is_(True),
    ))
    if membership_id is None:
        raise HTTPException(status_code=404, detail="Company not found.")
    transfer = db.scalar(select(InventoryStockTransfer).where(
        InventoryStockTransfer.id == transfer_id,
        InventoryStockTransfer.company_id == company_id,
    ))
    receipt = db.scalar(select(InventoryStockTransferReceipt).where(
        InventoryStockTransferReceipt.id == receipt_id,
        InventoryStockTransferReceipt.company_id == company_id,
        InventoryStockTransferReceipt.transfer_id == transfer_id,
    ))
    if transfer is None or receipt is None:
        raise HTTPException(status_code=404, detail="Stock transfer or receipt not found.")
    source = db.get(InventoryLocation, transfer.source_location_id)
    destination = db.get(InventoryLocation, transfer.destination_location_id)
    if source is None or destination is None:
        raise HTTPException(status_code=404, detail="Stock transfer locations not found.")
    _require_inventory_location_permission(db, auth, company_id, source, "inventory.transfers.read")
    _require_inventory_location_permission(db, auth, company_id, destination, "inventory.transfers.read")
    return db.scalars(select(InventoryStockTransferReceiptLine).where(
        InventoryStockTransferReceiptLine.company_id == company_id,
        InventoryStockTransferReceiptLine.receipt_id == receipt_id,
    ).order_by(InventoryStockTransferReceiptLine.transfer_line_id)).all()


@router.post(
    "/companies/{company_id}/inventory/transfers",
    response_model=InventoryStockTransferRead,
    status_code=201,
)
def create_inventory_stock_transfer(
    company_id: UUID,
    payload: InventoryStockTransferCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    source = db.scalar(select(InventoryLocation).where(
        InventoryLocation.id == payload.source_location_id,
        InventoryLocation.company_id == company_id,
        InventoryLocation.is_active.is_(True),
    ))
    destination = db.scalar(select(InventoryLocation).where(
        InventoryLocation.id == payload.destination_location_id,
        InventoryLocation.company_id == company_id,
        InventoryLocation.is_active.is_(True),
    ))
    if source is None or destination is None:
        raise HTTPException(status_code=404, detail="Both source and destination must be active locations in this company.")
    _require_inventory_location_permission(db, auth, company_id, source, "inventory.transfers.create")
    _require_inventory_location_permission(db, auth, company_id, destination, "inventory.transfers.create")

    transfer = InventoryStockTransfer(
        company_id=company_id,
        transfer_code=payload.transfer_code,
        source_location_id=source.id,
        destination_location_id=destination.id,
        requested_at=payload.requested_at,
        notes=payload.notes,
        created_by_user_id=auth.user.id,
        status="draft",
    )
    db.add(transfer)
    try:
        db.flush()
        for index, line in enumerate(payload.lines, start=1):
            item = db.scalar(select(InventoryItem).where(
                InventoryItem.id == line.item_id,
                InventoryItem.company_id == company_id,
                InventoryItem.is_active.is_(True),
            ))
            if item is None:
                raise HTTPException(status_code=404, detail="An active transfer item was not found.")
            if line.unit.lower() != item.base_unit:
                raise HTTPException(status_code=422, detail="Transfer line unit must match the item's base unit.")
            if item.stock_method == "full_empty_containers":
                if line.container_state is None or line.quantity_dispatched != line.quantity_dispatched.to_integral_value():
                    raise HTTPException(status_code=422, detail="Drum transfers require a full/empty state and whole drum quantities.")
            elif line.container_state is not None:
                raise HTTPException(status_code=422, detail="Container state is only valid for full/empty container items.")
            db.add(InventoryStockTransferLine(
                company_id=company_id,
                transfer_id=transfer.id,
                line_number=index,
                item_id=item.id,
                quantity_dispatched=line.quantity_dispatched,
                unit=item.base_unit,
                stock_condition=line.stock_condition,
                container_state=line.container_state,
                notes=line.notes,
            ))
        db.flush()
        record_inventory_stock_transfer_sync_event(
            db, transfer=transfer, operation_type="create", actor_user_id=auth.user.id,
        )
        _audit(db, auth, request, company_id, "inventory.stock_transfer_created",
               "inventory_stock_transfer", transfer.id,
               {"transfer_code": transfer.transfer_code,
                "source_location_id": str(source.id),
                "destination_location_id": str(destination.id),
                "line_count": len(payload.lines)})
        db.commit()
        db.refresh(transfer)
        return transfer
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Transfer code, item, unit, container state or location conflicts with inventory rules.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/transfers/{transfer_id}/dispatch",
    response_model=InventoryStockTransferRead,
)
def dispatch_inventory_stock_transfer(
    company_id: UUID,
    transfer_id: UUID,
    payload: InventoryStockTransferDispatch,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    transfer = db.scalar(select(InventoryStockTransfer).where(
        InventoryStockTransfer.id == transfer_id,
        InventoryStockTransfer.company_id == company_id,
    ).with_for_update())
    if transfer is None:
        raise HTTPException(status_code=404, detail="Stock transfer not found.")
    if transfer.status != "draft":
        raise HTTPException(status_code=409, detail="Only a draft transfer can be dispatched.")
    source = db.scalar(select(InventoryLocation).where(
        InventoryLocation.id == transfer.source_location_id,
        InventoryLocation.company_id == company_id,
    ))
    if source is None:
        raise HTTPException(status_code=409, detail="Transfer source location no longer exists.")
    _require_inventory_location_permission(db, auth, company_id, source, "inventory.transfers.dispatch")
    _require_inventory_employee_on_date(
        db, company_id, payload.dispatched_by_employee_id, payload.dispatched_at.date(),
        detail="The dispatching employee must be employed on the stock transfer dispatch date.",
    )

    lines = db.scalars(select(InventoryStockTransferLine).where(
        InventoryStockTransferLine.company_id == company_id,
        InventoryStockTransferLine.transfer_id == transfer.id,
    ).order_by(InventoryStockTransferLine.line_number).with_for_update()).all()
    if not lines:
        raise HTTPException(status_code=409, detail="A transfer without lines cannot be dispatched.")

    transaction = InventoryStockTransaction(
        company_id=company_id,
        transaction_code=f"TRD-{transfer.id.hex[:24].upper()}",
        transaction_type="issue",
        status="draft",
        occurred_at=payload.dispatched_at,
        source_reference=transfer.transfer_code,
        notes=transfer.notes,
        created_by_user_id=auth.user.id,
    )
    db.add(transaction)
    try:
        db.flush()
        for index, line in enumerate(lines, start=1):
            db.add(InventoryStockTransactionLine(
                company_id=company_id,
                transaction_id=transaction.id,
                line_number=index,
                item_id=line.item_id,
                movement_type="issue",
                from_location_id=transfer.source_location_id,
                quantity=line.quantity_dispatched,
                unit=line.unit,
                stock_condition=line.stock_condition,
                from_container_state=line.container_state,
                transfer_line_id=line.id,
            ))
        db.flush()
        transaction.status = "posted"
        transaction.posted_at = datetime.now(timezone.utc)
        transaction.posted_by_user_id = auth.user.id
        db.flush()
        transfer.status = "in_transit"
        transfer.dispatched_at = payload.dispatched_at
        transfer.dispatched_by_employee_id = payload.dispatched_by_employee_id
        transfer.dispatched_by_user_id = auth.user.id
        transfer.dispatch_transaction_id = transaction.id
        db.flush()
        record_inventory_stock_transaction_sync_event(
            db, transaction=transaction, actor_user_id=auth.user.id
        )
        record_inventory_stock_transfer_sync_event(
            db, transfer=transfer, operation_type="update", actor_user_id=auth.user.id,
            changed_fields={
                "status", "dispatched_at", "dispatched_by_employee_id",
                "dispatch_transaction_id", "updated_at",
            },
        )
        _audit(db, auth, request, company_id, "inventory.stock_transfer_dispatched",
               "inventory_stock_transfer", transfer.id,
               {"transfer_code": transfer.transfer_code,
                "dispatch_transaction_id": str(transaction.id),
                "line_count": len(lines)})
        db.commit()
        db.refresh(transfer)
        return transfer
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Transfer dispatch failed because source stock is insufficient or the transfer ledger does not match its draft lines.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/transfers/{transfer_id}/receive",
    response_model=InventoryStockTransferReceiptRead,
    status_code=201,
)
def receive_inventory_stock_transfer(
    company_id: UUID,
    transfer_id: UUID,
    payload: InventoryStockTransferReceiptCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    transfer = db.scalar(select(InventoryStockTransfer).where(
        InventoryStockTransfer.id == transfer_id,
        InventoryStockTransfer.company_id == company_id,
    ).with_for_update())
    if transfer is None:
        raise HTTPException(status_code=404, detail="Stock transfer not found.")
    if transfer.status not in ("in_transit", "partially_received"):
        raise HTTPException(status_code=409, detail="Only dispatched stock that remains in transit can be received.")
    destination = db.scalar(select(InventoryLocation).where(
        InventoryLocation.id == transfer.destination_location_id,
        InventoryLocation.company_id == company_id,
        InventoryLocation.is_active.is_(True),
    ))
    if destination is None:
        raise HTTPException(status_code=409, detail="Transfer destination is not active.")
    _require_inventory_location_permission(db, auth, company_id, destination, "inventory.transfers.receive")
    _require_inventory_employee_on_date(
        db, company_id, payload.received_by_employee_id, payload.received_at.date(),
        detail="The receiving employee must be employed on the stock transfer receipt date.",
    )

    receipt_id = uuid4()
    transaction = InventoryStockTransaction(
        company_id=company_id,
        transaction_code=f"TRR-{receipt_id.hex[:24].upper()}",
        transaction_type="receipt",
        status="draft",
        occurred_at=payload.received_at,
        source_reference=payload.receipt_code,
        notes=payload.notes,
        created_by_user_id=auth.user.id,
    )
    receipt = InventoryStockTransferReceipt(
        id=receipt_id,
        company_id=company_id,
        transfer_id=transfer.id,
        receipt_code=payload.receipt_code,
        received_at=payload.received_at,
        received_by_employee_id=payload.received_by_employee_id,
        stock_transaction_id=transaction.id if transaction.id else receipt_id,
        status="draft",
        created_by_user_id=auth.user.id,
        received_by_user_id=auth.user.id,
        notes=payload.notes,
    )
    db.add(transaction)
    try:
        db.flush()
        receipt.stock_transaction_id = transaction.id
        db.add(receipt)
        db.flush()
        for index, line_payload in enumerate(payload.lines, start=1):
            transfer_line = db.scalar(select(InventoryStockTransferLine).where(
                InventoryStockTransferLine.id == line_payload.transfer_line_id,
                InventoryStockTransferLine.company_id == company_id,
                InventoryStockTransferLine.transfer_id == transfer.id,
            ).with_for_update())
            if transfer_line is None:
                raise HTTPException(status_code=422, detail="Receipt line must refer to a line on this transfer.")
            already_received = db.execute(text("""
                SELECT coalesce(sum(rl.quantity_received),0)
                FROM inventory_stock_transfer_receipt_lines rl
                JOIN inventory_stock_transfer_receipts r
                  ON r.id=rl.receipt_id AND r.company_id=rl.company_id
                WHERE rl.transfer_line_id=:line_id AND rl.company_id=:company_id
                  AND r.status='posted'
            """), {"line_id": transfer_line.id, "company_id": company_id}).scalar_one()
            if already_received + line_payload.quantity_received > transfer_line.quantity_dispatched:
                raise HTTPException(status_code=409, detail="Received quantity exceeds the quantity dispatched on this transfer line.")
            if line_payload.container_state != transfer_line.container_state:
                raise HTTPException(status_code=422, detail="A transferred full/empty container must retain its recorded state during transit.")
            receipt_line = InventoryStockTransferReceiptLine(
                company_id=company_id,
                receipt_id=receipt.id,
                transfer_line_id=transfer_line.id,
                item_id=transfer_line.item_id,
                quantity_received=line_payload.quantity_received,
                stock_condition=line_payload.stock_condition,
                container_state=line_payload.container_state,
                notes=line_payload.notes,
            )
            db.add(receipt_line)
            db.flush()
            db.add(InventoryStockTransactionLine(
                company_id=company_id,
                transaction_id=transaction.id,
                line_number=index,
                item_id=transfer_line.item_id,
                movement_type="receipt",
                to_location_id=transfer.destination_location_id,
                quantity=line_payload.quantity_received,
                unit=transfer_line.unit,
                stock_condition=line_payload.stock_condition,
                to_container_state=line_payload.container_state,
                transfer_receipt_line_id=receipt_line.id,
            ))

        db.flush()
        transaction.status = "posted"
        transaction.posted_at = datetime.now(timezone.utc)
        transaction.posted_by_user_id = auth.user.id
        db.flush()
        receipt.status = "posted"
        receipt.posted_at = datetime.now(timezone.utc)
        receipt.posted_by_user_id = auth.user.id
        db.flush()
        received_total = db.execute(text("""
            SELECT coalesce(sum(rl.quantity_received),0)
            FROM inventory_stock_transfer_receipt_lines rl
            JOIN inventory_stock_transfer_receipts r
              ON r.id=rl.receipt_id AND r.company_id=rl.company_id
            WHERE r.transfer_id=:transfer_id AND r.company_id=:company_id
              AND r.status='posted'
        """), {"transfer_id": transfer.id, "company_id": company_id}).scalar_one()
        lost_total = db.execute(text("""
            SELECT coalesce(sum(dl.quantity_lost),0)
            FROM inventory_stock_transfer_discrepancy_lines dl
            JOIN inventory_stock_transfer_discrepancies d
              ON d.id=dl.discrepancy_id AND d.company_id=dl.company_id
            WHERE d.transfer_id=:transfer_id AND d.company_id=:company_id
              AND d.status='posted'
        """), {"transfer_id": transfer.id, "company_id": company_id}).scalar_one()
        dispatched_total = db.scalar(select(func.sum(InventoryStockTransferLine.quantity_dispatched)).where(
            InventoryStockTransferLine.company_id == company_id,
            InventoryStockTransferLine.transfer_id == transfer.id,
        ))
        remaining_total = dispatched_total - received_total - lost_total
        if remaining_total == 0:
            transfer.status = "closed_with_discrepancy" if lost_total > 0 else "received"
        else:
            transfer.status = "partially_received" if received_total > 0 else "in_transit"
        db.flush()
        record_inventory_stock_transaction_sync_event(
            db, transaction=transaction, actor_user_id=auth.user.id
        )
        record_inventory_stock_transfer_receipt_sync_event(
            db, receipt=receipt, actor_user_id=auth.user.id,
        )
        record_inventory_stock_transfer_sync_event(
            db, transfer=transfer, operation_type="update", actor_user_id=auth.user.id,
            changed_fields={"status", "updated_at"},
        )
        _audit(db, auth, request, company_id, "inventory.stock_transfer_received",
               "inventory_stock_transfer_receipt", receipt.id,
               {"transfer_id": str(transfer.id), "receipt_code": receipt.receipt_code,
                "stock_transaction_id": str(transaction.id),
                "line_count": len(payload.lines),
                "quantity_received_total": str(sum((line.quantity_received for line in payload.lines), Decimal("0")))})
        db.commit()
        db.refresh(receipt)
        return receipt
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Transfer receipt conflicts with the dispatched quantities, item, condition, container state or ledger rules.") from exc
    except Exception:
        db.rollback()
        raise


@router.get(
    "/companies/{company_id}/inventory/stock-counts",
    response_model=list[InventoryStockCountRead],
)
def list_inventory_stock_counts(
    company_id: UUID,
    location_id: UUID | None = None,
    status_filter: str | None = Query(default=None, alias="status", pattern="^(draft|reviewed|posted|cancelled)$"),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    membership_id = db.scalar(select(CompanyMembership.id).where(
        CompanyMembership.user_id == auth.user.id,
        CompanyMembership.company_id == company_id,
        CompanyMembership.is_active.is_(True),
    ))
    if membership_id is None:
        raise HTTPException(status_code=404, detail="Company not found.")
    statement = select(InventoryStockCount).where(
        InventoryStockCount.company_id == company_id
    )
    if location_id is not None:
        statement = statement.where(InventoryStockCount.location_id == location_id)
    if status_filter:
        statement = statement.where(InventoryStockCount.status == status_filter)
    counts = db.scalars(
        statement.order_by(InventoryStockCount.counted_at.desc(), InventoryStockCount.id)
    ).all()
    visible = []
    for count in counts:
        location = db.get(InventoryLocation, count.location_id)
        if location is None:
            continue
        try:
            _require_inventory_location_permission(db, auth, company_id, location, "inventory.counts.read")
        except HTTPException:
            continue
        visible.append(count)
    return visible


@router.get(
    "/companies/{company_id}/inventory/stock-counts/{count_id}/lines",
    response_model=list[InventoryStockCountLineRead],
)
def list_inventory_stock_count_lines(
    company_id: UUID,
    count_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    count = db.scalar(select(InventoryStockCount).where(
        InventoryStockCount.id == count_id,
        InventoryStockCount.company_id == company_id,
    ))
    if count is None:
        raise HTTPException(status_code=404, detail="Stock count not found.")
    location = db.get(InventoryLocation, count.location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Stock count location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.counts.read")
    lines = db.scalars(select(InventoryStockCountLine).where(
        InventoryStockCountLine.company_id == company_id,
        InventoryStockCountLine.count_id == count_id,
    ).order_by(InventoryStockCountLine.line_number)).all()
    return [
        {
            "id": line.id,
            "company_id": line.company_id,
            "count_id": line.count_id,
            "line_number": line.line_number,
            "item_id": line.item_id,
            "system_quantity": line.system_quantity,
            "counted_quantity": line.counted_quantity,
            "variance": line.counted_quantity - line.system_quantity,
            "unit": line.unit,
            "stock_condition": line.stock_condition,
            "container_state": line.container_state,
        }
        for line in lines
    ]


@router.post(
    "/companies/{company_id}/inventory/stock-counts",
    response_model=InventoryStockCountRead,
    status_code=201,
)
def create_inventory_stock_count(
    company_id: UUID,
    payload: InventoryStockCountCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    location = db.scalar(select(InventoryLocation).where(
        InventoryLocation.id == payload.location_id,
        InventoryLocation.company_id == company_id,
        InventoryLocation.is_active.is_(True),
    ))
    if location is None:
        raise HTTPException(status_code=404, detail="Active stock count location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.counts.create")
    _require_inventory_employee_on_date(
        db, company_id, payload.counted_by_employee_id, payload.counted_at.date(),
        detail="The counting employee must be employed on the stock count date.",
    )

    count = InventoryStockCount(
        company_id=company_id,
        count_code=payload.count_code,
        location_id=location.id,
        counted_at=payload.counted_at,
        counted_by_employee_id=payload.counted_by_employee_id,
        status="draft",
        notes=payload.notes,
        created_by_user_id=auth.user.id,
    )
    db.add(count)
    try:
        # The database count-header trigger takes a location advisory lock before
        # this snapshot query. Stock postings use the same lock.
        db.flush()
        balances = db.execute(text("""
            SELECT item_id, stock_condition, container_state, unit, quantity_on_hand
            FROM inventory_stock_balances
            WHERE company_id=:company_id AND location_id=:location_id
              AND quantity_on_hand > 0
        """), {"company_id": company_id, "location_id": location.id}).mappings().all()
        system_by_bucket = {
            (row["item_id"], row["stock_condition"], row["container_state"], row["unit"]): row["quantity_on_hand"]
            for row in balances
        }
        supplied_keys = {
            (line.item_id, line.stock_condition, line.container_state, line.unit)
            for line in payload.lines
        }
        missing_buckets = set(system_by_bucket) - supplied_keys
        if missing_buckets:
            raise HTTPException(
                status_code=422,
                detail=f"Count must include every positive stock bucket at this location; {len(missing_buckets)} bucket(s) were omitted.",
            )

        for index, line in enumerate(payload.lines, start=1):
            item = db.scalar(select(InventoryItem).where(
                InventoryItem.id == line.item_id,
                InventoryItem.company_id == company_id,
                InventoryItem.is_active.is_(True),
            ))
            if item is None:
                raise HTTPException(status_code=404, detail="An active count item was not found.")
            if line.unit != item.base_unit:
                raise HTTPException(status_code=422, detail="Count unit must match the item's base unit.")
            if item.stock_method == "full_empty_containers":
                if line.container_state is None or line.counted_quantity != line.counted_quantity.to_integral_value():
                    raise HTTPException(status_code=422, detail="Drum counts require a full/empty state and whole container quantities.")
            elif line.container_state is not None:
                raise HTTPException(status_code=422, detail="Container state is only valid for full/empty container items.")
            key = (line.item_id, line.stock_condition, line.container_state, line.unit)
            db.add(InventoryStockCountLine(
                company_id=company_id,
                count_id=count.id,
                line_number=index,
                item_id=item.id,
                system_quantity=system_by_bucket.get(key, Decimal("0")),
                counted_quantity=line.counted_quantity,
                unit=item.base_unit,
                stock_condition=line.stock_condition,
                container_state=line.container_state,
            ))
        db.flush()
        record_inventory_stock_count_sync_event(
            db, count=count, operation_type="create", actor_user_id=auth.user.id
        )
        _audit(db, auth, request, company_id, "inventory.stock_count_created",
               "inventory_stock_count", count.id,
               {"count_code": count.count_code, "location_id": str(location.id),
                "counted_by_employee_id": str(count.counted_by_employee_id),
                "line_count": len(payload.lines),
                "snapshot_at": count.created_at.isoformat()})
        db.commit()
        db.refresh(count)
        return count
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stock count conflicts with an existing count code, item bucket or count lifecycle rule.") from exc
    except Exception:
        db.rollback()
        raise


@router.put(
    "/companies/{company_id}/inventory/stock-counts/{count_id}/lines/{line_id}",
    response_model=InventoryStockCountLineRead,
)
def update_inventory_stock_count_line(
    company_id: UUID,
    count_id: UUID,
    line_id: UUID,
    payload: InventoryStockCountLineUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    # Resolve the location and authorise before taking mutation locks.
    count = db.scalar(select(InventoryStockCount).where(
        InventoryStockCount.id == count_id,
        InventoryStockCount.company_id == company_id,
    ))
    if count is None:
        raise HTTPException(status_code=404, detail="Stock count not found.")
    location = db.scalar(select(InventoryLocation).where(
        InventoryLocation.id == count.location_id,
        InventoryLocation.company_id == company_id,
    ))
    if location is None:
        raise HTTPException(status_code=404, detail="Stock count not found.")
    _require_inventory_location_permission_or_404(
        db, auth, company_id, location, "inventory.counts.create",
        "Stock count not found.",
    )

    try:
        count = db.scalar(select(InventoryStockCount).where(
            InventoryStockCount.id == count_id,
            InventoryStockCount.company_id == company_id,
        ).with_for_update())
        if count is None:
            raise HTTPException(status_code=404, detail="Stock count not found.")
        location = db.scalar(select(InventoryLocation).where(
            InventoryLocation.id == count.location_id,
            InventoryLocation.company_id == company_id,
        ))
        if location is None:
            raise HTTPException(status_code=404, detail="Stock count not found.")
        _require_inventory_location_permission_or_404(
            db, auth, company_id, location, "inventory.counts.create",
            "Stock count not found.",
        )
        if count.status != "draft":
            raise HTTPException(status_code=409, detail="Only draft count quantities can be corrected.")
        line = db.scalar(select(InventoryStockCountLine).where(
            InventoryStockCountLine.id == line_id,
            InventoryStockCountLine.company_id == company_id,
            InventoryStockCountLine.count_id == count_id,
        ).with_for_update())
        if line is None:
            raise HTTPException(status_code=404, detail="Stock count line not found.")
        item = db.scalar(select(InventoryItem).where(
            InventoryItem.id == line.item_id,
            InventoryItem.company_id == company_id,
        ))
        if item and item.stock_method == "full_empty_containers" and payload.counted_quantity != payload.counted_quantity.to_integral_value():
            raise HTTPException(status_code=422, detail="Full/empty container counts require whole container quantities.")

        previous_quantity = line.counted_quantity
        if previous_quantity != payload.counted_quantity:
            line.counted_quantity = payload.counted_quantity
            _audit(
                db, auth, request, company_id,
                "inventory.stock_count_line_corrected",
                "inventory_stock_count_line", line.id,
                {
                    "count_id": str(count.id),
                    "location_id": str(count.location_id),
                    "item_id": str(line.item_id),
                    "line_number": line.line_number,
                    "counted_quantity_before": str(previous_quantity),
                    "counted_quantity_after": str(payload.counted_quantity),
                    "variance_before": str(previous_quantity - line.system_quantity),
                    "variance_after": str(payload.counted_quantity - line.system_quantity),
                },
            )
            count.updated_at = datetime.now(timezone.utc)
            db.flush()
            record_inventory_stock_count_sync_event(
                db, count=count, operation_type="update", actor_user_id=auth.user.id,
                changed_fields={"lines", "updated_at"},
            )
        db.commit()
        db.refresh(line)
        return {
            "id": line.id,
            "company_id": line.company_id,
            "count_id": line.count_id,
            "line_number": line.line_number,
            "item_id": line.item_id,
            "system_quantity": line.system_quantity,
            "counted_quantity": line.counted_quantity,
            "variance": line.counted_quantity - line.system_quantity,
            "unit": line.unit,
            "stock_condition": line.stock_condition,
            "container_state": line.container_state,
        }
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Count line can only be changed while its count remains a draft.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/stock-counts/{count_id}/review",
    response_model=InventoryStockCountRead,
)
def review_inventory_stock_count(
    company_id: UUID,
    count_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    count = db.scalar(select(InventoryStockCount).where(
        InventoryStockCount.id == count_id,
        InventoryStockCount.company_id == company_id,
    ).with_for_update())
    if count is None:
        raise HTTPException(status_code=404, detail="Stock count not found.")
    if count.status != "draft":
        raise HTTPException(status_code=409, detail="Only a draft stock count can be reviewed.")
    location = db.get(InventoryLocation, count.location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Stock count location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.counts.review")
    if count.created_by_user_id == auth.user.id:
        raise HTTPException(status_code=409, detail="The person who prepared the count cannot review their own count.")
    count.reviewed_by_user_id = auth.user.id
    count.reviewed_at = datetime.now(timezone.utc)
    count.status = "reviewed"
    try:
        db.flush()
        record_inventory_stock_count_sync_event(
            db, count=count, operation_type="update", actor_user_id=auth.user.id,
            changed_fields={"status", "reviewed_at", "updated_at"},
        )
        _audit(db, auth, request, company_id, "inventory.stock_count_reviewed",
               "inventory_stock_count", count.id,
               {"count_code": count.count_code, "line_count": db.scalar(select(func.count()).select_from(InventoryStockCountLine).where(
                   InventoryStockCountLine.company_id == company_id,
                   InventoryStockCountLine.count_id == count.id,
               ))})
        db.commit()
        db.refresh(count)
        return count
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stock count cannot be reviewed because stock moved after its snapshot or the review evidence is invalid. Recount the location.") from exc


@router.post(
    "/companies/{company_id}/inventory/stock-counts/{count_id}/post",
    response_model=InventoryStockCountRead,
)
def post_inventory_stock_count(
    company_id: UUID,
    count_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    count = db.scalar(select(InventoryStockCount).where(
        InventoryStockCount.id == count_id,
        InventoryStockCount.company_id == company_id,
    ).with_for_update())
    if count is None:
        raise HTTPException(status_code=404, detail="Stock count not found.")
    if count.status != "reviewed":
        raise HTTPException(status_code=409, detail="Only a reviewed stock count can be posted.")
    location = db.get(InventoryLocation, count.location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Stock count location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.counts.post")
    if count.reviewed_by_user_id != auth.user.id:
        raise HTTPException(status_code=409, detail="The reviewer must post the reconciliation they approved.")

    lines = db.scalars(select(InventoryStockCountLine).where(
        InventoryStockCountLine.company_id == company_id,
        InventoryStockCountLine.count_id == count.id,
    ).order_by(InventoryStockCountLine.line_number)).all()
    variances = [line for line in lines if line.counted_quantity != line.system_quantity]
    transaction = None
    try:
        if variances:
            transaction = InventoryStockTransaction(
                company_id=company_id,
                transaction_code=f"CNT-{count.id.hex[:24].upper()}",
                transaction_type="adjustment",
                status="draft",
                occurred_at=count.counted_at,
                source_reference=count.count_code,
                notes=count.notes,
                created_by_user_id=auth.user.id,
            )
            db.add(transaction)
            db.flush()
            for index, line in enumerate(variances, start=1):
                variance = line.counted_quantity - line.system_quantity
                inbound = variance > 0
                db.add(InventoryStockTransactionLine(
                    company_id=company_id,
                    transaction_id=transaction.id,
                    line_number=index,
                    item_id=line.item_id,
                    movement_type="adjustment_in" if inbound else "adjustment_out",
                    from_location_id=None if inbound else count.location_id,
                    to_location_id=count.location_id if inbound else None,
                    quantity=abs(variance),
                    unit=line.unit,
                    stock_condition=line.stock_condition,
                    from_container_state=None if inbound else line.container_state,
                    to_container_state=line.container_state if inbound else None,
                    stock_count_line_id=line.id,
                ))
            db.flush()
            transaction.status = "posted"
            transaction.posted_at = datetime.now(timezone.utc)
            transaction.posted_by_user_id = auth.user.id
            db.flush()
            count.posted_transaction_id = transaction.id
        count.status = "posted"
        count.posted_at = datetime.now(timezone.utc)
        count.posted_by_user_id = auth.user.id
        db.flush()
        if transaction is not None:
            record_inventory_stock_transaction_sync_event(
                db, transaction=transaction, actor_user_id=auth.user.id
            )
        record_inventory_stock_count_sync_event(
            db, count=count, operation_type="update", actor_user_id=auth.user.id,
            changed_fields={"status", "posted_transaction_id", "posted_at", "updated_at"},
        )
        _audit(db, auth, request, company_id, "inventory.stock_count_posted",
               "inventory_stock_count", count.id,
               {"count_code": count.count_code,
                "posted_transaction_id": str(transaction.id) if transaction else None,
                "variance_line_count": len(variances),
                "net_variance": str(sum((line.counted_quantity - line.system_quantity for line in variances), Decimal("0")))})
        db.commit()
        db.refresh(count)
        return count
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Count reconciliation failed because stock moved after the snapshot or the adjustment transaction does not exactly match the reviewed variances.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/stock-counts/{count_id}/cancel",
    response_model=InventoryStockCountRead,
)
def cancel_inventory_stock_count(
    company_id: UUID,
    count_id: UUID,
    payload: InventoryStockCountCancel,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    count = db.scalar(select(InventoryStockCount).where(
        InventoryStockCount.id == count_id,
        InventoryStockCount.company_id == company_id,
    ).with_for_update())
    if count is None:
        raise HTTPException(status_code=404, detail="Stock count not found.")
    if count.status not in ("draft", "reviewed"):
        raise HTTPException(status_code=409, detail="Only a draft or reviewed count can be cancelled.")
    location = db.get(InventoryLocation, count.location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Stock count location not found.")
    permission = "inventory.counts.create" if count.status == "draft" else "inventory.counts.review"
    _require_inventory_location_permission(db, auth, company_id, location, permission)
    count.status = "cancelled"
    count.notes = f"{count.notes or ''}\nCancellation reason: {payload.reason}".strip()
    db.flush()
    record_inventory_stock_count_sync_event(
        db, count=count, operation_type="update", actor_user_id=auth.user.id,
        changed_fields={"status", "updated_at"},
    )
    _audit(db, auth, request, company_id, "inventory.stock_count_cancelled",
           "inventory_stock_count", count.id,
           {"count_code": count.count_code, "reason": payload.reason})
    db.commit()
    db.refresh(count)
    return count


@router.get(
    "/companies/{company_id}/inventory/stock-adjustments",
    response_model=list[InventoryStockAdjustmentRead],
)
def list_inventory_stock_adjustments(
    company_id: UUID,
    location_id: UUID | None = None,
    status_filter: str | None = Query(default=None, alias="status", pattern="^(draft|reviewed|posted|cancelled)$"),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    membership_id = db.scalar(select(CompanyMembership.id).where(
        CompanyMembership.user_id == auth.user.id,
        CompanyMembership.company_id == company_id,
        CompanyMembership.is_active.is_(True),
    ))
    if membership_id is None:
        raise HTTPException(status_code=404, detail="Company not found.")
    statement = select(InventoryStockAdjustment).where(
        InventoryStockAdjustment.company_id == company_id
    )
    if location_id is not None:
        statement = statement.where(InventoryStockAdjustment.location_id == location_id)
    if status_filter:
        statement = statement.where(InventoryStockAdjustment.status == status_filter)
    adjustments = db.scalars(
        statement.order_by(InventoryStockAdjustment.adjusted_at.desc(), InventoryStockAdjustment.id)
    ).all()
    visible = []
    for adjustment in adjustments:
        location = db.get(InventoryLocation, adjustment.location_id)
        if location is None:
            continue
        try:
            _require_inventory_location_permission(db, auth, company_id, location, "inventory.adjustments.read")
        except HTTPException:
            continue
        visible.append(adjustment)
    return visible


@router.get(
    "/companies/{company_id}/inventory/stock-adjustments/{adjustment_id}/lines",
    response_model=list[InventoryStockAdjustmentLineRead],
)
def list_inventory_stock_adjustment_lines(
    company_id: UUID,
    adjustment_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    adjustment = db.scalar(select(InventoryStockAdjustment).where(
        InventoryStockAdjustment.id == adjustment_id,
        InventoryStockAdjustment.company_id == company_id,
    ))
    if adjustment is None:
        raise HTTPException(status_code=404, detail="Stock adjustment not found.")
    location = db.get(InventoryLocation, adjustment.location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Stock adjustment location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.adjustments.read")
    return db.scalars(select(InventoryStockAdjustmentLine).where(
        InventoryStockAdjustmentLine.company_id == company_id,
        InventoryStockAdjustmentLine.adjustment_id == adjustment_id,
    ).order_by(InventoryStockAdjustmentLine.line_number)).all()


@router.post(
    "/companies/{company_id}/inventory/stock-adjustments",
    response_model=InventoryStockAdjustmentRead,
    status_code=201,
)
def create_inventory_stock_adjustment(
    company_id: UUID,
    payload: InventoryStockAdjustmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    location = db.scalar(select(InventoryLocation).where(
        InventoryLocation.id == payload.location_id,
        InventoryLocation.company_id == company_id,
        InventoryLocation.is_active.is_(True),
    ))
    if location is None:
        raise HTTPException(status_code=404, detail="Active stock adjustment location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.adjustments.create")
    _require_inventory_employee_on_date(
        db, company_id, payload.requested_by_employee_id, payload.adjusted_at.date(),
        detail="The requesting employee must be employed on the stock adjustment date.",
    )

    adjustment = InventoryStockAdjustment(
        company_id=company_id,
        adjustment_code=payload.adjustment_code,
        location_id=location.id,
        adjusted_at=payload.adjusted_at,
        requested_by_employee_id=payload.requested_by_employee_id,
        reason_code=payload.reason_code,
        reason_details=payload.reason_details,
        status="draft",
        notes=payload.notes,
        created_by_user_id=auth.user.id,
    )
    db.add(adjustment)
    try:
        db.flush()
        for index, line in enumerate(payload.lines, start=1):
            item = db.scalar(select(InventoryItem).where(
                InventoryItem.id == line.item_id,
                InventoryItem.company_id == company_id,
                InventoryItem.is_active.is_(True),
            ))
            if item is None:
                raise HTTPException(status_code=404, detail="An active adjustment item was not found.")
            if line.unit != item.base_unit:
                raise HTTPException(status_code=422, detail="Adjustment unit must match the item's base unit.")
            if item.stock_method == "full_empty_containers":
                if line.container_state is None or line.quantity != line.quantity.to_integral_value():
                    raise HTTPException(status_code=422, detail="Full/empty container adjustments require a state and whole-container quantity.")
            elif line.container_state is not None:
                raise HTTPException(status_code=422, detail="Container state is only valid for full/empty container items.")
            db.add(InventoryStockAdjustmentLine(
                company_id=company_id,
                adjustment_id=adjustment.id,
                line_number=index,
                item_id=item.id,
                direction=line.direction,
                quantity=line.quantity,
                unit=item.base_unit,
                stock_condition=line.stock_condition,
                container_state=line.container_state,
                notes=line.notes,
            ))
        db.flush()
        record_inventory_stock_adjustment_sync_event(
            db, adjustment=adjustment, operation_type="create", actor_user_id=auth.user.id
        )
        _audit(db, auth, request, company_id, "inventory.stock_adjustment_created",
               "inventory_stock_adjustment", adjustment.id,
               {"adjustment_code": adjustment.adjustment_code,
                "location_id": str(location.id),
                "reason_code": adjustment.reason_code,
                "requested_by_employee_id": str(adjustment.requested_by_employee_id),
                "line_count": len(payload.lines)})
        db.commit()
        db.refresh(adjustment)
        return adjustment
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stock adjustment conflicts with an existing code, item bucket or database workflow rule.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/stock-adjustments/{adjustment_id}/review",
    response_model=InventoryStockAdjustmentRead,
)
def review_inventory_stock_adjustment(
    company_id: UUID,
    adjustment_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    adjustment = db.scalar(select(InventoryStockAdjustment).where(
        InventoryStockAdjustment.id == adjustment_id,
        InventoryStockAdjustment.company_id == company_id,
    ).with_for_update())
    if adjustment is None:
        raise HTTPException(status_code=404, detail="Stock adjustment not found.")
    if adjustment.status != "draft":
        raise HTTPException(status_code=409, detail="Only a draft stock adjustment can be reviewed.")
    location = db.get(InventoryLocation, adjustment.location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Stock adjustment location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.adjustments.review")
    if adjustment.created_by_user_id == auth.user.id:
        raise HTTPException(status_code=409, detail="The person who prepared the adjustment cannot review their own adjustment.")
    adjustment.reviewed_by_user_id = auth.user.id
    adjustment.reviewed_at = datetime.now(timezone.utc)
    adjustment.status = "reviewed"
    try:
        db.flush()
        record_inventory_stock_adjustment_sync_event(
            db, adjustment=adjustment, operation_type="update", actor_user_id=auth.user.id,
            changed_fields={"status", "reviewed_at", "updated_at"},
        )
        _audit(db, auth, request, company_id, "inventory.stock_adjustment_reviewed",
               "inventory_stock_adjustment", adjustment.id,
               {"adjustment_code": adjustment.adjustment_code,
                "reason_code": adjustment.reason_code,
                "line_count": db.scalar(select(func.count()).select_from(InventoryStockAdjustmentLine).where(
                    InventoryStockAdjustmentLine.company_id == company_id,
                    InventoryStockAdjustmentLine.adjustment_id == adjustment.id,
                ))})
        db.commit()
        db.refresh(adjustment)
        return adjustment
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stock adjustment cannot be reviewed because its reason, line set or approval evidence is invalid.") from exc


@router.post(
    "/companies/{company_id}/inventory/stock-adjustments/{adjustment_id}/post",
    response_model=InventoryStockAdjustmentRead,
)
def post_inventory_stock_adjustment(
    company_id: UUID,
    adjustment_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    adjustment = db.scalar(select(InventoryStockAdjustment).where(
        InventoryStockAdjustment.id == adjustment_id,
        InventoryStockAdjustment.company_id == company_id,
    ).with_for_update())
    if adjustment is None:
        raise HTTPException(status_code=404, detail="Stock adjustment not found.")
    if adjustment.status != "reviewed":
        raise HTTPException(status_code=409, detail="Only a reviewed stock adjustment can be posted.")
    location = db.get(InventoryLocation, adjustment.location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Stock adjustment location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.adjustments.post")
    if adjustment.reviewed_by_user_id != auth.user.id:
        raise HTTPException(status_code=409, detail="The reviewer must post the adjustment they approved.")

    lines = db.scalars(select(InventoryStockAdjustmentLine).where(
        InventoryStockAdjustmentLine.company_id == company_id,
        InventoryStockAdjustmentLine.adjustment_id == adjustment.id,
    ).order_by(InventoryStockAdjustmentLine.line_number)).all()
    transaction = InventoryStockTransaction(
        company_id=company_id,
        transaction_code=f"ADJ-{adjustment.id.hex[:24].upper()}",
        transaction_type="adjustment",
        status="draft",
        occurred_at=adjustment.adjusted_at,
        source_reference=adjustment.adjustment_code,
        notes=adjustment.reason_details,
        created_by_user_id=auth.user.id,
    )
    db.add(transaction)
    try:
        db.flush()
        for index, line in enumerate(lines, start=1):
            inbound = line.direction == "increase"
            db.add(InventoryStockTransactionLine(
                company_id=company_id,
                transaction_id=transaction.id,
                line_number=index,
                item_id=line.item_id,
                movement_type="adjustment_in" if inbound else "adjustment_out",
                from_location_id=None if inbound else adjustment.location_id,
                to_location_id=adjustment.location_id if inbound else None,
                quantity=line.quantity,
                unit=line.unit,
                stock_condition=line.stock_condition,
                from_container_state=None if inbound else line.container_state,
                to_container_state=line.container_state if inbound else None,
                stock_adjustment_line_id=line.id,
            ))
        db.flush()
        transaction.status = "posted"
        transaction.posted_at = datetime.now(timezone.utc)
        transaction.posted_by_user_id = auth.user.id
        db.flush()
        adjustment.posted_transaction_id = transaction.id
        adjustment.posted_at = datetime.now(timezone.utc)
        adjustment.posted_by_user_id = auth.user.id
        adjustment.status = "posted"
        db.flush()
        record_inventory_stock_transaction_sync_event(
            db, transaction=transaction, actor_user_id=auth.user.id
        )
        record_inventory_stock_adjustment_sync_event(
            db, adjustment=adjustment, operation_type="update", actor_user_id=auth.user.id,
            changed_fields={"status", "posted_transaction_id", "posted_at", "updated_at"},
        )
        _audit(db, auth, request, company_id, "inventory.stock_adjustment_posted",
               "inventory_stock_adjustment", adjustment.id,
               {"adjustment_code": adjustment.adjustment_code,
                "reason_code": adjustment.reason_code,
                "posted_transaction_id": str(transaction.id),
                "line_count": len(lines)})
        db.commit()
        db.refresh(adjustment)
        return adjustment
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stock adjustment cannot be posted because it would overdraw available stock or its ledger lines do not match the reviewed document.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/stock-adjustments/{adjustment_id}/cancel",
    response_model=InventoryStockAdjustmentRead,
)
def cancel_inventory_stock_adjustment(
    company_id: UUID,
    adjustment_id: UUID,
    payload: InventoryStockAdjustmentCancel,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    adjustment = db.scalar(select(InventoryStockAdjustment).where(
        InventoryStockAdjustment.id == adjustment_id,
        InventoryStockAdjustment.company_id == company_id,
    ).with_for_update())
    if adjustment is None:
        raise HTTPException(status_code=404, detail="Stock adjustment not found.")
    if adjustment.status not in ("draft", "reviewed"):
        raise HTTPException(status_code=409, detail="Only a draft or reviewed stock adjustment can be cancelled.")
    location = db.get(InventoryLocation, adjustment.location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Stock adjustment location not found.")
    permission = "inventory.adjustments.create" if adjustment.status == "draft" else "inventory.adjustments.review"
    _require_inventory_location_permission(db, auth, company_id, location, permission)
    adjustment.status = "cancelled"
    adjustment.notes = f"{adjustment.notes or ''}\nCancellation reason: {payload.reason}".strip()
    db.flush()
    record_inventory_stock_adjustment_sync_event(
        db, adjustment=adjustment, operation_type="update", actor_user_id=auth.user.id,
        changed_fields={"status", "updated_at"},
    )
    _audit(db, auth, request, company_id, "inventory.stock_adjustment_cancelled",
           "inventory_stock_adjustment", adjustment.id,
           {"adjustment_code": adjustment.adjustment_code, "reason": payload.reason})
    db.commit()
    db.refresh(adjustment)
    return adjustment


@router.get(
    "/companies/{company_id}/inventory/container-reclassifications",
    response_model=list[InventoryContainerReclassificationRead],
)
def list_inventory_container_reclassifications(
    company_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    statement = select(InventoryContainerReclassification).where(
        InventoryContainerReclassification.company_id == company_id,
    ).order_by(
        InventoryContainerReclassification.reclassified_at.desc(),
        InventoryContainerReclassification.id,
    )
    return _filter_inventory_records_by_location(
        db, auth, company_id, statement, InventoryContainerReclassification.location_id,
        "inventory.containers.read", limit, offset,
    )


@router.get(
    "/companies/{company_id}/inventory/container-reclassifications/{reclassification_id}/lines",
    response_model=list[InventoryContainerReclassificationLineRead],
)
def list_inventory_container_reclassification_lines(
    company_id: UUID,
    reclassification_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    record = db.scalar(select(InventoryContainerReclassification).where(
        InventoryContainerReclassification.id == reclassification_id,
        InventoryContainerReclassification.company_id == company_id,
    ))
    if record is None:
        raise HTTPException(status_code=404, detail="Container reclassification not found.")
    location = db.get(InventoryLocation, record.location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Container reclassification location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.containers.read")
    return db.scalars(select(InventoryContainerReclassificationLine).where(
        InventoryContainerReclassificationLine.company_id == company_id,
        InventoryContainerReclassificationLine.reclassification_id == record.id,
    ).order_by(InventoryContainerReclassificationLine.line_number)).all()


@router.post(
    "/companies/{company_id}/inventory/container-reclassifications",
    response_model=InventoryContainerReclassificationRead,
    status_code=201,
)
def create_inventory_container_reclassification(
    company_id: UUID,
    payload: InventoryContainerReclassificationCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    location = db.scalar(select(InventoryLocation).where(
        InventoryLocation.id == payload.location_id,
        InventoryLocation.company_id == company_id,
        InventoryLocation.is_active.is_(True),
    ))
    if location is None:
        raise HTTPException(status_code=404, detail="Active container reclassification location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.containers.reclassify")

    record = InventoryContainerReclassification(
        company_id=company_id,
        reclassification_code=payload.reclassification_code,
        location_id=location.id,
        reclassified_at=payload.reclassified_at,
        reason_details=payload.reason_details,
        status="draft",
        notes=payload.notes,
        created_by_user_id=auth.user.id,
    )
    db.add(record)
    try:
        db.flush()
        for index, line in enumerate(payload.lines, start=1):
            item = db.scalar(select(InventoryItem).where(
                InventoryItem.id == line.item_id,
                InventoryItem.company_id == company_id,
                InventoryItem.is_active.is_(True),
            ))
            if item is None:
                raise HTTPException(status_code=404, detail="An active drum inventory item was not found.")
            if item.stock_method != "full_empty_containers" or item.base_unit != "drum":
                raise HTTPException(status_code=422, detail="Only full/empty container items measured in drums can be reclassified.")
            if line.quantity != line.quantity.to_integral_value():
                raise HTTPException(status_code=422, detail="Drum reclassification quantities must be whole containers.")
            db.add(InventoryContainerReclassificationLine(
                company_id=company_id,
                reclassification_id=record.id,
                line_number=index,
                item_id=item.id,
                quantity=line.quantity,
                unit="drum",
                from_container_state="full",
                to_container_state="empty",
                notes=line.notes,
            ))
        db.flush()
        record_inventory_container_reclassification_sync_event(
            db, record=record, operation_type="create", actor_user_id=auth.user.id
        )
        _audit(db, auth, request, company_id, "inventory.container_reclassification_created",
               "inventory_container_reclassification", record.id,
               {"reclassification_code": record.reclassification_code,
                "location_id": str(location.id),
                "line_count": len(payload.lines),
                "reason_details": record.reason_details})
        db.commit()
        db.refresh(record)
        return record
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Container reclassification conflicts with an existing code, item or database workflow rule.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/container-reclassifications/{reclassification_id}/review",
    response_model=InventoryContainerReclassificationRead,
)
def review_inventory_container_reclassification(
    company_id: UUID,
    reclassification_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    record = db.scalar(select(InventoryContainerReclassification).where(
        InventoryContainerReclassification.id == reclassification_id,
        InventoryContainerReclassification.company_id == company_id,
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=404, detail="Container reclassification not found.")
    if record.status != "draft":
        raise HTTPException(status_code=409, detail="Only a draft container reclassification can be reviewed.")
    location = db.get(InventoryLocation, record.location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Container reclassification location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.containers.review")
    if record.created_by_user_id == auth.user.id:
        raise HTTPException(status_code=409, detail="The person who prepared the reclassification cannot review their own request.")
    lines = db.scalars(select(InventoryContainerReclassificationLine).where(
        InventoryContainerReclassificationLine.company_id == company_id,
        InventoryContainerReclassificationLine.reclassification_id == record.id,
    )).all()
    if not lines:
        raise HTTPException(status_code=409, detail="A container reclassification must contain at least one drum line.")
    record.status = "reviewed"
    record.reviewed_at = datetime.now(timezone.utc)
    record.reviewed_by_user_id = auth.user.id
    db.flush()
    record_inventory_container_reclassification_sync_event(
        db, record=record, operation_type="update", actor_user_id=auth.user.id,
        changed_fields={"status", "reviewed_at", "updated_at"},
    )
    _audit(db, auth, request, company_id, "inventory.container_reclassification_reviewed",
           "inventory_container_reclassification", record.id,
           {"reclassification_code": record.reclassification_code, "line_count": len(lines)})
    db.commit()
    db.refresh(record)
    return record


@router.post(
    "/companies/{company_id}/inventory/container-reclassifications/{reclassification_id}/post",
    response_model=InventoryContainerReclassificationRead,
)
def post_inventory_container_reclassification(
    company_id: UUID,
    reclassification_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    record = db.scalar(select(InventoryContainerReclassification).where(
        InventoryContainerReclassification.id == reclassification_id,
        InventoryContainerReclassification.company_id == company_id,
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=404, detail="Container reclassification not found.")
    if record.status != "reviewed":
        raise HTTPException(status_code=409, detail="Only an independently reviewed container reclassification can be posted.")
    location = db.get(InventoryLocation, record.location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Container reclassification location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.containers.post")
    if record.reviewed_by_user_id != auth.user.id:
        raise HTTPException(status_code=409, detail="The reviewer must post the reclassification they approved.")

    lines = db.scalars(select(InventoryContainerReclassificationLine).where(
        InventoryContainerReclassificationLine.company_id == company_id,
        InventoryContainerReclassificationLine.reclassification_id == record.id,
    ).order_by(InventoryContainerReclassificationLine.line_number)).all()
    transaction = InventoryStockTransaction(
        company_id=company_id,
        transaction_code=f"CRF-{record.id.hex[:24].upper()}",
        transaction_type="container_reclassification",
        status="draft",
        occurred_at=record.reclassified_at,
        source_reference=record.reclassification_code,
        notes=f"{record.reason_details}\\n{record.notes or ''}".strip(),
        created_by_user_id=auth.user.id,
    )
    db.add(transaction)
    try:
        db.flush()
        for index, line in enumerate(lines, start=1):
            db.add(InventoryStockTransactionLine(
                company_id=company_id,
                transaction_id=transaction.id,
                line_number=index,
                item_id=line.item_id,
                movement_type="container_reclassify",
                from_location_id=location.id,
                to_location_id=location.id,
                quantity=line.quantity,
                unit=line.unit,
                stock_condition="available",
                from_container_state="full",
                to_container_state="empty",
                container_reclassification_line_id=line.id,
            ))
        db.flush()
        # Link the reviewed source document before the database permits the
        # container_reclassification transaction itself to become posted.
        record.posted_transaction_id = transaction.id
        db.flush()
        transaction.status = "posted"
        transaction.posted_at = datetime.now(timezone.utc)
        transaction.posted_by_user_id = auth.user.id
        db.flush()
        record.status = "posted"
        record.posted_at = datetime.now(timezone.utc)
        record.posted_by_user_id = auth.user.id
        db.flush()
        record_inventory_stock_transaction_sync_event(
            db, transaction=transaction, actor_user_id=auth.user.id
        )
        record_inventory_container_reclassification_sync_event(
            db, record=record, operation_type="update", actor_user_id=auth.user.id,
            changed_fields={"status", "posted_transaction_id", "posted_at", "updated_at"},
        )
        _audit(db, auth, request, company_id, "inventory.container_reclassification_posted",
               "inventory_container_reclassification", record.id,
               {"reclassification_code": record.reclassification_code,
                "posted_transaction_id": str(transaction.id),
                "drums_reclassified": str(sum((line.quantity for line in lines), Decimal("0")))})
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Container reclassification could not be posted. Confirm sufficient unreserved full drums remain at this location.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/container-reclassifications/{reclassification_id}/cancel",
    response_model=InventoryContainerReclassificationRead,
)
def cancel_inventory_container_reclassification(
    company_id: UUID,
    reclassification_id: UUID,
    payload: InventoryContainerReclassificationCancel,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    record = db.scalar(select(InventoryContainerReclassification).where(
        InventoryContainerReclassification.id == reclassification_id,
        InventoryContainerReclassification.company_id == company_id,
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=404, detail="Container reclassification not found.")
    if record.status not in ("draft", "reviewed"):
        raise HTTPException(status_code=409, detail="Only a draft or reviewed container reclassification can be cancelled.")
    location = db.get(InventoryLocation, record.location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Container reclassification location not found.")
    permission = "inventory.containers.reclassify" if record.status == "draft" else "inventory.containers.review"
    _require_inventory_location_permission(db, auth, company_id, location, permission)
    record.status = "cancelled"
    record.cancelled_at = datetime.now(timezone.utc)
    record.cancelled_by_user_id = auth.user.id
    record.cancellation_reason = payload.reason
    db.flush()
    record_inventory_container_reclassification_sync_event(
        db, record=record, operation_type="update", actor_user_id=auth.user.id,
        changed_fields={"status", "cancelled_at", "updated_at"},
    )
    _audit(db, auth, request, company_id, "inventory.container_reclassification_cancelled",
           "inventory_container_reclassification", record.id,
           {"reclassification_code": record.reclassification_code, "reason": payload.reason})
    db.commit()
    db.refresh(record)
    return record


@router.get(
    "/companies/{company_id}/inventory/transfers/{transfer_id}/discrepancies",
    response_model=list[InventoryStockTransferDiscrepancyRead],
)
def list_inventory_stock_transfer_discrepancies(
    company_id: UUID,
    transfer_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    transfer = db.scalar(select(InventoryStockTransfer).where(
        InventoryStockTransfer.id == transfer_id,
        InventoryStockTransfer.company_id == company_id,
    ))
    if transfer is None:
        raise HTTPException(status_code=404, detail="Stock transfer not found.")
    for location_id in (transfer.source_location_id, transfer.destination_location_id):
        location = db.get(InventoryLocation, location_id)
        if location is None:
            raise HTTPException(status_code=404, detail="Transfer location not found.")
        _require_inventory_location_permission(db, auth, company_id, location, "inventory.transfers.read")
    return db.scalars(select(InventoryStockTransferDiscrepancy).where(
        InventoryStockTransferDiscrepancy.company_id == company_id,
        InventoryStockTransferDiscrepancy.transfer_id == transfer_id,
    ).order_by(InventoryStockTransferDiscrepancy.reported_at.desc())).all()


@router.get(
    "/companies/{company_id}/inventory/transfers/{transfer_id}/discrepancies/{discrepancy_id}/lines",
    response_model=list[InventoryStockTransferDiscrepancyLineRead],
)
def list_inventory_stock_transfer_discrepancy_lines(
    company_id: UUID,
    transfer_id: UUID,
    discrepancy_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    transfer = db.scalar(select(InventoryStockTransfer).where(
        InventoryStockTransfer.id == transfer_id,
        InventoryStockTransfer.company_id == company_id,
    ))
    discrepancy = db.scalar(select(InventoryStockTransferDiscrepancy).where(
        InventoryStockTransferDiscrepancy.id == discrepancy_id,
        InventoryStockTransferDiscrepancy.company_id == company_id,
        InventoryStockTransferDiscrepancy.transfer_id == transfer_id,
    ))
    if transfer is None or discrepancy is None:
        raise HTTPException(status_code=404, detail="Transfer or discrepancy not found.")
    for location_id in (transfer.source_location_id, transfer.destination_location_id):
        location = db.get(InventoryLocation, location_id)
        if location is None:
            raise HTTPException(status_code=404, detail="Transfer location not found.")
        _require_inventory_location_permission(db, auth, company_id, location, "inventory.transfers.read")
    return db.scalars(select(InventoryStockTransferDiscrepancyLine).where(
        InventoryStockTransferDiscrepancyLine.company_id == company_id,
        InventoryStockTransferDiscrepancyLine.discrepancy_id == discrepancy_id,
    ).order_by(InventoryStockTransferDiscrepancyLine.line_number)).all()


@router.post(
    "/companies/{company_id}/inventory/transfers/{transfer_id}/discrepancies",
    response_model=InventoryStockTransferDiscrepancyRead,
    status_code=201,
)
def create_inventory_stock_transfer_discrepancy(
    company_id: UUID,
    transfer_id: UUID,
    payload: InventoryStockTransferDiscrepancyCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    transfer = db.scalar(select(InventoryStockTransfer).where(
        InventoryStockTransfer.id == transfer_id,
        InventoryStockTransfer.company_id == company_id,
    ).with_for_update())
    if transfer is None:
        raise HTTPException(status_code=404, detail="Stock transfer not found.")
    if transfer.status not in ("in_transit", "partially_received"):
        raise HTTPException(status_code=409, detail="A discrepancy can only be reported against a transfer with quantities still in transit.")
    destination = db.get(InventoryLocation, transfer.destination_location_id)
    if destination is None:
        raise HTTPException(status_code=404, detail="Transfer destination location not found.")
    _require_inventory_location_permission(db, auth, company_id, destination, "inventory.transfers.discrepancy.report")
    _require_inventory_employee_on_date(
        db, company_id, payload.reported_by_employee_id, payload.reported_at.date(),
        detail="The reporting employee must be employed on the stock discrepancy date.",
    )

    discrepancy = InventoryStockTransferDiscrepancy(
        company_id=company_id,
        transfer_id=transfer.id,
        discrepancy_code=payload.discrepancy_code,
        reported_at=payload.reported_at,
        reported_by_employee_id=payload.reported_by_employee_id,
        reason_code=payload.reason_code,
        reason_details=payload.reason_details,
        status="draft",
        notes=payload.notes,
        created_by_user_id=auth.user.id,
    )
    db.add(discrepancy)
    try:
        db.flush()
        for index, line in enumerate(payload.lines, start=1):
            transfer_line = db.scalar(select(InventoryStockTransferLine).where(
                InventoryStockTransferLine.id == line.transfer_line_id,
                InventoryStockTransferLine.company_id == company_id,
                InventoryStockTransferLine.transfer_id == transfer.id,
            ))
            if transfer_line is None:
                raise HTTPException(status_code=422, detail="Every discrepancy line must refer to a line on this transfer.")
            item = db.get(InventoryItem, transfer_line.item_id)
            if item is None or item.company_id != company_id:
                raise HTTPException(status_code=404, detail="Transfer item not found.")
            if item.stock_method == "full_empty_containers" and line.quantity_lost != line.quantity_lost.to_integral_value():
                raise HTTPException(status_code=422, detail="Lost drum quantities must be whole containers.")
            db.add(InventoryStockTransferDiscrepancyLine(
                company_id=company_id,
                discrepancy_id=discrepancy.id,
                line_number=index,
                transfer_line_id=transfer_line.id,
                item_id=transfer_line.item_id,
                quantity_lost=line.quantity_lost,
                notes=line.notes,
            ))
        db.flush()
        record_inventory_stock_transfer_discrepancy_sync_event(
            db, discrepancy=discrepancy, operation_type="create",
            actor_user_id=auth.user.id,
        )
        _audit(db, auth, request, company_id, "inventory.stock_transfer_discrepancy_reported",
               "inventory_stock_transfer_discrepancy", discrepancy.id,
               {"transfer_id": str(transfer.id),
                "discrepancy_code": discrepancy.discrepancy_code,
                "reason_code": discrepancy.reason_code,
                "line_count": len(payload.lines)})
        db.commit()
        db.refresh(discrepancy)
        return discrepancy
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Discrepancy quantity exceeds the remaining in-transit amount or conflicts with another report.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/transfers/{transfer_id}/discrepancies/{discrepancy_id}/review",
    response_model=InventoryStockTransferDiscrepancyRead,
)
def review_inventory_stock_transfer_discrepancy(
    company_id: UUID,
    transfer_id: UUID,
    discrepancy_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    transfer = db.scalar(select(InventoryStockTransfer).where(
        InventoryStockTransfer.id == transfer_id,
        InventoryStockTransfer.company_id == company_id,
    ).with_for_update())
    discrepancy = db.scalar(select(InventoryStockTransferDiscrepancy).where(
        InventoryStockTransferDiscrepancy.id == discrepancy_id,
        InventoryStockTransferDiscrepancy.company_id == company_id,
        InventoryStockTransferDiscrepancy.transfer_id == transfer_id,
    ).with_for_update())
    if transfer is None or discrepancy is None:
        raise HTTPException(status_code=404, detail="Transfer or discrepancy not found.")
    if discrepancy.status != "draft":
        raise HTTPException(status_code=409, detail="Only a draft transfer discrepancy can be reviewed.")
    for location_id in (transfer.source_location_id, transfer.destination_location_id):
        location = db.get(InventoryLocation, location_id)
        if location is None:
            raise HTTPException(status_code=404, detail="Transfer location not found.")
        _require_inventory_location_permission(db, auth, company_id, location, "inventory.transfers.discrepancy.review")
    if discrepancy.created_by_user_id == auth.user.id:
        raise HTTPException(status_code=409, detail="The person who reported the discrepancy cannot review their own report.")
    lines = db.scalars(select(InventoryStockTransferDiscrepancyLine).where(
        InventoryStockTransferDiscrepancyLine.company_id == company_id,
        InventoryStockTransferDiscrepancyLine.discrepancy_id == discrepancy.id,
    )).all()
    if not lines:
        raise HTTPException(status_code=409, detail="A transfer discrepancy must contain at least one line.")
    discrepancy.status = "reviewed"
    discrepancy.reviewed_at = datetime.now(timezone.utc)
    discrepancy.reviewed_by_user_id = auth.user.id
    db.flush()
    record_inventory_stock_transfer_discrepancy_sync_event(
        db, discrepancy=discrepancy, operation_type="update",
        actor_user_id=auth.user.id,
        changed_fields={"status", "reviewed_at", "updated_at"},
    )
    _audit(db, auth, request, company_id, "inventory.stock_transfer_discrepancy_reviewed",
           "inventory_stock_transfer_discrepancy", discrepancy.id,
           {"transfer_id": str(transfer.id), "discrepancy_code": discrepancy.discrepancy_code,
            "line_count": len(lines)})
    db.commit()
    db.refresh(discrepancy)
    return discrepancy


@router.post(
    "/companies/{company_id}/inventory/transfers/{transfer_id}/discrepancies/{discrepancy_id}/close",
    response_model=InventoryStockTransferDiscrepancyRead,
)
def close_inventory_stock_transfer_discrepancy(
    company_id: UUID,
    transfer_id: UUID,
    discrepancy_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    transfer = db.scalar(select(InventoryStockTransfer).where(
        InventoryStockTransfer.id == transfer_id,
        InventoryStockTransfer.company_id == company_id,
    ).with_for_update())
    discrepancy = db.scalar(select(InventoryStockTransferDiscrepancy).where(
        InventoryStockTransferDiscrepancy.id == discrepancy_id,
        InventoryStockTransferDiscrepancy.company_id == company_id,
        InventoryStockTransferDiscrepancy.transfer_id == transfer_id,
    ).with_for_update())
    if transfer is None or discrepancy is None:
        raise HTTPException(status_code=404, detail="Transfer or discrepancy not found.")
    if discrepancy.status != "reviewed":
        raise HTTPException(status_code=409, detail="Only an independently reviewed discrepancy can be closed.")
    if discrepancy.reviewed_by_user_id != auth.user.id:
        raise HTTPException(status_code=409, detail="The reviewer must close the discrepancy they approved.")
    for location_id in (transfer.source_location_id, transfer.destination_location_id):
        location = db.get(InventoryLocation, location_id)
        if location is None:
            raise HTTPException(status_code=404, detail="Transfer location not found.")
        _require_inventory_location_permission(db, auth, company_id, location, "inventory.transfers.discrepancy.close")

    lines = db.scalars(select(InventoryStockTransferDiscrepancyLine).where(
        InventoryStockTransferDiscrepancyLine.company_id == company_id,
        InventoryStockTransferDiscrepancyLine.discrepancy_id == discrepancy.id,
    )).all()
    try:
        discrepancy.status = "posted"
        discrepancy.posted_at = datetime.now(timezone.utc)
        discrepancy.posted_by_user_id = auth.user.id
        db.flush()
        received_total = db.execute(text("""
            SELECT coalesce(sum(rl.quantity_received),0)
            FROM inventory_stock_transfer_receipt_lines rl
            JOIN inventory_stock_transfer_receipts r
              ON r.id=rl.receipt_id AND r.company_id=rl.company_id
            WHERE r.transfer_id=:transfer_id AND r.company_id=:company_id
              AND r.status='posted'
        """), {"transfer_id": transfer.id, "company_id": company_id}).scalar_one()
        lost_total = db.execute(text("""
            SELECT coalesce(sum(dl.quantity_lost),0)
            FROM inventory_stock_transfer_discrepancy_lines dl
            JOIN inventory_stock_transfer_discrepancies d
              ON d.id=dl.discrepancy_id AND d.company_id=dl.company_id
            WHERE d.transfer_id=:transfer_id AND d.company_id=:company_id
              AND d.status='posted'
        """), {"transfer_id": transfer.id, "company_id": company_id}).scalar_one()
        dispatched_total = db.scalar(select(func.sum(InventoryStockTransferLine.quantity_dispatched)).where(
            InventoryStockTransferLine.company_id == company_id,
            InventoryStockTransferLine.transfer_id == transfer.id,
        ))
        remaining_total = dispatched_total - received_total - lost_total
        if remaining_total == 0:
            transfer.status = "closed_with_discrepancy" if lost_total > 0 else "received"
        else:
            transfer.status = "partially_received" if received_total > 0 else "in_transit"
        db.flush()
        record_inventory_stock_transfer_discrepancy_sync_event(
            db, discrepancy=discrepancy, operation_type="update",
            actor_user_id=auth.user.id,
            changed_fields={"status", "posted_at", "updated_at"},
        )
        record_inventory_stock_transfer_sync_event(
            db, transfer=transfer, operation_type="update",
            actor_user_id=auth.user.id, changed_fields={"status", "updated_at"},
        )
        _audit(db, auth, request, company_id, "inventory.stock_transfer_discrepancy_closed",
               "inventory_stock_transfer_discrepancy", discrepancy.id,
               {"transfer_id": str(transfer.id),
                "discrepancy_code": discrepancy.discrepancy_code,
                "quantity_closed_lost": str(sum((line.quantity_lost for line in lines), Decimal("0"))),
                "transfer_status": transfer.status})
        db.commit()
        db.refresh(discrepancy)
        return discrepancy
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Discrepancy closure exceeds the remaining in-transit quantities or conflicts with posted receipts/losses.") from exc
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/inventory/transfers/{transfer_id}/discrepancies/{discrepancy_id}/cancel",
    response_model=InventoryStockTransferDiscrepancyRead,
)
def cancel_inventory_stock_transfer_discrepancy(
    company_id: UUID,
    transfer_id: UUID,
    discrepancy_id: UUID,
    payload: InventoryStockTransferDiscrepancyCancel,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    transfer = db.scalar(select(InventoryStockTransfer).where(
        InventoryStockTransfer.id == transfer_id,
        InventoryStockTransfer.company_id == company_id,
    ).with_for_update())
    discrepancy = db.scalar(select(InventoryStockTransferDiscrepancy).where(
        InventoryStockTransferDiscrepancy.id == discrepancy_id,
        InventoryStockTransferDiscrepancy.company_id == company_id,
        InventoryStockTransferDiscrepancy.transfer_id == transfer_id,
    ).with_for_update())
    if transfer is None or discrepancy is None:
        raise HTTPException(status_code=404, detail="Transfer or discrepancy not found.")
    if discrepancy.status not in ("draft", "reviewed"):
        raise HTTPException(status_code=409, detail="Only a draft or reviewed discrepancy can be cancelled.")
    if discrepancy.status == "draft":
        location = db.get(InventoryLocation, transfer.destination_location_id)
        if location is None:
            raise HTTPException(status_code=404, detail="Transfer destination location not found.")
        _require_inventory_location_permission(
            db, auth, company_id, location, "inventory.transfers.discrepancy.report"
        )
    else:
        for location_id in (transfer.source_location_id, transfer.destination_location_id):
            location = db.get(InventoryLocation, location_id)
            if location is None:
                raise HTTPException(status_code=404, detail="Transfer location not found.")
            _require_inventory_location_permission(
                db, auth, company_id, location, "inventory.transfers.discrepancy.review"
            )
    discrepancy.status = "cancelled"
    discrepancy.cancelled_at = datetime.now(timezone.utc)
    discrepancy.cancelled_by_user_id = auth.user.id
    discrepancy.cancellation_reason = payload.reason
    db.flush()
    record_inventory_stock_transfer_discrepancy_sync_event(
        db, discrepancy=discrepancy, operation_type="update",
        actor_user_id=auth.user.id,
        changed_fields={"status", "cancelled_at", "updated_at"},
    )
    _audit(db, auth, request, company_id, "inventory.stock_transfer_discrepancy_cancelled",
           "inventory_stock_transfer_discrepancy", discrepancy.id,
           {"transfer_id": str(transfer.id), "discrepancy_code": discrepancy.discrepancy_code,
            "reason": payload.reason})
    db.commit()
    db.refresh(discrepancy)
    return discrepancy
