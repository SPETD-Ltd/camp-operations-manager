"""Database schema parity checks for the registered SQLAlchemy model.

These tests compare the live, migrated test database with the application's
complete model registry. They intentionally inspect the database rather than
calling create_all(), so migrations remain the only schema authority.
"""

import re
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import CheckConstraint, inspect

from app.db_base import Base
import app.models  # noqa: F401 - registers every application model on Base.metadata
from app.database import engine
from app.models.safety_incident import SAFETY_INCIDENT_EVENT_TYPES


def test_every_registered_model_table_exists_in_the_database():
    inspector = inspect(engine)
    database_tables = set(inspector.get_table_names())
    model_tables = set(Base.metadata.tables)

    missing_tables = sorted(model_tables - database_tables)

    assert not missing_tables, (
        "The migrated database is missing tables registered by SQLAlchemy: "
        + ", ".join(missing_tables)
    )


def _model_foreign_key_signatures(table):
    signatures = set()

    for constraint in table.foreign_key_constraints:
        constrained_columns = tuple(column.name for column in constraint.columns)
        referred_table = constraint.referred_table.name
        referred_columns = tuple(
            element.column.name for element in constraint.elements
        )
        signatures.add(
            (constrained_columns, referred_table, referred_columns)
        )

    return signatures


def _database_foreign_key_signatures(inspector, table):
    signatures = set()

    for foreign_key in inspector.get_foreign_keys(
        table.name,
        schema=table.schema,
    ):
        referred_table = foreign_key.get("referred_table")
        constrained_columns = foreign_key.get("constrained_columns")
        referred_columns = foreign_key.get("referred_columns")

        if referred_table and constrained_columns and referred_columns:
            signatures.add(
                (
                    tuple(constrained_columns),
                    referred_table,
                    tuple(referred_columns),
                )
            )

    return signatures


def test_every_model_foreign_key_is_enforced_by_the_migrated_database():
    inspector = inspect(engine)
    database_tables = set(inspector.get_table_names())
    missing = []

    for table in Base.metadata.tables.values():
        if table.name not in database_tables:
            continue

        expected = _model_foreign_key_signatures(table)
        actual = _database_foreign_key_signatures(inspector, table)

        for signature in sorted(expected - actual, key=repr):
            constrained, referred_table, referred = signature
            missing.append(
                f"{table.name}({', '.join(constrained)}) -> "
                f"{referred_table}({', '.join(referred)})"
            )

    assert not missing, (
        "The migrated database is missing foreign keys declared by the "
        "SQLAlchemy models:\n  - " + "\n  - ".join(missing)
    )


def test_every_model_check_constraint_is_present_in_the_migrated_database():
    inspector = inspect(engine)
    database_tables = set(inspector.get_table_names())
    missing = []

    for table in Base.metadata.tables.values():
        if table.name not in database_tables:
            continue

        expected = {
            constraint.name
            for constraint in table.constraints
            if isinstance(constraint, CheckConstraint) and constraint.name
        }
        actual = {
            constraint.get("name")
            for constraint in inspector.get_check_constraints(
                table.name,
                schema=table.schema,
            )
            if constraint.get("name")
        }

        for name in sorted(expected - actual):
            missing.append(f"{table.name}.{name}")

    assert not missing, (
        "The migrated database is missing CHECK constraints declared by "
        "the SQLAlchemy models:\n  - " + "\n  - ".join(missing)
    )


def test_alembic_migration_graph_has_exactly_one_head():
    backend_root = Path(__file__).resolve().parents[1]
    config = Config(str(backend_root / "alembic.ini"))
    config.set_main_option("script_location", str(backend_root / "migrations"))
    heads = ScriptDirectory.from_config(config).get_heads()

    assert len(heads) == 1, f"Expected exactly one Alembic head, found {heads!r}"


def test_safety_incident_event_type_check_matches_model_and_database():
    table = Base.metadata.tables["safety_incident_events"]
    model_constraint = next(
        constraint
        for constraint in table.constraints
        if isinstance(constraint, CheckConstraint)
        and constraint.name == "ck_safety_incident_event_type"
    )
    model_values = set(re.findall(r"'([^']+)'", str(model_constraint.sqltext)))

    inspector = inspect(engine)
    database_constraint = next(
        constraint
        for constraint in inspector.get_check_constraints("safety_incident_events")
        if constraint.get("name") == "ck_safety_incident_event_type"
    )
    database_values = set(re.findall(r"'([^']+)'", database_constraint["sqltext"]))

    assert model_values == set(SAFETY_INCIDENT_EVENT_TYPES)
    assert database_values == set(SAFETY_INCIDENT_EVENT_TYPES)
