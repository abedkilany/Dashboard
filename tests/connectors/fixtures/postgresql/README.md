# Synthetic PostgreSQL connector fixture

These SQL files are authoring artifacts and have **NOT_RUN**. They contain only
fabricated values and must be used only in a disposable local database named
`dashboard_test_<suffix>` (lowercase letters, digits, and underscores in the
suffix). Each script checks `current_database()` before its first DDL/DML action
and aborts outside that naming guard.

For a future owner-authorized synthetic trial, apply `setup.sql`, then
`seed.sql`. `teardown.sql` removes only the named objects in the
`connector_fixture` schema, in view/foreign-key dependency order; it leaves the
schema and database in place. Review the target database and preserve any
operator-owned objects before running teardown. No script should be run against
a development, staging, production, or customer database.

Run each file through `psql` with stop-on-error enabled and a target name that
matches the guard, for example:

```sh
psql -v ON_ERROR_STOP=1 -d dashboard_test_connectors -f tests/connectors/fixtures/postgresql/setup.sql
psql -v ON_ERROR_STOP=1 -d dashboard_test_connectors -f tests/connectors/fixtures/postgresql/seed.sql
# Only after reviewing the disposable target and fixture-owned objects:
psql -v ON_ERROR_STOP=1 -d dashboard_test_connectors -f tests/connectors/fixtures/postgresql/teardown.sql
```

The scripts also issue `\set ON_ERROR_STOP on` before their guards, so psql
stops before processing later statements if the guard raises an exception. The
commands above are documentation only; no script was executed.
