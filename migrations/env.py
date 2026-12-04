"""Alembic environment; migrations run under the non-login owner role."""

import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool, text


config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = None


def database_url() -> str:
    """Return the externally supplied URL without placing credentials in source."""
    value = os.environ.get("DASHBOARD_DATABASE_URL")
    if not value:
        raise RuntimeError("DASHBOARD_DATABASE_URL must be provided by the deployment")
    return value


def run_migrations_offline() -> None:
    """Emit SQL using the deployment URL without opening a connection."""
    url = database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_table_schema="dashboard_migrations",
    )
    context.execute("SET ROLE dashboard_migrator")
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations as dashboard_migrator, never as the runtime app role."""
    section = config.get_section(config.config_ini_section) or {}
    section["sqlalchemy.url"] = database_url().replace("%", "%%")
    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        if connection.dialect.name != "postgresql":
            raise RuntimeError("metadata migrations require PostgreSQL")
        login_posture = connection.execute(
            text(
                "SELECT rolsuper, rolbypassrls, "
                "pg_has_role(session_user, 'dashboard_app', 'MEMBER') AS is_app_login "
                "FROM pg_catalog.pg_roles WHERE rolname = session_user"
            )
        ).one()
        if login_posture.rolsuper or login_posture.rolbypassrls:
            raise RuntimeError("migrations require a non-superuser, non-BYPASSRLS login")
        if login_posture.is_app_login:
            raise RuntimeError("the runtime app login cannot be used for migrations")
        connection.execute(text("SET ROLE dashboard_migrator"))
        connection.commit()
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_table_schema="dashboard_migrations",
        )
        with context.begin_transaction():
            context.run_migrations()
    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
