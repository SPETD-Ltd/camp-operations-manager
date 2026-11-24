"""Add soft revocation to membership role assignments

Revision ID: b61c8e2f4a90
Revises: 9a31c7e5d204
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b61c8e2f4a90"
down_revision: Union[str, Sequence[str], None] = "9a31c7e5d204"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "membership_roles",
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.true(),
            nullable=False,
        ),
    )

    op.drop_index("uq_membership_role_company", table_name="membership_roles")
    op.drop_index("uq_membership_role_site", table_name="membership_roles")
    op.drop_index("uq_membership_role_department", table_name="membership_roles")
    op.drop_index("uq_membership_role_project", table_name="membership_roles")

    op.create_index(
        "uq_membership_role_company",
        "membership_roles",
        ["membership_id", "role_id"],
        unique=True,
        postgresql_where=sa.text(
            "scope_type = 'company' AND is_active IS TRUE"
        ),
    )
    op.create_index(
        "uq_membership_role_site",
        "membership_roles",
        ["membership_id", "role_id", "site_id"],
        unique=True,
        postgresql_where=sa.text(
            "scope_type = 'site' AND is_active IS TRUE"
        ),
    )
    op.create_index(
        "uq_membership_role_department",
        "membership_roles",
        ["membership_id", "role_id", "department_id"],
        unique=True,
        postgresql_where=sa.text(
            "scope_type = 'department' AND is_active IS TRUE"
        ),
    )
    op.create_index(
        "uq_membership_role_project",
        "membership_roles",
        ["membership_id", "role_id", "project_id"],
        unique=True,
        postgresql_where=sa.text(
            "scope_type = 'project' AND is_active IS TRUE"
        ),
    )


def downgrade() -> None:
    op.drop_index("uq_membership_role_project", table_name="membership_roles")
    op.drop_index("uq_membership_role_department", table_name="membership_roles")
    op.drop_index("uq_membership_role_site", table_name="membership_roles")
    op.drop_index("uq_membership_role_company", table_name="membership_roles")

    op.create_index(
        "uq_membership_role_company",
        "membership_roles",
        ["membership_id", "role_id"],
        unique=True,
        postgresql_where=sa.text("scope_type = 'company'"),
    )
    op.create_index(
        "uq_membership_role_site",
        "membership_roles",
        ["membership_id", "role_id", "site_id"],
        unique=True,
        postgresql_where=sa.text("scope_type = 'site'"),
    )
    op.create_index(
        "uq_membership_role_department",
        "membership_roles",
        ["membership_id", "role_id", "department_id"],
        unique=True,
        postgresql_where=sa.text("scope_type = 'department'"),
    )
    op.create_index(
        "uq_membership_role_project",
        "membership_roles",
        ["membership_id", "role_id", "project_id"],
        unique=True,
        postgresql_where=sa.text("scope_type = 'project'"),
    )

    op.drop_column("membership_roles", "is_active")
