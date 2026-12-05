# SQL Server synthetic fixture

`setup.sql` creates only the synthetic `synthetic_fixture` schema, its two
tables, one view, deterministic synthetic rows, and a database role with
schema `SELECT` and explicit DML denials. `teardown.sql` drops only those
fixture-owned objects and the role when it has no members. Both scripts refuse
to run unless the current database name matches `dashboard_test_<suffix>`
with at least one character in `<suffix>`; the bare name `dashboard_test_` is
rejected.

These files are authored for a future owner-authorized local test setup. They
were not executed. Before any future integration run, an operator must create
a fresh local disposable test database with that name prefix, apply the
fixture using a dedicated administrative test principal, then provision a
separate test user and grant it membership in `dashboard_synthetic_reader`.
Never use a development, staging, production, or customer database. The
scripts contain no network endpoints, credentials, or customer-shaped data.

Test execution status: **NOT_RUN**.
