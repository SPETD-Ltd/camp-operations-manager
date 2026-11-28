from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import distinct, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import require_company_permission
from app.database import get_db
from app.models import CompanyMembership, User
from app.models.auth import MembershipRole, Permission, Role, RolePermission
from app.models.core import Company
from app.schemas.users import (
    CompanyUserRead,
    MembershipCreate,
    MembershipRead,
    MembershipStatusUpdate,
    UserCreate,
)
from app.security import CurrentAuth, get_current_auth, hash_password
from app.services.audit import record_audit_event
from app.services.membership_admin import active_company_permission_holder_count
from app.request_context import get_client_ip


router = APIRouter(tags=["User Administration"])


def _request_audit_details(request: Request) -> dict:
    return {
        "ip_address": get_client_ip(request),
        "user_agent": request.headers.get("user-agent", "")[:500] or None,
    }


def _record_membership_event(
    db: Session,
    *,
    auth: CurrentAuth,
    company_id: UUID,
    membership: CompanyMembership,
    action: str,
    request: Request,
    details: dict | None = None,
) -> None:
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action=action,
        entity_type="company_membership",
        entity_id=membership.id,
        details=details or {},
        **_request_audit_details(request),
    )


@router.get(
    "/companies/{company_id}/users",
    response_model=list[CompanyUserRead],
)
def list_company_users(
    company_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    auth: CurrentAuth = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    require_company_permission(db, auth, company_id, "users.read")

    rows = db.execute(
        select(User, CompanyMembership)
        .join(CompanyMembership, CompanyMembership.user_id == User.id)
        .where(CompanyMembership.company_id == company_id)
        .order_by(User.username, User.id)
        .offset(offset)
        .limit(limit)
    ).all()

    return [
        CompanyUserRead(
            user_id=user.id,
            membership_id=membership.id,
            username=user.username,
            email=user.email,
            user_is_active=user.is_active,
            membership_is_active=membership.is_active,
            created_at=membership.created_at,
            last_login_at=user.last_login_at,
        )
        for user, membership in rows
    ]


@router.post(
    "/companies/{company_id}/users",
    response_model=MembershipRead,
    status_code=status.HTTP_201_CREATED,
)
def create_company_user(
    company_id: UUID,
    data: UserCreate,
    request: Request,
    auth: CurrentAuth = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    require_company_permission(db, auth, company_id, "users.manage")

    user = User(
        username=data.username,
        email=data.email,
        password_hash=hash_password(data.password),
        is_active=True,
    )
    db.add(user)

    try:
        db.flush()

        membership = CompanyMembership(
            user_id=user.id,
            company_id=company_id,
            is_active=True,
        )
        db.add(membership)
        db.flush()

        record_audit_event(
            db,
            actor_user_id=auth.user.id,
            company_id=company_id,
            action="user.created",
            entity_type="user",
            entity_id=user.id,
            details={
                "membership_id": str(membership.id),
            },
            **_request_audit_details(request),
        )

        _record_membership_event(
            db,
            auth=auth,
            company_id=company_id,
            membership=membership,
            action="membership.created",
            request=request,
            details={"user_id": str(user.id), "is_active": True},
        )

        db.commit()
        db.refresh(membership)
        return membership

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username, email, or company membership already exists.",
        )
    except Exception:
        db.rollback()
        raise


@router.post(
    "/companies/{company_id}/memberships",
    response_model=MembershipRead,
    status_code=status.HTTP_201_CREATED,
)
def add_existing_company_member(
    company_id: UUID,
    data: MembershipCreate,
    request: Request,
    auth: CurrentAuth = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    require_company_permission(db, auth, company_id, "users.manage")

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

    require_company_permission(db, auth, company_id, "users.manage")

    user = db.get(User, data.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account not found.",
        )

    membership = CompanyMembership(
        user_id=user.id,
        company_id=company_id,
        is_active=True,
    )
    db.add(membership)

    try:
        db.flush()

        _record_membership_event(
            db,
            auth=auth,
            company_id=company_id,
            membership=membership,
            action="membership.created",
            request=request,
            details={
                "user_id": str(user.id),
                "is_active": True,
            },
        )

        db.commit()
        db.refresh(membership)
        return membership

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This user already has a membership in the company.",
        )
    except Exception:
        db.rollback()
        raise


@router.patch(
    "/companies/{company_id}/memberships/{membership_id}",
    response_model=MembershipRead,
)
def update_company_membership(
    company_id: UUID,
    membership_id: UUID,
    data: MembershipStatusUpdate,
    request: Request,
    auth: CurrentAuth = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    require_company_permission(db, auth, company_id, "users.manage")

    # Serialize membership deactivations within this company.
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
    require_company_permission(db, auth, company_id, "users.manage")

    membership = db.scalar(
        select(CompanyMembership).where(
            CompanyMembership.id == membership_id,
            CompanyMembership.company_id == company_id,
        )
        .with_for_update()
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company membership not found.",
        )

    previous_status = membership.is_active
    if previous_status == data.is_active:
        return membership

    if not data.is_active:
        auditors_before = active_company_permission_holder_count(
            db, company_id, "audit.read"
        )

        administrator_memberships = (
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
                CompanyMembership.is_active.is_(True),
                Role.company_id == company_id,
                Role.is_system_role.is_(False),
                Permission.code.in_(("users.manage", "roles.manage")),
            )
            .group_by(MembershipRole.membership_id)
            .having(
                func.count(distinct(Permission.code)) == 2
            )
            .subquery()
        )

        administrator_count = db.scalar(
            select(func.count())
            .select_from(administrator_memberships)
        ) or 0

        is_administrator = db.scalar(
            select(administrator_memberships.c.membership_id).where(
                administrator_memberships.c.membership_id == membership.id
            )
        ) is not None

        if is_administrator and administrator_count <= 1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "The company's last active administrator cannot be "
                    "deactivated. Assign another company administrator first."
                ),
            )

    membership.is_active = data.is_active

    if not data.is_active:
        db.flush()
        auditors_after = active_company_permission_holder_count(
            db, company_id, "audit.read"
        )
        if auditors_before > 0 and auditors_after < 1:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "The company's last active auditor cannot be deactivated. "
                    "Assign audit access to another active company member first."
                ),
            )

    _record_membership_event(
        db,
        auth=auth,
        company_id=company_id,
        membership=membership,
        action=(
            "membership.activated"
            if data.is_active
            else "membership.deactivated"
        ),
        request=request,
        details={
            "user_id": str(membership.user_id),
            "previous_is_active": previous_status,
            "is_active": data.is_active,
        },
    )

    db.commit()
    db.refresh(membership)
    return membership
