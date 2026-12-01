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
    MembershipRole,
    Permission,
    Role,
    RolePermission,
)
from app.schemas.roles import (
    PermissionRead,
    RoleCreate,
    RoleRead,
    RoleUpdate,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.membership_admin import (
    active_company_administrator_count,
    active_company_permission_holder_count,
)
from app.request_context import get_client_ip


router = APIRouter(tags=["Role Administration"])


def _request_details(request: Request) -> dict:
    return {
        "ip_address": get_client_ip(request),
        "user_agent": request.headers.get("user-agent", "")[:500] or None,
    }


def _actor_company_permissions(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
) -> set[str]:
    """Return permissions the actor holds at company scope."""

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


def _get_role(
    db: Session,
    company_id: UUID,
    role_id: UUID,
    *,
    lock: bool = False,
) -> Role:
    statement = select(Role).where(
        Role.id == role_id,
        Role.company_id == company_id,
        Role.is_system_role.is_(False),
    )
    if lock:
        statement = statement.with_for_update()

    role = db.scalar(statement)
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found.",
        )
    return role


def _role_read(db: Session, role: Role) -> RoleRead:
    codes = db.scalars(
        select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .where(RolePermission.role_id == role.id)
        .order_by(Permission.code)
    ).all()

    return RoleRead(
        id=role.id,
        company_id=role.company_id,
        code=role.code,
        name=role.name,
        description=role.description,
        permission_codes=list(codes),
        template_code=role.template_code,
        template_version=role.template_version,
        created_at=role.created_at,
        updated_at=role.updated_at,
    )


def _replace_permissions(
    db: Session,
    role: Role,
    permission_codes: list[str],
) -> None:
    permissions = db.scalars(
        select(Permission).where(Permission.code.in_(permission_codes))
    ).all() if permission_codes else []

    found = {item.code for item in permissions}
    missing = set(permission_codes) - found
    if missing:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unknown permission codes: {sorted(missing)}",
        )

    db.execute(
        RolePermission.__table__.delete().where(
            RolePermission.role_id == role.id
        )
    )

    for permission in permissions:
        db.add(
            RolePermission(
                role_id=role.id,
                permission_id=permission.id,
            )
        )


@router.get(
    "/companies/{company_id}/permissions",
    response_model=list[PermissionRead],
)
def list_permissions(
    company_id: UUID,
    auth: CurrentAuth = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    require_company_permission(db, auth, company_id, "roles.read")

    return db.scalars(
        select(Permission).order_by(Permission.code)
    ).all()


@router.get(
    "/companies/{company_id}/roles",
    response_model=list[RoleRead],
)
def list_company_roles(
    company_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    auth: CurrentAuth = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    require_company_permission(db, auth, company_id, "roles.read")

    roles = db.scalars(
        select(Role)
        .where(
            Role.company_id == company_id,
            Role.is_system_role.is_(False),
        )
        .order_by(Role.name, Role.id)
        .offset(offset)
        .limit(limit)
    ).all()

    return [_role_read(db, role) for role in roles]


@router.get(
    "/companies/{company_id}/roles/{role_id}",
    response_model=RoleRead,
)
def get_company_role(
    company_id: UUID,
    role_id: UUID,
    auth: CurrentAuth = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    require_company_permission(db, auth, company_id, "roles.read")
    return _role_read(db, _get_role(db, company_id, role_id))


@router.post(
    "/companies/{company_id}/roles",
    response_model=RoleRead,
    status_code=status.HTTP_201_CREATED,
)
def create_company_role(
    company_id: UUID,
    data: RoleCreate,
    request: Request,
    auth: CurrentAuth = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    require_company_permission(db, auth, company_id, "roles.manage")

    actor_permissions = _actor_company_permissions(db, auth, company_id)
    requested = set(data.permission_codes)
    forbidden = requested - actor_permissions

    if forbidden:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "You cannot delegate permissions you do not hold: "
                f"{sorted(forbidden)}"
            ),
        )

    role = Role(
        company_id=company_id,
        code=data.code,
        name=data.name,
        description=data.description,
        is_system_role=False,
    )
    db.add(role)

    try:
        db.flush()
        _replace_permissions(db, role, data.permission_codes)

        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=company_id,
            action="role.created",
            entity_type="role",
            entity_id=role.id,
            details={
                "code": role.code,
                "name": role.name,
                "permission_codes": sorted(requested),
            },
            **_request_details(request),
        )

        db.commit()
        db.refresh(role)
        return _role_read(db, role)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A role with this code already exists in the company.",
        )
    except Exception:
        db.rollback()
        raise


@router.patch(
    "/companies/{company_id}/roles/{role_id}",
    response_model=RoleRead,
)
def update_company_role(
    company_id: UUID,
    role_id: UUID,
    data: RoleUpdate,
    request: Request,
    auth: CurrentAuth = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    require_company_permission(db, auth, company_id, "roles.manage")

    # Serialize permission changes against membership and role-assignment
    # changes so the company cannot lose its final active administrator.
    company = db.scalar(
        select(Company)
        .where(Company.id == company_id)
        .with_for_update()
    )
    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found.",
        )

    # Recheck authority after acquiring the company lock.
    require_company_permission(db, auth, company_id, "roles.manage")

    role = _get_role(db, company_id, role_id, lock=True)
    supplied = data.model_fields_set

    if not supplied:
        return _role_read(db, role)

    previous_role = _role_read(db, role)

    if "permission_codes" in supplied:
        requested = set(data.permission_codes or [])
        actor_permissions = _actor_company_permissions(
            db, auth, company_id
        )
        forbidden = requested - actor_permissions

        if forbidden:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "You cannot delegate permissions you do not hold: "
                    f"{sorted(forbidden)}"
                ),
            )

        if requested != set(previous_role.permission_codes):
            removes_audit_access = (
                "audit.read" in previous_role.permission_codes
                and "audit.read" not in requested
            )
            auditors_before = (
                active_company_permission_holder_count(
                    db, company_id, "audit.read"
                )
                if removes_audit_access
                else 0
            )

            _replace_permissions(db, role, list(requested))
            db.flush()

            if active_company_administrator_count(db, company_id) < 1:
                db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "The company's last active administrator cannot lose "
                        "administrator permissions. Assign another company "
                        "administrator first."
                    ),
                )

            if (
                removes_audit_access
                and auditors_before > 0
                and active_company_permission_holder_count(
                    db, company_id, "audit.read"
                ) < 1
            ):
                db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "The company's last active auditor cannot lose audit "
                        "access. Assign audit access to another active company "
                        "member first."
                    ),
                )

    if "name" in supplied:
        if data.name is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Role name cannot be null.",
            )
        role.name = data.name

    if "description" in supplied:
        role.description = data.description

    updated_role = _role_read(db, role)

    before = {
        "name": previous_role.name,
        "description": previous_role.description,
        "permission_codes": previous_role.permission_codes,
    }
    after = {
        "name": updated_role.name,
        "description": updated_role.description,
        "permission_codes": updated_role.permission_codes,
    }
    changed_fields = sorted(
        field for field in before if before[field] != after[field]
    )

    if not changed_fields:
        return updated_role

    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action="role.updated",
        entity_type="role",
        entity_id=role.id,
        details={
            "changed_fields": changed_fields,
            "before": before,
            "after": after,
        },
        **_request_details(request),
    )

    db.commit()
    db.refresh(role)
    return _role_read(db, role)
