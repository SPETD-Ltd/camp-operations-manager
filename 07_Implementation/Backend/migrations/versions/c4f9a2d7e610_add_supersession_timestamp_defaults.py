"""Add database timestamp defaults to evacuation arrangement supersession history."""

from alembic import op
import sqlalchemy as sa

revision = "c4f9a2d7e610"
down_revision = "b6e2d9a4c710"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "safety_emergency_evacuation_arrangement_supersessions",
        "created_at",
        existing_type=sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        existing_nullable=False,
    )
    op.alter_column(
        "safety_emergency_evacuation_arrangement_supersessions",
        "updated_at",
        existing_type=sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "safety_emergency_evacuation_arrangement_supersessions",
        "updated_at",
        existing_type=sa.DateTime(timezone=True),
        server_default=None,
        existing_nullable=False,
    )
    op.alter_column(
        "safety_emergency_evacuation_arrangement_supersessions",
        "created_at",
        existing_type=sa.DateTime(timezone=True),
        server_default=None,
        existing_nullable=False,
    )
