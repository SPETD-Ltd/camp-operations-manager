"""Allow user-attributed machinery defect lifecycle transitions.

Revision ID: a9d3e7c1f5b2
Revises: d9f4a6c2e810
Create Date: 2027-01-02
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a9d3e7c1f5b2"
down_revision: Union[str, Sequence[str], None] = "d9f4a6c2e810"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "machinery_defect_lifecycle_events",
        "recorded_by_employee_id",
        existing_type=sa.Uuid(),
        nullable=True,
    )


def downgrade() -> None:
    op.execute("""
    DO $$
    BEGIN
        IF EXISTS (
            SELECT 1
            FROM machinery_defect_lifecycle_events
            WHERE recorded_by_employee_id IS NULL
        ) THEN
            RAISE EXCEPTION
                'Cannot downgrade: system-attributed machinery defect lifecycle events exist';
        END IF;
    END;
    $$;
    """)
    op.alter_column(
        "machinery_defect_lifecycle_events",
        "recorded_by_employee_id",
        existing_type=sa.Uuid(),
        nullable=False,
    )
