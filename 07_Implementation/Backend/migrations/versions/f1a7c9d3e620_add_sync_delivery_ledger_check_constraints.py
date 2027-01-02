"""Add missing sync delivery ledger integrity constraints.

Revision ID: f1a7c9d3e620
Revises: a4d9e2f7c1b6
"""

from typing import Sequence, Union

from alembic import op


revision: str = "f1a7c9d3e620"
down_revision: Union[str, Sequence[str], None] = "a4d9e2f7c1b6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_sync_delivery_entry_revisions",
        "sync_device_delivery_entries",
        "company_revision >= 1 AND entity_revision >= 1",
    )
    op.create_check_constraint(
        "ck_sync_delivery_entry_schema_version",
        "sync_device_delivery_entries",
        "schema_version >= 1",
    )
    op.create_check_constraint(
        "ck_sync_delivery_entry_operation",
        "sync_device_delivery_entries",
        "operation_type IN ('create', 'update', 'delete')",
    )
    op.create_check_constraint(
        "ck_sync_delivery_entry_tombstone",
        "sync_device_delivery_entries",
        "is_tombstone = (operation_type = 'delete')",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_sync_delivery_entry_tombstone",
        "sync_device_delivery_entries",
        type_="check",
    )
    op.drop_constraint(
        "ck_sync_delivery_entry_operation",
        "sync_device_delivery_entries",
        type_="check",
    )
    op.drop_constraint(
        "ck_sync_delivery_entry_schema_version",
        "sync_device_delivery_entries",
        type_="check",
    )
    op.drop_constraint(
        "ck_sync_delivery_entry_revisions",
        "sync_device_delivery_entries",
        type_="check",
    )
