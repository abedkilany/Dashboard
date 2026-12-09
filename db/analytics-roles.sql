-- Run once by the analytical PostgreSQL DBA before analytics migrations.
-- These roles are isolated from metadata DB roles and never carry credentials.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'dashboard_analytics_migrator') THEN
        CREATE ROLE dashboard_analytics_migrator
            NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'dashboard_analytics_app') THEN
        CREATE ROLE dashboard_analytics_app
            NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
    END IF;
END
$$;

ALTER ROLE dashboard_analytics_migrator
    NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
ALTER ROLE dashboard_analytics_app
    NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;

CREATE SCHEMA IF NOT EXISTS dashboard_analytics_migrations
    AUTHORIZATION dashboard_analytics_migrator;
ALTER SCHEMA dashboard_analytics_migrations OWNER TO dashboard_analytics_migrator;
REVOKE ALL ON SCHEMA dashboard_analytics_migrations FROM PUBLIC;
DO $$
BEGIN
    EXECUTE format('GRANT CONNECT, CREATE ON DATABASE %I TO dashboard_analytics_migrator', current_database());
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO dashboard_analytics_app', current_database());
END
$$;
