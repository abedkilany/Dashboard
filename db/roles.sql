-- Run once by a PostgreSQL DBA before the first Alembic migration.
-- Deployment-specific LOGIN principals are created separately and receive
-- membership in exactly one of these NOLOGIN roles.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'dashboard_migrator') THEN
        CREATE ROLE dashboard_migrator
            NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'dashboard_app') THEN
        CREATE ROLE dashboard_app
            NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'dashboard_bootstrap') THEN
        CREATE ROLE dashboard_bootstrap
            NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
    END IF;
END
$$;

ALTER ROLE dashboard_migrator
    NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
ALTER ROLE dashboard_app
    NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
ALTER ROLE dashboard_bootstrap
    NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;

-- Keep Alembic bookkeeping outside public and separate from tenant data.
CREATE SCHEMA IF NOT EXISTS dashboard_migrations AUTHORIZATION dashboard_migrator;
ALTER SCHEMA dashboard_migrations OWNER TO dashboard_migrator;
REVOKE ALL ON SCHEMA dashboard_migrations FROM PUBLIC;

-- Migrations need database CREATE only to create the app-owned schema. The
-- runtime group can connect but cannot create schemas or other objects.
DO $$
BEGIN
    EXECUTE format('GRANT CONNECT, CREATE ON DATABASE %I TO dashboard_migrator', current_database());
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO dashboard_app', current_database());
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO dashboard_bootstrap', current_database());
END
$$;
