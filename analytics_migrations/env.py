"""Alembic environment for the physically separate analytical database."""

import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool, text

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = None


def database_url() -> str:
    value = os.environ.get("APP_ANALYTICS_DATABASE_URL")
    if not value:
        raise RuntimeError("APP_ANALYTICS_DATABASE_URL must be provided by deployment")
    return value


def run_migrations_offline() -> None:
    context.configure(
        url=database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_table_schema="dashboard_analytics_migrations",
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    section = config.get_section(config.config_ini_section) or {}
    section["sqlalchemy.url"] = database_url().replace("%", "%%")
    engine = engine_from_config(section, prefix="sqlalchemy.", poolclass=pool.NullPool)
    with engine.connect() as connection:
        if connection.dialect.name != "postgresql":
            raise RuntimeError("analytical migrations require PostgreSQL")
        posture = connection.execute(
            text(
                "SELECT rolsuper, rolbypassrls, "
                "pg_has_role(session_user, 'dashboard_analytics_app', 'MEMBER') AS is_app_login "
                "FROM pg_catalog.pg_roles WHERE rolname = session_user"
            )
        ).one()
        if posture.rolsuper or posture.rolbypassrls or posture.is_app_login:
            raise RuntimeError("analytical migrations require a separate non-runtime migrator login")
        connection.execute(text("SET ROLE dashboard_analytics_migrator"))
        connection.commit()
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_table_schema="dashboard_analytics_migrations",
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
