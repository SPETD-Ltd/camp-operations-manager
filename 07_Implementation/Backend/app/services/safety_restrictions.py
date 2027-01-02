"""Shared effective-safety-restriction lookup for task and machinery workflows."""

from collections.abc import Iterable
from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.models import SafetyOperationalRestriction, SafetyRestrictionTarget


EFFECTIVE_RESTRICTION_STATUSES = frozenset({"active", "review_pending"})

_TARGET_ID_COLUMNS = {
    "employee": SafetyRestrictionTarget.employee_id,
    "machine": SafetyRestrictionTarget.machinery_asset_id,
    "project": SafetyRestrictionTarget.project_id,
    "location": SafetyRestrictionTarget.project_location_id,
    "department": SafetyRestrictionTarget.department_id,
}


def get_effective_safety_restrictions(
    db: Session,
    company_id: UUID,
    at_time: datetime,
    *,
    targets: Iterable[tuple[str, UUID | None]],
    restriction_types: Iterable[str] | None = None,
    for_update: bool = False,
    limit: int | None = None,
) -> list[SafetyOperationalRestriction]:
    """Return restrictions effective for any supplied typed target at one instant.

    All callers share the same company scope, active/review-pending status set,
    inclusive expiry boundary, and target mapping. Machinery callers may lock
    the matched restriction rows before making a release decision.
    """
    if at_time.tzinfo is None or at_time.utcoffset() is None:
        raise ValueError("Safety restriction evaluation requires a timezone-aware timestamp.")

    target_predicates = []
    for target_type, target_id in targets:
        if target_id is None:
            continue
        target_column = _TARGET_ID_COLUMNS.get(target_type)
        if target_column is None:
            raise ValueError(f"Unsupported safety restriction target type: {target_type!r}")
        target_predicates.append(
            and_(
                SafetyRestrictionTarget.target_type == target_type,
                target_column == target_id,
            )
        )

    if not target_predicates:
        return []

    matching_target_ids = select(SafetyRestrictionTarget.restriction_id).where(
        SafetyRestrictionTarget.company_id == company_id,
        or_(*target_predicates),
    )
    statement = select(SafetyOperationalRestriction).where(
        SafetyOperationalRestriction.company_id == company_id,
        SafetyOperationalRestriction.id.in_(matching_target_ids),
        SafetyOperationalRestriction.status.in_(EFFECTIVE_RESTRICTION_STATUSES),
        SafetyOperationalRestriction.imposed_at <= at_time,
        or_(
            SafetyOperationalRestriction.expires_at.is_(None),
            SafetyOperationalRestriction.expires_at >= at_time,
        ),
    )

    if restriction_types is not None:
        statement = statement.where(
            SafetyOperationalRestriction.restriction_type.in_(tuple(restriction_types))
        )
    if limit is not None:
        statement = statement.limit(limit)
    if for_update:
        statement = statement.with_for_update(of=SafetyOperationalRestriction)

    return list(db.scalars(statement).all())
