"""add safety incident register and append-only event timeline

Revision ID: 7c2e9a4b6d10
Revises: 91c4e7b2a630
Create Date: 2026-12-25
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7c2e9a4b6d10"
down_revision: Union[str, Sequence[str], None] = "91c4e7b2a630"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safety_incidents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("incident_code", sa.String(length=60), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reported_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reported_by_employee_id", sa.Uuid(), nullable=False),
        sa.Column("assigned_to_employee_id", sa.Uuid(), nullable=True),
        sa.Column("machinery_asset_id", sa.Uuid(), nullable=True),
        sa.Column("project_id", sa.Uuid(), nullable=True),
        sa.Column("project_location_id", sa.Uuid(), nullable=True),
        sa.Column("category", sa.String(length=60), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=30), server_default="reported", nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("immediate_response", sa.Text(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("incident_code = upper(incident_code)", name="ck_safety_incident_code_upper"),
        sa.CheckConstraint("length(trim(category)) > 0", name="ck_safety_incident_category_nonempty"),
        sa.CheckConstraint("length(trim(description)) > 0", name="ck_safety_incident_description_nonempty"),
        sa.CheckConstraint("severity IN ('critical', 'high', 'moderate', 'low')", name="ck_safety_incident_severity"),
        sa.CheckConstraint("status IN ('reported', 'acknowledged', 'under_investigation', 'action_assigned', 'monitoring', 'resolved', 'closed')", name="ck_safety_incident_status"),
        sa.CheckConstraint("status NOT IN ('resolved', 'closed') OR (resolved_at IS NOT NULL AND resolution_notes IS NOT NULL AND length(trim(resolution_notes)) > 0)", name="ck_safety_incident_resolution_evidence"),
        sa.CheckConstraint("resolved_at IS NULL OR resolved_at >= occurred_at", name="ck_safety_incident_resolution_after_occurrence"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.ForeignKeyConstraint(["reported_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_incident_reporter_company"),
        sa.ForeignKeyConstraint(["assigned_to_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_incident_assignee_company"),
        sa.ForeignKeyConstraint(["machinery_asset_id", "company_id"], ["machinery_assets.id", "machinery_assets.company_id"], name="fk_safety_incident_asset_company"),
        sa.ForeignKeyConstraint(["project_id", "company_id"], ["projects.id", "projects.company_id"], name="fk_safety_incident_project_company"),
        sa.ForeignKeyConstraint(["project_location_id", "company_id"], ["project_locations.id", "project_locations.company_id"], name="fk_safety_incident_location_company"),
        sa.ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_incident_creator_membership"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("company_id", "incident_code", name="uq_safety_incident_company_code"),
        sa.UniqueConstraint("id", "company_id", name="uq_safety_incident_id_company"),
    )
    op.create_index("ix_safety_incident_company_status_severity", "safety_incidents", ["company_id", "status", "severity"])
    op.create_index("ix_safety_incident_asset_status", "safety_incidents", ["company_id", "machinery_asset_id", "status"])
    op.create_index("ix_safety_incident_occurred_at", "safety_incidents", ["company_id", "occurred_at"])

    op.create_table(
        "safety_incident_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(length=30), nullable=False),
        sa.Column("event_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("previous_status", sa.String(length=30), nullable=True),
        sa.Column("new_status", sa.String(length=30), nullable=True),
        sa.Column("details", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.ForeignKeyConstraint(["incident_id", "company_id"], ["safety_incidents.id", "safety_incidents.company_id"], name="fk_safety_incident_event_incident_company"),
        sa.ForeignKeyConstraint(["recorded_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_incident_event_recorder_membership"),
        sa.CheckConstraint("event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'note_added', 'evidence_linked', 'resolved', 'closed')", name="ck_safety_incident_event_type"),
        sa.CheckConstraint("length(trim(details)) > 0", name="ck_safety_incident_event_details_nonempty"),
        sa.CheckConstraint("previous_status IS NULL OR previous_status IN ('reported', 'acknowledged', 'under_investigation', 'action_assigned', 'monitoring', 'resolved', 'closed')", name="ck_safety_incident_event_previous_status"),
        sa.CheckConstraint("new_status IS NULL OR new_status IN ('reported', 'acknowledged', 'under_investigation', 'action_assigned', 'monitoring', 'resolved', 'closed')", name="ck_safety_incident_event_new_status"),
    )
    op.create_index("ix_safety_incident_event_timeline", "safety_incident_events", ["company_id", "incident_id", "event_at", "id"])

    op.execute("""
    CREATE FUNCTION campops_prevent_safety_incident_event_mutation()
    RETURNS trigger AS $$
    BEGIN
        RAISE EXCEPTION 'Safety incident events are append-only'
            USING ERRCODE = '23514';
    END;
    $$ LANGUAGE plpgsql;
    """)
    op.execute("""
    CREATE TRIGGER trg_safety_incident_events_append_only
    BEFORE UPDATE OR DELETE ON safety_incident_events
    FOR EACH ROW EXECUTE FUNCTION campops_prevent_safety_incident_event_mutation();
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_safety_incident_events_append_only ON safety_incident_events")
    op.execute("DROP FUNCTION IF EXISTS campops_prevent_safety_incident_event_mutation()")
    op.drop_index("ix_safety_incident_event_timeline", table_name="safety_incident_events")
    op.drop_table("safety_incident_events")
    op.drop_index("ix_safety_incident_occurred_at", table_name="safety_incidents")
    op.drop_index("ix_safety_incident_asset_status", table_name="safety_incidents")
    op.drop_index("ix_safety_incident_company_status_severity", table_name="safety_incidents")
    op.drop_table("safety_incidents")
