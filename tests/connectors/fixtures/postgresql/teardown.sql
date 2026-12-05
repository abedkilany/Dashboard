-- SYNTHETIC FIXTURE ONLY. Authoring artifact; NOT RUN during W02 development.
-- Drops only named connector_fixture objects; never drops the schema or database.

\set ON_ERROR_STOP on

DO $$
BEGIN
    IF current_database() !~ '^dashboard_test_[a-z0-9][a-z0-9_]*$' THEN
        RAISE EXCEPTION 'connector fixture teardown requires a dashboard_test_* database';
    END IF;
END
$$;

DROP VIEW IF EXISTS connector_fixture.order_summary;
DROP TABLE IF EXISTS connector_fixture.order_lines;
DROP TABLE IF EXISTS connector_fixture.orders;
DROP TABLE IF EXISTS connector_fixture.accounts;
DROP TABLE IF EXISTS connector_fixture.empty_events;
DROP TABLE IF EXISTS connector_fixture.permission_probe;
DROP TABLE IF EXISTS connector_fixture."select";
