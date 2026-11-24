"""Add credential version to sync devices.

Revision ID: 6f2a9c1d8b40
Revises: 4d8e2a6f91c3
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "6f2a9c1d8b40"
down_revision: Union[str, Sequence[str], None] = "4d8e2a6f91c3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "sync_devices",
        sa.Column(
            "credential_version",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("sync_devices", "credential_version")
