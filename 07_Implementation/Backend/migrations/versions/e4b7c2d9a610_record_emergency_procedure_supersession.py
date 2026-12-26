"""Record immutable emergency response procedure version supersession.

Revision ID: e4b7c2d9a610
Revises: d8a7c3e1f920
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "e4b7c2d9a610"
down_revision = "d8a7c3e1f920"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_safety_emergency_procedure_id_company",
        "safety_emergency_response_procedures",
        ["id", "company_id"],
    )
    op.create_table(
        "safety_emergency_response_procedure_supersessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("company_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("superseded_procedure_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("replacement_procedure_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=False),
        sa.Column("reference", sa.String(length=500), nullable=False),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("superseded_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "superseded_procedure_id <> replacement_procedure_id",
            name="ck_safety_emergency_procedure_supersession_distinct_versions",
        ),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_safety_emergency_procedure_supersession_company"),
        sa.ForeignKeyConstraint(
            ["superseded_procedure_id", "company_id"],
            ["safety_emergency_response_procedures.id", "safety_emergency_response_procedures.company_id"],
            name="fk_safety_emergency_procedure_supersession_old_version",
        ),
        sa.ForeignKeyConstraint(
            ["replacement_procedure_id", "company_id"],
            ["safety_emergency_response_procedures.id", "safety_emergency_response_procedures.company_id"],
            name="fk_safety_emergency_procedure_supersession_new_version",
        ),
        sa.ForeignKeyConstraint(
            ["superseded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_emergency_procedure_supersession_actor",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_safety_emergency_response_procedure_supersessions"),
        sa.UniqueConstraint("superseded_procedure_id", name="uq_safety_emergency_procedure_superseded_once"),
        sa.UniqueConstraint("replacement_procedure_id", name="uq_safety_emergency_procedure_replacement_once"),
    )
    op.create_index(
        "ix_safety_emergency_procedure_supersession_company_time",
        "safety_emergency_response_procedure_supersessions",
        ["company_id", "superseded_at"],
    )
    op.execute("""
        CREATE FUNCTION prevent_safety_emergency_procedure_supersession_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            RAISE EXCEPTION 'Emergency procedure supersession history is append-only.'
                USING ERRCODE = '23514';
        END;
        $$;
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_emergency_procedure_supersession_append_only
        BEFORE UPDATE OR DELETE ON safety_emergency_response_procedure_supersessions
        FOR EACH ROW
        EXECUTE FUNCTION prevent_safety_emergency_procedure_supersession_mutation();
    """)


def downgrade() -> None:
    op.execute("""
        DROP TRIGGER IF EXISTS trg_safety_emergency_procedure_supersession_append_only
        ON safety_emergency_response_procedure_supersessions;
    """)
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_emergency_procedure_supersession_mutation();")
    op.drop_index(
        "ix_safety_emergency_procedure_supersession_company_time",
        table_name="safety_emergency_response_procedure_supersessions",
    )
    op.drop_table("safety_emergency_response_procedure_supersessions")
    op.drop_constraint(
        "uq_safety_emergency_procedure_id_company",
        "safety_emergency_response_procedures",
        type_="unique",
    )
