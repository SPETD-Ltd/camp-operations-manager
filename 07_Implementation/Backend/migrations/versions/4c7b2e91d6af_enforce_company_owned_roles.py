"""Enforce company-owned roles and membership boundaries.

Revision ID: 4c7b2e91d6af
Revises: 2584012f4ab7
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "4c7b2e91d6af"
down_revision: Union[str, Sequence[str], None] = "2584012f4ab7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add ownership without disturbing existing role or assignment records.
    op.add_column(
        "roles",
        sa.Column("company_id", sa.Uuid(), nullable=True),
    )
    op.create_foreign_key(
        "fk_roles_company_id_companies",
        "roles",
        "companies",
        ["company_id"],
        ["id"],
    )

    # Refuse to guess if any existing role has ambiguous ownership.
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT r.id
                FROM roles r
                JOIN membership_roles mr ON mr.role_id = r.id
                JOIN company_memberships cm ON cm.id = mr.membership_id
                GROUP BY r.id
                HAVING COUNT(DISTINCT cm.company_id) > 1
            ) THEN
                RAISE EXCEPTION
                    'Migration stopped: a role is assigned across multiple companies.';
            END IF;

            IF EXISTS (
                SELECT 1
                FROM roles r
                WHERE r.is_system_role = false
                  AND NOT EXISTS (
                      SELECT 1
                      FROM membership_roles mr
                      WHERE mr.role_id = r.id
                  )
            ) THEN
                RAISE EXCEPTION
                    'Migration stopped: an unassigned non-system role has ambiguous ownership.';
            END IF;
        END
        $$;
    """)

    # Existing assigned roles become owned by their members' company.
    op.execute("""
        UPDATE roles AS r
        SET company_id = ownership.company_id,
            is_system_role = false
        FROM (
            SELECT
                mr.role_id,
                MIN(cm.company_id::text)::uuid AS company_id
            FROM membership_roles mr
            JOIN company_memberships cm
                ON cm.id = mr.membership_id
            GROUP BY mr.role_id
            HAVING COUNT(DISTINCT cm.company_id) = 1
        ) AS ownership
        WHERE r.id = ownership.role_id;
    """)

    # Enforce mutually exclusive system-template/company-role ownership.
    op.drop_constraint("roles_code_key", "roles", type_="unique")

    op.create_unique_constraint(
        "uq_role_company_code",
        "roles",
        ["company_id", "code"],
    )
    op.create_check_constraint(
        "ck_role_company_ownership",
        "roles",
        "(is_system_role = true AND company_id IS NULL) OR "
        "(is_system_role = false AND company_id IS NOT NULL)",
    )
    op.create_index(
        "uq_role_system_code",
        "roles",
        ["code"],
        unique=True,
        postgresql_where=sa.text("company_id IS NULL"),
    )

    # Database-level protection: a membership can only receive a role
    # owned by the same company. Global system templates cannot be assigned.
    op.execute("""
        CREATE FUNCTION enforce_membership_role_company()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        DECLARE
            membership_company uuid;
            role_company uuid;
            system_role boolean;
        BEGIN
            SELECT company_id
            INTO membership_company
            FROM company_memberships
            WHERE id = NEW.membership_id
            FOR SHARE;

            SELECT company_id, is_system_role
            INTO role_company, system_role
            FROM roles
            WHERE id = NEW.role_id
            FOR SHARE;

            IF membership_company IS NULL OR role_company IS NULL
               OR system_role IS DISTINCT FROM false
               OR membership_company <> role_company THEN
                RAISE EXCEPTION
                    'Role assignment rejected: role and membership must belong to the same company.';
            END IF;

            RETURN NEW;
        END;
        $$;
    """)

    op.execute("""
        CREATE TRIGGER trg_membership_role_company
        BEFORE INSERT OR UPDATE OF membership_id, role_id
        ON membership_roles
        FOR EACH ROW
        EXECUTE FUNCTION enforce_membership_role_company();
    """)

    # Ownership cannot later be changed in a way that invalidates assignments.
    op.execute("""
        CREATE FUNCTION protect_assigned_role_ownership()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM membership_roles mr
                JOIN company_memberships cm
                    ON cm.id = mr.membership_id
                WHERE mr.role_id = NEW.id
                  AND (
                      NEW.company_id IS DISTINCT FROM cm.company_id
                      OR NEW.is_system_role IS DISTINCT FROM false
                  )
            ) THEN
                RAISE EXCEPTION
                    'Role ownership cannot be changed while the role is assigned.';
            END IF;
            RETURN NEW;
        END;
        $$;
    """)

    op.execute("""
        CREATE TRIGGER trg_protect_assigned_role_ownership
        BEFORE UPDATE OF company_id, is_system_role
        ON roles
        FOR EACH ROW
        EXECUTE FUNCTION protect_assigned_role_ownership();
    """)

    op.execute("""
        CREATE FUNCTION protect_assigned_membership_ownership()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM membership_roles mr
                JOIN roles r ON r.id = mr.role_id
                WHERE mr.membership_id = NEW.id
                  AND r.company_id IS DISTINCT FROM NEW.company_id
            ) THEN
                RAISE EXCEPTION
                    'Membership company cannot be changed while assigned roles belong to another company.';
            END IF;
            RETURN NEW;
        END;
        $$;
    """)

    op.execute("""
        CREATE TRIGGER trg_protect_assigned_membership_ownership
        BEFORE UPDATE OF company_id
        ON company_memberships
        FOR EACH ROW
        EXECUTE FUNCTION protect_assigned_membership_ownership();
    """)


def downgrade() -> None:
    op.execute("""
        DROP TRIGGER IF EXISTS trg_membership_role_company
        ON membership_roles;
    """)
    op.execute("""
        DROP FUNCTION IF EXISTS enforce_membership_role_company();
    """)
    op.execute("""
        DROP TRIGGER IF EXISTS trg_protect_assigned_role_ownership ON roles;
    """)
    op.execute("""
        DROP FUNCTION IF EXISTS protect_assigned_role_ownership();
    """)
    op.execute("""
        DROP TRIGGER IF EXISTS trg_protect_assigned_membership_ownership
        ON company_memberships;
    """)
    op.execute("""
        DROP FUNCTION IF EXISTS protect_assigned_membership_ownership();
    """)

    # A downgrade to globally unique role codes is unsafe if companies
    # have independently created roles with the same code.
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT code
                FROM roles
                GROUP BY code
                HAVING COUNT(*) > 1
            ) THEN
                RAISE EXCEPTION
                    'Downgrade stopped: role codes are no longer globally unique.';
            END IF;
        END
        $$;
    """)

    op.drop_constraint(
        "ck_role_company_ownership",
        "roles",
        type_="check",
    )
    op.drop_index("uq_role_system_code", table_name="roles")

    # Restore the old global-template interpretation before removing ownership.
    op.execute("UPDATE roles SET is_system_role = true")

    op.drop_constraint(
        "uq_role_company_code",
        "roles",
        type_="unique",
    )
    op.create_unique_constraint(
        "roles_code_key",
        "roles",
        ["code"],
    )
    op.drop_constraint(
        "fk_roles_company_id_companies",
        "roles",
        type_="foreignkey",
    )
    op.drop_column("roles", "company_id")
