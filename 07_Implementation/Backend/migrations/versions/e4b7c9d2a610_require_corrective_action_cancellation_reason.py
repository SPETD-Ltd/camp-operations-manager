"""require reasons for corrective action cancellation

Revision ID: e4b7c9d2a610
Revises: d3a7c9e1b520
Create Date: 2026-12-25
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "e4b7c9d2a610"
down_revision: Union[str, Sequence[str], None] = "d3a7c9e1b520"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("safety_incident_actions", sa.Column("cancellation_reason", sa.Text(), nullable=True))
    op.execute(
        "UPDATE safety_incident_actions "
        "SET cancellation_reason = 'Legacy cancellation recorded before mandatory cancellation reasons were introduced.' "
        "WHERE status = 'cancelled'"
    )
    op.create_check_constraint(
        "ck_safety_incident_action_cancellation_evidence",
        "safety_incident_actions",
        "status != 'cancelled' OR (cancellation_reason IS NOT NULL AND length(trim(cancellation_reason)) > 0)",
    )


def downgrade() -> None:
    op.drop_constraint("ck_safety_incident_action_cancellation_evidence", "safety_incident_actions", type_="check")
    op.drop_column("safety_incident_actions", "cancellation_reason")
