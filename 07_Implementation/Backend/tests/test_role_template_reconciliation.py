from sqlalchemy import select

from app.access_control_catalogue import ROLE_TEMPLATES, seed_access_control
from app.database import SessionLocal
from app.models import Company, Permission, Role, RolePermission
from app.services.role_templates import (
    adopt_role_template_baseline,
    preview_role_template_reconciliation,
    reconcile_company_role_template,
    role_permission_codes,
    template_version,
)


def _permission(db, code):
    item = db.scalar(select(Permission).where(Permission.code == code))
    if item is None:
        item = Permission(code=code, name=code, description=code)
        db.add(item)
        db.flush()
    return item


def test_reconciliation_preserves_local_policy_and_adds_new_template_grants(monkeypatch):
    with SessionLocal() as db:
        try:
            with db.begin_nested():
                seed_access_control(db)
                company = Company(code="TPL_SAFE_TEST", name="Template test")
                db.add(company)
                db.flush()

                baseline = {"company.read", "roles.read", "company.manage"}
                for code in baseline | {"new.permission", "local.custom"}:
                    _permission(db, code)

                role = Role(
                    company_id=company.id,
                    code="company_admin",
                    name="Company Administrator",
                    is_system_role=False,
                    template_code="company_admin",
                    template_version="old-version",
                    template_baseline_permissions=sorted(baseline),
                )
                db.add(role)
                db.flush()

                current = baseline - {"company.read"} | {"local.custom"}
                for code in current:
                    db.add(RolePermission(
                        role_id=role.id,
                        permission_id=_permission(db, code).id,
                    ))
                db.flush()

                monkeypatch.setitem(
                    ROLE_TEMPLATES,
                    "company_admin",
                    {
                        "name": "Company Administrator",
                        "description": "Test template",
                        "permissions": (
                            "company.read",
                            "roles.read",
                            "new.permission",
                        ),
                    },
                )

                preview = preview_role_template_reconciliation(db, role)
                assert preview["status"] == "drift"
                assert preview["template_permissions_to_add"] == ["new.permission"]
                assert preview["local_permission_revocations"] == ["company.read"]
                assert preview["local_permission_grants"] == ["local.custom"]
                assert preview["template_permissions_removed_but_retained"] == [
                    "company.manage"
                ]

                result = reconcile_company_role_template(db, role)
                assert result["status"] == "reconciled"
                after = role_permission_codes(db, role.id)
                assert after == {"roles.read", "company.manage", "new.permission", "local.custom"}
                assert role.template_baseline_permissions == [
                    "company.read",
                    "new.permission",
                    "roles.read",
                ]
                assert role.template_version == template_version("company_admin")

                second = preview_role_template_reconciliation(db, role)
                assert second["status"] == "current"
                assert second["local_permission_revocations"] == ["company.read"]
                assert second["local_permission_grants"] == ["company.manage", "local.custom"]
        finally:
            db.rollback()


def test_legacy_adoption_uses_template_as_baseline_and_preserves_deviations():
    with SessionLocal() as db:
        try:
            with db.begin_nested():
                templates = seed_access_control(db)
                template = templates["company_admin"]
                company = Company(code="TPL_ADOPT_TEST", name="Template adoption test")
                db.add(company)
                db.flush()

                role = Role(
                    company_id=company.id,
                    code="company_admin",
                    name="Company Administrator",
                    is_system_role=False,
                )
                db.add(role)
                db.flush()

                all_codes = set(db.scalars(
                    select(Permission.code)
                    .join(RolePermission, RolePermission.permission_id == Permission.id)
                    .where(RolePermission.role_id == template.id)
                ).all())
                current_codes = all_codes - {"company.read"}
                for code in current_codes:
                    permission = db.scalar(
                        select(Permission).where(Permission.code == code)
                    )
                    db.add(RolePermission(role_id=role.id, permission_id=permission.id))
                db.flush()

                adopted = adopt_role_template_baseline(db, role, "company_admin")
                assert adopted["status"] == "adopted"
                assert adopted["local_permission_revocations"] == ["company.read"]
                assert role.template_baseline_permissions == sorted(all_codes)
                assert role.template_version == template_version("company_admin")

                preview = preview_role_template_reconciliation(db, role)
                assert preview["status"] == "current"
                assert preview["local_permission_revocations"] == ["company.read"]
        finally:
            db.rollback()


def test_unlinked_legacy_role_is_never_reconciled_automatically():
    with SessionLocal() as db:
        try:
            with db.begin_nested():
                company = Company(code="TPL_UNLINKED_TEST", name="Unlinked test")
                db.add(company)
                db.flush()
                role = Role(
                    company_id=company.id,
                    code="company_admin",
                    name="Company Administrator",
                    is_system_role=False,
                )
                db.add(role)
                db.flush()

                result = preview_role_template_reconciliation(db, role)
                assert result["status"] == "unlinked"
                assert role.template_code is None
                assert role.template_baseline_permissions is None
        finally:
            db.rollback()
