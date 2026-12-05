# Adding a Database Connector Adapter

This guide describes how to extend the connector boundary without changing the
platform's tenant, security, or query-safety rules. The current connector code
is implementation work in progress. A declaration or passing fake-boundary
test is not an engine support claim.

## Contract and compatibility

The shared contract is versioned by
[`CONNECTOR_CONTRACT_VERSION`](../../src/dashboard_api/connectors/contract.py)
(currently `1.0`). Adapters declare their contract version and implement an
async page-read operation that receives a `SourceIdentity`, a trusted
`TenantScope`, the current positive source revision, a typed `ConnectorRequest`,
a page token, and `ConnectorLimits`. `ConnectorRequest` is a Pydantic model
base; each adapter defines a narrow typed request, while shared
`MetadataDiscoveryRequest` uses the normalized metadata contract. There is no
string SQL slot. Requests come from trusted server logic and must never become
an API for clients to submit SQL text.

The compatibility helper accepts the current major version and compatible
minor versions (`1.x`). Reject malformed versions and unsupported major
versions with a stable connector error. Additive minor changes must preserve
existing behavior. A breaking contract change needs a new major version and
review of dependent adapters and callers. Do not label an adapter compatible
with a database release based only on contract-version compatibility.

## Declare capabilities explicitly

Each adapter publishes a
[`ConnectorCapabilities`](../../src/dashboard_api/connectors/capabilities.py)
record. Its features default to false: read-only access, row queries,
pagination, cancellation, discovery, and incremental sync. Mark a capability
true only when that adapter implements and has authored meaningful cases for
it. Use `require_capabilities` to fail closed when a workflow needs a missing or
unknown feature. Do not silently substitute a different operation.

Keep per-engine limitations visible. The
[`compatibility matrix`](compatibility-matrix.md) is **PROPOSED / UNVERIFIED**;
it does not select or support any engine, driver, package version, platform, or
authentication mode. ADR-0003 remains deferred.

## Source identity, tenants, and credentials

[`SourceIdentity`](../../src/dashboard_api/connectors/contract.py) carries a
stable source ID, engine name, read-only marker, and opaque `secret://` reference.
It must never contain usernames, passwords, connection strings, tokens, or
other credential material. Resolve the reference only through the approved
server-side secret boundary; do not log it alongside query values or driver
diagnostics.

Source identity does not establish tenant authorization. The application must
derive the tenant from trusted authorization context and authorize the source
configuration before dispatching an adapter operation. The
[`source lifecycle policy`](../../src/dashboard_api/connectors/source_lifecycle.py)
associates configurations with tenant IDs and omits secret references from
audit events. Pass the tenant scope and current source revision on every
adapter operation; providers must authorize the reference and atomically
revalidate the tenant/source/revision binding before resolution. Recheck
authorization for every page/request; a page token is not an authorization
grant. Keep source configuration repositories tenant scoped and return
indistinguishable not-found outcomes for another tenant's source.

The source lifecycle requires a trusted
[`CredentialReferenceAuthorizer`](../../src/dashboard_api/security/tenant_authorization.py).
`CredentialAction.BIND` is used when a reference is first attached or rotated;
an unauthorized or revoked reference fails before any repository mutation.
`CredentialAction.RESOLVE` is reserved for connector use. A source operation
must call `AuthorizedSecretResolver.resolve_for_source` with the verified
`TenantScope`, source ID, current source revision, and opaque reference. The
resolver must revalidate current subject membership, source ownership and
revision, credential-to-source binding, and revocation before reading secret
material. It must fail closed before opening a source connection and must
never resolve an opaque reference without tenant/source context.

The repository contract takes `tenant_id` on every read and mutation. Create
uniqueness is the pair `(tenant_id, source_id)`, so different tenants may use
the same source ID without sharing records. `create_with_audit` commits the
configuration and sanitized creation event together. `mutate_with_audit`
compares `expected_revision`, applies the replacement or deletion, and appends
the corresponding audit event in the same transaction. A stale revision
returns a conflict without a partial write or audit event. A concrete
repository must implement these operations transactionally; a separate
best-effort audit append is not equivalent. Audit events include tenant,
source, actor, action, and revision only.

These are policy and protocol contracts. This repository does not yet provide
production authentication/membership wiring, a durable tenant-qualified
repository, transactional audit storage, credential ownership/revocation
store, or a production secret resolver. A production composition root must
construct scope only from verified identity and current membership, and its
implementations must enforce the contracts rather than relying on adapter
callers to remember authorization. Synthetic regression tests are authored
for these boundaries and remain **NOT_RUN**.

Use a database principal that can only read the approved database, schemas,
tables/views, and metadata. Do not grant ownership, DDL, DML, procedure
execution, role administration, or broad catalog access unless a separately
reviewed capability requires it. A read-only transaction or provider setting
is defense in depth; it does not replace least-privilege grants. The synthetic
fixtures and current implementation notes are in the
[`test inventory`](test-inventory.md),
[`PostgreSQL adapter`](../../src/dashboard_api/connectors/postgresql.py), and
[`SQL Server adapter`](../../src/dashboard_api/connectors/sqlserver.py).

## Generate safe, bounded reads

Do not expose raw client SQL. Define a narrow structured request whose supported
fields are explicit. For every row read:

1. Check the requested schema/table and every selected, filtered, or ordered
   column against a server-owned allowlist.
2. Validate identifier syntax and quote identifiers for the target dialect;
   never interpolate an unvalidated identifier.
3. Use a fixed allowlist of filter operators and bind every filter value as a
   driver parameter. Reject multi-statement input, arbitrary fragments,
   procedures, DML, and DDL.
4. Order pages by a stable unique key (including a unique tie-breaker when the
   requested sort is not unique). Require bounded page tokens and apply the
   same authorization and result limits on every page.
5. Return explicit continuation or a stable limit error. Never silently return
   a partial result as a complete one.

Metadata discovery must use a fixed metadata query and allowlisted scope. It
must not sample source rows. Return normalized column/object identity, native
and logical types, nullability, supported object kinds, and row-query
capability. Use the same page token and row/byte limits as other reads.
PostgreSQL and SQL Server implement the shared typed metadata request and
bounded page contract in their adapter modules. These implementation files
are source-reviewed examples, not a promise of equivalent engine behavior.

## Limits, pooling, cancellation, and errors

[`ConnectorLimits`](../../src/dashboard_api/connectors/limits.py) enforces
hard ceilings that callers may lower but may not raise:

| Limit | Maximum |
|---|---:|
| Operation deadline | 10 seconds |
| Returned rows | 10,000 |
| Serialized result | 10 MiB |
| Rows per page | 1,000 |

`PoolConfig` also bounds concurrency (32), pool size (16), overflow (16), and
acquisition timeout (10 seconds). Enforce the actual source/provider connection
bound; do not assume that a configuration object by itself creates a safe pool.
These ceilings are design limits, not measured performance claims or service
level objectives.

Validate result row counts and serialized bytes against the caller's limits.
Use server/driver timeouts where available in addition to the operation
deadline. On caller cancellation or deadline expiry, request driver
cancellation, close or discard uncertain sessions, and propagate caller
cancellation without returning partial success. A failed cancellation cleanup
must not expose diagnostics or credentials.

Map normalized failures to the stable `ConnectorErrorCode` values in
`contract.py`. Do not return raw exception text, SQL, parameter values,
connection strings, or secrets in public errors or audit events. Preserve
retryability only for transient conditions. Unsupported capabilities,
permission denials, schema changes, invalid requests, deadline expiry, row/byte
limits, pool exhaustion, source unavailability, and internal failures should
remain distinguishable.

## Add an adapter and its synthetic cases

1. Review the [deferred connector decision](../architecture/adr/0003-connector-support.md),
   [proposed compatibility matrix](compatibility-matrix.md), and current
   [W02 test inventory](test-inventory.md). Keep engine and driver versions,
   platform support, authentication, licenses, and deployment prerequisites
   explicitly proposed until reviewed.
2. Add an engine-specific module implementing the versioned operation boundary.
   Keep connection/session acquisition behind a narrow provider interface,
   secrets behind a resolver, and engine metadata/query generation in the
   adapter. Avoid changes to shared interfaces unless the manager checkpoints
   the contract change first.
3. Set capabilities from implemented behavior. Add a structured request and
   exact object/column/operator allowlists. Keep the adapter read-only at both
   principal and transaction/session levels.
4. Author synthetic fake-boundary cases for success and boundary behavior:
   supported/unsupported versions and capabilities, tenant/source separation,
   read-only/permission denial, malicious filter values and raw SQL rejection,
   exact and one-over row/page/byte limits, explicit pagination, timeout and
   cancellation cleanup, schema drift, sanitized errors, and secret/audit
   hygiene. Use disposable SQL fixtures only for later authorized integration
   trials; do not make fake tests depend on a live database.
5. Inventory the authored test paths and fixture scripts. Mark execution
   **NOT_RUN** unless the owner personally authorizes the exact revision and
   scope. Do not run discovery, tests, builds, lint, typechecks, benchmarks,
   database/container operations, or CI under this documentation task.

The current fixture scripts, inventory, and SQL Server boundary notes are linked
from [`test-inventory.md`](test-inventory.md) and
[`sqlserver-adapter.md`](sqlserver-adapter.md). Those sources record authored
coverage and limitations; they are not compatibility evidence.

## Support and acceptance gate

Before publishing support for any engine/version/platform combination, obtain
lead review of the capability declaration, authentication and TLS model,
read-only grants, source/object allowlists, driver and native dependency
licenses, pool/deadline/cancellation behavior, fixtures, and documented
limitations. Then collect source- and driver-specific compatibility evidence
under personal owner authorization for the exact test scope and revision.
Record failures and unverified combinations explicitly. Until review and
authorized evidence are complete, label combinations **PROPOSED / UNVERIFIED**
and do not claim they are supported. Universal connectivity is not implied.
