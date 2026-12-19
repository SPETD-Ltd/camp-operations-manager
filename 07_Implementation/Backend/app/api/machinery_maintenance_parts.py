from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    Employee,
    InventoryItem,
    InventoryLocation,
    InventoryStockIssue,
    InventoryStockRequest,
    InventoryStockTransaction,
    InventoryStockTransactionLine,
    MachineryFuelIssue,
    MachineryMaintenanceEvent,
    MachineryMaintenanceLabourEntry,
    MachineryMaintenancePartIssue,
    MachineryRepairPartIssue,
)
from app.request_context import get_client_ip
from app.schemas.machinery_maintenance_parts import (
    MaintenancePartIssueCreate,
    MaintenancePartIssueRead,
    MaintenanceExecutionSummaryRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event


router = APIRouter(
    prefix="/companies/{company_id}/machinery",
    tags=["Machinery Maintenance Parts"],
)


def _audit(db, auth, request, company_id, event, record):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="machinery_maintenance.parts_issued",
        entity_type="machinery_maintenance_event",
        entity_id=event.id,
        details={
            "maintenance_part_issue_id": str(record.id),
            "machinery_asset_id": str(record.machinery_asset_id),
            "stock_issue_id": str(record.stock_issue_id),
            "stock_transaction_line_id": str(record.stock_transaction_line_id),
            "item_id": str(record.item_id),
            "quantity_issued": str(record.quantity),
            "unit": record.unit,
            "issued_to_employee_id": str(record.issued_to_employee_id),
            "project_id": str(record.project_id) if record.project_id else None,
            "measure": "issued_quantity_not_consumption",
        },
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )


@router.post(
    "/maintenance-events/{event_id}/parts-issues",
    response_model=MaintenancePartIssueRead,
    status_code=201,
)
def record_maintenance_parts_issue(
    company_id: UUID,
    event_id: UUID,
    payload: MaintenancePartIssueCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.manage")
    require_company_permission(db, auth, company_id, "inventory.issues.read")

    event = db.scalar(
        select(MachineryMaintenanceEvent)
        .where(
            MachineryMaintenanceEvent.id == event_id,
            MachineryMaintenanceEvent.company_id == company_id,
        )
        .with_for_update()
    )
    if event is None:
        raise HTTPException(404, "Maintenance event not found.")
    if event.status == "cancelled":
        raise HTTPException(409, "Cancelled maintenance cannot receive parts issue records.")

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

    already_attributed = any((
        db.scalar(select(MachineryMaintenancePartIssue.id).where(
            MachineryMaintenancePartIssue.company_id == company_id,
            MachineryMaintenancePartIssue.stock_transaction_line_id == line.id,
        )),
        db.scalar(select(MachineryRepairPartIssue.id).where(
            MachineryRepairPartIssue.company_id == company_id,
            MachineryRepairPartIssue.stock_transaction_line_id == line.id,
        )),
        db.scalar(select(MachineryFuelIssue.id).where(
            MachineryFuelIssue.company_id == company_id,
            MachineryFuelIssue.stock_transaction_line_id == line.id,
        )),
    ))
    if already_attributed:
        raise HTTPException(409, "This inventory issue line is already attributed to another machinery record.")

    record = MachineryMaintenancePartIssue(
        company_id=company_id,
        maintenance_event_id=event.id,
        machinery_asset_id=event.machinery_asset_id,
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
        _audit(db, auth, request, company_id, event, record)
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            409,
            "The maintenance parts attribution conflicts with an existing record or company relationship.",
        ) from exc
    except Exception:
        db.rollback()
        raise


@router.get(
    "/maintenance-events/{event_id}/parts-issues",
    response_model=list[MaintenancePartIssueRead],
)
def list_maintenance_parts_issues(
    company_id: UUID,
    event_id: UUID,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "machinery.read")
    require_company_permission(db, auth, company_id, "inventory.issues.read")
    event = db.scalar(select(MachineryMaintenanceEvent).where(
        MachineryMaintenanceEvent.id == event_id,
        MachineryMaintenanceEvent.company_id == company_id,
    ))
    if event is None:
        raise HTTPException(404, "Maintenance event not found.")
    return db.scalars(
        select(MachineryMaintenancePartIssue).where(
            MachineryMaintenancePartIssue.company_id == company_id,
            MachineryMaintenancePartIssue.maintenance_event_id == event.id,
        ).order_by(
            MachineryMaintenancePartIssue.issued_at.desc(),
            MachineryMaintenancePartIssue.created_at.desc(),
            MachineryMaintenancePartIssue.id.desc(),
        ).offset(offset).limit(limit)
    ).all()



@router.get(
    "/maintenance-events/{event_id}/execution-summary",
    response_model=MaintenanceExecutionSummaryRead,
)
def get_maintenance_execution_summary(
    company_id: UUID,
    event_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    """Read-only roll-up of recorded labour and inventory parts issued to an event."""
    require_company_permission(db, auth, company_id, "machinery.read")
    require_company_permission(db, auth, company_id, "inventory.issues.read")

    event = db.scalar(select(MachineryMaintenanceEvent).where(
        MachineryMaintenanceEvent.id == event_id,
        MachineryMaintenanceEvent.company_id == company_id,
    ))
    if event is None:
        raise HTTPException(404, "Maintenance event not found.")

    labour_rows = db.execute(
        select(
            Employee.id,
            Employee.employee_number,
            Employee.first_name,
            Employee.last_name,
            func.count(MachineryMaintenanceLabourEntry.id),
            func.coalesce(func.sum(MachineryMaintenanceLabourEntry.minutes_spent), 0),
        )
        .join(
            MachineryMaintenanceLabourEntry,
            (MachineryMaintenanceLabourEntry.employee_id == Employee.id)
            & (MachineryMaintenanceLabourEntry.company_id == Employee.company_id),
        )
        .where(
            MachineryMaintenanceLabourEntry.company_id == company_id,
            MachineryMaintenanceLabourEntry.maintenance_event_id == event_id,
        )
        .group_by(Employee.id, Employee.employee_number, Employee.first_name, Employee.last_name)
        .order_by(Employee.employee_number, Employee.id)
    ).all()

    parts_rows = db.execute(
        select(
            InventoryItem.id,
            InventoryItem.item_code,
            InventoryItem.name,
            MachineryMaintenancePartIssue.unit,
            func.count(MachineryMaintenancePartIssue.id),
            func.sum(MachineryMaintenancePartIssue.quantity),
        )
        .join(
            MachineryMaintenancePartIssue,
            (MachineryMaintenancePartIssue.item_id == InventoryItem.id)
            & (MachineryMaintenancePartIssue.company_id == InventoryItem.company_id),
        )
        .where(
            MachineryMaintenancePartIssue.company_id == company_id,
            MachineryMaintenancePartIssue.maintenance_event_id == event_id,
        )
        .group_by(
            InventoryItem.id, InventoryItem.item_code, InventoryItem.name,
            MachineryMaintenancePartIssue.unit,
        )
        .order_by(InventoryItem.item_code, MachineryMaintenancePartIssue.unit, InventoryItem.id)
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
    parts = [
        {
            "item_id": row[0],
            "item_code": row[1],
            "item_name": row[2],
            "unit": row[3],
            "issue_count": row[4],
            "quantity_issued": row[5],
        }
        for row in parts_rows
    ]
    return {
        "event_id": event.id,
        "machinery_asset_id": event.machinery_asset_id,
        "status": event.status,
        "started_at": event.started_at,
        "performed_at": event.performed_at,
        "labour_entry_count": sum(item["entry_count"] for item in labour),
        "total_labour_minutes": sum(item["total_minutes"] for item in labour),
        "labour_by_employee": labour,
        "parts_issue_count": sum(item["issue_count"] for item in parts),
        "parts_issued": parts,
        "measure": "issued_quantity_not_consumption",
    }
