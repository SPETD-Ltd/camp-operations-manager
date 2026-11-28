from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import (
    Company,
    CompanyMembership,
    Department,
    MembershipRole,
    Permission,
    Project,
    Role,
    RolePermission,
    Site,
)
from app.schemas.membership_roles import (
    MembershipRoleCreate,
    MembershipRoleRead,
    MembershipRoleStatusUpdate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.membership_admin import (
    active_company_administrator_count,
    active_company_permission_holder_count,
)
from app.request_context import get_client_ip


router = APIRouter(tags=["Membership Role Assignments"])


def _request_details(request: Request) -> dict:
    return {
        "ip_address": get_client_ip(request),
        "user_agent": request.headers.get("user-agent", "")[:500] or None,
    }


def _lock_company(db: Session, company_id: UUID) -> None:
    company = db.scalar(
        select(Company)
        .where(Company.id == company_id)
        .with_for_update()
    )
    if company is None:
        raise HTTPException(
            status_code=404, detail="Company not found."
        )


def _get_membership(
    db: Session,
    company_id: UUID,
    membership_id: UUID,
    *,
    lock: bool = False,
) -> CompanyMembership:
    statement = select(CompanyMembership).where(
        CompanyMembership.id == membership_id,
        CompanyMembership.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()

    membership = db.scalar(statement)
    if membership is None:
        raise HTTPException(
            status_code=404, detail="Company membership not found."
        )
    return membership


def _actor_permissions(
    db: Session, auth: CurrentAuth, company_id: UUID
) -> set[str]:
    statement = (
        select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(Role, Role.id == RolePermission.role_id)
        .join(MembershipRole, MembershipRole.role_id == Role.id)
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
            MembershipRole.scope_type == "company",
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
        )
        .distinct()
    )
    return set(db.scalars(statement).all())


def _get_assignable_role(
    db: Session, company_id: UUID, role_id: UUID
) -> Role:
    role = db.scalar(
        select(Role).where(
            Role.id == role_id,
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
        )
    )
    if role is None:
        raise HTTPException(status_code=404, detail="Company role not found.")
    return role


def _check_delegation(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    role: Role,
) -> None:
    requested = set(
        db.scalars(
            select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(RolePermission.role_id == role.id)
        ).all()
    )
    allowed = _actor_permissions(db, auth, company_id)
    forbidden = requested - allowed
    if forbidden:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "You cannot delegate permissions you do not hold: "
                f"{sorted(forbidden)}"
            ),
        )


def _validate_scope(
    db: Session, company_id: UUID, data: MembershipRoleCreate
) -> None:
    models = {
        "site": (Site, data.site_id),
        "department": (Department, data.department_id),
        "project": (Project, data.project_id),
    }
    if data.scope_type == "company":
        return

    model, target_id = models[data.scope_type]
    target = db.scalar(
        select(model).where(
            model.id == target_id,
            model.company_id == company_id,
            model.is_active.is_(True),
        )
    )
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"The selected {data.scope_type} does not exist, "
                "is inactive, or does not belong to this company."
            ),
        )


@router.get(
    "/companies/{company_id}/memberships/{membership_id}/roles",
    response_model=list[MembershipRoleRead],
)
def list_membership_roles(
    company_id: UUID,
    membership_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    auth: CurrentAuth = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    require_company_permission(db, auth, company_id, "roles.read")
    _get_membership(db, company_id, membership_id)
    return db.scalars(
        select(MembershipRole)
        .where(
            MembershipRole.company_id == company_id,
            MembershipRole.membership_id == membership_id,
        )
        .order_by(MembershipRole.created_at, MembershipRole.id)
        .offset(offset)
        .limit(limit)
    ).all()


@router.post(
    "/companies/{company_id}/memberships/{membership_id}/roles",
    response_model=MembershipRoleRead,
    status_code=status.HTTP_201_CREATED,
)
def assign_membership_role(
    company_id: UUID,
    membership_id: UUID,
    data: MembershipRoleCreate,
    request: Request,
    auth: CurrentAuth = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    require_company_permission(db, auth, company_id, "roles.manage")
    _lock_company(db, company_id)
    require_company_permission(db, auth, company_id, "roles.manage")
    membership = _get_membership(
        db, company_id, membership_id, lock=True
    )

    if not membership.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An inactive membership cannot receive a role assignment.",
        )

    role = _get_assignable_role(db, company_id, data.role_id)
    _check_delegation(db, auth, company_id, role)
    _validate_scope(db, company_id, data)

    assignment = MembershipRole(
        company_id=company_id,
        membership_id=membership_id,
        role_id=role.id,
        scope_type=data.scope_type,
        site_id=data.site_id,
        department_id=data.department_id,
        project_id=data.project_id,
        is_active=True,
    )
    db.add(assignment)

    try:
        db.flush()
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=company_id,
            action="membership_role.assigned",
            entity_type="membership_role",
            entity_id=assignment.id,
            details={
                "membership_id": str(membership_id),
                "member_user_id": str(membership.user_id),
                "role_id": str(role.id),
                "role_code": role.code,
                "role_name": role.name,
                "scope_type": data.scope_type,
                "site_id": str(data.site_id) if data.site_id else None,
                "department_id": (
                    str(data.department_id) if data.department_id else None
                ),
                "project_id": (
                    str(data.project_id) if data.project_id else None
                ),
            },
            **_request_details(request),
        )
        db.commit()
        db.refresh(assignment)
        return assignment
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This active role assignment already exists.",
        )
    except Exception:
        db.rollback()
        raise


@router.patch(
    "/companies/{company_id}/memberships/{membership_id}/roles/{assignment_id}",
    response_model=MembershipRoleRead,
)
def update_membership_role(
    company_id: UUID,
    membership_id: UUID,
    assignment_id: UUID,
    data: MembershipRoleStatusUpdate,
    request: Request,
    auth: CurrentAuth = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    require_company_permission(db, auth, company_id, "roles.manage")
    _lock_company(db, company_id)
    require_company_permission(db, auth, company_id, "roles.manage")
    membership = _get_membership(
        db, company_id, membership_id, lock=True
    )

    assignment = db.scalar(
        select(MembershipRole)
        .where(
            MembershipRole.id == assignment_id,
            MembershipRole.company_id == company_id,
            MembershipRole.membership_id == membership_id,
        )
        .with_for_update()
    )
    if assignment is None:
        raise HTTPException(
            status_code=404, detail="Membership role assignment not found."
        )

    previous = assignment.is_active
    if previous == data.is_active:
        return assignment

    if data.is_active:
        if not membership.is_active:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An inactive membership cannot receive an active role.",
            )
        role = _get_assignable_role(db, company_id, assignment.role_id)
        _check_delegation(db, auth, company_id, role)

    if not data.is_active and assignment.scope_type == "company":
        administrators_before = active_company_administrator_count(
            db, company_id
        )
        auditors_before = active_company_permission_holder_count(
            db, company_id, "audit.read"
        )

        assignment.is_active = False
        db.flush()

        administrators_after = active_company_administrator_count(
            db, company_id
        )
        auditors_after = active_company_permission_holder_count(
            db, company_id, "audit.read"
        )

        if administrators_before >= 1 and administrators_after < 1:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "The company's last active administrator assignment "
                    "cannot be revoked. Assign another company administrator "
                    "first."
                ),
            )

        if auditors_before > 0 and auditors_after < 1:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "The company's last active auditor assignment cannot be "
                    "revoked. Assign audit access to another active company "
                    "member first."
                ),
            )
    else:
        assignment.is_active = data.is_active

    role = db.get(Role, assignment.role_id)
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The assigned role no longer exists.",
        )

    action = (
        "membership_role.reactivated"
        if data.is_active
        else "membership_role.revoked"
    )

    try:
        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=company_id,
            action=action,
            entity_type="membership_role",
            entity_id=assignment.id,
            details={
                "membership_id": str(membership_id),
                "member_user_id": str(membership.user_id),
                "role_id": str(assignment.role_id),
                "role_code": role.code,
                "role_name": role.name,
                "previous_is_active": previous,
                "is_active": data.is_active,
            },
            **_request_details(request),
        )
        db.commit()
        db.refresh(assignment)
        return assignment
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This active role assignment already exists.",
        )
    except Exception:
        db.rollback()
        raise
