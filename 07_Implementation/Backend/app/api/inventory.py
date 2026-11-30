from datetime import datetime, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import and_, func, or_, select, text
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
    InventoryStockReservation,
    CompanyMembership, MembershipRole, Role, RolePermission, Permission,
    InventoryStockTransaction,
    InventoryStockTransactionLine,
    InventoryReorderAlert,
    InventoryReorderAlertEvent,
    InventoryReorderThreshold,
)
from app.request_context import get_client_ip
from app.schemas.inventory import (
    InventoryAvailabilityRead,
    InventoryGoodsReceiptCreate,
    InventoryGoodsReceiptRead,
    InventoryItemCreate,
    InventoryItemRead,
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
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event


router = APIRouter(tags=["Inventory"])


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


@router.get("/companies/{company_id}/inventory/locations", response_model=list[InventoryLocationRead])
def list_inventory_locations(
    company_id: UUID,
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "inventory.locations.read")
    statement = select(InventoryLocation).where(InventoryLocation.company_id == company_id)
    if active_only:
        statement = statement.where(InventoryLocation.is_active.is_(True))
    return db.scalars(statement.order_by(InventoryLocation.location_code)).all()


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
    require_company_permission(db, auth, company_id, "inventory.stock.read")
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
    return [dict(row) for row in rows]


@router.post("/companies/{company_id}/inventory/reorder-thresholds", response_model=InventoryReorderThresholdRead, status_code=201)
def create_inventory_reorder_threshold(
    company_id: UUID,
    payload: InventoryReorderThresholdCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "inventory.thresholds.manage")
    threshold = InventoryReorderThreshold(
        company_id=company_id,
        created_by_user_id=auth.user.id,
        **payload.model_dump(),
    )
    db.add(threshold)
    try:
        db.flush()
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
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "inventory.alerts.read")
    statement = select(InventoryReorderAlert).where(InventoryReorderAlert.company_id == company_id)
    if status_filter:
        statement = statement.where(InventoryReorderAlert.status == status_filter)
    return db.scalars(statement.order_by(InventoryReorderAlert.last_detected_at.desc())).all()


@router.get("/companies/{company_id}/inventory/reorder-alerts/{alert_id}/events", response_model=list[InventoryReorderAlertEventRead])
def list_inventory_reorder_alert_events(
    company_id: UUID,
    alert_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "inventory.alerts.read")
    alert = db.scalar(select(InventoryReorderAlert.id).where(
        InventoryReorderAlert.id == alert_id,
        InventoryReorderAlert.company_id == company_id,
    ))
    if alert is None:
        raise HTTPException(status_code=404, detail="Reorder alert not found.")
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
    require_company_permission(db, auth, company_id, "inventory.alerts.acknowledge")
    alert = db.scalar(select(InventoryReorderAlert).where(
        InventoryReorderAlert.id == alert_id,
        InventoryReorderAlert.company_id == company_id,
    ).with_for_update())
    if alert is None:
        raise HTTPException(status_code=404, detail="Reorder alert not found.")
    if alert.status != "open":
        raise HTTPException(status_code=409, detail="Only an open reorder alert can be acknowledged.")
    alert.status = "acknowledged"
    alert.acknowledged_at = datetime.now(timezone.utc)
    alert.acknowledged_by_user_id = auth.user.id
    try:
        db.flush()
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
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "inventory.receipts.read")
    statement = select(InventoryGoodsReceipt).where(InventoryGoodsReceipt.company_id == company_id)
    if status_filter:
        statement = statement.where(InventoryGoodsReceipt.status == status_filter)
    return db.scalars(statement.order_by(InventoryGoodsReceipt.received_at.desc())).all()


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
    ).with_for_update())
    if receipt is None:
        raise HTTPException(status_code=404, detail="Goods receipt not found.")
    location = db.scalar(select(InventoryLocation).where(
        InventoryLocation.id == receipt.location_id,
        InventoryLocation.company_id == company_id,
    ))
    if location is None:
        raise HTTPException(status_code=404, detail="Goods receipt location not found.")
    _require_inventory_location_permission(db, auth, company_id, location, "inventory.receipts.receive")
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
    require_company_permission(db, auth, company_id, "inventory.requests.read")
    statement = select(InventoryStockRequest).where(InventoryStockRequest.company_id == company_id)
    if status_filter:
        statement = statement.where(InventoryStockRequest.status == status_filter)
    return db.scalars(statement.order_by(InventoryStockRequest.requested_at.desc())).all()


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
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "inventory.issues.read")
    statement = select(InventoryStockIssue).where(
        InventoryStockIssue.company_id == company_id
    )
    if request_id is not None:
        statement = statement.where(InventoryStockIssue.request_id == request_id)
    if status_filter:
        statement = statement.where(InventoryStockIssue.status == status_filter)
    return db.scalars(
        statement.order_by(InventoryStockIssue.issued_at.desc(), InventoryStockIssue.id)
    ).all()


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

    employee = db.execute(
        text("SELECT id FROM employees WHERE id=:employee_id AND company_id=:company_id AND is_active IS TRUE"),
        {"employee_id": payload.issued_to_employee_id, "company_id": company_id},
    ).first()
    if employee is None:
        raise HTTPException(status_code=422, detail="The receiving employee is not active in this company.")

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
        for index, issue_line in enumerate(payload.lines, start=1):
            request_line = request_lines_by_id[issue_line.request_line_id]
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

            db.add(InventoryStockTransactionLine(
                company_id=company_id,
                transaction_id=transaction.id,
                line_number=index,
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
            if reservation is not None:
                issued_reservation_ids.append(reservation.id)

        db.flush()
        transaction.status = "posted"
        transaction.posted_at = now
        transaction.posted_by_user_id = auth.user.id
        db.flush()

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
        _audit(
            db, auth, request, company_id, "inventory.stock_issued",
            "inventory_stock_issue", issue.id,
            {
                "issue_code": issue.issue_code,
                "request_id": str(stock_request.id),
                "location_id": str(location.id),
                "issued_to_employee_id": str(issue.issued_to_employee_id),
                "stock_transaction_id": str(transaction.id),
                "line_count": len(payload.lines),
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
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "inventory.reservations.read")
    statement = select(InventoryStockReservation).where(
        InventoryStockReservation.company_id == company_id
    )
    if request_line_id is not None:
        statement = statement.where(InventoryStockReservation.request_line_id == request_line_id)
    if location_id is not None:
        statement = statement.where(InventoryStockReservation.location_id == location_id)
    if status_filter:
        statement = statement.where(InventoryStockReservation.status == status_filter)
    return db.scalars(
        statement.order_by(InventoryStockReservation.reserved_at.desc(), InventoryStockReservation.id)
    ).all()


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
    stock_request = db.scalar(
        select(InventoryStockRequest)
        .where(
            InventoryStockRequest.id == request_line.request_id,
            InventoryStockRequest.company_id == company_id,
        )
        .with_for_update()
    )
    if stock_request is None:
        raise HTTPException(status_code=404, detail="Stock request not found.")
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
    status_filter: str | None = Query(default=None, alias="status", pattern="^(draft|posted)$"),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "inventory.returns.read")
    statement = select(InventoryStockReturn).where(
        InventoryStockReturn.company_id == company_id
    )
    if original_issue_id is not None:
        statement = statement.where(InventoryStockReturn.original_issue_id == original_issue_id)
    if status_filter:
        statement = statement.where(InventoryStockReturn.status == status_filter)
    return db.scalars(
        statement.order_by(InventoryStockReturn.returned_at.desc(), InventoryStockReturn.id)
    ).all()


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

    active_employees = db.execute(
        text("""
            SELECT count(*)
            FROM employees
            WHERE company_id=:company_id
              AND id IN (:returner_id, :receiver_id)
              AND is_active IS TRUE
        """),
        {
            "company_id": company_id,
            "returner_id": payload.returned_by_employee_id,
            "receiver_id": payload.received_by_employee_id,
        },
    ).scalar_one()
    if active_employees != 2:
        raise HTTPException(status_code=422, detail="Returning and receiving employees must both be active in this company.")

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
            original_line = db.scalar(
                select(InventoryStockTransactionLine)
                .where(
                    InventoryStockTransactionLine.id == return_line_payload.original_issue_transaction_line_id,
                    InventoryStockTransactionLine.transaction_id == original_issue.stock_transaction_id,
                    InventoryStockTransactionLine.company_id == company_id,
                    InventoryStockTransactionLine.movement_type == "issue",
                )
                .with_for_update()
            )
            if original_line is None:
                raise HTTPException(status_code=422, detail="Every return line must refer to an issue movement on the selected original issue.")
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
                          AND r.status='posted' AND rt.status='posted'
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
            ))

        db.flush()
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
