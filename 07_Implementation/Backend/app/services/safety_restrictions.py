"""Shared effective-safety-restriction lookup for task and machinery workflows."""

from collections.abc import Iterable
from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.models import MachineryAsset, SafetyOperationalRestriction, SafetyRestrictionTarget


EFFECTIVE_RESTRICTION_STATUSES = frozenset({"active", "review_pending"})


def lock_machine_safety_targets(
    db: Session,
    company_id: UUID,
    asset_ids: Iterable[UUID | None],
) -> list[MachineryAsset]:
    """Lock machine targets in stable order before creating their restrictions.

    Machinery operations that evaluate machine restrictions take the same asset
    row lock before evaluating the restriction stream. This closes the
    check-versus-insert race where a new restriction could otherwise commit
    after a release/status check had observed no matching rows.
    """
    ordered_ids = sorted(
        {asset_id for asset_id in asset_ids if asset_id is not None},
        key=str,
    )
    if not ordered_ids:
        return []
    return list(
        db.scalars(
            select(MachineryAsset)
            .where(
                MachineryAsset.company_id == company_id,
                MachineryAsset.id.in_(ordered_ids),
            )
            .order_by(MachineryAsset.id)
            .with_for_update()
        ).all()
    )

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

    matching_target_ids = (
        select(SafetyRestrictionTarget.restriction_id)
        .join(
            SafetyOperationalRestriction,
            (SafetyOperationalRestriction.id == SafetyRestrictionTarget.restriction_id)
            & (SafetyOperationalRestriction.company_id == SafetyRestrictionTarget.company_id),
        )
        .where(
            SafetyRestrictionTarget.company_id == company_id,
            or_(*target_predicates),
        )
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


def get_overlapping_safety_restrictions(
    db: Session,
    company_id: UUID,
    start_at: datetime,
    end_at: datetime | None,
    *,
    target_restriction_types: Iterable[tuple[str, UUID | None, Iterable[str]]],
    scope_code: str | None = None,
    for_update: bool = False,
    limit: int | None = None,
) -> list[SafetyOperationalRestriction]:
    """Return active restrictions whose effective interval overlaps a work period.

    Each typed target is paired with the restriction types that apply to it.
    This keeps assignment-period overlap semantics centralised alongside the
    single-instant evaluator used by task and workshop workflows.
    """
    if start_at.tzinfo is None or start_at.utcoffset() is None:
        raise ValueError("Safety restriction evaluation requires a timezone-aware start timestamp.")
    if end_at is not None:
        if end_at.tzinfo is None or end_at.utcoffset() is None:
            raise ValueError("Safety restriction evaluation requires a timezone-aware end timestamp.")
        if end_at < start_at:
            raise ValueError("Safety restriction evaluation end timestamp precedes its start.")

    period_end = end_at or start_at
    target_predicates = []
    for target_type, target_id, applicable_types in target_restriction_types:
        if target_id is None:
            continue
        target_column = _TARGET_ID_COLUMNS.get(target_type)
        if target_column is None:
            raise ValueError(f"Unsupported safety restriction target type: {target_type!r}")
        restriction_types = tuple(applicable_types)
        if not restriction_types:
            continue
        target_predicates.append(
            and_(
                SafetyRestrictionTarget.target_type == target_type,
                target_column == target_id,
                SafetyOperationalRestriction.restriction_type.in_(restriction_types),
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
        SafetyOperationalRestriction.imposed_at <= period_end,
        or_(
            SafetyOperationalRestriction.expires_at.is_(None),
            SafetyOperationalRestriction.expires_at >= start_at,
        ),
    )
    if scope_code is not None:
        statement = statement.where(
            or_(
                SafetyOperationalRestriction.scope_code.is_(None),
                SafetyOperationalRestriction.scope_code == scope_code,
            )
        )
    if limit is not None:
        statement = statement.limit(limit)
    if for_update:
        statement = statement.with_for_update(of=SafetyOperationalRestriction)
    return list(db.scalars(statement.order_by(
        SafetyOperationalRestriction.imposed_at,
        SafetyOperationalRestriction.id,
    )).all())
