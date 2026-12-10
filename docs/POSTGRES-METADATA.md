# PostgreSQL metadata baseline

The metadata database is PostgreSQL and is separate from customer source databases and any future analytics store. Revision `0001_tenant_audit` creates the `dashboard_metadata` schema, tenant registry, and append-only audit events. Revision `0002_dashboard_layouts` adds current dashboard heads and immutable versioned layout rows. Apply revisions in order through Alembic. Migrations require `DASHBOARD_DATABASE_URL` from the deployment secret mechanism and run after `SET ROLE dashboard_migrator`; the runner rejects superuser/`BYPASSRLS` logins and the runtime app login. The DBA bootstrap creates a separate `dashboard_migrations` schema for Alembic's version table so the migrator needs no `CREATE` privilege on `public`.

## Roles and privileges

Have a DBA apply [`db/roles.sql`](../db/roles.sql), then grant the deployment's dedicated migration login membership in `dashboard_migrator` and the API login membership in `dashboard_app`. Grant only required database `CONNECT` access. Neither group role may log in, create databases/roles, become superuser, or bypass row security. The migrator owns the application schema and the separate migration ledger schema. The application role receives schema `USAGE`, `SELECT` on `tenants`, and only `SELECT`/`INSERT` on `audit_events`; it has no schema or table DDL, no tenant registry writes, and no audit update/delete/truncate rights. For dashboards it receives `SELECT`/`INSERT` on immutable layout revisions and column-scoped `UPDATE` on current revision pointers; it cannot update or delete revision history.

Each metadata transaction must set `app.tenant_id` locally from the server-resolved authenticated tenant context. All metadata tables enable and force row-level security; absent or empty context matches no rows and rejects writes. The dashboard adapter sets the `dashboard_app` role and tenant context per transaction. Its update compares the expected dashboard revision in the same atomic statement that advances the current pointer, then appends the next immutable layout revision in that transaction. A custom PostgreSQL setting is defense in depth, not an independent authentication boundary: only trusted API code may choose the setting, and SQL access must remain parameterized. The non-login app role must never be exposed to clients.

The downgrade drops the complete `dashboard_metadata` schema and all rows in it. It is a development rollback for a disposable database; production data rollback requires an approved backup/restore plan and must not be performed casually.

## Synthetic isolated migration tests

`tests/test_metadata_migrations.py` uses PostgreSQL itself because SQLite cannot exercise PostgreSQL row-level security, role grants, concurrent revision compare-and-swap, or Alembic behavior. It authors migration, runtime privilege, RLS, tenant-isolation, dashboard round-trip/history, and concurrent stale-update cases. Run it only with an explicitly provisioned disposable database and two externally supplied URLs:

- `DASHBOARD_TEST_MIGRATION_DATABASE_URL`: dedicated migration login with membership in `dashboard_migrator`.
- `DASHBOARD_TEST_APP_DATABASE_URL`: separate login with membership in `dashboard_app`.
- `DASHBOARD_TEST_ALLOW_SCHEMA_RESET=1`: explicit opt-in for resetting only the app-owned `dashboard_metadata` schema and Alembic version table.

Both URLs must name the same database matching `dashboard_test_<name>` on the same local server. The fixture refuses other names, remote hosts, non-PostgreSQL URLs, or a missing reset opt-in; missing URLs skip integration cases. Provision that database from a fresh local PostgreSQL instance, apply `db/roles.sql`, grant the two test logins role membership and `CONNECT`, then use synthetic UUIDs and synthetic audit metadata only. Never point these variables at development, staging, production, or customer databases. Tests reset only the dedicated test database's T05-owned schema and version table.

No database, migration, or test execution is performed as part of authoring this foundation. Test status remains **NOT_RUN** until personally authorized by the owner for an exact revision and run.
