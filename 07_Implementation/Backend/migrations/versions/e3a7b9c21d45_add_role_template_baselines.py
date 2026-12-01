"""Track explicit company-role template baselines.

Revision ID: e3a7b9c21d45
Revises: d7c3a91e5b42
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "e3a7b9c21d45"
down_revision: Union[str, Sequence[str], None] = "d7c3a91e5b42"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("roles", sa.Column("template_code", sa.String(length=60), nullable=True))
    op.add_column("roles", sa.Column("template_version", sa.String(length=64), nullable=True))
    op.add_column(
        "roles",
        sa.Column(
            "template_baseline_permissions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )
    op.create_check_constraint(
        "ck_role_template_tracking_complete",
        "roles",
        """(
            template_code IS NULL
            AND template_version IS NULL
            AND template_baseline_permissions IS NULL
        ) OR (
            is_system_role = false
            AND template_code IS NOT NULL
            AND template_version IS NOT NULL
            AND template_baseline_permissions IS NOT NULL
        )""",
    )


def downgrade() -> None:
    op.drop_constraint("ck_role_template_tracking_complete", "roles", type_="check")
    op.drop_column("roles", "template_baseline_permissions")
    op.drop_column("roles", "template_version")
    op.drop_column("roles", "template_code")
