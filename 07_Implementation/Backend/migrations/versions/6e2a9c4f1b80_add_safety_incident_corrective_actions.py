"""add safety incident corrective action register

Revision ID: 6e2a9c4f1b80
Revises: 4d8a1c6f2b90
Create Date: 2026-12-25
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "6e2a9c4f1b80"
down_revision: Union[str, Sequence[str], None] = "4d8a1c6f2b90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safety_incident_actions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("assigned_to_employee_id", sa.Uuid(), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="open", nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completion_notes", sa.Text(), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_safety_incident_action_company"),
        sa.ForeignKeyConstraint(["incident_id", "company_id"], ["safety_incidents.id", "safety_incidents.company_id"], name="fk_safety_incident_action_incident_company"),
        sa.ForeignKeyConstraint(["assigned_to_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_incident_action_assignee_company"),
        sa.ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_incident_action_creator_membership"),
        sa.UniqueConstraint("id", "company_id", name="uq_safety_incident_action_id_company"),
        sa.CheckConstraint("status IN ('open', 'in_progress', 'completed', 'cancelled')", name="ck_safety_incident_action_status"),
        sa.CheckConstraint("length(trim(title)) > 0", name="ck_safety_incident_action_title_nonempty"),
        sa.CheckConstraint("length(trim(description)) > 0", name="ck_safety_incident_action_description_nonempty"),
        sa.CheckConstraint("status != 'completed' OR (completed_at IS NOT NULL AND completion_notes IS NOT NULL AND length(trim(completion_notes)) > 0)", name="ck_safety_incident_action_completion_evidence"),
        sa.PrimaryKeyConstraint("id", name="pk_safety_incident_actions"),
    )
    op.create_index("ix_safety_incident_action_company_incident_status", "safety_incident_actions", ["company_id", "incident_id", "status"])
    op.create_index("ix_safety_incident_action_due", "safety_incident_actions", ["company_id", "status", "due_at"])
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type", "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'resolved', 'closed')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type", "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'resolved', 'closed')",
    )
    op.drop_index("ix_safety_incident_action_due", table_name="safety_incident_actions")
    op.drop_index("ix_safety_incident_action_company_incident_status", table_name="safety_incident_actions")
    op.drop_table("safety_incident_actions")
