"""track sync scope validation date for temporal assignment boundaries

Revision ID: d3c4b9e7a12f
Revises: a6e6cc75273b
Create Date: 2026-12-02

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d3c4b9e7a12f"
down_revision: Union[str, Sequence[str], None] = "a6e6cc75273b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "sync_device_delivery_states",
        sa.Column("last_scope_validation_date", sa.Date(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("sync_device_delivery_states", "last_scope_validation_date")
