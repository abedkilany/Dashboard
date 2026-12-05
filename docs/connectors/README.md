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

## Adapters and status

- [PostgreSQL adapter](../../src/dashboard_api/connectors/postgresql.py):
  metadata and allowlisted structured row reads with parameterized values,
  bounded pages, explicit row/byte/deadline limits, and cancellation cleanup.
  It opens a connection per operation under a bounded semaphore; a reusable
  source pool is not implemented.
- [SQL Server adapter](../../src/dashboard_api/connectors/sqlserver.py):
  structured SQL Server reads and metadata discovery behind a session/provider
  interface. No concrete ODBC provider is included; the provider must enforce
  secret resolution, read-only identity, pooling, byte limits, TLS, and
  cancellation/session eviction.

These boundaries have authored synthetic fake-provider tests, but those tests
remain **NOT_RUN**. They do not prove live database or driver compatibility.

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
