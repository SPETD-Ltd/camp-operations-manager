from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    InventoryItem,
    InventoryLocation,
    InventoryGoodsReceipt,
    InventoryGoodsReceiptLine,
    InventoryStockRequest,
    InventoryStockRequestLine,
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
    require_company_permission(db, auth, company_id, "inventory.receipts.receive")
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
    require_company_permission(db, auth, company_id, "inventory.receipts.receive")
    receipt = db.scalar(select(InventoryGoodsReceipt).where(
        InventoryGoodsReceipt.id == receipt_id,
        InventoryGoodsReceipt.company_id == company_id,
    ).with_for_update())
    if receipt is None:
        raise HTTPException(status_code=404, detail="Goods receipt not found.")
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
    require_company_permission(db, auth, company_id, "inventory.requests.submit")
    stock_request = db.scalar(select(InventoryStockRequest).where(
        InventoryStockRequest.id == request_id,
        InventoryStockRequest.company_id == company_id,
    ).with_for_update())
    if stock_request is None:
        raise HTTPException(status_code=404, detail="Stock request not found.")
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
    require_company_permission(db, auth, company_id, "inventory.requests.approve")
    stock_request = db.scalar(select(InventoryStockRequest).where(
        InventoryStockRequest.id == request_id,
        InventoryStockRequest.company_id == company_id,
    ).with_for_update())
    if stock_request is None:
        raise HTTPException(status_code=404, detail="Stock request not found.")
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
