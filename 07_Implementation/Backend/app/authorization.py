from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import Session

from app.models import (
    CompanyMembership,
    Employee,
    EmploymentAssignment,
    MembershipRole,
    Permission,
    Role,
    RolePermission,
)
from app.security import CurrentAuth


def require_company_permission(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    permission_code: str,
) -> CompanyMembership:
    """Require an active membership with company-wide permission."""

    membership = db.scalar(
        select(CompanyMembership).where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
        )
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found.",
        )

    permission_exists = db.scalar(
        select(Permission.id)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(MembershipRole, MembershipRole.role_id == RolePermission.role_id)
        .join(Role, Role.id == MembershipRole.role_id)
        .where(
            MembershipRole.membership_id == membership.id,
            MembershipRole.is_active.is_(True),
            MembershipRole.scope_type == "company",
            Role.company_id == membership.company_id,
            Role.is_system_role.is_(False),
            Permission.code == permission_code,
        )
        .limit(1)
    )

    if permission_exists is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action.",
        )

    return membership


def require_project_permission(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    project_id: UUID,
    permission_code: str,
) -> CompanyMembership:
    """Require a permission granted company-wide or for this exact project.

    Site- and department-scoped grants do not implicitly grant project access.
    Project-team appointments never grant permissions by themselves.
    """

    membership = db.scalar(
        select(CompanyMembership).where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
        )
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found.",
        )

    permission_exists = db.scalar(
        select(MembershipRole.id)
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(
            MembershipRole.membership_id == membership.id,
            MembershipRole.company_id == company_id,
            MembershipRole.is_active.is_(True),
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
            Permission.code == permission_code,
            or_(
                MembershipRole.scope_type == "company",
                and_(
                    MembershipRole.scope_type == "project",
                    MembershipRole.project_id == project_id,
                ),
            ),
        )
        .limit(1)
    )

    if permission_exists is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action in this project.",
        )

    return membership



def get_authorized_project_ids(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    permission_code: str,
) -> list[UUID] | None:
    """Return permitted project IDs, or None when company-wide access applies.

    Only company and exact-project scopes grant project-register access.
    Site and department scopes are not treated as project access.
    """

    membership = db.scalar(
        select(CompanyMembership).where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
        )
    )
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found.",
        )

    scopes = db.execute(
        select(MembershipRole.scope_type, MembershipRole.project_id)
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(
            MembershipRole.membership_id == membership.id,
            MembershipRole.company_id == company_id,
            MembershipRole.is_active.is_(True),
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
            Permission.code == permission_code,
            MembershipRole.scope_type.in_(("company", "project")),
        )
    ).all()

    if any(scope_type == "company" for scope_type, _ in scopes):
        return None

    project_ids = list(dict.fromkeys(
        project_id
        for scope_type, project_id in scopes
        if scope_type == "project" and project_id is not None
    ))
    if not project_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access any project in this company.",
        )

    return project_ids


def get_authorized_company_ids(
    db: Session,
    auth: CurrentAuth,
    permission_code: str,
) -> list[UUID]:
    """Return companies where the user has company-wide permission."""

    statement = (
        select(CompanyMembership.company_id)
        .join(
            MembershipRole,
            MembershipRole.membership_id == CompanyMembership.id,
        )
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(
            Role.company_id == CompanyMembership.company_id,
            Role.is_system_role.is_(False),
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.is_active.is_(True),
            MembershipRole.is_active.is_(True),
            MembershipRole.scope_type == "company",
            Permission.code == permission_code,
        )
        .distinct()
    )

    return list(db.scalars(statement).all())


def _employee_permission_statement(
    auth: CurrentAuth,
    permission_code: str,
    company_id: UUID | None = None,
):
    """Build a query limited to employees covered by the user's role scopes."""

    current_date = func.current_date()

    active_assignment = (
        select(EmploymentAssignment.id)
        .where(
            EmploymentAssignment.employee_id == Employee.id,
            EmploymentAssignment.company_id == Employee.company_id,
            EmploymentAssignment.start_date <= current_date,
            or_(
                EmploymentAssignment.end_date.is_(None),
                EmploymentAssignment.end_date >= current_date,
            ),
        )
    )

    site_assignment = exists(
        active_assignment.where(
            EmploymentAssignment.site_id == MembershipRole.site_id
        )
    )

    department_assignment = exists(
        active_assignment.where(
            EmploymentAssignment.department_id == MembershipRole.department_id
        )
    )

    project_assignment = exists(
        active_assignment.where(
            EmploymentAssignment.project_id == MembershipRole.project_id
        )
    )

    scope_matches_employee = or_(
        MembershipRole.scope_type == "company",
        and_(
            MembershipRole.scope_type == "site",
            site_assignment,
        ),
        and_(
            MembershipRole.scope_type == "department",
            department_assignment,
        ),
        and_(
            MembershipRole.scope_type == "project",
            project_assignment,
        ),
    )

    statement = (
        select(Employee)
        .join(
            CompanyMembership,
            CompanyMembership.company_id == Employee.company_id,
        )
        .join(
            MembershipRole,
            MembershipRole.membership_id == CompanyMembership.id,
        )
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.is_active.is_(True),
            Role.company_id == Employee.company_id,
            Role.is_system_role.is_(False),
            MembershipRole.is_active.is_(True),
            Permission.code == permission_code,
            scope_matches_employee,
        )
    )

    if company_id is not None:
        statement = statement.where(Employee.company_id == company_id)

    return statement.distinct()


def require_employee_company_permission(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    permission_code: str,
) -> CompanyMembership:
    """Require membership and the permission at any scope in that company."""

    membership = db.scalar(
        select(CompanyMembership).where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
        )
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found.",
        )

    permission_exists = db.scalar(
        select(Permission.id)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(MembershipRole, MembershipRole.role_id == RolePermission.role_id)
        .join(Role, Role.id == MembershipRole.role_id)
        .where(
            MembershipRole.membership_id == membership.id,
            MembershipRole.is_active.is_(True),
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
            Permission.code == permission_code,
        )
        .limit(1)
    )

    if permission_exists is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action.",
        )

    return membership


def get_authorized_employee_statement(
    auth: CurrentAuth,
    permission_code: str,
    company_id: UUID | None = None,
):
    """Return an employee query constrained by company and assignment scopes."""

    return _employee_permission_statement(
        auth,
        permission_code,
        company_id,
    )


def require_employee_permission(
    db: Session,
    auth: CurrentAuth,
    employee_id: UUID,
    permission_code: str,
) -> Employee:
    """Return an employee only if the user can access it at their assigned scope."""

    employee = db.scalar(
        _employee_permission_statement(auth, permission_code).where(
            Employee.id == employee_id
        ).limit(1)
    )

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found.",
        )

    return employee


def has_scoped_permission(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    permission_code: str,
    *,
    site_id: UUID | None = None,
    department_id: UUID | None = None,
    project_id: UUID | None = None,
) -> bool:
    """Return whether a grant covers this saved operational work scope.

    Company grants cover every scope. Otherwise a grant must match one of the
    non-null scope dimensions on the target record.
    """
    membership_id = db.scalar(
        select(CompanyMembership.id).where(
            CompanyMembership.user_id == auth.user.id,
            CompanyMembership.company_id == company_id,
            CompanyMembership.is_active.is_(True),
        )
    )
    if membership_id is None:
        return False

    scope_conditions = [MembershipRole.scope_type == "company"]
    if site_id is not None:
        scope_conditions.append(and_(
            MembershipRole.scope_type == "site",
            MembershipRole.site_id == site_id,
        ))
    if department_id is not None:
        scope_conditions.append(and_(
            MembershipRole.scope_type == "department",
            MembershipRole.department_id == department_id,
        ))
    if project_id is not None:
        scope_conditions.append(and_(
            MembershipRole.scope_type == "project",
            MembershipRole.project_id == project_id,
        ))

    return db.scalar(
        select(MembershipRole.id)
        .join(Role, Role.id == MembershipRole.role_id)
        .join(RolePermission, RolePermission.role_id == Role.id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(
            MembershipRole.membership_id == membership_id,
            MembershipRole.company_id == company_id,
            MembershipRole.is_active.is_(True),
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
            Permission.code == permission_code,
            or_(*scope_conditions),
        )
        .limit(1)
    ) is not None


def require_scoped_permission(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    permission_code: str,
    *,
    site_id: UUID | None = None,
    department_id: UUID | None = None,
    project_id: UUID | None = None,
) -> None:
    """Require permission for a specific saved or proposed work scope."""
    if not has_scoped_permission(
        db, auth, company_id, permission_code,
        site_id=site_id, department_id=department_id, project_id=project_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action in this work scope.",
        )
