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
