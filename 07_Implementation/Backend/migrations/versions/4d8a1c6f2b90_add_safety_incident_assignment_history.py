"""add safety incident assignment history

Revision ID: 4d8a1c6f2b90
Revises: 7c2e9a4b6d10
Create Date: 2026-12-25
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "4d8a1c6f2b90"
down_revision: Union[str, Sequence[str], None] = "7c2e9a4b6d10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("safety_incident_events", sa.Column("previous_assigned_to_employee_id", sa.Uuid(), nullable=True))
    op.add_column("safety_incident_events", sa.Column("new_assigned_to_employee_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_safety_incident_event_previous_assignee_company", "safety_incident_events", "employees",
        ["previous_assigned_to_employee_id", "company_id"], ["id", "company_id"],
    )
    op.create_foreign_key(
        "fk_safety_incident_event_new_assignee_company", "safety_incident_events", "employees",
        ["new_assigned_to_employee_id", "company_id"], ["id", "company_id"],
    )
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type", "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'resolved', 'closed')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type", "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'note_added', 'evidence_linked', 'resolved', 'closed')",
    )
    op.drop_constraint("fk_safety_incident_event_new_assignee_company", "safety_incident_events", type_="foreignkey")
    op.drop_constraint("fk_safety_incident_event_previous_assignee_company", "safety_incident_events", type_="foreignkey")
    op.drop_column("safety_incident_events", "new_assigned_to_employee_id")
    op.drop_column("safety_incident_events", "previous_assigned_to_employee_id")
