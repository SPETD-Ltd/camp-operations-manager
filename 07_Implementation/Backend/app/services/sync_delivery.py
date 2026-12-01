"""Authorised record selection and explicit projections for sync delivery.

The Android snapshot API uses these selectors, but no Android delta pull
endpoint is exposed. Entity delivery remains disabled until delta sequencing,
acknowledgement, domain invalidation, tombstones and end-to-end recovery are
complete.
"""
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.authorization import (
    get_authorized_project_ids,
    require_company_permission,
)
from app.models import (
    CompanyMembership,
    Employee,
    EmploymentAssignment,
    MembershipRole,
    Permission,
    Project,
    Role,
    RolePermission,
)
from app.security import CurrentAuth
from app.sync_policy import get_sync_entity_policy


def build_sync_entity_scope_statement(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    entity_type: str,
):
    """Build a database-filtered query using current sync and domain grants.

    The sync.delivery permission is a company-level feature gate. The domain
    read permission then applies its existing record-level scope semantics.
    Unknown entity types and entities without an implemented resolver fail
    closed. This is not an Android enablement switch.
    """
    policy = get_sync_entity_policy(entity_type)
    require_company_permission(
        db, auth, company_id, policy.delivery_permission
    )

    if policy.scope_kind == "employee":
        membership = aliased(CompanyMembership)
        assignment = aliased(EmploymentAssignment)
        active_assignment = and_(
            assignment.employee_id == Employee.id,
            assignment.company_id == Employee.company_id,
            assignment.start_date <= func.current_date(),
            or_(
                assignment.end_date.is_(None),
                assignment.end_date >= func.current_date(),
            ),
        )

        def employee_read_grant(*, target_assignment=None, company_only=False):
            grant_query = (
                select(MembershipRole.id)
                .join(Role, Role.id == MembershipRole.role_id)
                .join(RolePermission, RolePermission.role_id == Role.id)
                .join(Permission, Permission.id == RolePermission.permission_id)
                .where(
                    MembershipRole.membership_id == membership.id,
                    MembershipRole.company_id == Employee.company_id,
                    MembershipRole.is_active.is_(True),
                    Role.company_id == Employee.company_id,
                    Role.is_system_role.is_(False),
                    Permission.code == policy.read_permission,
                )
            )
            if company_only:
                grant_query = grant_query.where(
                    MembershipRole.scope_type == "company"
                )
            else:
                grant_query = grant_query.where(or_(
                    MembershipRole.scope_type == "company",
                    and_(
                        MembershipRole.scope_type == "site",
                        MembershipRole.site_id == target_assignment.site_id,
                    ),
                    and_(
                        MembershipRole.scope_type == "department",
                        MembershipRole.department_id == target_assignment.department_id,
                    ),
                    and_(
                        MembershipRole.scope_type == "project",
                        MembershipRole.project_id == target_assignment.project_id,
                    ),
                ))
            return exists(grant_query)

        has_active_assignment = exists(
            select(assignment.id).where(active_assignment)
        )
        has_uncovered_assignment = exists(
            select(assignment.id).where(
                active_assignment,
                ~employee_read_grant(target_assignment=assignment),
            )
        )
        has_company_read_grant = employee_read_grant(company_only=True)
        employee_scope_is_authorised = or_(
            has_company_read_grant,
            and_(has_active_assignment, ~has_uncovered_assignment),
        )
        return select(Employee).where(
            Employee.company_id == company_id,
            exists(
                select(membership.id).where(
                    membership.user_id == auth.user.id,
                    membership.company_id == Employee.company_id,
                    membership.is_active.is_(True),
                    employee_scope_is_authorised,
                )
            ),
        )

    if policy.scope_kind == "project":
        allowed_project_ids = get_authorized_project_ids(
            db, auth, company_id, policy.read_permission
        )
        statement = select(Project).where(
            Project.company_id == company_id,
            Project.is_active.is_(True),
        )
        if allowed_project_ids is not None:
            statement = statement.where(Project.id.in_(allowed_project_ids))
        return statement

    raise ValueError(
        f"Sync scope resolver for '{policy.entity_type}' is not implemented."
    )


def build_android_delivery_statement(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    entity_type: str,
):
    """Return an Android feed query only when the registry enables it.

    This is the mandatory entry point for a future Android pull route. The
    lower-level scope builder exists for policy verification and internal
    testing, but must never be wired directly to an Android endpoint.
    """
    policy = get_sync_entity_policy(entity_type)
    if not policy.android_enabled:
        raise HTTPException(
            status_code=403,
            detail=f"Android delivery is not enabled for '{policy.entity_type}'.",
        )
    return build_sync_entity_scope_statement(
        db, auth, company_id, policy.entity_type
    )


def resolve_sync_entity(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    entity_type: str,
    entity_id: UUID,
):
    """Resolve one record only if it is inside the caller's current scope."""
    policy = get_sync_entity_policy(entity_type)
    statement = build_sync_entity_scope_statement(
        db, auth, company_id, entity_type
    )
    model = {
        "employee": Employee,
        "project": Project,
    }.get(policy.scope_kind)
    if model is None:
        raise ValueError(
            f"Sync scope resolver for '{policy.entity_type}' is not implemented."
        )
    record = db.scalar(statement.where(model.id == entity_id))
    if record is None:
        # Do not reveal whether an inaccessible record exists.
        raise HTTPException(status_code=404, detail="Record not found.")
    return record


def serialize_sync_entity(entity_type: str, record) -> dict:
    """Return a deliberately small JSON-compatible entity projection."""
    policy = get_sync_entity_policy(entity_type)
    expected_model = {
        "employee": Employee,
        "project": Project,
    }.get(policy.scope_kind)
    if expected_model is None or not isinstance(record, expected_model):
        raise ValueError(
            f"No delivery serializer is registered for '{policy.entity_type}'."
        )

    if policy.entity_type == "employee":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "employee_number": record.employee_number,
            "first_name": record.first_name,
            "last_name": record.last_name,
            "preferred_name": record.preferred_name,
            "is_active": record.is_active,
        }
    elif policy.entity_type == "project":
        projection = {
            "id": str(record.id),
            "company_id": str(record.company_id),
            "code": record.code,
            "name": record.name,
            "description": record.description,
            "start_date": record.start_date.isoformat() if record.start_date else None,
            "end_date": record.end_date.isoformat() if record.end_date else None,
            "status": record.status,
            "priority": record.priority,
            "is_active": record.is_active,
        }
    else:
        raise ValueError(
            f"No delivery serializer is registered for '{policy.entity_type}'."
        )

    if set(projection) != policy.delivery_fields:
        raise RuntimeError(
            f"Delivery serializer for '{policy.entity_type}' does not match its field policy."
        )
    return projection


def resolve_android_sync_entity(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    entity_type: str,
    entity_id: UUID,
):
    """Resolve one entity through the mandatory Android-enabled query gate."""
    policy = get_sync_entity_policy(entity_type)
    statement = build_android_delivery_statement(
        db, auth, company_id, policy.entity_type
    )
    model = {
        "employee": Employee,
        "project": Project,
    }.get(policy.scope_kind)
    if model is None:
        raise ValueError(
            f"Sync scope resolver for '{policy.entity_type}' is not implemented."
        )
    record = db.scalar(statement.where(model.id == entity_id))
    if record is None:
        raise HTTPException(status_code=404, detail="Record not found.")
    return record
