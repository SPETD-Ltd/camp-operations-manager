"""Central catalogue of permissions and standard role templates."""

from sqlalchemy import select

from app.models import Permission, Role, RolePermission
from app.services.audit import record_audit_event


PERMISSIONS = {
    "company.read": "View company information",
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
    "positions.read": "View positions",
    "positions.manage": "Manage positions",
    "employees.read": "View employee records",
    "employees.create": "Create employee records",
    "employees.update": "Update employee records",
    "employees.deactivate": "Deactivate employee records",
    "employees.activate": "Reactivate employee records",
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
    "inventory.read": "View inventory",
    "inventory.manage": "Manage inventory",
    "fleet.read": "View fleet records",
    "fleet.manage": "Manage fleet records",
    "maintenance.read": "View maintenance records",
    "maintenance.manage": "Manage maintenance records",
    "reports.read": "View operational reports",
    "audit.read": "View audit records",
    "sessions.manage": "Manage user sessions",
    "sync.connect": "Connect registered devices and submit synchronisation changes",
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

    db.flush()

    if audit_changes and (
        changes["permissions_created"]
        or changes["permissions_updated"]
        or changes["role_templates_created"]
        or changes["role_templates_updated"]
        or changes["role_permissions_added"]
        or changes["role_permissions_removed"]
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
