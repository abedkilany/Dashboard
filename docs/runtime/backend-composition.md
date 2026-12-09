# Backend composition boundary

## R20 synthetic pilot

`create_app` composes the PostgreSQL pilot runtime when both
`APP_METADATA_DATABASE_URL` and `APP_ANALYTICS_DATABASE_URL` are configured.
Both must use the async `postgresql+psycopg` driver. The runtime also requires
`APP_ANALYTICS_CURSOR_KEY_FILE` and a server-only source secret root. Missing or
invalid configuration leaves protected routes unavailable; there is no
development identity or sample-result fallback. `/api/v1/health` reports
process liveness. `/api/v1/ready` verifies the required migrated metadata and
analytics relations and their database connections.

Bearer sessions are opaque, short-lived, tenant-bound tokens provisioned by the
operator CLI. PostgreSQL stores only SHA-256 token digests. Middleware resolves
the session's trusted subject and tenant, rejects a conflicting `X-Tenant-ID`,
and checks current membership for each request. Role, source, resource, and
dataset grants are rechecked by their operation adapters. Source passwords are
resolved only from restrictive mounted files using tenant/source/revision
scoped references; the Flutter client receives no database URL or credential.

Source discovery and mapping are persistent and tenant scoped. Mapping changes
use manual drafts, approval decisions, audit rows, and revision/token checks.
The runtime composes the bounded analytics store, checkpointed sync, semantic
KPI operations, dashboard layouts, interactions, visualizations, and CSV/JSON
export. The pilot resolver permits only the `synthetic-postgres` source and
`public.orders`; a KPI binds only when one exact approved mapping candidate
matches its required fields. Ambiguous bindings fail closed. Sync status uses
the catalog dataset ID as its route handle because a separate sync run journal
is not implemented.

PostgreSQL 17 is the scoped pilot configuration. The checked-in source fixture
contains three synthetic orders. Analytics queries currently support COUNT,
SUM, and AVERAGE. The source reader supplies bounded snapshot pages and current
checkpoint freshness; it does not provide CDC or detect in-place source updates
and deletes. Source shrink fails closed. Concurrency ceilings apply per API
process, not fleet wide. These limits and fixture values are implementation
inputs, not measured performance evidence.

## Operational limits

No databases were provisioned, migrations were not run, and no API, Compose
stack, or client was launched for this mission. Tests are authored but
**NOT_RUN**. Readiness, migration behavior, runtime connections, Windows
packaging, and end-to-end behavior therefore remain unverified. Production
identity provider selection and production analytics-store selection remain
open. The operator must provision roles, memberships, grants, database
connections, source secret files, and the stable cursor-key file before a
synthetic runtime can become ready.
