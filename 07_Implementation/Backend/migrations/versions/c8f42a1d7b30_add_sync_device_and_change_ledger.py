"""Add company-bound sync devices and durable incoming change ledger.

Revision ID: c8f42a1d7b30
Revises: b61c8e2f4a90
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "c8f42a1d7b30"
down_revision: Union[str, Sequence[str], None] = "b61c8e2f4a90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "sync_devices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("membership_id", sa.Uuid(), nullable=False),
        sa.Column("installation_id", sa.Uuid(), nullable=False),
        sa.Column("device_name", sa.String(length=120), nullable=False),
        sa.Column("device_type", sa.String(length=30), nullable=False),
        sa.Column("platform", sa.String(length=80), nullable=True),
        sa.Column("app_version", sa.String(length=40), nullable=True),
        sa.Column(
            "registered_at", sa.DateTime(timezone=True),
            server_default=sa.text("now()"), nullable=False,
        ),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "device_type IN ('gm_desktop', 'android')",
            name="ck_sync_device_type",
        ),
        sa.ForeignKeyConstraint(
            ["company_id"], ["companies.id"],
            name="fk_sync_devices_company",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["membership_id", "company_id"],
            ["company_memberships.id", "company_memberships.company_id"],
            name="fk_sync_device_membership_company",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "company_id", "membership_id", "installation_id",
            name="uq_sync_device_installation",
        ),
        sa.UniqueConstraint("id", "company_id", name="uq_sync_device_id_company"),
    )
    op.create_index(
        "ix_sync_devices_company", "sync_devices", ["company_id"]
    )
    op.create_index(
        "ix_sync_devices_membership", "sync_devices", ["membership_id"]
    )

    op.create_table(
        "sync_changes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("device_id", sa.Uuid(), nullable=False),
        sa.Column("change_id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=False),
        sa.Column("entity_type", sa.String(length=80), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("operation_type", sa.String(length=20), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("base_revision", sa.Integer(), nullable=True),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "status", sa.String(length=20),
            server_default="received", nullable=False,
        ),
        sa.Column(
            "received_at", sa.DateTime(timezone=True),
            server_default=sa.text("now()"), nullable=False,
        ),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('received', 'accepted', 'conflict', 'rejected')",
            name="ck_sync_change_status",
        ),
        sa.CheckConstraint(
            "operation_type IN ('create', 'update', 'delete')",
            name="ck_sync_change_operation",
        ),
        sa.CheckConstraint(
            "base_revision IS NULL OR base_revision >= 0",
            name="ck_sync_change_base_revision",
        ),
        sa.ForeignKeyConstraint(
            ["company_id"], ["companies.id"],
            name="fk_sync_changes_company",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"], ["users.id"],
            name="fk_sync_changes_actor",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["device_id", "company_id"],
            ["sync_devices.id", "sync_devices.company_id"],
            name="fk_sync_change_device_company",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "device_id", "change_id",
            name="uq_sync_change_device_change",
        ),
    )
    op.create_index(
        "ix_sync_changes_company_received",
        "sync_changes", ["company_id", "received_at"],
    )
    op.create_index(
        "ix_sync_changes_company_entity",
        "sync_changes", ["company_id", "entity_type", "entity_id"],
    )
    op.create_index(
        "ix_sync_changes_device_status",
        "sync_changes", ["device_id", "status"],
    )


def downgrade() -> None:
    op.drop_index("ix_sync_changes_device_status", table_name="sync_changes")
    op.drop_index("ix_sync_changes_company_entity", table_name="sync_changes")
    op.drop_index("ix_sync_changes_company_received", table_name="sync_changes")
    op.drop_table("sync_changes")

    op.drop_index("ix_sync_devices_membership", table_name="sync_devices")
    op.drop_index("ix_sync_devices_company", table_name="sync_devices")
    op.drop_table("sync_devices")
