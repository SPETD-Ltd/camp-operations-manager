"""Domain-safe outbox event helpers for supported operational entities."""

import uuid
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Department,
    Employee,
    EmploymentAssignment,
    EmploymentPeriod,
    EmploymentStatusEvent,
    InventoryItem,
    InventoryLocation,
    InventoryStockTransaction,
    InventoryStockTransactionLine,
    InventoryStockRequest,
    InventoryStockRequestLine,
    InventoryGoodsReceipt, InventoryGoodsReceiptLine,
    InventoryStockCount, InventoryStockCountLine,
    InventoryStockAdjustment, InventoryStockAdjustmentLine,
    InventoryContainerReclassification, InventoryContainerReclassificationLine,
    InventoryReorderThreshold, InventoryReorderAlert, InventoryReorderAlertEvent,
    InventoryStockReservation,
    InventoryStockIssue,
    InventoryStockReturn,
    InventoryStockReturnLine,
    InventoryStockTransfer,
    InventoryStockTransferLine,
    InventoryStockTransferReceipt,
    InventoryStockTransferReceiptLine,
    InventoryStockTransferDiscrepancy,
    InventoryStockTransferDiscrepancyLine,
    InventoryToolAsset,
    InventoryToolEvent,
    InventoryToolCustodyHandover,
    InventoryToolCustodyHandoverLine,
    InventoryToolMissingInvestigation,
    Site,
    OperationalTask,
    OperationalTaskContributor,
    OperationalTaskAssignmentHistory,
    OperationalTaskWorkforceRequirement,
    OperationalTaskStatusHistory,
    Position,
    Project,
    ProjectDepartmentAssignment,
    ProjectSiteAssignment,
    ProjectTeamAppointment,
    ReferenceDataCategory,
    ReferenceDataItem,
    ReferenceDataItemVersion,
)
from app.services.sync_outbox import record_sync_outbox_event
from app.services.inventory_sync_projection import (
    inventory_stock_transaction_projection,
    inventory_stock_reservation_projection,
)
from app.services.inventory_stock_request_sync_projection import (
    inventory_stock_request_projection,
)
from app.services.inventory_source_document_sync_projection import (
    inventory_stock_issue_projection,
    inventory_stock_return_projection,
)
from app.services.inventory_control_sync_projection import (
    inventory_goods_receipt_projection, inventory_stock_count_projection,
    inventory_stock_adjustment_projection, inventory_container_reclassification_projection,
    inventory_reorder_threshold_projection, inventory_reorder_alert_acknowledgement_projection,
)
from app.services.inventory_transfer_sync_projection import (
    inventory_stock_transfer_projection,
    inventory_stock_transfer_receipt_projection,
    inventory_stock_transfer_discrepancy_projection,
)
from app.services.inventory_tool_sync_projection import (
    inventory_tool_asset_projection,
    inventory_tool_event_projection,
    inventory_tool_custody_handover_projection,
    inventory_tool_missing_investigation_projection,
)
from app.sync_policy import get_sync_entity_policy


def _project_sync_values(project: Project) -> dict:
    return {
        "code": project.code,
        "name": project.name,
        "description": project.description,
        "start_date": project.start_date.isoformat() if project.start_date else None,
        "end_date": project.end_date.isoformat() if project.end_date else None,
        "status": project.status,
        "priority": project.priority,
        "is_active": project.is_active,
    }


def record_project_sync_event(
    db: Session,
    *,
    project: Project,
    actor_user_id,
    operation_type: str,
    changed_fields: Iterable[str] | None = None,
):
    """Record the allowlisted project fields changed by one business mutation.

    Call only after the project row has been flushed, in the same transaction
    as the project mutation. Project visibility is company/project scoped;
    site and department relationship rows do not grant project-register access.
    """
    policy = get_sync_entity_policy("project")
    values = _project_sync_values(project)
    if operation_type == "create":
        allowed_fields = policy.create_fields
        selected_fields = allowed_fields
    elif operation_type == "update":
        allowed_fields = policy.update_fields
        selected_fields = set(changed_fields or ())
    else:
        raise ValueError("Project sync events support create and update only.")

    unsupported = set(selected_fields) - allowed_fields
    if unsupported:
        raise ValueError(
            "Project sync event contains fields outside the registry: "
            + ", ".join(sorted(unsupported))
        )
    payload = {
        field: values[field]
        for field in sorted(selected_fields)
    }
    if not payload:
        raise ValueError("A project sync event must contain at least one changed field.")

    return record_sync_outbox_event(
        db,
        company_id=project.company_id,
        entity_type="project",
        entity_id=project.id,
        operation_type=operation_type,
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_organisation_reference_sync_event(
    db: Session,
    *,
    record: Site | Department | Position,
    entity_type: str,
    actor_user_id,
    operation_type: str,
    changed_fields: Iterable[str] | None = None,
):
    """Record safe company reference changes for GM replica delivery.

    Site, Department and Position are company-wide operational reference records.
    Their payloads contain only stable codes, display names, descriptions,
    active state and the Position rain-day eligibility flag. No client-supplied
    fields or ORM serialisation is used.
    """
    expected_type = {
        "site": Site,
        "department": Department,
        "position": Position,
    }.get(entity_type)
    if expected_type is None or type(record) is not expected_type:
        raise ValueError("The record does not match the registered reference entity.")
    policy = get_sync_entity_policy(entity_type)
    values = {
        "code": record.code,
        "name": record.name,
        "description": record.description,
        "is_active": record.is_active,
    }
    if isinstance(record, Position):
        values["rain_day_eligible"] = record.rain_day_eligible
    if operation_type == "create":
        allowed_fields = policy.create_fields
        selected_fields = allowed_fields
    elif operation_type == "update":
        allowed_fields = policy.update_fields
        selected_fields = set(changed_fields or ())
    else:
        raise ValueError("Reference sync events support create and update only.")

    unsupported = set(selected_fields) - allowed_fields
    if unsupported:
        raise ValueError(
            f"{entity_type.title()} sync event contains fields outside the registry: "
            + ", ".join(sorted(unsupported))
        )
    payload = {field: values[field] for field in sorted(selected_fields)}
    if not payload:
        return None
    return record_sync_outbox_event(
        db,
        company_id=record.company_id,
        entity_type=entity_type,
        entity_id=record.id,
        operation_type=operation_type,
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_reference_data_sync_event(
    db: Session,
    *,
    record: ReferenceDataCategory | ReferenceDataItem | ReferenceDataItemVersion,
    entity_type: str,
    actor_user_id,
    operation_type: str = "create",
):
    """Append a safe event for immutable/effective-dated company reference data.

    Creator IDs are retained in the outbox actor metadata, not duplicated in
    payloads. Item versions remain append-only create events; category active
    state is the only mutable category field represented here.
    """
    expected_types = {
        "reference_category": ReferenceDataCategory,
        "reference_item": ReferenceDataItem,
        "reference_item_version": ReferenceDataItemVersion,
    }
    expected_type = expected_types.get(entity_type)
    if expected_type is None or type(record) is not expected_type:
        raise ValueError("The record does not match the registered reference-data entity.")

    if isinstance(record, ReferenceDataCategory):
        values = {
            "code": record.code,
            "name": record.name,
            "description": record.description,
            "owner_module": record.owner_module,
            "allow_custom_values": record.allow_custom_values,
            "is_hierarchical": record.is_hierarchical,
            "is_active": record.is_active,
        }
    elif isinstance(record, ReferenceDataItem):
        values = {
            "category_id": str(record.category_id),
            "code": record.code,
        }
    else:
        values = {
            "category_id": str(record.category_id),
            "item_id": str(record.item_id),
            "version_number": record.version_number,
            "display_name": record.display_name,
            "description": record.description,
            "parent_item_id": (
                str(record.parent_item_id) if record.parent_item_id else None
            ),
            "effective_from": record.effective_from.isoformat(),
            "is_active": record.is_active,
            "change_reason": record.change_reason,
        }

    policy = get_sync_entity_policy(entity_type)
    if operation_type == "create":
        allowed_fields = policy.create_fields
        selected_fields = allowed_fields
    elif operation_type == "update":
        allowed_fields = policy.update_fields
        selected_fields = {"is_active"}
    else:
        raise ValueError("Reference-data sync supports create and approved update events only.")

    unsupported = set(selected_fields) - allowed_fields
    if unsupported:
        raise ValueError(
            f"{entity_type} sync event contains fields outside the registry: "
            + ", ".join(sorted(unsupported))
        )
    payload = {field: values[field] for field in sorted(selected_fields)}
    return record_sync_outbox_event(
        db,
        company_id=record.company_id,
        entity_type=entity_type,
        entity_id=record.id,
        operation_type=operation_type,
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_employment_assignment_sync_event(
    db: Session,
    *,
    assignment: EmploymentAssignment,
    actor_user_id,
    operation_type: str,
    changed_fields: Iterable[str] | None = None,
):
    """Record operational assignment fields, excluding free-text notes.

    Assignment identity and scope are required by the two full GM replicas.
    Notes remain outside the sync payload because they are unstructured and
    may contain private details. Employee visibility refresh events remain a
    separate marker for changes to site/department/project/start-date scope.
    """
    if type(assignment) is not EmploymentAssignment:
        raise ValueError(
            "The record does not match the registered employment assignment entity."
        )
    policy = get_sync_entity_policy("employment_assignment")
    values = {
        "employee_id": str(assignment.employee_id),
        "site_id": str(assignment.site_id),
        "department_id": (
            str(assignment.department_id) if assignment.department_id else None
        ),
        "project_id": (
            str(assignment.project_id) if assignment.project_id else None
        ),
        "position_id": str(assignment.position_id),
        "start_date": assignment.start_date.isoformat(),
        "end_date": assignment.end_date.isoformat() if assignment.end_date else None,
    }
    if operation_type == "create":
        allowed_fields = policy.create_fields
        selected_fields = set(allowed_fields)
    elif operation_type == "update":
        allowed_fields = policy.update_fields
        selected_fields = set(changed_fields or ())
        excluded_fields = selected_fields - allowed_fields
        unexpected_fields = excluded_fields - {"notes"}
        if unexpected_fields:
            raise ValueError(
                "Employment assignment sync event contains fields outside the registry: "
                + ", ".join(sorted(unexpected_fields))
            )
        selected_fields &= allowed_fields
    else:
        raise ValueError(
            "Employment assignment sync events support create and update only."
        )

    unsupported = selected_fields - allowed_fields
    if unsupported:
        raise ValueError(
            "Employment assignment sync event contains fields outside the registry: "
            + ", ".join(sorted(unsupported))
        )
    payload = {field: values[field] for field in sorted(selected_fields)}
    if not payload:
        return None
    return record_sync_outbox_event(
        db,
        company_id=assignment.company_id,
        entity_type="employment_assignment",
        entity_id=assignment.id,
        operation_type=operation_type,
        payload=payload,
        actor_user_id=actor_user_id,
    )

def record_project_relationship_sync_event(
    db: Session,
    *,
    record: ProjectSiteAssignment | ProjectDepartmentAssignment | ProjectTeamAppointment,
    entity_type: str,
    actor_user_id,
    operation_type: str,
    changed_fields: Iterable[str] | None = None,
):
    """Record date-ranged project/site/department/team relationships.

    Free-text notes and assigning-user IDs are deliberately excluded. The
    authenticated actor is preserved in outbox metadata. Team appointment
    scope-of-responsibility is retained as operational role information.
    """
    expected_types = {
        "project_site_assignment": ProjectSiteAssignment,
        "project_department_assignment": ProjectDepartmentAssignment,
        "project_team_appointment": ProjectTeamAppointment,
    }
    expected_type = expected_types.get(entity_type)
    if expected_type is None or type(record) is not expected_type:
        raise ValueError("The record does not match the registered project relationship entity.")

    if isinstance(record, ProjectSiteAssignment):
        values = {
            "project_id": str(record.project_id),
            "site_id": str(record.site_id),
            "relationship_type": record.relationship_type,
            "start_date": record.start_date.isoformat(),
            "end_date": record.end_date.isoformat() if record.end_date else None,
        }
    elif isinstance(record, ProjectDepartmentAssignment):
        values = {
            "project_id": str(record.project_id),
            "department_id": str(record.department_id),
            "relationship_type": record.relationship_type,
            "start_date": record.start_date.isoformat(),
            "end_date": record.end_date.isoformat() if record.end_date else None,
        }
    else:
        values = {
            "project_id": str(record.project_id),
            "employee_id": str(record.employee_id),
            "responsibility": record.responsibility,
            "start_date": record.start_date.isoformat(),
            "end_date": record.end_date.isoformat() if record.end_date else None,
            "scope_of_responsibility": record.scope_of_responsibility,
        }

    policy = get_sync_entity_policy(entity_type)
    if operation_type == "create":
        allowed_fields = policy.create_fields
        selected_fields = set(allowed_fields)
    elif operation_type == "update":
        allowed_fields = policy.update_fields
        selected_fields = set(changed_fields or ())
    else:
        raise ValueError("Project relationship sync events support create and update only.")

    unsupported = selected_fields - allowed_fields
    if unsupported:
        raise ValueError(
            f"{entity_type} sync event contains fields outside the registry: "
            + ", ".join(sorted(unsupported))
        )
    payload = {field: values[field] for field in sorted(selected_fields)}
    if not payload:
        return None
    return record_sync_outbox_event(
        db,
        company_id=record.company_id,
        entity_type=entity_type,
        entity_id=record.id,
        operation_type=operation_type,
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_employee_sync_event(
    db: Session,
    *,
    employee: Employee,
    actor_user_id,
    operation_type: str,
    changed_fields: Iterable[str] | None = None,
):
    """Record only employee fields approved for the sync projection.

    Middle name and all other non-delivery fields remain outside the outbox.
    Assignment changes use the explicit scope-refresh helper below.
    """
    policy = get_sync_entity_policy("employee")
    values = {
        "employee_number": employee.employee_number,
        "first_name": employee.first_name,
        "last_name": employee.last_name,
        "preferred_name": employee.preferred_name,
        "is_active": employee.is_active,
    }
    if operation_type == "create":
        allowed_fields = policy.create_fields
        selected_fields = allowed_fields
    elif operation_type == "update":
        allowed_fields = policy.update_fields
        selected_fields = set(changed_fields or ()) & allowed_fields
    else:
        raise ValueError("Employee sync events support create and update only.")

    payload = {field: values[field] for field in sorted(selected_fields)}
    if not payload:
        return None
    return record_sync_outbox_event(
        db,
        company_id=employee.company_id,
        entity_type="employee",
        entity_id=employee.id,
        operation_type=operation_type,
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_employee_scope_refresh_event(
    db: Session,
    *,
    employee: Employee,
    actor_user_id,
):
    """Emit a safe employee update marker after assignment visibility changes."""
    return record_employee_sync_event(
        db,
        employee=employee,
        actor_user_id=actor_user_id,
        operation_type="update",
        changed_fields={"is_active"},
    )

def record_task_sync_event(
    db: Session,
    *,
    task: OperationalTask,
    actor_user_id,
    operation_type: str,
    changed_fields: Iterable[str] | None = None,
):
    """Record safe Task root changes without actor IDs or lifecycle free text.

    The event is transactional with the task mutation. Device-specific
    reference visibility is resolved later by the delivery serializer, never
    copied into this company outbox payload.
    """
    policy = get_sync_entity_policy("task")
    values = {
        "project_id": str(task.project_id),
        "task_code": task.task_code,
        "title": task.title,
        "description": task.description,
        "expected_outcome": task.expected_outcome,
        "category_code": task.category_code,
        "priority": task.priority,
        "plan_revision_id": str(task.plan_revision_id) if task.plan_revision_id else None,
        "stage_id": str(task.stage_id) if task.stage_id else None,
        "activity_id": str(task.activity_id) if task.activity_id else None,
        "project_location_id": str(task.project_location_id) if task.project_location_id else None,
        "responsible_employee_id": str(task.responsible_employee_id) if task.responsible_employee_id else None,
        "planned_start_date": task.planned_start_date.isoformat() if task.planned_start_date else None,
        "target_completion_date": task.target_completion_date.isoformat() if task.target_completion_date else None,
        "expected_duration_hours": str(task.expected_duration_hours) if task.expected_duration_hours is not None else None,
        "completion_criteria": task.completion_criteria,
        "approval_required": task.approval_required,
        "acknowledgement_required": task.acknowledgement_required,
        "verification_required": task.verification_required,
        "status": task.status,
        "acknowledged_at": task.acknowledged_at.isoformat() if task.acknowledged_at else None,
        "actual_start_at": task.actual_start_at.isoformat() if task.actual_start_at else None,
        "blocked_at": task.blocked_at.isoformat() if task.blocked_at else None,
        "suspended_at": task.suspended_at.isoformat() if task.suspended_at else None,
        "cancelled_at": task.cancelled_at.isoformat() if task.cancelled_at else None,
        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
        "verified_at": task.verified_at.isoformat() if task.verified_at else None,
    }
    if operation_type == "create":
        allowed_fields = policy.create_fields
        selected_fields = set(allowed_fields)
    elif operation_type == "update":
        allowed_fields = policy.update_fields
        selected_fields = set(changed_fields or ())
    else:
        raise ValueError("Task sync events support create and update only.")

    unsupported = set(selected_fields) - allowed_fields
    if unsupported:
        raise ValueError(
            "Task sync event contains fields outside the registry: "
            + ", ".join(sorted(unsupported))
        )
    payload = {field: values[field] for field in sorted(selected_fields)}
    if not payload:
        return None
    return record_sync_outbox_event(
        db,
        company_id=task.company_id,
        entity_type="task",
        entity_id=task.id,
        operation_type=operation_type,
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_task_status_history_sync_event(
    db: Session,
    *,
    history: OperationalTaskStatusHistory,
    actor_user_id,
):
    """Append a minimal status-history event without reason or actor identity."""
    policy = get_sync_entity_policy("task_status_history")
    if history.id is None:
        history.id = uuid.uuid4()
    values = {
        "project_id": str(history.project_id),
        "task_id": str(history.task_id),
        "previous_status": history.previous_status,
        "new_status": history.new_status,
        "changed_at": history.changed_at.isoformat(),
    }
    payload = {
        field: values[field]
        for field in sorted(policy.create_fields)
    }
    return record_sync_outbox_event(
        db,
        company_id=history.company_id,
        entity_type="task_status_history",
        entity_id=history.id,
        operation_type="create",
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_task_assignment_history_sync_event(
    db: Session,
    *,
    history: OperationalTaskAssignmentHistory,
    actor_user_id,
):
    """Append a minimal assignment-history marker without employee or actor IDs."""
    policy = get_sync_entity_policy("task_assignment_history")
    if history.id is None:
        history.id = uuid.uuid4()
    values = {
        "project_id": str(history.project_id),
        "task_id": str(history.task_id),
        "assigned_at": history.assigned_at.isoformat(),
    }
    payload = {field: values[field] for field in sorted(policy.create_fields)}
    return record_sync_outbox_event(
        db,
        company_id=history.company_id,
        entity_type="task_assignment_history",
        entity_id=history.id,
        operation_type="create",
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_task_contributor_sync_event(
    db: Session,
    *,
    contributor: OperationalTaskContributor,
    actor_user_id,
    operation_type: str,
):
    """Emit contributor membership changes without notes, roles or actor IDs."""
    policy = get_sync_entity_policy("task_contributor")
    values = {
        "project_id": str(contributor.project_id),
        "task_id": str(contributor.task_id),
        "added_at": contributor.added_at.isoformat(),
        "ended_at": contributor.ended_at.isoformat() if contributor.ended_at else None,
    }
    if operation_type == "create":
        selected_fields = set(policy.create_fields)
    elif operation_type == "update":
        selected_fields = {"ended_at"}
    else:
        raise ValueError("Task contributor sync events support create and update only.")
    unsupported = selected_fields - (
        policy.create_fields if operation_type == "create" else policy.update_fields
    )
    if unsupported:
        raise ValueError(
            "Task contributor sync event contains fields outside the registry: "
            + ", ".join(sorted(unsupported))
        )
    payload = {field: values[field] for field in sorted(selected_fields)}
    return record_sync_outbox_event(
        db,
        company_id=contributor.company_id,
        entity_type="task_contributor",
        entity_id=contributor.id,
        operation_type=operation_type,
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_task_dependency_sync_event(
    db: Session,
    *,
    dependency,
    actor_user_id,
    operation_type: str,
):
    """Emit safe Task dependency edges without reason or actor identities."""
    policy = get_sync_entity_policy("task_dependency")
    values = {
        "project_id": str(dependency.project_id),
        "prerequisite_task_id": str(dependency.prerequisite_task_id),
        "dependent_task_id": str(dependency.dependent_task_id),
        "relationship_type": dependency.relationship_type,
        "lag_days": dependency.lag_days,
        "is_active": dependency.is_active,
        "created_at": dependency.created_at.isoformat() if dependency.created_at else None,
        "ended_at": dependency.ended_at.isoformat() if dependency.ended_at else None,
    }
    if operation_type == "create":
        selected_fields = set(policy.create_fields)
    elif operation_type == "update":
        selected_fields = {"is_active", "ended_at"}
    else:
        raise ValueError("Task dependency sync events support create and update only.")
    unsupported = selected_fields - (
        policy.create_fields if operation_type == "create" else policy.update_fields
    )
    if unsupported:
        raise ValueError(
            "Task dependency sync event contains fields outside the registry: "
            + ", ".join(sorted(unsupported))
        )
    payload = {field: values[field] for field in sorted(selected_fields)}
    return record_sync_outbox_event(
        db,
        company_id=dependency.company_id,
        entity_type="task_dependency",
        entity_id=dependency.id,
        operation_type=operation_type,
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_task_workforce_requirement_sync_event(
    db: Session,
    *,
    requirement: OperationalTaskWorkforceRequirement,
    actor_user_id,
    operation_type: str,
):
    """Emit safe version markers, excluding refs, notes, reasons and actors."""
    policy = get_sync_entity_policy("task_workforce_requirement")
    if requirement.id is None:
        requirement.id = uuid.uuid4()
    if operation_type == "create":
        values = {
            "project_id": str(requirement.project_id),
            "task_id": str(requirement.task_id),
            "requirement_code": requirement.requirement_code,
            "version_number": requirement.version_number,
        }
        fields = policy.create_fields
    elif operation_type == "update":
        values = {
            "is_current": requirement.is_current,
            "superseded_at": (
                requirement.superseded_at.isoformat()
                if requirement.superseded_at else None
            ),
        }
        fields = policy.update_fields
    else:
        raise ValueError("Task workforce requirement sync supports create and update only.")
    return record_sync_outbox_event(
        db,
        company_id=requirement.company_id,
        entity_type="task_workforce_requirement",
        entity_id=requirement.id,
        operation_type=operation_type,
        payload={field: values[field] for field in sorted(fields)},
        actor_user_id=actor_user_id,
    )


def record_inventory_reorder_threshold_sync_event(
    db: Session, *, threshold: InventoryReorderThreshold, actor_user_id,
):
    if type(threshold) is not InventoryReorderThreshold:
        raise ValueError("The record does not match the registered reorder threshold entity.")
    policy = get_sync_entity_policy("inventory_reorder_threshold")
    projection = inventory_reorder_threshold_projection(threshold)
    return record_sync_outbox_event(
        db, company_id=threshold.company_id, entity_type="inventory_reorder_threshold",
        entity_id=threshold.id, operation_type="create",
        payload={field: projection[field] for field in sorted(policy.create_fields)},
        actor_user_id=actor_user_id,
    )


def record_inventory_reorder_alert_ack_sync_event(
    db: Session, *, alert: InventoryReorderAlert, actor_user_id,
):
    if type(alert) is not InventoryReorderAlert or alert.status != "acknowledged":
        raise ValueError("Only an acknowledged reorder alert can produce an acknowledgement event.")
    event = db.scalar(
        select(InventoryReorderAlertEvent)
        .where(
            InventoryReorderAlertEvent.company_id == alert.company_id,
            InventoryReorderAlertEvent.alert_id == alert.id,
            InventoryReorderAlertEvent.event_type == "acknowledged",
            InventoryReorderAlertEvent.actor_user_id == actor_user_id,
        )
        .order_by(InventoryReorderAlertEvent.occurred_at.desc(), InventoryReorderAlertEvent.id.desc())
        .limit(1)
    )
    if event is None:
        raise ValueError("The reorder alert acknowledgement audit event was not created.")
    policy = get_sync_entity_policy("inventory_reorder_alert_acknowledgement")
    projection = inventory_reorder_alert_acknowledgement_projection(event, alert)
    return record_sync_outbox_event(
        db, company_id=alert.company_id,
        entity_type="inventory_reorder_alert_acknowledgement", entity_id=event.id,
        operation_type="create",
        payload={field: projection[field] for field in sorted(policy.create_fields)},
        actor_user_id=actor_user_id,
    )


def _record_inventory_control_sync_event(
    db: Session, *, record, entity_type: str, operation_type: str,
    actor_user_id, changed_fields: Iterable[str] | None, projection: dict,
):
    policy = get_sync_entity_policy(entity_type)
    if operation_type == "create":
        fields = policy.create_fields
    elif operation_type == "update":
        fields = set(changed_fields or ())
        unsupported = fields - policy.update_fields
        if unsupported:
            raise ValueError(f"{entity_type} sync event contains fields outside the registry: " + ", ".join(sorted(unsupported)))
    else:
        raise ValueError(f"{entity_type} sync events support create and update only.")
    if not fields:
        raise ValueError(f"{entity_type} sync event must contain approved fields.")
    return record_sync_outbox_event(
        db, company_id=record.company_id, entity_type=entity_type,
        entity_id=record.id, operation_type=operation_type,
        payload={field: projection[field] for field in sorted(fields)},
        actor_user_id=actor_user_id,
    )


def record_inventory_goods_receipt_sync_event(
    db: Session, *, receipt: InventoryGoodsReceipt, operation_type: str,
    actor_user_id, changed_fields: Iterable[str] | None = None,
):
    if type(receipt) is not InventoryGoodsReceipt:
        raise ValueError("The record does not match the registered goods receipt entity.")
    lines = db.scalars(select(InventoryGoodsReceiptLine).where(
        InventoryGoodsReceiptLine.company_id == receipt.company_id,
        InventoryGoodsReceiptLine.goods_receipt_id == receipt.id,
    ).order_by(InventoryGoodsReceiptLine.line_number)).all()
    if not lines:
        raise ValueError("A goods receipt replica aggregate must contain at least one line.")
    return _record_inventory_control_sync_event(
        db, record=receipt, entity_type="inventory_goods_receipt",
        operation_type=operation_type, actor_user_id=actor_user_id,
        changed_fields=changed_fields, projection=inventory_goods_receipt_projection(receipt, lines),
    )


def record_inventory_stock_count_sync_event(
    db: Session, *, count: InventoryStockCount, operation_type: str,
    actor_user_id, changed_fields: Iterable[str] | None = None,
):
    if type(count) is not InventoryStockCount:
        raise ValueError("The record does not match the registered stock count entity.")
    lines = db.scalars(select(InventoryStockCountLine).where(
        InventoryStockCountLine.company_id == count.company_id,
        InventoryStockCountLine.count_id == count.id,
    ).order_by(InventoryStockCountLine.line_number)).all()
    if not lines:
        raise ValueError("A stock count replica aggregate must contain at least one line.")
    return _record_inventory_control_sync_event(
        db, record=count, entity_type="inventory_stock_count",
        operation_type=operation_type, actor_user_id=actor_user_id,
        changed_fields=changed_fields, projection=inventory_stock_count_projection(count, lines),
    )


def record_inventory_stock_adjustment_sync_event(
    db: Session, *, adjustment: InventoryStockAdjustment, operation_type: str,
    actor_user_id, changed_fields: Iterable[str] | None = None,
):
    if type(adjustment) is not InventoryStockAdjustment:
        raise ValueError("The record does not match the registered stock adjustment entity.")
    lines = db.scalars(select(InventoryStockAdjustmentLine).where(
        InventoryStockAdjustmentLine.company_id == adjustment.company_id,
        InventoryStockAdjustmentLine.adjustment_id == adjustment.id,
    ).order_by(InventoryStockAdjustmentLine.line_number)).all()
    if not lines:
        raise ValueError("A stock adjustment replica aggregate must contain at least one line.")
    return _record_inventory_control_sync_event(
        db, record=adjustment, entity_type="inventory_stock_adjustment",
        operation_type=operation_type, actor_user_id=actor_user_id,
        changed_fields=changed_fields, projection=inventory_stock_adjustment_projection(adjustment, lines),
    )


def record_inventory_container_reclassification_sync_event(
    db: Session, *, record: InventoryContainerReclassification, operation_type: str,
    actor_user_id, changed_fields: Iterable[str] | None = None,
):
    if type(record) is not InventoryContainerReclassification:
        raise ValueError("The record does not match the registered container reclassification entity.")
    lines = db.scalars(select(InventoryContainerReclassificationLine).where(
        InventoryContainerReclassificationLine.company_id == record.company_id,
        InventoryContainerReclassificationLine.reclassification_id == record.id,
    ).order_by(InventoryContainerReclassificationLine.line_number)).all()
    if not lines:
        raise ValueError("A container reclassification replica aggregate must contain at least one line.")
    return _record_inventory_control_sync_event(
        db, record=record, entity_type="inventory_container_reclassification",
        operation_type=operation_type, actor_user_id=actor_user_id,
        changed_fields=changed_fields, projection=inventory_container_reclassification_projection(record, lines),
    )


def record_inventory_stock_request_sync_event(
    db: Session,
    *,
    stock_request: InventoryStockRequest,
    operation_type: str,
    actor_user_id,
    changed_fields: Iterable[str] | None = None,
):
    """Append a complete safe request aggregate or an approved lifecycle delta."""
    if type(stock_request) is not InventoryStockRequest:
        raise ValueError("The record does not match the registered stock request entity.")
    lines = db.query(InventoryStockRequestLine).filter(
        InventoryStockRequestLine.company_id == stock_request.company_id,
        InventoryStockRequestLine.request_id == stock_request.id,
    ).order_by(InventoryStockRequestLine.line_number).all()
    if not lines:
        raise ValueError("A stock request replica aggregate must contain at least one line.")
    policy = get_sync_entity_policy("inventory_stock_request")
    projection = inventory_stock_request_projection(stock_request, lines)
    if operation_type == "create":
        fields = policy.create_fields
    elif operation_type == "update":
        fields = set(changed_fields or ())
        unsupported = fields - policy.update_fields
        if unsupported:
            raise ValueError(
                "Stock request sync event contains fields outside the registry: "
                + ", ".join(sorted(unsupported))
            )
    else:
        raise ValueError("Stock request sync events support create and update only.")
    if not fields:
        raise ValueError("A stock request sync event must contain approved fields.")
    payload = {field: projection[field] for field in sorted(fields)}
    return record_sync_outbox_event(
        db,
        company_id=stock_request.company_id,
        entity_type="inventory_stock_request",
        entity_id=stock_request.id,
        operation_type=operation_type,
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_inventory_stock_reservation_sync_event(
    db: Session,
    *,
    reservation: InventoryStockReservation,
    operation_type: str,
    actor_user_id,
    changed_fields: Iterable[str] | None = None,
):
    """Append a safe reservation create event or a status/release delta."""
    if type(reservation) is not InventoryStockReservation:
        raise ValueError("The record does not match the registered stock reservation entity.")
    policy = get_sync_entity_policy("inventory_stock_reservation")
    projection = inventory_stock_reservation_projection(reservation)
    if operation_type == "create":
        fields = policy.create_fields
    elif operation_type == "update":
        fields = set(changed_fields or ())
        unsupported = fields - policy.update_fields
        if unsupported:
            raise ValueError(
                "Stock reservation sync event contains fields outside the registry: "
                + ", ".join(sorted(unsupported))
            )
    else:
        raise ValueError("Stock reservation sync events support create and update only.")
    if not fields:
        raise ValueError("A stock reservation sync event must contain approved fields.")
    payload = {field: projection[field] for field in sorted(fields)}
    return record_sync_outbox_event(
        db,
        company_id=reservation.company_id,
        entity_type="inventory_stock_reservation",
        entity_id=reservation.id,
        operation_type=operation_type,
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_inventory_stock_issue_sync_event(
    db: Session, *, issue: InventoryStockIssue, operation_type: str,
    actor_user_id, changed_fields: Iterable[str] | None = None,
):
    """Append a safe issue create event or acknowledgement delta."""
    if type(issue) is not InventoryStockIssue:
        raise ValueError("The record does not match the registered stock issue entity.")
    policy = get_sync_entity_policy("inventory_stock_issue")
    projection = inventory_stock_issue_projection(issue)
    if operation_type == "create":
        fields = policy.create_fields
    elif operation_type == "update":
        fields = set(changed_fields or ())
        unsupported = fields - policy.update_fields
        if unsupported:
            raise ValueError("Stock issue sync event contains fields outside the registry: " + ", ".join(sorted(unsupported)))
    else:
        raise ValueError("Stock issue sync events support create and update only.")
    if not fields:
        raise ValueError("A stock issue sync event must contain approved fields.")
    return record_sync_outbox_event(
        db, company_id=issue.company_id, entity_type="inventory_stock_issue",
        entity_id=issue.id, operation_type=operation_type,
        payload={field: projection[field] for field in sorted(fields)},
        actor_user_id=actor_user_id,
    )


def record_inventory_stock_return_sync_event(
    db: Session, *, stock_return: InventoryStockReturn, operation_type: str,
    actor_user_id, changed_fields: Iterable[str] | None = None,
):
    """Append the complete immutable return-line aggregate or a lifecycle delta."""
    if type(stock_return) is not InventoryStockReturn:
        raise ValueError("The record does not match the registered stock return entity.")
    lines = db.query(InventoryStockReturnLine).filter(
        InventoryStockReturnLine.company_id == stock_return.company_id,
        InventoryStockReturnLine.return_id == stock_return.id,
    ).order_by(InventoryStockReturnLine.original_issue_transaction_line_id, InventoryStockReturnLine.id).all()
    if not lines:
        raise ValueError("A stock return replica aggregate must contain at least one line.")
    policy = get_sync_entity_policy("inventory_stock_return")
    projection = inventory_stock_return_projection(stock_return, lines)
    if operation_type == "create":
        fields = policy.create_fields
    elif operation_type == "update":
        fields = set(changed_fields or ())
        unsupported = fields - policy.update_fields
        if unsupported:
            raise ValueError("Stock return sync event contains fields outside the registry: " + ", ".join(sorted(unsupported)))
    else:
        raise ValueError("Stock return sync events support create and update only.")
    if not fields:
        raise ValueError("A stock return sync event must contain approved fields.")
    return record_sync_outbox_event(
        db, company_id=stock_return.company_id, entity_type="inventory_stock_return",
        entity_id=stock_return.id, operation_type=operation_type,
        payload={field: projection[field] for field in sorted(fields)},
        actor_user_id=actor_user_id,
    )


def record_inventory_stock_transfer_sync_event(
    db: Session, *, transfer: InventoryStockTransfer, operation_type: str,
    actor_user_id, changed_fields: Iterable[str] | None = None,
):
    """Append the complete dispatch plan or an allowlisted transfer lifecycle delta."""
    if type(transfer) is not InventoryStockTransfer:
        raise ValueError("The record does not match the registered stock transfer entity.")
    lines = db.scalars(
        select(InventoryStockTransferLine).where(
            InventoryStockTransferLine.company_id == transfer.company_id,
            InventoryStockTransferLine.transfer_id == transfer.id,
        ).order_by(InventoryStockTransferLine.line_number)
    ).all()
    if not lines:
        raise ValueError("A stock transfer replica aggregate must contain at least one line.")
    policy = get_sync_entity_policy("inventory_stock_transfer")
    projection = inventory_stock_transfer_projection(transfer, lines)
    if operation_type == "create":
        fields = policy.create_fields
    elif operation_type == "update":
        fields = set(changed_fields or ())
        unsupported = fields - policy.update_fields
        if unsupported:
            raise ValueError("Stock transfer sync event contains fields outside the registry: " + ", ".join(sorted(unsupported)))
    else:
        raise ValueError("Stock transfer sync events support create and update only.")
    if not fields:
        raise ValueError("A stock transfer sync event must contain approved fields.")
    return record_sync_outbox_event(
        db, company_id=transfer.company_id, entity_type="inventory_stock_transfer",
        entity_id=transfer.id, operation_type=operation_type,
        payload={field: projection[field] for field in sorted(fields)},
        actor_user_id=actor_user_id,
    )


def record_inventory_stock_transfer_receipt_sync_event(
    db: Session, *, receipt: InventoryStockTransferReceipt, actor_user_id,
):
    """Append one complete posted receipt aggregate; receipts are immutable thereafter."""
    if type(receipt) is not InventoryStockTransferReceipt:
        raise ValueError("The record does not match the registered stock transfer receipt entity.")
    if receipt.status != "posted" or receipt.posted_at is None:
        raise ValueError("Only posted stock transfer receipts can be synchronised.")
    lines = db.scalars(
        select(InventoryStockTransferReceiptLine).where(
            InventoryStockTransferReceiptLine.company_id == receipt.company_id,
            InventoryStockTransferReceiptLine.receipt_id == receipt.id,
        ).order_by(InventoryStockTransferReceiptLine.transfer_line_id)
    ).all()
    if not lines:
        raise ValueError("A stock transfer receipt replica aggregate must contain at least one line.")
    policy = get_sync_entity_policy("inventory_stock_transfer_receipt")
    projection = inventory_stock_transfer_receipt_projection(receipt, lines)
    return record_sync_outbox_event(
        db, company_id=receipt.company_id,
        entity_type="inventory_stock_transfer_receipt", entity_id=receipt.id,
        operation_type="create",
        payload={field: projection[field] for field in sorted(policy.create_fields)},
        actor_user_id=actor_user_id,
    )


def record_inventory_stock_transfer_discrepancy_sync_event(
    db: Session, *, discrepancy: InventoryStockTransferDiscrepancy,
    operation_type: str, actor_user_id, changed_fields: Iterable[str] | None = None,
):
    """Append a complete loss report or a reviewed/posted/cancelled lifecycle delta."""
    if type(discrepancy) is not InventoryStockTransferDiscrepancy:
        raise ValueError("The record does not match the registered transfer discrepancy entity.")
    lines = db.scalars(
        select(InventoryStockTransferDiscrepancyLine).where(
            InventoryStockTransferDiscrepancyLine.company_id == discrepancy.company_id,
            InventoryStockTransferDiscrepancyLine.discrepancy_id == discrepancy.id,
        ).order_by(InventoryStockTransferDiscrepancyLine.line_number)
    ).all()
    if not lines:
        raise ValueError("A transfer discrepancy replica aggregate must contain at least one line.")
    policy = get_sync_entity_policy("inventory_stock_transfer_discrepancy")
    projection = inventory_stock_transfer_discrepancy_projection(discrepancy, lines)
    if operation_type == "create":
        fields = policy.create_fields
    elif operation_type == "update":
        fields = set(changed_fields or ())
        unsupported = fields - policy.update_fields
        if unsupported:
            raise ValueError("Transfer discrepancy sync event contains fields outside the registry: " + ", ".join(sorted(unsupported)))
    else:
        raise ValueError("Transfer discrepancy sync events support create and update only.")
    if not fields:
        raise ValueError("A transfer discrepancy sync event must contain approved fields.")
    return record_sync_outbox_event(
        db, company_id=discrepancy.company_id,
        entity_type="inventory_stock_transfer_discrepancy",
        entity_id=discrepancy.id, operation_type=operation_type,
        payload={field: projection[field] for field in sorted(fields)},
        actor_user_id=actor_user_id,
    )


def record_inventory_tool_event_sync_events(
    db: Session,
    *,
    event: InventoryToolEvent,
):
    """Publish a DB-generated append-only event and its resulting asset state."""
    if type(event) is not InventoryToolEvent:
        raise ValueError("The record does not match the registered tool event entity.")
    asset = db.scalar(
        select(InventoryToolAsset).where(
            InventoryToolAsset.id == event.tool_asset_id,
            InventoryToolAsset.company_id == event.company_id,
        )
    )
    if asset is None:
        raise ValueError("A tool custody event must reference an existing company tool asset.")

    asset_policy = get_sync_entity_policy("inventory_tool_asset")
    asset_projection = inventory_tool_asset_projection(asset)
    asset_operation = "create" if event.event_type == "registered" else "update"
    asset_fields = (
        asset_policy.create_fields if asset_operation == "create"
        else asset_policy.update_fields
    )
    asset_payload = {
        field: asset_projection[field] for field in sorted(asset_fields)
    }
    record_sync_outbox_event(
        db,
        company_id=asset.company_id,
        entity_type="inventory_tool_asset",
        entity_id=asset.id,
        operation_type=asset_operation,
        payload=asset_payload,
        actor_user_id=event.actor_user_id,
    )

    event_policy = get_sync_entity_policy("inventory_tool_event")
    event_projection = inventory_tool_event_projection(event)
    event_payload = {
        field: event_projection[field]
        for field in sorted(event_policy.create_fields)
    }
    return record_sync_outbox_event(
        db,
        company_id=event.company_id,
        entity_type="inventory_tool_event",
        entity_id=event.id,
        operation_type="create",
        payload=event_payload,
        actor_user_id=event.actor_user_id,
    )


def record_inventory_tool_custody_handover_sync_event(
    db: Session,
    *,
    handover: InventoryToolCustodyHandover,
    operation_type: str,
    actor_user_id,
):
    if type(handover) is not InventoryToolCustodyHandover:
        raise ValueError("The record does not match the registered tool custody handover entity.")
    if operation_type not in {"create", "update"}:
        raise ValueError("Only create and update handover events are supported.")
    lines = db.query(InventoryToolCustodyHandoverLine).filter(
        InventoryToolCustodyHandoverLine.company_id == handover.company_id,
        InventoryToolCustodyHandoverLine.handover_id == handover.id,
    ).order_by(InventoryToolCustodyHandoverLine.asset_tag).all()
    if not lines:
        raise ValueError("A tool custody handover must contain at least one asset line.")
    policy = get_sync_entity_policy("inventory_tool_custody_handover")
    projection = inventory_tool_custody_handover_projection(handover, lines)
    fields = policy.create_fields if operation_type == "create" else policy.update_fields
    payload = {field: projection[field] for field in sorted(fields)}
    return record_sync_outbox_event(
        db,
        company_id=handover.company_id,
        entity_type="inventory_tool_custody_handover",
        entity_id=handover.id,
        operation_type=operation_type,
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_inventory_tool_missing_investigation_sync_event(
    db: Session,
    *,
    investigation: InventoryToolMissingInvestigation,
    operation_type: str,
    actor_user_id,
):
    if type(investigation) is not InventoryToolMissingInvestigation:
        raise ValueError("The record does not match the registered tool missing investigation entity.")
    if operation_type not in {"create", "update"}:
        raise ValueError("Only create and update missing-investigation events are supported.")
    policy = get_sync_entity_policy("inventory_tool_missing_investigation")
    projection = inventory_tool_missing_investigation_projection(investigation)
    fields = policy.create_fields if operation_type == "create" else policy.update_fields
    payload = {field: projection[field] for field in sorted(fields)}
    return record_sync_outbox_event(
        db,
        company_id=investigation.company_id,
        entity_type="inventory_tool_missing_investigation",
        entity_id=investigation.id,
        operation_type=operation_type,
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_inventory_stock_transaction_sync_event(
    db: Session,
    *,
    transaction: InventoryStockTransaction,
    actor_user_id,
):
    """Append one complete posted stock movement aggregate, including every line."""
    if type(transaction) is not InventoryStockTransaction:
        raise ValueError("The record does not match the registered stock transaction entity.")
    if transaction.status != "posted" or transaction.posted_at is None:
        raise ValueError("Only a fully posted stock transaction can enter the replica feed.")
    lines = db.query(InventoryStockTransactionLine).filter(
        InventoryStockTransactionLine.company_id == transaction.company_id,
        InventoryStockTransactionLine.transaction_id == transaction.id,
    ).order_by(InventoryStockTransactionLine.line_number).all()
    if not lines:
        raise ValueError("A posted stock transaction must contain at least one movement line.")
    policy = get_sync_entity_policy("inventory_stock_transaction")
    projection = inventory_stock_transaction_projection(transaction, lines)
    payload = {field: projection[field] for field in sorted(policy.create_fields)}
    return record_sync_outbox_event(
        db,
        company_id=transaction.company_id,
        entity_type="inventory_stock_transaction",
        entity_id=transaction.id,
        operation_type="create",
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_inventory_location_sync_event(
    db: Session,
    *,
    location: InventoryLocation,
    actor_user_id,
):
    """Record a new physical stock location using its explicit safe projection.

    Site and project IDs are retained because they determine location visibility
    on the receiving GM replica. Creator identity remains outbox actor metadata.
    """
    if type(location) is not InventoryLocation:
        raise ValueError("The record does not match the registered inventory location entity.")
    policy = get_sync_entity_policy("inventory_location")
    values = {
        "location_code": location.location_code,
        "name": location.name,
        "location_type": location.location_type,
        "parent_location_id": str(location.parent_location_id) if location.parent_location_id else None,
        "site_id": str(location.site_id) if location.site_id else None,
        "project_id": str(location.project_id) if location.project_id else None,
        "description": location.description,
        "is_active": location.is_active,
    }
    payload = {field: values[field] for field in sorted(policy.create_fields)}
    return record_sync_outbox_event(
        db,
        company_id=location.company_id,
        entity_type="inventory_location",
        entity_id=location.id,
        operation_type="create",
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_inventory_item_sync_event(
    db: Session,
    *,
    item: InventoryItem,
    actor_user_id,
):
    """Record a newly created inventory item using the approved catalogue projection.

    Inventory item definitions are company-wide reference data. The creator
    membership ID is retained only in outbox actor metadata; stock balances,
    supplier/payment data and arbitrary ORM fields are never serialized here.
    """
    if type(item) is not InventoryItem:
        raise ValueError("The record does not match the registered inventory item entity.")
    policy = get_sync_entity_policy("inventory_item")
    values = {
        "item_code": item.item_code,
        "name": item.name,
        "description": item.description,
        "category": item.category,
        "manufacturer": item.manufacturer,
        "manufacturer_part_number": item.manufacturer_part_number,
        "barcode": item.barcode,
        "stock_method": item.stock_method,
        "base_unit": item.base_unit,
        "package_description": item.package_description,
        "container_capacity_litres": (
            format(item.container_capacity_litres, ".3f")
            if item.container_capacity_litres is not None else None
        ),
        "minimum_stock_threshold": (
            format(item.minimum_stock_threshold, ".3f")
            if item.minimum_stock_threshold is not None else None
        ),
        "is_active": item.is_active,
    }
    payload = {field: values[field] for field in sorted(policy.create_fields)}
    return record_sync_outbox_event(
        db,
        company_id=item.company_id,
        entity_type="inventory_item",
        entity_id=item.id,
        operation_type="create",
        payload=payload,
        actor_user_id=actor_user_id,
    )


def record_employment_period_sync_event(
    db: Session,
    *,
    period: EmploymentPeriod,
    actor_user_id,
    operation_type: str,
    changed_fields: Iterable[str] | None = None,
):
    """Publish only non-narrative employment period state to GM replicas."""
    if type(period) is not EmploymentPeriod:
        raise ValueError("The record does not match the employment period entity.")
    policy = get_sync_entity_policy("employment_period")
    values = {
        "employee_id": str(period.employee_id),
        "start_date": period.start_date.isoformat(),
        "end_date": period.end_date.isoformat() if period.end_date else None,
        "status": period.status,
        "status_changed_at": (
            period.status_changed_at.isoformat() if period.status_changed_at else None
        ),
        "updated_at": period.updated_at.isoformat() if period.updated_at else None,
    }
    if operation_type == "create":
        selected = set(policy.create_fields)
    elif operation_type == "update":
        selected = set(changed_fields or ())
    else:
        raise ValueError("Employment period sync supports create and update only.")
    unsupported = selected - (policy.create_fields if operation_type == "create" else policy.update_fields)
    if unsupported:
        raise ValueError("Employment period sync contains fields outside the registry: " + ", ".join(sorted(unsupported)))
    payload = {field: values[field] for field in sorted(selected)}
    if not payload:
        return None
    return record_sync_outbox_event(
        db, company_id=period.company_id, entity_type="employment_period",
        entity_id=period.id, operation_type=operation_type,
        payload=payload, actor_user_id=actor_user_id,
    )


def record_employment_status_event_sync_event(
    db: Session,
    *,
    event: EmploymentStatusEvent,
    actor_user_id,
):
    """Publish immutable status facts without actor identity or private reason."""
    if type(event) is not EmploymentStatusEvent:
        raise ValueError("The record does not match the employment status event entity.")
    policy = get_sync_entity_policy("employment_status_event")
    payload = {
        "employee_id": str(event.employee_id),
        "employment_period_id": str(event.employment_period_id),
        "event_type": event.event_type,
        "from_status": event.from_status,
        "to_status": event.to_status,
        "effective_date": event.effective_date.isoformat(),
    }
    if set(payload) != set(policy.create_fields):
        raise ValueError("Employment status event projection does not match its allowlist.")
    return record_sync_outbox_event(
        db, company_id=event.company_id, entity_type="employment_status_event",
        entity_id=event.id, operation_type="create",
        payload=payload, actor_user_id=actor_user_id,
    )
