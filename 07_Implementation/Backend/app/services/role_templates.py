"""Safe, explicit reconciliation of company-owned roles with system templates.

Reconciliation adds newly introduced template permissions, preserves every
existing company-role grant, and preserves local revocations. Permissions
removed from a template are reported and retained for operator review.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.access_control_catalogue import ROLE_TEMPLATES
from app.models import Permission, Role, RolePermission
from app.services.audit import record_audit_event


def template_permission_codes(template_code: str) -> set[str]:
    definition = ROLE_TEMPLATES.get(template_code)
    if definition is None:
        raise ValueError(f"Unknown role template: {template_code}")
    return set(definition["permissions"])


def template_version(template_code: str) -> str:
    codes = sorted(template_permission_codes(template_code))
    payload = json.dumps(codes, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def role_permission_codes(db: Session, role_id) -> set[str]:
    return set(db.scalars(
        select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .where(RolePermission.role_id == role_id)
    ).all())


def preview_role_template_reconciliation(
    db: Session,
    role: Role,
) -> dict[str, Any]:
    if role.company_id is None or role.is_system_role:
        raise ValueError("Only company-owned roles can be reconciled.")
    if not role.template_code:
        return {
            "role_id": str(role.id),
            "role_code": role.code,
            "status": "unlinked",
            "message": "Legacy/custom role has no recorded template baseline.",
        }
    if role.template_code not in ROLE_TEMPLATES:
        return {
            "role_id": str(role.id),
            "role_code": role.code,
            "status": "unknown_template",
            "template_code": role.template_code,
        }
    if role.template_baseline_permissions is None or role.template_version is None:
        raise ValueError("Tracked role is missing its template baseline.")

    baseline = set(role.template_baseline_permissions)
    current = role_permission_codes(db, role.id)
    desired = template_permission_codes(role.template_code)
    new_template_grants = desired - baseline
    removed_from_template = baseline - desired
    return {
        "role_id": str(role.id),
        "role_code": role.code,
        "template_code": role.template_code,
        "status": "current" if not new_template_grants and not removed_from_template else "drift",
        "previous_template_version": role.template_version,
        "current_template_version": template_version(role.template_code),
        "template_permissions_to_add": sorted(new_template_grants),
        "template_permissions_removed_but_retained": sorted(removed_from_template & current),
        "local_permission_grants": sorted(current - baseline),
        "local_permission_revocations": sorted(baseline - current),
        "permission_count_before": len(current),
        "permission_count_after_apply": len(current | new_template_grants),
    }


def adopt_role_template_baseline(
    db: Session,
    role: Role,
    template_code: str,
) -> dict[str, Any]:
    if role.company_id is None or role.is_system_role:
        raise ValueError("Only company-owned roles can be linked to a template.")
    if role.code != template_code:
        raise ValueError("Role code must match the selected template code.")
    desired = template_permission_codes(template_code)
    current = role_permission_codes(db, role.id)
    role.template_code = template_code
    # Snapshot the template, not the company's current permissions. This
    # records existing deviations as local grants/revocations.
    role.template_baseline_permissions = sorted(desired)
    role.template_version = template_version(template_code)
    record_audit_event(
        db,
        actor_user_id=None,
        company_id=role.company_id,
        action="system.role_template_baseline_adopted",
        entity_type="role",
        entity_id=role.id,
        details={
            "template_code": template_code,
            "template_version": role.template_version,
            "local_permission_grants": sorted(current - desired),
            "local_permission_revocations": sorted(desired - current),
        },
    )
    return {
        "role_id": str(role.id),
        "template_code": template_code,
        "status": "adopted",
        "local_permission_grants": sorted(current - desired),
        "local_permission_revocations": sorted(desired - current),
    }


def reconcile_company_role_template(db: Session, role: Role) -> dict[str, Any]:
    preview = preview_role_template_reconciliation(db, role)
    if preview["status"] in {"unlinked", "unknown_template", "current"}:
        return preview

    current = role_permission_codes(db, role.id)
    baseline = set(role.template_baseline_permissions or [])
    desired = template_permission_codes(role.template_code)
    additions = desired - baseline
    removed_from_template = baseline - desired

    permission_rows = db.scalars(
        select(Permission).where(Permission.code.in_(additions))
    ).all() if additions else []
    found = {item.code for item in permission_rows}
    if found != additions:
        raise ValueError(
            f"Template references missing permission records: {sorted(additions - found)}"
        )

    for permission in permission_rows:
        if permission.code not in current:
            db.add(RolePermission(role_id=role.id, permission_id=permission.id))

    # Deliberately do not revoke permissions removed from the global template.
    # They may represent local policy. Once the baseline advances, retained
    # grants become explicit local additions and remain visible in later previews.
    role.template_baseline_permissions = sorted(desired)
    role.template_version = template_version(role.template_code)
    db.flush()

    result = {
        **preview,
        "status": "reconciled",
        "template_permissions_added": sorted(additions),
        "template_permissions_removed_but_retained": sorted(removed_from_template & current),
        "permission_count_after_apply": len(current | additions),
    }
    record_audit_event(
        db,
        actor_user_id=None,
        company_id=role.company_id,
        action="system.role_template_reconciled",
        entity_type="role",
        entity_id=role.id,
        details={
            "template_code": role.template_code,
            "template_version": role.template_version,
            "permissions_added": sorted(additions),
            "removed_template_permissions_retained": sorted(removed_from_template & current),
            "local_permission_grants": sorted(current - baseline),
            "local_permission_revocations": sorted(baseline - current),
        },
    )
    return result
