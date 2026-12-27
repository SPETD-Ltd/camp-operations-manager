"""Add the standard update timestamp to evacuation verification history."""

from alembic import op
import sqlalchemy as sa

revision = "f3a9c6d2e810"
down_revision = "e4c8a2d6f190"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "safety_emergency_evacuation_arrangement_verification_events",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column(
        "safety_emergency_evacuation_arrangement_verification_events",
        "updated_at",
    )
