"""add structured machinery inspection checklist evidence

Revision ID: d4a7b91e2c63
Revises: c2f7a9e31b64
Create Date: 2026-12-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "d4a7b91e2c63"
down_revision: Union[str, Sequence[str], None] = "c2f7a9e31b64"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "machinery_inspections",
        sa.Column(
            "checklist_results",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "ck_machinery_inspection_checklist_array",
        "machinery_inspections",
        "jsonb_typeof(checklist_results) = 'array'",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_machinery_inspection_checklist_array",
        "machinery_inspections",
        type_="check",
    )
    op.drop_column("machinery_inspections", "checklist_results")
