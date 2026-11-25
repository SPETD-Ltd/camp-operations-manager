import os
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine

from app.db_base import Base
import app.models

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

target_metadata = Base.metadata

app_environment = os.getenv("APP_ENV", "development").strip().lower()
migration_user = os.getenv("MIGRATION_DB_USER")
migration_password = os.getenv("MIGRATION_DB_PASSWORD")

if bool(migration_user) != bool(migration_password):
    raise RuntimeError(
        "MIGRATION_DB_USER and MIGRATION_DB_PASSWORD must be supplied together."
    )

if app_environment == "production" and not (
    migration_user and migration_password
):
    raise RuntimeError(
        "Production migrations require MIGRATION_DB_USER and "
        "MIGRATION_DB_PASSWORD. Refusing to use the application database role."
    )

database_url = URL.create(
    drivername="postgresql+psycopg",
    username=migration_user or os.environ["DB_USER"],
    password=migration_password or os.environ["DB_PASSWORD"],
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    database=os.environ["DB_NAME"],
)

migration_engine = create_engine(database_url, pool_pre_ping=True)


def run_migrations_offline():
    url = migration_engine.url.render_as_string(hide_password=False)
    url = url.replace("%", "%%")

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    with migration_engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

migration_engine.dispose()
