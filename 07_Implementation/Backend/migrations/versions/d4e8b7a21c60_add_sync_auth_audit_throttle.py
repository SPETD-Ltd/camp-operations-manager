"""Add per-device sync authentication audit throttling.

Revision ID: d4e8b7a21c60
Revises: c8f2a6d91e43
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4e8b7a21c60"
down_revision: Union[str, Sequence[str], None] = "c8f2a6d91e43"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "sync_auth_audit_throttles",
        sa.Column("device_id", sa.Uuid(), nullable=False),
        sa.Column("last_audit_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["sync_devices.id"],
            name="fk_sync_auth_audit_throttle_device",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("device_id"),
    )


def downgrade() -> None:
    op.drop_table("sync_auth_audit_throttles")
