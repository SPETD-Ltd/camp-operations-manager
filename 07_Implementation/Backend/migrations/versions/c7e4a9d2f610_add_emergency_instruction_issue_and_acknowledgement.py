"""Add emergency instruction issue and append-only delivery history.

Revision ID: c7e4a9d2f610
Revises: f8a3c6d1e920
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import uuid

revision = "c7e4a9d2f610"
down_revision = "f8a3c6d1e920"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "safety_emergency_instructions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("emergency_type", sa.String(length=40), nullable=False),
        sa.Column("issuing_authority", sa.String(length=200), nullable=False),
        sa.Column("affected_scope_type", sa.String(length=20), nullable=False),
        sa.Column("affected_scope_description", sa.String(length=500), nullable=False),
        sa.Column("immediate_instructions", sa.Text(), nullable=False),
        sa.Column("intended_recipients", sa.Text(), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("issued_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="active", nullable=False),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "emergency_type IN ('fire', 'tsunami', 'medical_emergency', 'evacuation', 'communications_failure', 'severe_weather', 'security', 'other')",
            name="ck_safety_emergency_instruction_type",
        ),
        sa.CheckConstraint("affected_scope_type IN ('company', 'camp', 'project', 'location')", name="ck_safety_emergency_instruction_scope"),
        sa.CheckConstraint(
            "status IN ('active', 'cancelled') AND ((status = 'active' AND cancelled_at IS NULL) OR (status = 'cancelled' AND cancelled_at IS NOT NULL))",
            name="ck_safety_emergency_instruction_status",
        ),
        sa.CheckConstraint(
            "length(trim(issuing_authority)) > 0 AND length(trim(affected_scope_description)) > 0 AND "
            "length(trim(immediate_instructions)) > 0 AND length(trim(intended_recipients)) > 0",
            name="ck_safety_emergency_instruction_required_text",
        ),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_safety_emergency_instruction_company"),
        sa.ForeignKeyConstraint(
            ["issued_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_emergency_instruction_issuer_membership",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "company_id", name="uq_safety_emergency_instruction_id_company"),
    )
    op.create_index(
        "ix_safety_emergency_instruction_company_status_issued",
        "safety_emergency_instructions", ["company_id", "status", "issued_at"], unique=False,
    )
    op.create_table(
        "safety_emergency_instruction_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("instruction_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(length=32), nullable=False),
        sa.Column("event_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("recipient_reference", sa.String(length=300), nullable=True),
        sa.Column("delivery_status", sa.String(length=24), nullable=True),
        sa.Column("acknowledgement_status", sa.String(length=32), nullable=True),
        sa.Column("revised_instructions", sa.Text(), nullable=True),
        sa.Column("event_details", sa.Text(), nullable=False),
        sa.Column("evidence_reference", sa.String(length=500), nullable=True),
        sa.CheckConstraint(
            "event_type IN ('instruction_updated', 'delivery_recorded', 'acknowledgement_recorded', 'action_recorded', 'cancelled')",
            name="ck_safety_emergency_instruction_event_type",
        ),
        sa.CheckConstraint("length(trim(event_details)) > 0", name="ck_safety_emergency_instruction_event_details"),
        sa.CheckConstraint(
            "(event_type = 'delivery_recorded' AND recipient_reference IS NOT NULL AND length(trim(recipient_reference)) > 0 "
            "AND delivery_status IS NOT NULL AND delivery_status IN ('delivered', 'not_delivered', 'unable_to_confirm')) "
            "OR (event_type <> 'delivery_recorded' AND delivery_status IS NULL)",
            name="ck_safety_emergency_instruction_event_delivery",
        ),
        sa.CheckConstraint(
            "(event_type = 'acknowledgement_recorded' AND recipient_reference IS NOT NULL AND length(trim(recipient_reference)) > 0 "
            "AND acknowledgement_status IS NOT NULL AND acknowledgement_status IN ('acknowledged', 'declined', 'unable_to_acknowledge')) "
            "OR (event_type <> 'acknowledgement_recorded' AND acknowledgement_status IS NULL)",
            name="ck_safety_emergency_instruction_event_acknowledgement",
        ),
        sa.CheckConstraint(
            "(event_type = 'instruction_updated' AND revised_instructions IS NOT NULL AND length(trim(revised_instructions)) > 0) "
            "OR (event_type <> 'instruction_updated' AND revised_instructions IS NULL)",
            name="ck_safety_emergency_instruction_event_revision",
        ),
        sa.ForeignKeyConstraint(
            ["instruction_id", "company_id"],
            ["safety_emergency_instructions.id", "safety_emergency_instructions.company_id"],
            name="fk_safety_emergency_instruction_event_instruction_company",
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_emergency_instruction_event_recorder_membership",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_safety_emergency_instruction_event_company_instruction_time",
        "safety_emergency_instruction_events", ["company_id", "instruction_id", "event_at"], unique=False,
    )
    op.execute("""
    CREATE OR REPLACE FUNCTION campops_reject_safety_emergency_instruction_event_mutation()
    RETURNS trigger AS $$
    BEGIN
        RAISE EXCEPTION '% is append-only; % is not permitted', TG_TABLE_NAME, TG_OP
            USING ERRCODE = '23514';
    END;
    $$ LANGUAGE plpgsql;
    """)
    op.execute(
        "CREATE TRIGGER trg_safety_emergency_instruction_events_append_only "
        "BEFORE UPDATE OR DELETE ON safety_emergency_instruction_events "
        "FOR EACH ROW EXECUTE FUNCTION campops_reject_safety_emergency_instruction_event_mutation()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_safety_emergency_instruction_events_append_only ON safety_emergency_instruction_events")
    op.execute("DROP FUNCTION IF EXISTS campops_reject_safety_emergency_instruction_event_mutation()")
    op.drop_index("ix_safety_emergency_instruction_event_company_instruction_time", table_name="safety_emergency_instruction_events")
    op.drop_table("safety_emergency_instruction_events")
    op.drop_index("ix_safety_emergency_instruction_company_status_issued", table_name="safety_emergency_instructions")
    op.drop_table("safety_emergency_instructions")
