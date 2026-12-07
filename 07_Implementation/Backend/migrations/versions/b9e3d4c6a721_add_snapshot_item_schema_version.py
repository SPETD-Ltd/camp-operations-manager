"""add schema version to staged snapshot items

Revision ID: b9e3d4c6a721
Revises: 08413b13f276
Create Date: 2026-12-07 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b9e3d4c6a721"
down_revision: Union[str, Sequence[str], None] = "08413b13f276"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Older staged manifests did not hash a projection schema version. Retire
    # any in-flight snapshots rather than accepting an ambiguous old manifest.
    op.execute(
        "UPDATE sync_device_snapshots SET status = 'invalidated' "
        "WHERE status = 'ready'"
    )
    op.add_column(
        "sync_device_snapshot_items",
        sa.Column("schema_version", sa.Integer(), server_default="1", nullable=False),
    )
    op.create_check_constraint(
        "ck_sync_device_snapshot_item_schema_version",
        "sync_device_snapshot_items",
        "schema_version >= 1",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_sync_device_snapshot_item_schema_version",
        "sync_device_snapshot_items",
        type_="check",
    )
    op.drop_column("sync_device_snapshot_items", "schema_version")
