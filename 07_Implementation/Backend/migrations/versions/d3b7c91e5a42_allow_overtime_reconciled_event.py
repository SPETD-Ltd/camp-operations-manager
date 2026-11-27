"""allow overtime reconciled review event

Revision ID: d3b7c91e5a42
Revises: fae605fc3ddd
Create Date: 2026-11-28
"""

from typing import Sequence, Union

from alembic import op


revision: str = "d3b7c91e5a42"
down_revision: Union[str, Sequence[str], None] = "fae605fc3ddd"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "ck_overtime_review_action",
        "overtime_review_events",
        type_="check",
    )
    op.create_check_constraint(
        "ck_overtime_review_action",
        "overtime_review_events",
        "action IN ('created', 'approved', 'rejected', "
        "'actual_recorded', 'reconciliation_required', 'reconciled')",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_overtime_review_action",
        "overtime_review_events",
        type_="check",
    )
    op.create_check_constraint(
        "ck_overtime_review_action",
        "overtime_review_events",
        "action IN ('created', 'approved', 'rejected', "
        "'actual_recorded', 'reconciliation_required')",
    )
