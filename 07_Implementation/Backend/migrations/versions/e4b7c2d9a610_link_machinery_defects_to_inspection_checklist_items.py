"""link machinery defects to failed inspection checklist items

Revision ID: e4b7c2d9a610
Revises: b62e4a1c9d70, d4a7b91e2c63
Create Date: 2026-12-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e4b7c2d9a610"
down_revision: Union[str, Sequence[str], None] = ("b62e4a1c9d70", "d4a7b91e2c63")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "machinery_defects",
        sa.Column("checklist_item_code", sa.String(length=60), nullable=True),
    )
    op.create_check_constraint(
        "ck_machinery_defect_checklist_item_requires_inspection",
        "machinery_defects",
        "checklist_item_code IS NULL OR inspection_id IS NOT NULL",
    )
    op.create_check_constraint(
        "ck_machinery_defect_checklist_item_code",
        "machinery_defects",
        "checklist_item_code IS NULL OR (length(checklist_item_code) BETWEEN 1 AND 60 AND checklist_item_code ~ '^[A-Za-z0-9][A-Za-z0-9_.-]*$')",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_machinery_defect_checklist_item_code",
        "machinery_defects",
        type_="check",
    )
    op.drop_constraint(
        "ck_machinery_defect_checklist_item_requires_inspection",
        "machinery_defects",
        type_="check",
    )
    op.drop_column("machinery_defects", "checklist_item_code")
