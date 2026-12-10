# Database connectors

**W02 implementation status:** connector code and synthetic cases are authored
on the W02 integration branch. Tests, fixtures, driver installs, database
connections, and compatibility execution are **NOT_RUN**. The matrix is
**PROPOSED / UNVERIFIED**; no engine, driver, platform, or source version is
claimed as supported. ADR-0003 remains Deferred.

## Contracts and security

- [Versioned connector contract](../../src/dashboard_api/connectors/contract.py)
- [Capabilities](../../src/dashboard_api/connectors/capabilities.py)
- [Operation and pool limits](../../src/dashboard_api/connectors/limits.py)
- [Tenant authorization boundary](../../src/dashboard_api/security/tenant_authorization.py)
- [Tenant-scoped source lifecycle](../../src/dashboard_api/connectors/source_lifecycle.py)

The shared contract allows only read-only source identity through opaque secret
references. Application composition must authorize every source and page using
verified identity and current tenant membership. Adapters receive structured,
trusted requests; they do not expose arbitrary client SQL.

Credential authorization uses two server-owned boundaries in
[`tenant_authorization.py`](../../src/dashboard_api/security/tenant_authorization.py):
`CredentialReferenceAuthorizer.is_authorized` checks the current tenant scope,
source, opaque reference, and revocation state for `BIND` (create/rotation) or
`RESOLVE` use. A source operation resolves credentials through
`AuthorizedSecretResolver.resolve_for_source(scope, source_id,
source_revision, secret_ref)`. Its implementation must recheck current
membership, tenant ownership, source revision, credential binding, and
revocation before returning material. Resolving by reference alone is
forbidden; failures deny access before any database connection opens.

[`SourceConfigurationRepository`](../../src/dashboard_api/connectors/source_lifecycle.py)
uses tenant-qualified reads and writes. Source IDs are unique only within a
tenant. Create and revision-checked update/rotation/delete operations include
their sanitized audit event in the same transaction. Updates compare the
expected revision and fail with a conflict if another mutation won; audit
events contain tenant, source, actor, action, and revision, never a credential
reference or secret. The repository, credential authorizer, secret resolver,
and trusted authentication/membership composition are interfaces, not a
production persistence or identity provider. Production wiring must implement
their guarantees and revalidate current authorization on each source operation.

## Adapters and status

- [PostgreSQL adapter](../../src/dashboard_api/connectors/postgresql.py):
  metadata and allowlisted structured row reads with parameterized values,
  bounded pages, explicit row/byte/deadline limits, and cancellation cleanup.
  Discovery requires a server-owned schema-wide grant or exact object allowlist
  and returns the common `MetadataColumn` identity/type/nullability shape for
  visible table, view, materialized-view and foreign-table columns. `native_type`
  preserves engine detail; `logical_type` and `row_query_supported` expose the
  normalized family and current row-read capability. Page tokens and shared
  result limits bound metadata as well as rows. Each read requires trusted
  `TenantScope` and source revision, authorizes the credential reference before
  resolution, and passes tenant/source/revision/reference together to the
  resolver for atomic ownership and revocation revalidation. The adapter opens
  a connection per operation under a bounded semaphore; a reusable source pool
  is not implemented.
- [SQL Server adapter](../../src/dashboard_api/connectors/sqlserver.py):
  typed structured reads and normalized metadata discovery through the shared
  tenant/revision-aware contract. The repository includes a concrete,
  dependency-free DB-API/ODBC provider with bounded acquisition, read-only
  principal checks, TLS validation, query limits, cancellation, and cleanup.
  No ODBC package or native driver is declared or installed; compatibility and
  live connection behavior remain unverified, and a reusable connection pool
  is not implemented. The provider's adapter and endpoint metadata allowlists
  must be kept aligned by trusted production composition.

These boundaries have authored synthetic fake-provider tests, but those tests
remain **NOT_RUN**. They do not prove live database or driver compatibility.
Lifecycle tests model tenant-qualified storage, denied/revoked credential
references, revision conflicts, and same-transaction audit behavior in memory;
they do not prove a production repository transaction or secret-manager policy.

## Extending and reviewing

- [How to add an adapter](adding-an-adapter.md)
- [Proposed compatibility matrix](compatibility-matrix.md)
- [Database capability design](database-capability-design.md)
- [SQL Server provider and deployment notes](sqlserver-adapter.md)
- [Synthetic test inventory and fixture safety](test-inventory.md)
- [ADR-0003: connector support decision](../architecture/adr/0003-connector-support.md)

Choose a concrete engine, version, driver, platform, and license only after lead
and security review. Obtain separate owner authorization before running any
tests, fixture scripts, database/container operation, build, lint/typecheck,
benchmark, or CI.
