"""enforce one overtime record per attendance allocation

Revision ID: b7c41e9a2d60
Revises: d3b7c91e5a42
Create Date: 2026-11-28
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "b7c41e9a2d60"
down_revision: Union[str, Sequence[str], None] = "d3b7c91e5a42"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "uq_overtime_allocation_no_project",
        "overtime_records",
        [
            "company_id", "attendance_id", "employee_id", "assignment_id",
            "site_id", "position_id",
        ],
        unique=True,
        postgresql_where=sa.text("project_id IS NULL"),
    )
    op.create_index(
        "uq_overtime_allocation_with_project",
        "overtime_records",
        [
            "company_id", "attendance_id", "employee_id", "assignment_id",
            "site_id", "position_id", "project_id",
        ],
        unique=True,
        postgresql_where=sa.text("project_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_overtime_allocation_with_project",
        table_name="overtime_records",
    )
    op.drop_index(
        "uq_overtime_allocation_no_project",
        table_name="overtime_records",
    )
