"""Add company-scoped identity constraint to breakdown lifecycle events.

Revision ID: a4d9e2f7c1b6
Revises: e4b1d7c9a6f2
"""

from typing import Sequence, Union

from alembic import op


revision: str = "a4d9e2f7c1b6"
down_revision: Union[str, Sequence[str], None] = "e4b1d7c9a6f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_machinery_breakdown_event_id_company",
        "machinery_breakdown_lifecycle_events",
        ["id", "company_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_machinery_breakdown_event_id_company",
        "machinery_breakdown_lifecycle_events",
        type_="unique",
    )
