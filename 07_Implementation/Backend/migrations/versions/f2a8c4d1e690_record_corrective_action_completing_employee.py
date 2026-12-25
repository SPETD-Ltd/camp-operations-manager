"""record corrective action completing employee

Revision ID: f2a8c4d1e690
Revises: e4b7c9d2a610
Create Date: 2026-12-25
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "f2a8c4d1e690"
down_revision: Union[str, Sequence[str], None] = "e4b7c9d2a610"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("safety_incident_actions", sa.Column("completed_by_employee_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_safety_incident_action_completer_company",
        "safety_incident_actions",
        "employees",
        ["completed_by_employee_id", "company_id"],
        ["id", "company_id"],
    )


def downgrade() -> None:
    op.drop_constraint("fk_safety_incident_action_completer_company", "safety_incident_actions", type_="foreignkey")
    op.drop_column("safety_incident_actions", "completed_by_employee_id")
