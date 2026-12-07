"""add entity revision to staged snapshot items

Revision ID: c2a4d8e7f901
Revises: b9e3d4c6a721
Create Date: 2026-12-07 12:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c2a4d8e7f901"
down_revision: Union[str, Sequence[str], None] = "b9e3d4c6a721"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "UPDATE sync_device_snapshots SET status = 'invalidated' "
        "WHERE status = 'ready'"
    )
    op.add_column(
        "sync_device_snapshot_items",
        sa.Column("entity_revision", sa.BigInteger(), server_default="0", nullable=False),
    )
    op.create_check_constraint(
        "ck_sync_device_snapshot_item_entity_revision",
        "sync_device_snapshot_items",
        "entity_revision >= 0",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_sync_device_snapshot_item_entity_revision",
        "sync_device_snapshot_items",
        type_="check",
    )
    op.drop_column("sync_device_snapshot_items", "entity_revision")
