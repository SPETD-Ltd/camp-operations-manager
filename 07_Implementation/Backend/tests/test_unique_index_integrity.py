"""Verify model-declared uniqueness is enforced by the migrated database.

These checks inspect PostgreSQL's migrated schema. They do not create or alter
objects; Alembic migrations remain the sole schema authority.
"""

from sqlalchemy import Column, UniqueConstraint, inspect

from app.db_base import Base
import app.models  # noqa: F401 - register every model on Base.metadata
from app.database import engine


def _model_unique_constraint_signatures(table):
    return {
        tuple(column.name for column in constraint.columns)
        for constraint in table.constraints
        if isinstance(constraint, UniqueConstraint)
    }


def _database_unique_constraint_signatures(inspector, table):
    return {
        tuple(constraint.get("column_names") or ())
        for constraint in inspector.get_unique_constraints(
            table.name,
            schema=table.schema,
        )
    }


def test_every_model_unique_constraint_is_enforced_by_the_database():
    inspector = inspect(engine)
    database_tables = set(inspector.get_table_names())
    missing = []

    for table in Base.metadata.tables.values():
        if table.name not in database_tables:
            continue

        expected = _model_unique_constraint_signatures(table)
        actual = _database_unique_constraint_signatures(inspector, table)

        for columns in sorted(expected - actual):
            missing.append(f"{table.name}({', '.join(columns)})")

    assert not missing, (
        "The migrated database is missing UNIQUE constraints declared by "
        "the SQLAlchemy models:\\n  - " + "\\n  - ".join(missing)
    )


def test_every_model_unique_index_exists_and_remains_unique():
    inspector = inspect(engine)
    database_tables = set(inspector.get_table_names())
    missing = []
    weakened = []

    for table in Base.metadata.tables.values():
        if table.name not in database_tables:
            continue

        expected_indexes = {
            index.name: index
            for index in table.indexes
            if index.unique and index.name
        }
        actual_indexes = {
            index.get("name"): index
            for index in inspector.get_indexes(
                table.name,
                schema=table.schema,
            )
            if index.get("name")
        }

        for name, model_index in expected_indexes.items():
            actual = actual_indexes.get(name)

            if actual is None:
                missing.append(f"{table.name}.{name}")
                continue

            if not actual.get("unique"):
                weakened.append(f"{table.name}.{name} is not unique")
                continue

            expected_columns = tuple(
                expression.name
                for expression in model_index.expressions
                if isinstance(expression, Column)
            )
            actual_columns = tuple(actual.get("column_names") or ())

            # Compare ordinary column indexes directly. Expression indexes
            # are checked for their named expression and uniqueness below.
            if len(expected_columns) == len(model_index.expressions):
                if actual_columns != expected_columns:
                    weakened.append(
                        f"{table.name}.{name} columns are {actual_columns!r}; "
                        f"expected {expected_columns!r}"
                    )
            else:
                expressions = actual.get("expressions") or ()
                if not any(expressions):
                    weakened.append(
                        f"{table.name}.{name} is missing its indexed expression"
                    )

            expected_where = model_index.dialect_options["postgresql"].get("where")
            actual_options = actual.get("dialect_options") or {}
            actual_where = actual_options.get("postgresql_where")

            if expected_where is not None and not actual_where:
                weakened.append(
                    f"{table.name}.{name} is missing its partial-index predicate"
                )

    assert not missing, (
        "The migrated database is missing model-declared unique indexes:\\n  - "
        + "\\n  - ".join(missing)
    )
    assert not weakened, (
        "The migrated database has weakened model-declared unique indexes:\\n  - "
        + "\\n  - ".join(weakened)
    )
