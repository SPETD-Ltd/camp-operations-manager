"""Authorised record selection and explicit projections for sync delivery.

The Android snapshot and filtered delta APIs use these selectors. Entity
policies remain disabled until each entity's mutation coverage, invalidation,
tombstone/cache-purge semantics and end-to-end client recovery are complete.
"""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import Session, aliased, selectinload

from app.authorization import (
    get_authorized_employee_statement,
    get_authorized_project_ids,
    require_company_permission,
)
from app.models import (
    CompanyMembership,
    Department,
    Employee,
    InventoryItem,
    InventoryLocation,
    InventoryStockTransaction,
    InventoryStockTransactionLine,
    InventoryStockRequest,
    InventoryGoodsReceipt, InventoryStockCount, InventoryStockAdjustment,
    InventoryContainerReclassification,
    InventoryReorderThreshold, InventoryReorderAlert, InventoryReorderAlertEvent,
    InventoryStockReservation,
    InventoryStockIssue,
    InventoryStockReturn,
    InventoryStockTransfer,
    InventoryStockTransferReceipt,
    InventoryStockTransferDiscrepancy,
    InventoryToolAsset,
    InventoryToolEvent,
    InventoryToolCustodyHandover,
    InventoryToolCustodyHandoverLine,
    InventoryToolMissingInvestigation,
    EmploymentAssignment,
    EmploymentPeriod,
    EmploymentStatusEvent,
    MembershipRole,
    Position,
    Site,
    ReferenceDataCategory,
    ReferenceDataItem,
    ReferenceDataItemVersion,
    ProjectSiteAssignment,
    ProjectDepartmentAssignment,
    ProjectTeamAppointment,
    OperationalTask,
    OperationalTaskStatusHistory,
    OperationalTaskDependency,
    OperationalTaskContributor,
    OperationalTaskAssignmentHistory,
    OperationalTaskWorkforceRequirement,
    CompetencyDefinition,
    AuthorisationDefinition,
    Position,
    ProjectLocationAssignment,
    Permission,
    Project,
    Role,
    RolePermission,
)
from app.security import CurrentAuth
from app.sync_policy import get_sync_entity_policy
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


# One authoritative model registry shared by point resolution, serializers,
# and the future GM full-snapshot manifest builder.
SYNC_ENTITY_MODELS = {
    "site": Site,
    "department": Department,
    "position": Position,
    "employment_assignment": EmploymentAssignment,
    "employment_period": EmploymentPeriod,
    "employment_status_event": EmploymentStatusEvent,
    "reference_category": ReferenceDataCategory,
    "reference_item": ReferenceDataItem,
    "reference_item_version": ReferenceDataItemVersion,
    "project": Project,
    "project_site_assignment": ProjectSiteAssignment,
    "project_department_assignment": ProjectDepartmentAssignment,
    "project_team_appointment": ProjectTeamAppointment,
    "employee": Employee,
    "task": OperationalTask,
    "task_status_history": OperationalTaskStatusHistory,
    "task_dependency": OperationalTaskDependency,
    "task_contributor": OperationalTaskContributor,
    "task_assignment_history": OperationalTaskAssignmentHistory,
    "task_workforce_requirement": OperationalTaskWorkforceRequirement,
    "inventory_item": InventoryItem,
    "inventory_location": InventoryLocation,
    "inventory_stock_transaction": InventoryStockTransaction,
    "inventory_stock_request": InventoryStockRequest,
    "inventory_stock_reservation": InventoryStockReservation,
    "inventory_reorder_threshold": InventoryReorderThreshold,
    "inventory_reorder_alert_acknowledgement": InventoryReorderAlertEvent,
    "inventory_goods_receipt": InventoryGoodsReceipt,
    "inventory_stock_count": InventoryStockCount,
    "inventory_stock_adjustment": InventoryStockAdjustment,
    "inventory_container_reclassification": InventoryContainerReclassification,
    "inventory_stock_issue": InventoryStockIssue,
    "inventory_stock_return": InventoryStockReturn,
    "inventory_stock_transfer": InventoryStockTransfer,
    "inventory_stock_transfer_receipt": InventoryStockTransferReceipt,
    "inventory_stock_transfer_discrepancy": InventoryStockTransferDiscrepancy,
    "inventory_tool_asset": InventoryToolAsset,
    "inventory_tool_event": InventoryToolEvent,
    "inventory_tool_custody_handover": InventoryToolCustodyHandover,
    "inventory_tool_missing_investigation": InventoryToolMissingInvestigation,
}


@dataclass(frozen=True)
class SyncSerializationContext:
    """Batch-resolved visibility for references embedded in Task projections."""

    visible_employee_ids: frozenset[UUID] = frozenset()
    plan_project_ids: frozenset[UUID] = frozenset()
    location_project_ids: frozenset[UUID] = frozenset()
    visible_location_pairs: frozenset[tuple[UUID, UUID]] = frozenset()
    visible_position_ids: frozenset[UUID] = frozenset()
    visible_competency_ids: frozenset[UUID] = frozenset()
    visible_authorisation_ids: frozenset[UUID] = frozenset()


def _inventory_location_scope_grant(auth, company_id, location, permission_code):
    """Correlated grant matching the inventory API's company/site/project rule."""
    return exists(
        select(1)
        .select_from(MembershipRole)
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .join(
            CompanyMembership,
            CompanyMembership.id == MembershipRole.membership_id,
        )
        .where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
            MembershipRole.company_id == company_id,
            MembershipRole.is_active.is_(True),
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
            Permission.code == permission_code,
            or_(
                MembershipRole.scope_type == "company",
                and_(
                    MembershipRole.scope_type == "site",
                    location.site_id.is_not(None),
                    MembershipRole.site_id == location.site_id,
                ),
                and_(
                    MembershipRole.scope_type == "project",
                    location.project_id.is_not(None),
                    MembershipRole.project_id == location.project_id,
                ),
            ),
        )
    )


def _inventory_location_id_visible(auth, company_id, location_id_column, permission_code):
    location = aliased(InventoryLocation)
    return exists(
        select(1).select_from(location).where(
            location.id == location_id_column,
            location.company_id == company_id,
            _inventory_location_scope_grant(auth, company_id, location, permission_code),
        )
    )



def _company_permission_scope_grant(auth, company_id, permission_code):
    return exists(
        select(1)
        .select_from(MembershipRole)
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .join(CompanyMembership, CompanyMembership.id == MembershipRole.membership_id)
        .where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
            MembershipRole.company_id == company_id,
            MembershipRole.is_active.is_(True),
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
            Permission.code == permission_code,
            MembershipRole.scope_type == "company",
        )
    )


def _project_scope_grant(auth, company_id, project, permission_code):
    return exists(
        select(1)
        .select_from(MembershipRole)
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .join(CompanyMembership, CompanyMembership.id == MembershipRole.membership_id)
        .where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
            MembershipRole.company_id == company_id,
            MembershipRole.is_active.is_(True),
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
            Permission.code == permission_code,
            or_(
                MembershipRole.scope_type == "company",
                and_(
                    MembershipRole.scope_type == "project",
                    MembershipRole.project_id == project.id,
                ),
            ),
        )
    )


def _project_id_visible(auth, company_id, project_id_column, permission_code):
    project = aliased(Project)
    return exists(
        select(1).select_from(project).where(
            project.id == project_id_column,
            project.company_id == company_id,
            _project_scope_grant(auth, company_id, project, permission_code),
        )
    )


def _assignment_scope_grant(auth, company_id, assignment, permission_code):
    """Match the assignment API's company/site/department/project scope rule."""
    return exists(
        select(1)
        .select_from(MembershipRole)
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .join(CompanyMembership, CompanyMembership.id == MembershipRole.membership_id)
        .where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
            MembershipRole.company_id == company_id,
            MembershipRole.is_active.is_(True),
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
            Permission.code == permission_code,
            or_(
                MembershipRole.scope_type == "company",
                and_(MembershipRole.scope_type == "site", MembershipRole.site_id == assignment.site_id),
                and_(MembershipRole.scope_type == "department", MembershipRole.department_id == assignment.department_id),
                and_(MembershipRole.scope_type == "project", MembershipRole.project_id == assignment.project_id),
            ),
        )
    )


def _tool_asset_visibility(auth, company_id, asset):
    permission = "inventory.tools.read"
    return or_(
        and_(
            asset.current_location_id.is_not(None),
            _inventory_location_id_visible(
                auth, company_id, asset.current_location_id, permission
            ),
        ),
        and_(
            asset.current_location_id.is_(None),
            asset.current_project_id.is_not(None),
            _project_id_visible(
                auth, company_id, asset.current_project_id, permission
            ),
        ),
        and_(
            asset.current_location_id.is_(None),
            asset.current_project_id.is_(None),
            _company_permission_scope_grant(auth, company_id, permission),
        ),
    )


def build_task_serialization_context(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    tasks: list[OperationalTask],
) -> SyncSerializationContext:
    """Resolve optional Task references in batches using their own read grants."""
    employee_ids = {
        task.responsible_employee_id
        for task in tasks
        if task.responsible_employee_id is not None
    }
    visible_employee_ids = frozenset()
    if employee_ids:
        visible_employee_ids = frozenset(
            row.id
            for row in db.scalars(
                get_authorized_employee_statement(
                    auth, "employees.read", company_id
                ).where(Employee.id.in_(employee_ids))
            ).all()
        )

    project_ids = {task.project_id for task in tasks}

    def permitted_projects(permission: str) -> frozenset[UUID]:
        try:
            allowed = get_authorized_project_ids(
                db, auth, company_id, permission
            )
        except HTTPException as exc:
            if exc.status_code == 403:
                return frozenset()
            raise
        if allowed is None:
            return frozenset(project_ids)
        return frozenset(project_ids.intersection(allowed))

    plan_project_ids = permitted_projects("operational_plans.read")
    location_project_ids = permitted_projects("project_locations.read")
    location_ids = {
        task.project_location_id
        for task in tasks
        if task.project_location_id is not None
    }
    visible_location_pairs = frozenset()
    if location_ids and location_project_ids:
        visible_location_pairs = frozenset(
            (project_id, location_id)
            for project_id, location_id in db.execute(
                select(
                    ProjectLocationAssignment.project_id,
                    ProjectLocationAssignment.location_id,
                ).where(
                    ProjectLocationAssignment.company_id == company_id,
                    ProjectLocationAssignment.project_id.in_(location_project_ids),
                    ProjectLocationAssignment.location_id.in_(location_ids),
                )
            ).all()
        )

    return SyncSerializationContext(
        visible_employee_ids=visible_employee_ids,
        plan_project_ids=plan_project_ids,
        location_project_ids=location_project_ids,
        visible_location_pairs=visible_location_pairs,
    )


def build_task_assignment_history_serialization_context(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    history_rows: list[OperationalTaskAssignmentHistory],
) -> SyncSerializationContext:
    employee_ids = {
        employee_id
        for row in history_rows
        for employee_id in (row.previous_employee_id, row.new_employee_id)
        if employee_id is not None
    }
    visible_employee_ids = frozenset()
    if employee_ids:
        visible_employee_ids = frozenset(
            row.id
            for row in db.scalars(
                get_authorized_employee_statement(
                    auth, "employees.read", company_id
                ).where(Employee.id.in_(employee_ids))
            ).all()
        )
    return SyncSerializationContext(visible_employee_ids=visible_employee_ids)


def build_task_contributor_serialization_context(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    contributors: list[OperationalTaskContributor],
) -> SyncSerializationContext:
    employee_ids = {
        row.employee_id
        for row in contributors
        if row.employee_id is not None
    }
    visible_employee_ids = frozenset()
    if employee_ids:
        visible_employee_ids = frozenset(
            row.id
            for row in db.scalars(
                get_authorized_employee_statement(
                    auth, "employees.read", company_id
                ).where(Employee.id.in_(employee_ids))
            ).all()
        )
    return SyncSerializationContext(visible_employee_ids=visible_employee_ids)



def build_task_workforce_requirement_serialization_context(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    requirements: list[OperationalTaskWorkforceRequirement],
) -> SyncSerializationContext:
    """Resolve independently permissioned catalogue refs in batch queries."""

    def visible_ids(permission: str, model, ids: set[UUID]) -> frozenset[UUID]:
        if not ids:
            return frozenset()
        try:
            require_company_permission(db, auth, company_id, permission)
        except HTTPException as exc:
            if exc.status_code == 403:
                return frozenset()
            raise
        return frozenset(
            db.scalars(
                select(model.id).where(
                    model.company_id == company_id,
                    model.id.in_(ids),
                )
            ).all()
        )

    positions = {
        row.required_position_id
        for row in requirements
        if row.required_position_id is not None
    }
    competencies = {
        row.competency_definition_id
        for row in requirements
        if row.competency_definition_id is not None
    }
    authorisations = {
        row.authorisation_definition_id
        for row in requirements
        if row.authorisation_definition_id is not None
    }
    return SyncSerializationContext(
        visible_position_ids=visible_ids("positions.read", Position, positions),
        visible_competency_ids=visible_ids(
            "competencies.read", CompetencyDefinition, competencies
        ),
        visible_authorisation_ids=visible_ids(
            "authorisations.read", AuthorisationDefinition, authorisations
        ),
    )


def build_sync_entity_scope_statement(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    entity_type: str,
):
    """Build a database-filtered query using current sync and domain grants.

    The sync.delivery permission is a company-level feature gate. The domain
    read permission then applies its existing record-level scope semantics.
    Unknown entity types and entities without an implemented resolver fail
    closed. This is not an Android enablement switch.
    """
    policy = get_sync_entity_policy(entity_type)
    require_company_permission(
        db, auth, company_id, policy.delivery_permission
    )

    if policy.scope_kind == "inventory_item":
        require_company_permission(db, auth, company_id, policy.read_permission)
        return select(InventoryItem).where(
            InventoryItem.company_id == company_id
        )

    if policy.scope_kind == "inventory_location":
        # Company, exact-site and exact-project visibility mirrors the API.
        location_read_grant = _inventory_location_scope_grant(
            auth, company_id, InventoryLocation, policy.read_permission
        )
        return select(InventoryLocation).where(
            InventoryLocation.company_id == company_id,
            location_read_grant,
        )

    if policy.scope_kind == "inventory_stock_transaction":
        # Item identity is company-wide; each physical endpoint must be inside
        # the caller's stock-read scope or the entire transaction is withheld.
        require_company_permission(db, auth, company_id, "inventory.items.read")
        any_line = aliased(InventoryStockTransactionLine)
        line_with_hidden_location = aliased(InventoryStockTransactionLine)
        hidden_endpoint = or_(
            and_(
                line_with_hidden_location.from_location_id.is_not(None),
                ~_inventory_location_id_visible(
                    auth, company_id, line_with_hidden_location.from_location_id,
                    policy.read_permission,
                ),
            ),
            and_(
                line_with_hidden_location.to_location_id.is_not(None),
                ~_inventory_location_id_visible(
                    auth, company_id, line_with_hidden_location.to_location_id,
                    policy.read_permission,
                ),
            ),
        )
        return (
            select(InventoryStockTransaction)
            .options(selectinload(InventoryStockTransaction.lines))
            .where(
                InventoryStockTransaction.company_id == company_id,
                InventoryStockTransaction.status == "posted",
                exists(
                    select(1).select_from(any_line).where(
                        any_line.company_id == company_id,
                        any_line.transaction_id == InventoryStockTransaction.id,
                    )
                ),
                ~exists(
                    select(1).select_from(line_with_hidden_location).where(
                        line_with_hidden_location.company_id == company_id,
                        line_with_hidden_location.transaction_id == InventoryStockTransaction.id,
                        hidden_endpoint,
                    )
                ),
            )
        )

    if policy.scope_kind == "inventory_stock_request":
        return select(InventoryStockRequest).options(
            selectinload(InventoryStockRequest.lines)
        ).where(
            InventoryStockRequest.company_id == company_id,
            or_(
                and_(
                    InventoryStockRequest.project_id.is_not(None),
                    _project_id_visible(
                        auth, company_id, InventoryStockRequest.project_id,
                        policy.read_permission,
                    ),
                ),
                and_(
                    InventoryStockRequest.project_id.is_(None),
                    _company_permission_scope_grant(
                        auth, company_id, policy.read_permission
                    ),
                ),
            ),
        )

    if policy.scope_kind == "inventory_stock_reservation":
        return select(InventoryStockReservation).where(
            InventoryStockReservation.company_id == company_id,
            _inventory_location_id_visible(
                auth, company_id, InventoryStockReservation.location_id,
                policy.read_permission,
            ),
        )

    if policy.scope_kind == "inventory_reorder_threshold":
        return select(InventoryReorderThreshold).where(
            InventoryReorderThreshold.company_id == company_id,
            _inventory_location_id_visible(auth, company_id, InventoryReorderThreshold.location_id, policy.read_permission),
        )

    if policy.scope_kind == "inventory_reorder_alert_acknowledgement":
        return select(InventoryReorderAlertEvent).options(
            selectinload(InventoryReorderAlertEvent.alert)
        ).join(
            InventoryReorderAlert,
            and_(
                InventoryReorderAlert.id == InventoryReorderAlertEvent.alert_id,
                InventoryReorderAlert.company_id == InventoryReorderAlertEvent.company_id,
            ),
        ).where(
            InventoryReorderAlertEvent.company_id == company_id,
            InventoryReorderAlertEvent.event_type == "acknowledged",
            _inventory_location_id_visible(auth, company_id, InventoryReorderAlert.location_id, policy.read_permission),
        )

    if policy.scope_kind == "inventory_goods_receipt":
        return select(InventoryGoodsReceipt).options(
            selectinload(InventoryGoodsReceipt.lines)
        ).where(
            InventoryGoodsReceipt.company_id == company_id,
            _inventory_location_id_visible(auth, company_id, InventoryGoodsReceipt.location_id, policy.read_permission),
        )

    if policy.scope_kind == "inventory_stock_count":
        return select(InventoryStockCount).options(
            selectinload(InventoryStockCount.lines)
        ).where(
            InventoryStockCount.company_id == company_id,
            _inventory_location_id_visible(auth, company_id, InventoryStockCount.location_id, policy.read_permission),
        )

    if policy.scope_kind == "inventory_stock_adjustment":
        return select(InventoryStockAdjustment).options(
            selectinload(InventoryStockAdjustment.lines)
        ).where(
            InventoryStockAdjustment.company_id == company_id,
            _inventory_location_id_visible(auth, company_id, InventoryStockAdjustment.location_id, policy.read_permission),
        )

    if policy.scope_kind == "inventory_container_reclassification":
        return select(InventoryContainerReclassification).options(
            selectinload(InventoryContainerReclassification.lines)
        ).where(
            InventoryContainerReclassification.company_id == company_id,
            _inventory_location_id_visible(auth, company_id, InventoryContainerReclassification.location_id, policy.read_permission),
        )

    if policy.scope_kind == "inventory_stock_issue":
        return select(InventoryStockIssue).where(
            InventoryStockIssue.company_id == company_id,
            _inventory_location_id_visible(
                auth, company_id, InventoryStockIssue.location_id, policy.read_permission
            ),
        )

    if policy.scope_kind == "inventory_stock_return":
        return select(InventoryStockReturn).options(
            selectinload(InventoryStockReturn.lines)
        ).where(
            InventoryStockReturn.company_id == company_id,
            _inventory_location_id_visible(
                auth, company_id, InventoryStockReturn.location_id, policy.read_permission
            ),
        )

    if policy.scope_kind == "inventory_stock_transfer":
        return select(InventoryStockTransfer).options(
            selectinload(InventoryStockTransfer.lines)
        ).where(
            InventoryStockTransfer.company_id == company_id,
            _inventory_location_id_visible(
                auth, company_id, InventoryStockTransfer.source_location_id,
                policy.read_permission,
            ),
            _inventory_location_id_visible(
                auth, company_id, InventoryStockTransfer.destination_location_id,
                policy.read_permission,
            ),
        )

    if policy.scope_kind in {
        "inventory_stock_transfer_receipt",
        "inventory_stock_transfer_discrepancy",
    }:
        transfer = aliased(InventoryStockTransfer)
        if policy.scope_kind == "inventory_stock_transfer_receipt":
            model = InventoryStockTransferReceipt
            lines_relationship = InventoryStockTransferReceipt.lines
        else:
            model = InventoryStockTransferDiscrepancy
            lines_relationship = InventoryStockTransferDiscrepancy.lines
        return select(model).options(
            selectinload(lines_relationship)
        ).join(
            transfer,
            and_(
                transfer.id == model.transfer_id,
                transfer.company_id == model.company_id,
            ),
        ).where(
            model.company_id == company_id,
            transfer.company_id == company_id,
            _inventory_location_id_visible(
                auth, company_id, transfer.source_location_id,
                policy.read_permission,
            ),
            _inventory_location_id_visible(
                auth, company_id, transfer.destination_location_id,
                policy.read_permission,
            ),
        )

    if policy.scope_kind == "inventory_tool_asset":
        return select(InventoryToolAsset).where(
            InventoryToolAsset.company_id == company_id,
            _tool_asset_visibility(auth, company_id, InventoryToolAsset),
        )

    if policy.scope_kind == "inventory_tool_event":
        asset = aliased(InventoryToolAsset)
        visible_asset = exists(
            select(1).select_from(asset).where(
                asset.id == InventoryToolEvent.tool_asset_id,
                asset.company_id == company_id,
                _tool_asset_visibility(auth, company_id, asset),
            )
        )
        return select(InventoryToolEvent).where(
            InventoryToolEvent.company_id == company_id,
            visible_asset,
        )

    if policy.scope_kind == "inventory_tool_custody_handover":
        return select(InventoryToolCustodyHandover).options(
            selectinload(InventoryToolCustodyHandover.lines)
        ).where(
            InventoryToolCustodyHandover.company_id == company_id,
            _project_id_visible(
                auth, company_id, InventoryToolCustodyHandover.project_id,
                policy.read_permission,
            ),
        )

    if policy.scope_kind == "inventory_tool_missing_investigation":
        return select(InventoryToolMissingInvestigation).where(
            InventoryToolMissingInvestigation.company_id == company_id,
            _project_id_visible(
                auth, company_id, InventoryToolMissingInvestigation.project_id,
                policy.read_permission,
            ),
        )

    if policy.scope_kind in {
        "site", "department", "position",
        "reference_category", "reference_item", "reference_item_version",
    }:
        company_models = {
            "site": Site,
            "department": Department,
            "position": Position,
            "reference_category": ReferenceDataCategory,
            "reference_item": ReferenceDataItem,
            "reference_item_version": ReferenceDataItemVersion,
        }
        require_company_permission(db, auth, company_id, policy.read_permission)
        model = company_models[policy.scope_kind]
        return select(model).where(model.company_id == company_id)

    if policy.scope_kind == "employment_history":
        # Employment history is deliberately company-wide HR data. Only GM
        # replicas with both the delivery gate and dedicated history-read
        # permission receive reason-free, actor-free projections.
        require_company_permission(db, auth, company_id, policy.read_permission)
        model = (
            EmploymentPeriod
            if policy.entity_type == "employment_period"
            else EmploymentStatusEvent
        )
        return select(model).where(model.company_id == company_id)

    if policy.scope_kind == "employment_assignment":
        # The API requires a company-level assignments.read grant, then checks
        # each saved assignment against its site/department/project scope.
        require_company_permission(db, auth, company_id, policy.read_permission)
        return select(EmploymentAssignment).where(
            EmploymentAssignment.company_id == company_id,
            _assignment_scope_grant(
                auth, company_id, EmploymentAssignment, policy.read_permission
            ),
        )

    if policy.scope_kind in {
        "project_site_assignment", "project_department_assignment",
    }:
        allowed_project_ids = get_authorized_project_ids(
            db, auth, company_id, policy.read_permission
        )
        model = (
            ProjectSiteAssignment
            if policy.scope_kind == "project_site_assignment"
            else ProjectDepartmentAssignment
        )
        statement = select(model).where(model.company_id == company_id)
        if allowed_project_ids is not None:
            statement = statement.where(model.project_id.in_(allowed_project_ids))
        return statement

    if policy.scope_kind == "project_team_appointment":
        allowed_project_ids = get_authorized_project_ids(
            db, auth, company_id, policy.read_permission
        )
        statement = select(ProjectTeamAppointment).where(
            ProjectTeamAppointment.company_id == company_id
        )
        if allowed_project_ids is not None:
            statement = statement.where(
                ProjectTeamAppointment.project_id.in_(allowed_project_ids)
            )
        return statement

    if policy.scope_kind == "employee":
        assignment = aliased(EmploymentAssignment)
        active_assignment = and_(
            assignment.employee_id == Employee.id,
            assignment.company_id == Employee.company_id,
            assignment.start_date <= func.current_date(),
            or_(
                assignment.end_date.is_(None),
                assignment.end_date >= func.current_date(),
            ),
        )

        def employee_read_grant(*, target_assignment=None, company_only=False):
            grant_membership = aliased(CompanyMembership)
            grant_query = (
                select(MembershipRole.id)
                .select_from(grant_membership)
                .join(
                    MembershipRole,
                    MembershipRole.membership_id == grant_membership.id,
                )
                .join(Role, Role.id == MembershipRole.role_id)
                .join(RolePermission, RolePermission.role_id == Role.id)
                .join(Permission, Permission.id == RolePermission.permission_id)
                .where(
                    grant_membership.user_id == auth.user.id,
                    grant_membership.company_id == Employee.company_id,
                    grant_membership.is_active.is_(True),
                    MembershipRole.company_id == Employee.company_id,
                    MembershipRole.is_active.is_(True),
                    Role.company_id == Employee.company_id,
                    Role.is_system_role.is_(False),
                    Permission.code == policy.read_permission,
                )
            )
            if company_only:
                grant_query = grant_query.where(
                    MembershipRole.scope_type == "company"
                )
            else:
                grant_query = grant_query.where(or_(
                    MembershipRole.scope_type == "company",
                    and_(
                        MembershipRole.scope_type == "site",
                        MembershipRole.site_id == target_assignment.site_id,
                    ),
                    and_(
                        MembershipRole.scope_type == "department",
                        MembershipRole.department_id == target_assignment.department_id,
                    ),
                    and_(
                        MembershipRole.scope_type == "project",
                        MembershipRole.project_id == target_assignment.project_id,
                    ),
                ))
            return exists(grant_query)

        has_active_assignment = exists(
            select(assignment.id).where(active_assignment)
        )
        has_uncovered_assignment = exists(
            select(assignment.id).where(
                active_assignment,
                ~employee_read_grant(target_assignment=assignment),
            )
        )
        has_company_read_grant = employee_read_grant(company_only=True)
        employee_scope_is_authorised = or_(
            has_company_read_grant,
            and_(has_active_assignment, ~has_uncovered_assignment),
        )
        # Each qualifying read grant is already tied to an active membership
        # for this user and company. Keeping the authorisation predicate directly
        # on the employee query avoids an unnecessary extra EXISTS nesting level,
        # which can interfere with SQLAlchemy's correlation of the assignment
        # grant subqueries.
        return select(Employee).where(
            Employee.company_id == company_id,
            employee_scope_is_authorised,
        )

    if policy.scope_kind == "project":
        allowed_project_ids = get_authorized_project_ids(
            db, auth, company_id, policy.read_permission
        )
        statement = select(Project).where(
            Project.company_id == company_id,
            Project.is_active.is_(True),
        )
        if allowed_project_ids is not None:
            statement = statement.where(Project.id.in_(allowed_project_ids))
        return statement

    if policy.scope_kind == "task":
        allowed_project_ids = get_authorized_project_ids(
            db, auth, company_id, policy.read_permission
        )
        statement = select(OperationalTask).where(
            OperationalTask.company_id == company_id
        )
        if allowed_project_ids is not None:
            statement = statement.where(
                OperationalTask.project_id.in_(allowed_project_ids)
            )
        # Task reads follow tasks.read project scope, even on inactive projects.
        return statement

    if policy.scope_kind == "task_status_history":
        allowed_project_ids = get_authorized_project_ids(
            db, auth, company_id, policy.read_permission
        )
        statement = (
            select(OperationalTaskStatusHistory)
            .join(
                OperationalTask,
                and_(
                    OperationalTask.id == OperationalTaskStatusHistory.task_id,
                    OperationalTask.company_id == OperationalTaskStatusHistory.company_id,
                    OperationalTask.project_id == OperationalTaskStatusHistory.project_id,
                ),
            )
            .where(OperationalTaskStatusHistory.company_id == company_id)
        )
        if allowed_project_ids is not None:
            statement = statement.where(
                OperationalTaskStatusHistory.project_id.in_(allowed_project_ids)
            )
        return statement

    if policy.scope_kind == "task_assignment_history":
        allowed_project_ids = get_authorized_project_ids(
            db, auth, company_id, policy.read_permission
        )
        statement = (
            select(OperationalTaskAssignmentHistory)
            .join(
                OperationalTask,
                and_(
                    OperationalTask.id == OperationalTaskAssignmentHistory.task_id,
                    OperationalTask.company_id == OperationalTaskAssignmentHistory.company_id,
                    OperationalTask.project_id == OperationalTaskAssignmentHistory.project_id,
                ),
            )
            .where(OperationalTaskAssignmentHistory.company_id == company_id)
        )
        if allowed_project_ids is not None:
            statement = statement.where(
                OperationalTaskAssignmentHistory.project_id.in_(allowed_project_ids)
            )
        return statement

    if policy.scope_kind == "task_contributor":
        allowed_project_ids = get_authorized_project_ids(
            db, auth, company_id, policy.read_permission
        )
        statement = (
            select(OperationalTaskContributor)
            .join(
                OperationalTask,
                and_(
                    OperationalTask.id == OperationalTaskContributor.task_id,
                    OperationalTask.company_id == OperationalTaskContributor.company_id,
                    OperationalTask.project_id == OperationalTaskContributor.project_id,
                ),
            )
            .where(OperationalTaskContributor.company_id == company_id)
        )
        if allowed_project_ids is not None:
            statement = statement.where(
                OperationalTaskContributor.project_id.in_(allowed_project_ids)
            )
        return statement

    if policy.scope_kind == "task_dependency":
        allowed_project_ids = get_authorized_project_ids(
            db, auth, company_id, policy.read_permission
        )
        prerequisite = aliased(OperationalTask)
        dependent = aliased(OperationalTask)
        statement = (
            select(OperationalTaskDependency)
            .join(
                prerequisite,
                and_(
                    prerequisite.id == OperationalTaskDependency.prerequisite_task_id,
                    prerequisite.company_id == OperationalTaskDependency.company_id,
                    prerequisite.project_id == OperationalTaskDependency.project_id,
                ),
            )
            .join(
                dependent,
                and_(
                    dependent.id == OperationalTaskDependency.dependent_task_id,
                    dependent.company_id == OperationalTaskDependency.company_id,
                    dependent.project_id == OperationalTaskDependency.project_id,
                ),
            )
            .where(OperationalTaskDependency.company_id == company_id)
        )
        if allowed_project_ids is not None:
            statement = statement.where(
                OperationalTaskDependency.project_id.in_(allowed_project_ids)
            )
        return statement

    if policy.scope_kind == "task_workforce_requirement":
        allowed_project_ids = get_authorized_project_ids(
            db, auth, company_id, policy.read_permission
        )
        statement = (
            select(OperationalTaskWorkforceRequirement)
            .join(
                OperationalTask,
                and_(
                    OperationalTask.id == OperationalTaskWorkforceRequirement.task_id,
                    OperationalTask.company_id
                    == OperationalTaskWorkforceRequirement.company_id,
                    OperationalTask.project_id
                    == OperationalTaskWorkforceRequirement.project_id,
                ),
            )
            .where(OperationalTaskWorkforceRequirement.company_id == company_id)
        )
        if allowed_project_ids is not None:
            statement = statement.where(
                OperationalTaskWorkforceRequirement.project_id.in_(allowed_project_ids)
            )
        return statement

    raise ValueError(
        f"Sync scope resolver for '{policy.entity_type}' is not implemented."
    )


def build_android_delivery_statement(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    entity_type: str,
):
    """Return an Android feed query only when the registry enables it.

    This is the mandatory entry point for a future Android pull route. The
    lower-level scope builder exists for policy verification and internal
    testing, but must never be wired directly to an Android endpoint.
    """
    policy = get_sync_entity_policy(entity_type)
    if not policy.android_enabled:
        raise HTTPException(
            status_code=403,
            detail=f"Android delivery is not enabled for '{policy.entity_type}'.",
        )
    if policy.scope_kind in {
        "task_status_history", "task_dependency", "task_contributor",
        "task_assignment_history", "task_workforce_requirement",
    }:
        parent_policy = get_sync_entity_policy("task")
        if not parent_policy.android_enabled:
            raise HTTPException(
                status_code=403,
                detail="Task child delivery requires Task root delivery to be enabled first.",
            )
        # A child feed cannot be enabled for a user who cannot receive its
        # parent aggregate. Both feature gates are required.
        require_company_permission(
            db, auth, company_id, parent_policy.delivery_permission
        )
    return build_sync_entity_scope_statement(
        db, auth, company_id, policy.entity_type
    )


def resolve_sync_entity(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    entity_type: str,
    entity_id: UUID,
):
    """Resolve one record only if it is inside the caller's current scope."""
    policy = get_sync_entity_policy(entity_type)
    statement = build_sync_entity_scope_statement(
        db, auth, company_id, entity_type
    )
    model = SYNC_ENTITY_MODELS.get(policy.entity_type)
    if model is None:
        raise ValueError(
            f"Sync scope resolver for '{policy.entity_type}' is not implemented."
        )
    record = db.scalar(statement.where(model.id == entity_id))
    if record is None:
        # Do not reveal whether an inaccessible record exists.
        raise HTTPException(status_code=404, detail="Record not found.")
    return record


def serialize_sync_entity(
    entity_type: str,
    record,
    *,
    context: SyncSerializationContext | None = None,
) -> dict:
    """Return a deliberately small JSON-compatible entity projection."""
    policy = get_sync_entity_policy(entity_type)
    expected_model = SYNC_ENTITY_MODELS.get(policy.entity_type)
    if expected_model is None or not isinstance(record, expected_model):
        raise ValueError(
            f"No delivery serializer is registered for '{policy.entity_type}'."
        )

    if policy.entity_type == "inventory_item":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "item_code": record.item_code,
            "name": record.name,
            "description": record.description,
            "category": record.category,
            "manufacturer": record.manufacturer,
            "manufacturer_part_number": record.manufacturer_part_number,
            "barcode": record.barcode,
            "stock_method": record.stock_method,
            "base_unit": record.base_unit,
            "package_description": record.package_description,
            "container_capacity_litres": (
                format(record.container_capacity_litres, ".3f")
                if record.container_capacity_litres is not None else None
            ),
            "minimum_stock_threshold": (
                format(record.minimum_stock_threshold, ".3f")
                if record.minimum_stock_threshold is not None else None
            ),
            "is_active": record.is_active,
            "created_at": record.created_at.isoformat() if record.created_at else None,
            "updated_at": record.updated_at.isoformat() if record.updated_at else None,
        }
    elif policy.entity_type == "inventory_reorder_threshold":
        projection = inventory_reorder_threshold_projection(record)
    elif policy.entity_type == "inventory_reorder_alert_acknowledgement":
        alert = record.alert
        if alert is None or alert.company_id != record.company_id:
            raise ValueError("The reorder alert acknowledgement parent is unavailable.")
        projection = inventory_reorder_alert_acknowledgement_projection(record, alert)
    elif policy.entity_type == "inventory_goods_receipt":
        projection = inventory_goods_receipt_projection(record, record.lines)
    elif policy.entity_type == "inventory_stock_count":
        projection = inventory_stock_count_projection(record, record.lines)
    elif policy.entity_type == "inventory_stock_adjustment":
        projection = inventory_stock_adjustment_projection(record, record.lines)
    elif policy.entity_type == "inventory_container_reclassification":
        projection = inventory_container_reclassification_projection(record, record.lines)
    elif policy.entity_type == "inventory_stock_request":
        projection = inventory_stock_request_projection(record, record.lines)
    elif policy.entity_type == "inventory_stock_reservation":
        projection = inventory_stock_reservation_projection(record)
    elif policy.entity_type == "inventory_stock_issue":
        projection = inventory_stock_issue_projection(record)
    elif policy.entity_type == "inventory_stock_return":
        projection = inventory_stock_return_projection(record, record.lines)
    elif policy.entity_type == "inventory_stock_transfer":
        projection = inventory_stock_transfer_projection(record, record.lines)
    elif policy.entity_type == "inventory_stock_transfer_receipt":
        projection = inventory_stock_transfer_receipt_projection(record, record.lines)
    elif policy.entity_type == "inventory_stock_transfer_discrepancy":
        projection = inventory_stock_transfer_discrepancy_projection(record, record.lines)
    elif policy.entity_type == "inventory_tool_asset":
        projection = inventory_tool_asset_projection(record)
    elif policy.entity_type == "inventory_tool_event":
        projection = inventory_tool_event_projection(record)
    elif policy.entity_type == "inventory_tool_custody_handover":
        projection = inventory_tool_custody_handover_projection(record, record.lines)
    elif policy.entity_type == "inventory_tool_missing_investigation":
        projection = inventory_tool_missing_investigation_projection(record)
    elif policy.entity_type == "inventory_stock_transaction":
        if record.status != "posted" or record.posted_at is None:
            raise ValueError("Only fully posted stock transactions can be serialised.")
        if not record.lines:
            raise ValueError("A stock transaction projection must include its complete line aggregate.")
        projection = inventory_stock_transaction_projection(record, record.lines)
    elif policy.entity_type == "inventory_location":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "location_code": record.location_code,
            "name": record.name,
            "location_type": record.location_type,
            "parent_location_id": str(record.parent_location_id) if record.parent_location_id else None,
            "site_id": str(record.site_id) if record.site_id else None,
            "project_id": str(record.project_id) if record.project_id else None,
            "description": record.description,
            "is_active": record.is_active,
            "created_at": record.created_at.isoformat() if record.created_at else None,
            "updated_at": record.updated_at.isoformat() if record.updated_at else None,
        }
    elif policy.entity_type == "site":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "code": record.code,
            "name": record.name,
            "description": record.description,
            "is_active": record.is_active,
        }
    elif policy.entity_type == "department":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "code": record.code,
            "name": record.name,
            "description": record.description,
            "is_active": record.is_active,
        }
    elif policy.entity_type == "position":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "code": record.code,
            "name": record.name,
            "description": record.description,
            "rain_day_eligible": record.rain_day_eligible,
            "is_active": record.is_active,
        }
    elif policy.entity_type == "employment_assignment":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "employee_id": str(record.employee_id),
            "site_id": str(record.site_id),
            "department_id": str(record.department_id) if record.department_id else None,
            "project_id": str(record.project_id) if record.project_id else None,
            "position_id": str(record.position_id),
            "start_date": record.start_date.isoformat(),
            "end_date": record.end_date.isoformat() if record.end_date else None,
        }
    elif policy.entity_type == "reference_category":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "code": record.code,
            "name": record.name,
            "description": record.description,
            "owner_module": record.owner_module,
            "allow_custom_values": record.allow_custom_values,
            "is_hierarchical": record.is_hierarchical,
            "is_active": record.is_active,
        }
    elif policy.entity_type == "reference_item":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "category_id": str(record.category_id),
            "code": record.code,
        }
    elif policy.entity_type == "reference_item_version":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "category_id": str(record.category_id),
            "item_id": str(record.item_id),
            "version_number": record.version_number,
            "display_name": record.display_name,
            "description": record.description,
            "parent_item_id": str(record.parent_item_id) if record.parent_item_id else None,
            "effective_from": record.effective_from.isoformat(),
            "is_active": record.is_active,
            "change_reason": record.change_reason,
        }
    elif policy.entity_type == "project_site_assignment":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "project_id": str(record.project_id),
            "site_id": str(record.site_id),
            "relationship_type": record.relationship_type,
            "start_date": record.start_date.isoformat(),
            "end_date": record.end_date.isoformat() if record.end_date else None,
        }
    elif policy.entity_type == "project_department_assignment":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "project_id": str(record.project_id),
            "department_id": str(record.department_id),
            "relationship_type": record.relationship_type,
            "start_date": record.start_date.isoformat(),
            "end_date": record.end_date.isoformat() if record.end_date else None,
        }
    elif policy.entity_type == "project_team_appointment":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "project_id": str(record.project_id),
            "employee_id": str(record.employee_id),
            "responsibility": record.responsibility,
            "start_date": record.start_date.isoformat(),
            "end_date": record.end_date.isoformat() if record.end_date else None,
            "scope_of_responsibility": record.scope_of_responsibility,
        }
    elif policy.entity_type == "employment_period":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "employee_id": str(record.employee_id),
            "start_date": record.start_date.isoformat(),
            "end_date": record.end_date.isoformat() if record.end_date else None,
            "status": record.status,
            "status_changed_at": record.status_changed_at.isoformat() if record.status_changed_at else None,
            "created_at": record.created_at.isoformat() if record.created_at else None,
            "updated_at": record.updated_at.isoformat() if record.updated_at else None,
        }
    elif policy.entity_type == "employment_status_event":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "employee_id": str(record.employee_id),
            "employment_period_id": str(record.employment_period_id),
            "event_type": record.event_type,
            "from_status": record.from_status,
            "to_status": record.to_status,
            "effective_date": record.effective_date.isoformat(),
            "created_at": record.created_at.isoformat() if record.created_at else None,
        }
    elif policy.entity_type == "employee":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "employee_number": record.employee_number,
            "first_name": record.first_name,
            "last_name": record.last_name,
            "preferred_name": record.preferred_name,
            "is_active": record.is_active,
        }
    elif policy.entity_type == "project":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "code": record.code,
            "name": record.name,
            "description": record.description,
            "start_date": record.start_date.isoformat() if record.start_date else None,
            "end_date": record.end_date.isoformat() if record.end_date else None,
            "status": record.status,
            "priority": record.priority,
            "is_active": record.is_active,
        }
    elif policy.entity_type == "task":
        if context is None:
            raise ValueError(
                "Task serialization requires a permission-resolved reference context."
            )

        def reference(value, visible):
            if value is None:
                return None, "none"
            if visible:
                return str(value), "visible"
            return None, "restricted"

        employee_id = record.responsible_employee_id
        employee_value, employee_visibility = reference(
            employee_id,
            employee_id is not None and employee_id in context.visible_employee_ids,
        )
        plan_visible = record.project_id in context.plan_project_ids
        location_visible = (
            record.project_id, record.project_location_id
        ) in context.visible_location_pairs
        plan_value, plan_visibility = reference(record.plan_revision_id, plan_visible)
        stage_value, stage_visibility = reference(record.stage_id, plan_visible)
        activity_value, activity_visibility = reference(record.activity_id, plan_visible)
        location_value, location_visibility = reference(
            record.project_location_id, location_visible
        )

        def iso(value):
            if value is None:
                return None
            if isinstance(value, (date, datetime)):
                return value.isoformat()
            if isinstance(value, Decimal):
                return str(value)
            return value

        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "project_id": str(record.project_id),
            "task_code": record.task_code,
            "title": record.title,
            "description": record.description,
            "expected_outcome": record.expected_outcome,
            "category_code": record.category_code,
            "priority": record.priority,
            "completion_criteria": record.completion_criteria,
            "planned_start_date": iso(record.planned_start_date),
            "target_completion_date": iso(record.target_completion_date),
            "expected_duration_hours": iso(record.expected_duration_hours),
            "approval_required": record.approval_required,
            "acknowledgement_required": record.acknowledgement_required,
            "verification_required": record.verification_required,
            "status": record.status,
            "acknowledged_at": iso(record.acknowledged_at),
            "actual_start_at": iso(record.actual_start_at),
            "blocked_at": iso(record.blocked_at),
            "suspended_at": iso(record.suspended_at),
            "cancelled_at": iso(record.cancelled_at),
            "completed_at": iso(record.completed_at),
            "verified_at": iso(record.verified_at),
            "responsible_employee_id": employee_value,
            "responsible_employee_visibility": employee_visibility,
            "plan_revision_id": plan_value,
            "plan_revision_visibility": plan_visibility,
            "stage_id": stage_value,
            "stage_visibility": stage_visibility,
            "activity_id": activity_value,
            "activity_visibility": activity_visibility,
            "project_location_id": location_value,
            "project_location_visibility": location_visibility,
            "created_at": iso(record.created_at),
            "updated_at": iso(record.updated_at),
        }
    elif policy.entity_type == "task_status_history":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "project_id": str(record.project_id),
            "task_id": str(record.task_id),
            "previous_status": record.previous_status,
            "new_status": record.new_status,
            "changed_at": record.changed_at.isoformat(),
            "created_at": record.created_at.isoformat(),
            "updated_at": record.updated_at.isoformat(),
        }
    elif policy.entity_type == "task_assignment_history":
        if context is None:
            raise ValueError(
                "Task assignment history serialization requires employee visibility context."
            )

        def employee_reference(value):
            if value is None:
                return None, "none"
            if value in context.visible_employee_ids:
                return str(value), "visible"
            return None, "restricted"

        previous_value, previous_visibility = employee_reference(record.previous_employee_id)
        new_value, new_visibility = employee_reference(record.new_employee_id)
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "project_id": str(record.project_id),
            "task_id": str(record.task_id),
            "previous_employee_id": previous_value,
            "previous_employee_visibility": previous_visibility,
            "new_employee_id": new_value,
            "new_employee_visibility": new_visibility,
            "assigned_at": record.assigned_at.isoformat(),
            "created_at": record.created_at.isoformat(),
            "updated_at": record.updated_at.isoformat(),
        }
    elif policy.entity_type == "task_contributor":
        if context is None:
            raise ValueError(
                "Task contributor serialization requires employee visibility context."
            )
        employee_visible = record.employee_id in context.visible_employee_ids
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "project_id": str(record.project_id),
            "task_id": str(record.task_id),
            "employee_id": str(record.employee_id) if employee_visible else None,
            "employee_visibility": "visible" if employee_visible else "restricted",
            "added_at": record.added_at.isoformat(),
            "ended_at": record.ended_at.isoformat() if record.ended_at else None,
            "created_at": record.created_at.isoformat(),
            "updated_at": record.updated_at.isoformat(),
        }
    elif policy.entity_type == "task_dependency":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "project_id": str(record.project_id),
            "prerequisite_task_id": str(record.prerequisite_task_id),
            "dependent_task_id": str(record.dependent_task_id),
            "relationship_type": record.relationship_type,
            "lag_days": record.lag_days,
            "is_active": record.is_active,
            "ended_at": record.ended_at.isoformat() if record.ended_at else None,
            "created_at": record.created_at.isoformat(),
            "updated_at": record.updated_at.isoformat(),
        }
    elif policy.entity_type == "task_workforce_requirement":
        if context is None:
            raise ValueError(
                "Task workforce requirement serialization requires catalogue visibility context."
            )

        def reference(value, visible_ids):
            if value is None:
                return None, "none"
            if value in visible_ids:
                return str(value), "visible"
            return None, "restricted"

        position_id, position_visibility = reference(
            record.required_position_id, context.visible_position_ids
        )
        competency_id, competency_visibility = reference(
            record.competency_definition_id, context.visible_competency_ids
        )
        authorisation_id, authorisation_visibility = reference(
            record.authorisation_definition_id, context.visible_authorisation_ids
        )

        def iso(value):
            if value is None:
                return None
            if isinstance(value, Decimal):
                return str(value)
            if isinstance(value, (date, datetime)):
                return value.isoformat()
            return value

        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "project_id": str(record.project_id),
            "task_id": str(record.task_id),
            "requirement_code": record.requirement_code,
            "version_number": record.version_number,
            "required_headcount": record.required_headcount,
            "required_position_id": position_id,
            "position_visibility": position_visibility,
            "competency_definition_id": competency_id,
            "competency_visibility": competency_visibility,
            "required_competency_level": record.required_competency_level,
            "authorisation_definition_id": authorisation_id,
            "authorisation_visibility": authorisation_visibility,
            "required_authorisation_level": record.required_authorisation_level,
            "minimum_experience_months": record.minimum_experience_months,
            "supervision_required": record.supervision_required,
            "required_start_date": iso(record.required_start_date),
            "required_end_date": iso(record.required_end_date),
            "estimated_hours_per_person": iso(record.estimated_hours_per_person),
            "is_current": record.is_current,
            "superseded_at": iso(record.superseded_at),
            "created_at": iso(record.created_at),
            "updated_at": iso(record.updated_at),
        }
    else:
        raise ValueError(
            f"No delivery serializer is registered for '{policy.entity_type}'."
        )

    if set(projection) != policy.delivery_fields:
        raise RuntimeError(
            f"Delivery serializer for '{policy.entity_type}' does not match its field policy."
        )
    return projection


def resolve_android_sync_entity(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    entity_type: str,
    entity_id: UUID,
):
    """Resolve one entity through the mandatory Android-enabled query gate."""
    policy = get_sync_entity_policy(entity_type)
    statement = build_android_delivery_statement(
        db, auth, company_id, policy.entity_type
    )
    model = {
        "employee": Employee,
        "project": Project,
        "task": OperationalTask,
        "task_status_history": OperationalTaskStatusHistory,
        "task_dependency": OperationalTaskDependency,
        "task_contributor": OperationalTaskContributor,
        "task_assignment_history": OperationalTaskAssignmentHistory,
        "task_workforce_requirement": OperationalTaskWorkforceRequirement,
    }.get(policy.scope_kind)
    if model is None:
        raise ValueError(
            f"Sync scope resolver for '{policy.entity_type}' is not implemented."
        )
    record = db.scalar(statement.where(model.id == entity_id))
    if record is None:
        raise HTTPException(status_code=404, detail="Record not found.")
    return record
