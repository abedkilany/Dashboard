# SQL Server connector provider

**Status: provider and policy authored; live connection support and driver
compatibility remain unverified.** No SQL Server endpoint, ODBC driver, test,
build, or database operation was run for this change.

## Implemented boundary

`SqlServerAdapter` accepts typed `SqlServerSelect` and
`MetadataDiscoveryRequest` values through the shared `ConnectorRequest`
contract. It rejects raw strings and other request types. Schema, table, and
column identifiers must match server-owned policy. It quotes identifiers,
binds predicate values, adds the configured key as a stable order, and
performs bounded offset/fetch pagination.

Discovery returns normalized `MetadataColumn` rows with schema/object
identity, object kind, column order, native/logical type, nullability, and
`row_query_supported`. Per-object discovery requires the object in the
row-read allowlist or the separate exact-object metadata grant;
schema-wide discovery requires an explicit `allowed_discovery_schemas` grant.
These metadata grants do not authorize row reads. Pagination uses the same
bounded connector page token and row/byte limits. Tables and views can be
marked queryable only when the adapter also has their key and column policy;
external tables and table-valued functions are reported as foreign/unsupported
metadata, never made queryable by discovery alone. No source rows are sampled.

`OdbcSqlServerSessionProvider` is the concrete dependency-free DB-API/ODBC
provider. It receives an endpoint map keyed by `(tenant ID, source ID)`, checks
the tenant-owned credential reference before resolving it, and passes tenant
scope, source ID, source revision, and reference to the authorized secret
resolver. It constructs the ODBC connection string itself; source configuration
cannot supply a DSN, password, or connection string. Only typed credentials
whose trusted decoder marks the identity read-only can be used.

The provider requires `Encrypt=yes`, `TrustServerCertificate=no`, and
`ApplicationIntent=ReadOnly`. After connecting, it rejects broad reader,
writer, owner, DDL, security, access-admin, and sysadmin roles; uses a bounded
`TOP (1)` effective-permission scan to reject unexpected write permissions;
and verifies `SELECT` on each configured readable object. It permits
object-scoped SELECT grants without requiring the broader `db_datareader`
role. Broad database/schema SELECT grants and object SELECT grants outside the
explicit readable-object list are denied; an empty list permits metadata-only
access but no source-object SELECT. The configured readable-object list is
capped at 256 entries so its bound permission query remains below SQL Server's
parameter limit. The SQL Server principal remains the security boundary:
deployment must use a dedicated user with no custom write grants or
metadata-hidden write permissions. The credential decoder's read-only
identity flag must come from trusted deployment/secret metadata, not a
request field.

`SqlServerEndpoint.discoverable_schemas` and `discoverable_objects` are
separate server-owned metadata allowlists; exact-object grants permit discovery
without schema-wide visibility. The provider permits only `CONNECT SQL` at
server scope and only `CONNECT` at database scope; it rejects server escalation
grants, database `VIEW DEFINITION`, `VIEW DATABASE STATE`, and schema-wide
`SELECT`. Schema-level `VIEW DEFINITION` is accepted only for an explicitly
discoverable schema; effective object-level `VIEW DEFINITION` is accepted only
when that schema or exact object is explicitly discoverable. Out-of-scope
metadata permissions are rejected.
Metadata-only connections can leave `readable_objects` empty while retaining a
limited discovery schema list.

The provider bounds concurrency, source authorization, revision-bound
credential resolution, driver login, and principal verification under one
acquisition deadline. The adapter applies one hard operation deadline across
acquisition, query, and a reserved cancel/close budget. It
fetches incrementally and enforces the byte cap before materializing an
unbounded result, cancels on timeout/caller cancellation, and closes uncertain
sessions. Each operation opens and closes a connection. This is a bounded
concurrency gate, not a reusable connection pool. The provider retains its
concurrency slot while a thread-backed connect, permission check, fetch, cancel,
or close remains active; a native call that never returns can therefore retain
capacity indefinitely. Cancellation and cleanup are best effort within the
request deadline, and a stuck DB-API call can only be interrupted if the
selected driver's cancel/timeout behavior works. The selected driver remains
unverified, so deployments must verify that cancel terminates an in-flight call
before relying on this boundary.

## Driver, dependency, and licensing gate

No ODBC dependency or native driver was added or installed. The proposed
deployment binding is `pyodbc` (MIT-licensed Python package) with Microsoft's
ODBC Driver 18 for SQL Server and, on Linux, a compatible `unixODBC` manager.
`pyodbc` and the Microsoft driver are material dependency and packaging
choices and remain unselected pending owner/lead disposition. Microsoft driver
license/EULA, redistribution rights, native component notices, and exact
installation methods must be reviewed before packaging. The provider accepts
an injected DB-API `connect` callable so a reviewed deployment can bind its
chosen driver without changing application dependencies.

Linux deployment must pin and review Python ABI, OS/libc, architecture,
unixODBC build, ODBC Driver 18 build, registration, trust roots, and license
terms. Windows needs a separate Python/driver architecture matrix, Microsoft
driver install, registration, certificate trust configuration, and license
review. No exact combination or platform is supported yet. DNS, egress,
firewall, and certificate chain/hostname validation are deployment
prerequisites. Never enable `TrustServerCertificate` to bypass TLS checks.

## Evidence and remaining acceptance

Synthetic adapter/provider regression tests are authored and **NOT_RUN**.
There is no live database evidence, performance measurement, or verified
driver compatibility. Before a support claim, the lead must disposition the
driver/dependency choice, security must review credential decoding and
effective permission checks, and an owner must separately authorize execution
of the targeted test and build plan. No real customer data was used.
