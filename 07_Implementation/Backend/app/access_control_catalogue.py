"""Central catalogue of permissions and standard role templates."""

from sqlalchemy import select

from app.models import Permission, Role, RolePermission
from app.services.audit import record_audit_event


PERMISSIONS = {
    "company.read": "View company information",
    "reference_data.read": "View company reference data and value history",
    "reference_data.manage": "Manage company reference categories and versioned values",
    "company.manage": "Manage company settings",
    "users.read": "View user accounts",
    "users.manage": "Manage user accounts and memberships",
    "roles.read": "View roles and permissions",
    "roles.manage": "Manage roles and permissions",
    "sites.read": "View operational sites",
    "sites.manage": "Manage operational sites",
    "departments.read": "View departments",
    "departments.manage": "Manage departments",
    "projects.read": "View projects",
    "projects.manage": "Manage projects",
    "project_teams.read": "View project Team Leader and Team Clerk appointments",
    "project_teams.manage": "Create and end project Team Leader and Team Clerk appointments",
    "project_locations.read": "View project location records and project-location relationships",
    "project_locations.manage": "Create, update, verify and assign project locations",
    "operational_plans.read": "View project operational plans and revisions",
    "operational_plans.propose": "Create, revise and submit project operational plans for approval",
    "operational_plans.approve": "Approve or reject submitted project operational plan revisions",
    "tasks.read": "View project tasks and task history",
    "tasks.audit.read": "View Task actor identities and audit metadata within authorised project scope",
    "tasks.notes.read": "View operational Task notes and narratives within authorised project scope",
    "tasks.propose": "Create and revise proposed project tasks",
    "tasks.approve": "Approve or reject proposed project tasks",
    "tasks.assign": "Assign and reassign accountable task owners",
    "tasks.acknowledge": "Record acknowledgement of an assigned task",
    "tasks.manage": "Manage task execution status, blocks, suspensions and cancellation",
    "tasks.verify": "Independently verify or return submitted task completion reports",
    "documents.read": "View document metadata and content where independently authorised",
    "documents.create": "Create managed document records",
    "documents.manage": "Manage document metadata, classification and lifecycle",
    "documents.upload": "Upload and verify document versions",
    "documents.download": "Download authorised verified document versions",
    "documents.attach": "Attach documents to authorised operational records",
    "documents.detach": "Detach documents from authorised operational records",
    "documents.archive": "Archive or withdraw managed documents",
    "documents.storage.manage": "Manage configured document storage locations and replication",
    "documents.audit.read": "View document access and lifecycle audit records",
    "documents.read.confidential": "View documents classified as confidential",
    "documents.read.restricted": "View documents classified as restricted",
    "competencies.read": "View company competency definitions",
    "competencies.manage": "Create and retire company competency definitions",
    "authorisations.read": "View company operational authorisation definitions",
    "authorisations.manage": "Create and retire company operational authorisation definitions",
    "workforce_demand.read": "View consolidated workforce demand within authorised project scope",
    "competency_evidence.read": "View employee competency assessment history and current evidence",
    "competency_evidence.manage": "Record employee competency assessments and practical evidence",
    "authorisation_records.read": "View employee operational authorisations and their history",
    "authorisation_records.grant": "Grant employee operational authorisations",
    "authorisation_records.suspend": "Immediately suspend active employee operational authorisations",
    "authorisation_records.restore": "Restore suspended employee operational authorisations",
    "authorisation_records.withdraw": "Withdraw employee operational authorisations",
    "qualification_records.read": "View employee qualification and certificate records",
    "qualification_records.manage": "Record and supersede employee qualifications",
    "qualification_records.verify": "Verify employee qualifications and certificates",
    "qualification_records.withdraw": "Withdraw employee qualification records",
    "experience_records.read": "View employee practical experience records and review history",
    "experience_records.manage": "Record employee practical experience",
    "experience_records.review": "Review and corroborate employee practical experience",
    "experience_records.withdraw": "Withdraw employee practical experience records",
    "training_records.read": "View training programmes, sessions, participation and supervised work",
    "training_records.manage": "Create and record training activity and supervised practical work",
    "positions.read": "View positions",
    "positions.manage": "Manage positions",
    "employees.read": "View employee records",
    "employees.create": "Create employee records",
    "employees.update": "Update employee records",
    "employees.deactivate": "Deactivate employee records",
    "employees.activate": "Reactivate employee records",
    "employment.history.read": "View non-narrative employment period and status history",
    "sync.delivery.employment_period": "Receive reason-free employment period history on an approved GM replica",
    "sync.delivery.employment_status_event": "Receive reason-free employment status events on an approved GM replica",
    "employment.manage": "Record formal employment separation and rehire decisions",
    "assignments.read": "View employee employment assignments",
    "assignments.manage": "Create, update and end employment assignments",
    "attendance.read": "View attendance records",
    "attendance.manage": "Manage attendance records",
    "attendance.review": "Review and approve attendance records",
    "overtime.read": "View overtime records and review history",
    "overtime.manage": "Record and manage overtime hours",
    "overtime.review": "Approve or reject overtime within authorised scope",
    "payroll.read": "View payroll information and pay rates",
    "payroll.manage": "Manage pay rates and payroll processing",
    "purchasing.read": "View purchasing requests",
    "purchasing.manage": "Manage purchasing requests",
    # Legacy broad inventory permissions remain catalogued for historical
    # role records, but current inventory endpoints require granular grants.
    "inventory.read": "Legacy broad inventory read permission (not accepted by current endpoints)",
    "inventory.manage": "Legacy broad inventory management permission (not accepted by current endpoints)",
    "inventory.items.read": "View the inventory item catalogue",
    "inventory.items.manage": "Create and maintain inventory item definitions",
    "inventory.locations.read": "View inventory storage locations",
    "inventory.locations.manage": "Create and maintain inventory storage locations",
    "inventory.stock.read": "View stock balances, availability and physical stock status",
    "inventory.stock.issue": "Record actual physical issues against approved stock requests",
    "inventory.reservations.read": "View stock reservations and fulfilment status",
    "inventory.reservations.create": "Reserve available stock for approved project requests",
    "inventory.reservations.release": "Release unused stock reservations with a recorded reason",
    "inventory.returns.read": "View stock returns and their condition/disposition",
    "inventory.returns.receive": "Receive and post returned stock into an authorised location",
    "inventory.returns.acknowledge": "Independently review and acknowledge posted stock returns for a project",
    "inventory.transfers.read": "View stock transfers and quantities in transit",
    "inventory.transfers.create": "Prepare draft stock transfers between authorised locations",
    "inventory.transfers.dispatch": "Dispatch stock from an authorised source location",
    "inventory.transfers.receive": "Record and post physical transfer receipts at an authorised destination",
    "inventory.transfers.discrepancy.report": "Report quantities confirmed missing from a dispatched transfer",
    "inventory.transfers.discrepancy.review": "Independently review transfer loss and discrepancy evidence",
    "inventory.transfers.discrepancy.close": "Post approved transfer discrepancy closures and remove lost quantities from in-transit stock",
    "inventory.counts.read": "View physical stock counts and reconciliation variances",
    "inventory.counts.create": "Create physical stock count snapshots at authorised locations",
    "inventory.counts.review": "Review and approve physical count variances independently of the counter",
    "inventory.counts.post": "Post approved physical count reconciliations to the stock ledger",
    "inventory.adjustments.read": "View stock adjustment requests and posted corrections",
    "inventory.adjustments.create": "Prepare stock adjustment requests with documented reasons",
    "inventory.adjustments.review": "Review and approve stock adjustments independently of the requester",
    "inventory.adjustments.post": "Post approved stock adjustments to the immutable ledger",
    "inventory.containers.read": "View full/empty container reclassification records",
    "inventory.containers.reclassify": "Prepare full-to-opened/part-used container reclassification requests",
    "inventory.containers.review": "Review container reclassification requests independently",
    "inventory.containers.post": "Post approved container reclassifications to the immutable stock ledger",
    "inventory.tools.read": "View individually tracked reusable tools and custody history",
    "inventory.tools.register": "Register individually tracked tools against verified stock on hand",
    "inventory.tools.handover": "Prepare and cancel project-level reusable-tool custody handovers",
    "inventory.tools.handover.acknowledge": "Acknowledge and accept a pending reusable-tool custody handover",
    "inventory.tools.missing.report": "Report a project-issued reusable tool missing and open an investigation",
    "inventory.tools.missing.investigate": "Add and review progress notes on a missing-tool investigation",
    "inventory.tools.missing.resolve": "Independently resolve a missing-tool investigation as recovered or confirmed lost",
    "inventory.issues.read": "View physical stock issue records and acknowledgement status",
    "inventory.issues.acknowledge": "Acknowledge receipt of issued project materials and tools",
    "inventory.thresholds.manage": "Configure per-item and per-location reorder thresholds",
    "inventory.alerts.read": "View reorder alerts and alert history",
    "inventory.alerts.acknowledge": "Acknowledge open reorder alerts",
    "inventory.receipts.read": "View goods receipt records",
    "inventory.receipts.receive": "Record and post physical goods receipts into stock",
    "inventory.requests.read": "View internal stock requests",
    "inventory.requests.create": "Prepare internal stock requests",
    "inventory.requests.submit": "Submit prepared stock requests for decision",
    "inventory.requests.approve": "Approve, partially approve or reject stock requests",
    "machinery.read": "View machinery categories, types, asset registers and lifecycle history",
    "machinery.manage": "Manage machinery categories, types, asset registration and lifecycle records",
    "safety.incidents.read": "View factual safety incident records and their event timelines",
    "safety.incidents.manage": "Record factual safety incidents and their initial report details",
    "fleet.read": "View fleet records",
    "fleet.manage": "Manage fleet records",
    "maintenance.read": "View maintenance records",
    "maintenance.manage": "Manage maintenance records",
    "reports.read": "View operational reports",
    "audit.read": "View audit records",
    "sessions.manage": "Manage user sessions",
    "sync.connect": "Connect registered devices and submit synchronisation changes",
    "sync.delivery.site": "Receive site reference changes on a device with approved site scope",
    "sync.delivery.department": "Receive department reference changes on a device with approved department scope",
    "sync.delivery.position": "Receive position reference changes on a device with approved position scope",
    "sync.delivery.reference_category": "Receive controlled reference category changes on an approved device",
    "sync.delivery.reference_item": "Receive controlled reference value identities on an approved device",
    "sync.delivery.reference_item_version": "Receive effective-dated reference value versions on an approved device",
    "sync.delivery.employment_assignment": "Receive employment assignment changes on an approved device",
    "sync.delivery.project_site_assignment": "Receive project-to-site relationship changes on an approved device",
    "sync.delivery.project_department_assignment": "Receive project-to-department relationship changes on an approved device",
    "sync.delivery.project_team_appointment": "Receive project Team Leader and Team Clerk appointment changes on an approved device",
    "sync.delivery.employee": "Receive employee profile changes on a device with approved employee scope",
    "sync.delivery.inventory_item": "Receive the company inventory item catalogue on an approved GM replica",
    "sync.delivery.inventory_location": "Receive authorised inventory storage locations on an approved GM replica",
    "sync.delivery.inventory_reorder_threshold": "Receive location/item reorder thresholds for local low-stock calculation on an approved GM replica",
    "sync.delivery.inventory_reorder_alert_acknowledgement": "Receive human reorder-alert acknowledgements on an approved GM replica",
    "sync.delivery.inventory_goods_receipt": "Receive authorised physical goods receipt aggregates on an approved GM replica",
    "sync.delivery.inventory_stock_count": "Receive authorised physical stock count snapshots and reconciliation state on an approved GM replica",
    "sync.delivery.inventory_stock_adjustment": "Receive authorised reviewed stock correction documents on an approved GM replica",
    "sync.delivery.inventory_container_reclassification": "Receive authorised full/empty drum reclassification records on an approved GM replica",
    "sync.delivery.inventory_stock_request": "Receive internal stock request aggregates and approval state on an approved GM replica",
    "sync.delivery.inventory_stock_reservation": "Receive authorised stock reservation state and fulfilment links on an approved GM replica",
    "sync.delivery.inventory_stock_issue": "Receive authorised stock issue records and acknowledgement state on an approved GM replica",
    "sync.delivery.inventory_stock_return": "Receive authorised stock return aggregates and disposition state on an approved GM replica",
    "sync.delivery.inventory_stock_transfer": "Receive authorised stock transfer records and dispatch state on an approved GM replica",
    "sync.delivery.inventory_stock_transfer_receipt": "Receive authorised stock transfer receipt aggregates on an approved GM replica",
    "sync.delivery.inventory_stock_transfer_discrepancy": "Receive authorised stock transfer discrepancy and loss-closure records on an approved GM replica",
    "sync.delivery.inventory_stock_transaction": "Receive immutable posted stock movement aggregates on an approved GM replica",
    "sync.delivery.inventory_tool_asset": "Receive authorised reusable tool identities and current custody state on an approved GM replica",
    "sync.delivery.inventory_tool_event": "Receive authorised append-only reusable tool custody events on an approved GM replica",
    "sync.delivery.inventory_tool_custody_handover": "Receive authorised project tool custody handover aggregates on an approved GM replica",
    "sync.delivery.inventory_tool_missing_investigation": "Receive authorised project missing-tool investigation state on an approved GM replica",
    "sync.delivery.project": "Receive project changes on a device with approved project scope",
    "sync.delivery.task": "Receive task changes on a device with approved project scope",
    "sync.delivery.task_status_history": "Receive task status history on a device with approved project scope",
    "sync.delivery.task_dependency": "Receive task dependency relationships on a device with approved project scope",
    "sync.delivery.task_contributor": (
        "Receive task contributors with independently authorised employee references"
    ),
    "sync.delivery.task_workforce_requirement": (
        "Receive task workforce requirements with independently authorised catalogue references"
    ),
    "sync.delivery.task_assignment_history": (
        "Receive task assignment history with independently authorised employee references"
    ),
    "sync.replica.full": "Receive the complete company change stream on an authorised GM desktop replica",
    "sync.manage": "Register, inspect and revoke synchronisation devices",
}


ROLE_TEMPLATES = {
    "company_admin": {
        "name": "Company Administrator",
        "description": (
            "Full administrative authority within the assigned company."
        ),
        "permissions": tuple(PERMISSIONS),
    },
}


def seed_access_control(db, *, audit_changes=False):
    """Create or synchronise global permissions and system role templates.

    System roles are templates only. MembershipRole's company-boundary
    constraints intentionally prevent direct assignment of these roles.

    When audit_changes is enabled, record one system event only if the
    catalogue actually changes. The event participates in the caller's
    transaction.
    """

    changes = {
        "permissions_created": [],
        "permissions_updated": [],
        "role_templates_created": [],
        "role_templates_updated": [],
        "role_permissions_added": 0,
        "role_permissions_removed": 0,
        "company_admin_replica_grants_added": 0,
    }

    permission_records = {}

    for code, description in PERMISSIONS.items():
        permission = db.scalar(
            select(Permission).where(Permission.code == code)
        )

        if permission is None:
            permission = Permission(
                code=code,
                name=description,
                description=description,
            )
            db.add(permission)
            db.flush()
            changes["permissions_created"].append(code)
        else:
            if (
                permission.name != description
                or permission.description != description
            ):
                changes["permissions_updated"].append(code)
                permission.name = description
                permission.description = description

        permission_records[code] = permission

    templates = {}

    for code, definition in ROLE_TEMPLATES.items():
        role = db.scalar(
            select(Role).where(
                Role.is_system_role.is_(True),
                Role.company_id.is_(None),
                Role.code == code,
            )
        )

        if role is None:
            role = Role(
                company_id=None,
                code=code,
                name=definition["name"],
                description=definition["description"],
                is_system_role=True,
            )
            db.add(role)
            db.flush()
            changes["role_templates_created"].append(code)
        else:
            if (
                role.name != definition["name"]
                or role.description != definition["description"]
            ):
                changes["role_templates_updated"].append(code)
            role.name = definition["name"]
            role.description = definition["description"]

        desired_ids = {
            permission_records[item].id
            for item in definition["permissions"]
        }

        existing = db.scalars(
            select(RolePermission).where(
                RolePermission.role_id == role.id
            )
        ).all()

        existing_ids = {item.permission_id for item in existing}

        for item in existing:
            if item.permission_id not in desired_ids:
                db.delete(item)
                changes["role_permissions_removed"] += 1

        for permission_id in desired_ids - existing_ids:
            db.add(
                RolePermission(
                    role_id=role.id,
                    permission_id=permission_id,
                )
            )
            changes["role_permissions_added"] += 1

        templates[code] = role

    # Existing company administrators are company-owned copies of the global
    # template. Bring forward the full-replica feature gate and the entity-level
    # delivery gates for roles that still have the complete administrator
    # boundary and existing sync access. Do not widen ordinary/custom roles.
    company_admin_replica_grants = {
        code: permission
        for code, permission in permission_records.items()
        if code == "sync.replica.full" or code.startswith("sync.delivery.")
    }
    if company_admin_replica_grants:
        company_admin_roles = db.scalars(
            select(Role).where(
                Role.company_id.is_not(None),
                Role.is_system_role.is_(False),
                Role.code == "company_admin",
            )
        ).all()
        for company_role in company_admin_roles:
            existing_codes = set(db.scalars(
                select(Permission.code)
                .join(RolePermission, RolePermission.permission_id == Permission.id)
                .where(RolePermission.role_id == company_role.id)
            ).all())
            if not {"users.manage", "roles.manage", "sync.connect"}.issubset(existing_codes):
                continue
            for code, permission in company_admin_replica_grants.items():
                if code in existing_codes:
                    continue
                db.add(RolePermission(
                    role_id=company_role.id,
                    permission_id=permission.id,
                ))
                changes["company_admin_replica_grants_added"] += 1

    db.flush()

    if audit_changes and (
        changes["permissions_created"]
        or changes["permissions_updated"]
        or changes["role_templates_created"]
        or changes["role_templates_updated"]
        or changes["role_permissions_added"]
        or changes["role_permissions_removed"]
        or changes["company_admin_replica_grants_added"]
    ):
        record_audit_event(
            db,
            actor_user_id=None,
            company_id=None,
            action="system.access_control_catalogue_synced",
            entity_type="access_control_catalogue",
            details=changes,
        )

    return templates
