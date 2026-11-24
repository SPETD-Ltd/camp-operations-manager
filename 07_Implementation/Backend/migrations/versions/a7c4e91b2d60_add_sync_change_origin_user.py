"""Add original change author to sync change ledger.

Revision ID: a7c4e91b2d60
Revises: 6f2a9c1d8b40
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a7c4e91b2d60"
down_revision: Union[str, Sequence[str], None] = "6f2a9c1d8b40"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "sync_changes",
        sa.Column("origin_user_id", sa.Uuid(), nullable=True),
    )

    # Existing changes were attributed to their authenticated uploader.
    op.execute(
        "UPDATE sync_changes SET origin_user_id = actor_user_id "
        "WHERE origin_user_id IS NULL"
    )

    op.alter_column(
        "sync_changes",
        "origin_user_id",
        existing_type=sa.Uuid(),
        nullable=False,
    )

    op.create_foreign_key(
        "fk_sync_changes_origin",
        "sync_changes",
        "users",
        ["origin_user_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_sync_changes_origin",
        "sync_changes",
        type_="foreignkey",
    )
    op.drop_column("sync_changes", "origin_user_id")
