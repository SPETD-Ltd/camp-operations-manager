"""Mark pre-lifecycle employee identities that have no dated period.

Revision ID: c7e9a1b3d5f0
Revises: f2b8d4a6c910
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c7e9a1b3d5f0"
down_revision: Union[str, Sequence[str], None] = "f2b8d4a6c910"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "employees",
        sa.Column(
            "employment_legacy_compatibility",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
    )
    # Existing employees without a period predate the employment-lifecycle
    # workflow. Preserve their current/past compatibility without fabricating
    # a commencement date. New employee identities keep the default false.
    op.execute(
        sa.text(
            """
            UPDATE employees AS employee
            SET employment_legacy_compatibility = TRUE
            WHERE NOT EXISTS (
                SELECT 1
                FROM employment_periods AS period
                WHERE period.company_id = employee.company_id
                  AND period.employee_id = employee.id
            )
            """
        )
    )


def downgrade() -> None:
    op.drop_column("employees", "employment_legacy_compatibility")
