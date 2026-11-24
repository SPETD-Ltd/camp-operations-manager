"""Enforce company ownership across assignments and role scopes.

Revision ID: 6b8f2c1d9a40
Revises: 4c7b2e91d6af
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "6b8f2c1d9a40"
down_revision: Union[str, Sequence[str], None] = "4c7b2e91d6af"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Refuse to proceed if existing relationships cross company boundaries.
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM membership_roles mr
                JOIN company_memberships cm ON cm.id = mr.membership_id
                JOIN roles r ON r.id = mr.role_id
                WHERE cm.company_id IS DISTINCT FROM r.company_id
            ) THEN
                RAISE EXCEPTION
                    'Migration stopped: membership and role company mismatch.';
            END IF;

            IF EXISTS (
                SELECT 1
                FROM membership_roles mr
                JOIN company_memberships cm ON cm.id = mr.membership_id
                LEFT JOIN sites s ON s.id = mr.site_id
                LEFT JOIN departments d ON d.id = mr.department_id
                LEFT JOIN projects p ON p.id = mr.project_id
                WHERE
                    (mr.site_id IS NOT NULL AND s.company_id IS DISTINCT FROM cm.company_id)
                    OR (mr.department_id IS NOT NULL AND d.company_id IS DISTINCT FROM cm.company_id)
                    OR (mr.project_id IS NOT NULL AND p.company_id IS DISTINCT FROM cm.company_id)
            ) THEN
                RAISE EXCEPTION
                    'Migration stopped: membership role scope crosses company boundary.';
            END IF;

            IF EXISTS (
                SELECT 1
                FROM employment_assignments ea
                JOIN employees e ON e.id = ea.employee_id
                JOIN sites s ON s.id = ea.site_id
                LEFT JOIN departments d ON d.id = ea.department_id
                LEFT JOIN projects p ON p.id = ea.project_id
                JOIN positions po ON po.id = ea.position_id
                WHERE
                    e.company_id IS DISTINCT FROM s.company_id
                    OR e.company_id IS DISTINCT FROM po.company_id
                    OR (ea.department_id IS NOT NULL AND e.company_id IS DISTINCT FROM d.company_id)
                    OR (ea.project_id IS NOT NULL AND e.company_id IS DISTINCT FROM p.company_id)
            ) THEN
                RAISE EXCEPTION
                    'Migration stopped: employment assignment crosses company boundary.';
            END IF;
        END
        $$;
    """)

    # Add the referenced composite unique keys.
    for table, name in [
        ("company_memberships", "uq_membership_id_company"),
        ("roles", "uq_role_id_company"),
        ("sites", "uq_site_id_company"),
        ("departments", "uq_department_id_company"),
        ("projects", "uq_project_id_company"),
        ("positions", "uq_position_id_company"),
        ("employees", "uq_employee_id_company"),
    ]:
        op.create_unique_constraint(name, table, ["id", "company_id"])

    # Membership role ownership is derived from its existing membership.
    op.add_column(
        "membership_roles",
        sa.Column("company_id", sa.Uuid(), nullable=True),
    )
    op.execute("""
        UPDATE membership_roles mr
        SET company_id = cm.company_id
        FROM company_memberships cm
        WHERE cm.id = mr.membership_id;
    """)
    op.alter_column(
        "membership_roles",
        "company_id",
        existing_type=sa.Uuid(),
        nullable=False,
    )
    op.create_foreign_key(
        "fk_membership_roles_company_id_companies",
        "membership_roles",
        "companies",
        ["company_id"],
        ["id"],
    )

    # Employment assignment ownership is derived from its employee.
    op.add_column(
        "employment_assignments",
        sa.Column("company_id", sa.Uuid(), nullable=True),
    )
    op.execute("""
        UPDATE employment_assignments ea
        SET company_id = e.company_id
        FROM employees e
        WHERE e.id = ea.employee_id;
    """)
    op.alter_column(
        "employment_assignments",
        "company_id",
        existing_type=sa.Uuid(),
        nullable=False,
    )
    op.create_foreign_key(
        "fk_employment_assignments_company_id_companies",
        "employment_assignments",
        "companies",
        ["company_id"],
        ["id"],
    )

    # Composite keys enforce same-company ownership on every relationship.
    op.create_foreign_key(
        "fk_membership_role_membership_company",
        "membership_roles",
        "company_memberships",
        ["membership_id", "company_id"],
        ["id", "company_id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_membership_role_role_company",
        "membership_roles",
        "roles",
        ["role_id", "company_id"],
        ["id", "company_id"],
    )
    op.create_foreign_key(
        "fk_membership_role_site_company",
        "membership_roles",
        "sites",
        ["site_id", "company_id"],
        ["id", "company_id"],
    )
    op.create_foreign_key(
        "fk_membership_role_department_company",
        "membership_roles",
        "departments",
        ["department_id", "company_id"],
        ["id", "company_id"],
    )
    op.create_foreign_key(
        "fk_membership_role_project_company",
        "membership_roles",
        "projects",
        ["project_id", "company_id"],
        ["id", "company_id"],
    )

    op.create_foreign_key(
        "fk_assignment_employee_company",
        "employment_assignments",
        "employees",
        ["employee_id", "company_id"],
        ["id", "company_id"],
    )
    op.create_foreign_key(
        "fk_assignment_site_company",
        "employment_assignments",
        "sites",
        ["site_id", "company_id"],
        ["id", "company_id"],
    )
    op.create_foreign_key(
        "fk_assignment_department_company",
        "employment_assignments",
        "departments",
        ["department_id", "company_id"],
        ["id", "company_id"],
    )
    op.create_foreign_key(
        "fk_assignment_project_company",
        "employment_assignments",
        "projects",
        ["project_id", "company_id"],
        ["id", "company_id"],
    )
    op.create_foreign_key(
        "fk_assignment_position_company",
        "employment_assignments",
        "positions",
        ["position_id", "company_id"],
        ["id", "company_id"],
    )


def downgrade() -> None:
    for name in [
        "fk_assignment_position_company",
        "fk_assignment_project_company",
        "fk_assignment_department_company",
        "fk_assignment_site_company",
        "fk_assignment_employee_company",
    ]:
        op.drop_constraint(name, "employment_assignments", type_="foreignkey")

    for name in [
        "fk_membership_role_project_company",
        "fk_membership_role_department_company",
        "fk_membership_role_site_company",
        "fk_membership_role_role_company",
        "fk_membership_role_membership_company",
    ]:
        op.drop_constraint(name, "membership_roles", type_="foreignkey")

    op.drop_constraint(
        "fk_employment_assignments_company_id_companies",
        "employment_assignments",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_membership_roles_company_id_companies",
        "membership_roles",
        type_="foreignkey",
    )
    op.drop_column("employment_assignments", "company_id")
    op.drop_column("membership_roles", "company_id")

    for table, name in [
        ("employees", "uq_employee_id_company"),
        ("positions", "uq_position_id_company"),
        ("projects", "uq_project_id_company"),
        ("departments", "uq_department_id_company"),
        ("sites", "uq_site_id_company"),
        ("roles", "uq_role_id_company"),
        ("company_memberships", "uq_membership_id_company"),
    ]:
        op.drop_constraint(name, table, type_="unique")
