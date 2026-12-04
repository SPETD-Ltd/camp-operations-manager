from sqlalchemy import select

from app.access_control_catalogue import (
    PERMISSIONS,
    ROLE_TEMPLATES,
    seed_access_control,
)
from app.database import SessionLocal
from app.models import Permission, Role, RolePermission


def test_access_control_catalogue_is_repeatable():
    with SessionLocal() as db:
        with db.begin():
            first = seed_access_control(db)
            first_template_id = first["company_admin"].id

        with db.begin():
            second = seed_access_control(db)
            second_template_id = second["company_admin"].id

        assert first_template_id == second_template_id

        permissions = db.scalars(
            select(Permission).where(
                Permission.code.in_(PERMISSIONS.keys())
            )
        ).all()
        assert {item.code for item in permissions} == set(PERMISSIONS)

        template = db.scalar(
            select(Role).where(
                Role.id == second_template_id,
                Role.company_id.is_(None),
                Role.is_system_role.is_(True),
            )
        )
        assert template is not None

        assigned_permission_ids = set(
            db.scalars(
                select(RolePermission.permission_id).where(
                    RolePermission.role_id == template.id
                )
            ).all()
        )

        expected_permission_ids = {
            item.id
            for item in permissions
            if item.code in ROLE_TEMPLATES["company_admin"]["permissions"]
        }

        assert assigned_permission_ids == expected_permission_ids


def test_catalogue_seed_audits_actual_changes_only():
    from sqlalchemy import func
    from app.models.audit import AuditLog

    with SessionLocal() as db:
        try:
            with db.begin_nested():
                seed_access_control(db, audit_changes=True)
                db.flush()

                first_count = db.scalar(
                    select(func.count()).select_from(AuditLog).where(
                        AuditLog.action
                        == "system.access_control_catalogue_synced"
                    )
                )

                seed_access_control(db, audit_changes=True)
                db.flush()

                second_count = db.scalar(
                    select(func.count()).select_from(AuditLog).where(
                        AuditLog.action
                        == "system.access_control_catalogue_synced"
                    )
                )

                assert first_count == second_count
        finally:
            db.rollback()


def test_catalogue_seed_audits_real_permission_change():
    from app.models import Permission
    from app.models.audit import AuditLog

    with SessionLocal() as db:
        try:
            with db.begin_nested():
                permission = db.scalar(
                    select(Permission).where(
                        Permission.code == "company.read"
                    )
                )
                assert permission is not None

                permission.description = "Temporary test description"

                seed_access_control(db, audit_changes=True)
                db.flush()

                events = db.scalars(
                    select(AuditLog).where(
                        AuditLog.action
                        == "system.access_control_catalogue_synced"
                    )
                ).all()

                assert any(
                    "company.read" in (
                        event.details.get("permissions_updated", [])
                    )
                    for event in events
                )
        finally:
            db.rollback()



def test_sync_delivery_permissions_are_entity_specific_and_in_admin_template():
    assert "sync.delivery.site" in PERMISSIONS
    assert "sync.delivery.department" in PERMISSIONS
    assert "sync.delivery.position" in PERMISSIONS
    assert "sync.delivery.reference_category" in PERMISSIONS
    assert "sync.delivery.reference_item" in PERMISSIONS
    assert "sync.delivery.reference_item_version" in PERMISSIONS
    assert "sync.delivery.employment_assignment" in PERMISSIONS
    assert "sync.delivery.inventory_item" in PERMISSIONS
    assert "sync.delivery.project_site_assignment" in PERMISSIONS
    assert "sync.delivery.project_department_assignment" in PERMISSIONS
    assert "sync.delivery.project_team_appointment" in PERMISSIONS
    assert "sync.delivery.site" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.department" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.position" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.reference_category" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.reference_item" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.reference_item_version" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.employment_assignment" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.inventory_item" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.project_site_assignment" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.project_department_assignment" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.project_team_appointment" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.employee" in PERMISSIONS
    assert "sync.delivery.project" in PERMISSIONS
    assert "sync.delivery.task" in PERMISSIONS
    assert "sync.delivery.task_status_history" in PERMISSIONS
    assert "sync.delivery.task_dependency" in PERMISSIONS
    assert "sync.delivery.task_contributor" in PERMISSIONS
    assert "sync.delivery.task_assignment_history" in PERMISSIONS
    assert "sync.delivery.employee" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.project" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.task" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.task_status_history" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.task_dependency" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.task_contributor" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "sync.delivery.task_assignment_history" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "tasks.audit.read" in ROLE_TEMPLATES["company_admin"]["permissions"]
    assert "tasks.notes.read" in ROLE_TEMPLATES["company_admin"]["permissions"]


def test_document_permissions_are_separate_and_present_in_admin_template():
    expected = {
        "documents.read",
        "documents.create",
        "documents.manage",
        "documents.upload",
        "documents.download",
        "documents.attach",
        "documents.detach",
        "documents.archive",
        "documents.storage.manage",
        "documents.audit.read",
        "documents.read.confidential",
        "documents.read.restricted",
    }
    assert expected.issubset(PERMISSIONS)
    assert expected.issubset(
        set(ROLE_TEMPLATES["company_admin"]["permissions"])
    )
