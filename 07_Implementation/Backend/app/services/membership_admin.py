from uuid import UUID

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.models import (
    CompanyMembership,
    MembershipRole,
    Permission,
    Role,
    RolePermission,
)


def _active_company_administrator_memberships(db: Session, company_id: UUID):
    return (
        select(MembershipRole.membership_id)
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .join(
            CompanyMembership,
            CompanyMembership.id == MembershipRole.membership_id,
        )
        .where(
            MembershipRole.company_id == company_id,
            MembershipRole.scope_type == "company",
            MembershipRole.is_active.is_(True),
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
            Permission.code.in_(("users.manage", "roles.manage")),
        )
        .group_by(MembershipRole.membership_id)
        .having(func.count(distinct(Permission.code)) == 2)
        .subquery()
    )


def active_company_administrator_count(
    db: Session, company_id: UUID
) -> int:
    administrator_memberships = _active_company_administrator_memberships(
        db, company_id
    )
    return db.scalar(
        select(func.count()).select_from(administrator_memberships)
    ) or 0


def is_active_company_administrator(
    db: Session, company_id: UUID, membership_id: UUID
) -> bool:
    administrator_memberships = _active_company_administrator_memberships(
        db, company_id
    )
    return (
        db.scalar(
            select(administrator_memberships.c.membership_id).where(
                administrator_memberships.c.membership_id == membership_id
            )
        )
        is not None
    )


def active_company_permission_holder_count(
    db: Session, company_id: UUID, permission_code: str
) -> int:
    permission_memberships = (
        select(MembershipRole.membership_id)
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .join(
            CompanyMembership,
            CompanyMembership.id == MembershipRole.membership_id,
        )
        .where(
            MembershipRole.company_id == company_id,
            MembershipRole.scope_type == "company",
            MembershipRole.is_active.is_(True),
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
            Permission.code == permission_code,
        )
        .distinct()
        .subquery()
    )
    return db.scalar(
        select(func.count()).select_from(permission_memberships)
    ) or 0
