"""Add evidence-backed emergency evacuation arrangement supersession links."""

from alembic import op
import sqlalchemy as sa

revision = "b6e2d9a4c710"
down_revision = "a2d9c6e4f810"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "safety_emergency_evacuation_arrangement_supersessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("superseded_arrangement_id", sa.Uuid(), nullable=False),
        sa.Column("replacement_arrangement_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=False),
        sa.Column("reference", sa.String(length=500), nullable=False),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("superseded_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "superseded_arrangement_id <> replacement_arrangement_id",
            name="ck_safety_evac_arrangement_supersession_distinct",
        ),
        sa.CheckConstraint(
            "length(trim(reason)) > 0 AND length(trim(evidence)) > 0 AND length(trim(reference)) > 0",
            name="ck_safety_evac_arrangement_supersession_evidence",
        ),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.ForeignKeyConstraint(
            ["superseded_arrangement_id", "company_id"],
            ["safety_emergency_evacuation_arrangements.id", "safety_emergency_evacuation_arrangements.company_id"],
            name="fk_safety_evac_arrangement_supersession_old",
        ),
        sa.ForeignKeyConstraint(
            ["replacement_arrangement_id", "company_id"],
            ["safety_emergency_evacuation_arrangements.id", "safety_emergency_evacuation_arrangements.company_id"],
            name="fk_safety_evac_arrangement_supersession_new",
        ),
        sa.ForeignKeyConstraint(
            ["superseded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_evac_arrangement_supersession_actor",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("superseded_arrangement_id", name="uq_safety_evac_arrangement_superseded_once"),
    )
    op.create_index(
        "ix_safety_evac_arrangement_supersession_company_time",
        "safety_emergency_evacuation_arrangement_supersessions",
        ["company_id", "superseded_at"],
    )
    op.execute("""
        CREATE FUNCTION prevent_safety_evac_arrangement_supersession_mutation()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'Emergency evacuation arrangement supersession history is append-only.'
                USING ERRCODE = '23514',
                      CONSTRAINT = 'ck_safety_evac_arrangement_supersession_append_only';
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_evac_arrangement_supersession_append_only
        BEFORE UPDATE OR DELETE ON safety_emergency_evacuation_arrangement_supersessions
        FOR EACH ROW
        EXECUTE FUNCTION prevent_safety_evac_arrangement_supersession_mutation();
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_safety_evac_arrangement_supersession_append_only "
        "ON safety_emergency_evacuation_arrangement_supersessions"
    )
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_evac_arrangement_supersession_mutation()")
    op.drop_index(
        "ix_safety_evac_arrangement_supersession_company_time",
        table_name="safety_emergency_evacuation_arrangement_supersessions",
    )
    op.drop_table("safety_emergency_evacuation_arrangement_supersessions")
