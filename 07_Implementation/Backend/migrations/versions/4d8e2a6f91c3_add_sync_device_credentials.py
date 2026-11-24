"""Add hashed credentials to registered sync devices.

Revision ID: 4d8e2a6f91c3
Revises: c8f42a1d7b30
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "4d8e2a6f91c3"
down_revision: Union[str, Sequence[str], None] = "c8f42a1d7b30"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "sync_devices",
        sa.Column("device_token_hash", sa.String(length=64), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("sync_devices", "device_token_hash")
