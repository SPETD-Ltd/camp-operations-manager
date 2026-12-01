"""Add attendance return-for-correction and draft-edit history.

Revision ID: a7b3c9d2e4f6
Revises: e3a7b9c21d45
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a7b3c9d2e4f6"
down_revision: Union[str, Sequence[str], None] = "e3a7b9c21d45"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint(
        "ck_attendance_record_workflow_status",
        "attendance_records",
        type_="check",
    )
    op.create_check_constraint(
        "ck_attendance_record_workflow_status",
        "attendance_records",
        "workflow_status IN ('draft', 'returned', 'submitted', 'approved')",
    )

    op.drop_constraint(
        "ck_attendance_review_event_action",
        "attendance_review_events",
        type_="check",
    )
    op.create_check_constraint(
        "ck_attendance_review_event_action",
        "attendance_review_events",
        """action IN (
            'submitted', 'approved', 'correction_requested',
            'corrected', 'draft_updated'
        )""",
    )


def downgrade() -> None:
    bind = op.get_bind()
    draft_event_count = bind.execute(
        sa.text(
            "SELECT count(*) FROM attendance_review_events "
            "WHERE action = 'draft_updated'"
        )
    ).scalar_one()
    if draft_event_count:
        raise RuntimeError(
            "Cannot downgrade: immutable attendance draft-update events exist."
        )

    op.drop_constraint(
        "ck_attendance_review_event_action",
        "attendance_review_events",
        type_="check",
    )
    op.create_check_constraint(
        "ck_attendance_review_event_action",
        "attendance_review_events",
        "action IN ('submitted', 'approved', 'correction_requested', 'corrected')",
    )

    op.execute(
        "UPDATE attendance_records SET workflow_status = 'draft' "
        "WHERE workflow_status = 'returned'"
    )
    op.drop_constraint(
        "ck_attendance_record_workflow_status",
        "attendance_records",
        type_="check",
    )
    op.create_check_constraint(
        "ck_attendance_record_workflow_status",
        "attendance_records",
        "workflow_status IN ('draft', 'submitted', 'approved')",
    )
