# SQL Server adapter boundary and deployment prerequisites

**Status: adapter policy implemented; SQL Server support is untested and
unclaimed.** This document describes the current driver-independent adapter
and obligations for a future provider. No SQL Server/Python/ODBC combination
has been validated. The candidate version/platform matrix is in
[compatibility-matrix.md](compatibility-matrix.md); all entries there remain
proposed and unverified.

## Implemented policy boundary

`SqlServerAdapter` implements the connector contract through an injected
`SqlServerSessionProvider` and `SqlServerSession`. There is **no concrete ODBC
provider**, ODBC package, native ODBC driver, connection string, or database
configuration in this repository.

The adapter accepts the connector contract's query string slot as JSON for a
structured `SqlServerSelect` request. Only trusted server query-building code
should create that request. It rejects raw SQL and unknown request fields,
checks schema/table/column identifiers against the adapter's exact configured
allowlist, quotes checked identifiers, and binds filter values separately.
The supported predicates are the structured comparison operators in the
request model. It adds a configured unique key to the ascending order so
offset/fetch paging has deterministic tie-breaking. The source identity must
name the `sqlserver` engine and remain read-only.

`discover_columns` reads allowlisted `INFORMATION_SCHEMA.COLUMNS` metadata; it
does not sample source rows or enumerate other databases. Discovery and query
capabilities do not imply broad T-SQL compatibility. Routines, arbitrary SQL,
cross-database discovery, unallowlisted identifiers, and unsupported
capabilities remain unavailable.

The adapter probes one row beyond each requested page to decide whether to
return a continuation token. It rejects a result that exceeds the configured
row ceiling instead of returning a successful, silently truncated result. It
passes the deadline and response-byte budget to the session's `fetch` call and
checks serialized page size before returning. A concrete driver must enforce
the byte budget while fetching so an oversized row/result is bounded before
it is fully materialized.

On timeout or caller cancellation, the adapter requests session cancellation
and closes the session. The future provider must evict a session if its TDS
state is uncertain; cancellation/close safety and connection reuse need
provider-specific tests. The adapter passes `PoolConfig` and a bounded
acquisition timeout to the provider, but it does not implement or enforce a
concrete pool. The provider is responsible for enforcing concurrency, pool
size, overflow, acquisition timeout, and per-source/per-tenant quotas.

## Required provider and deployment behavior

- Resolve `SourceIdentity.secret_ref` only through
  `AuthorizedSecretResolver.resolve_for_source`, with the verified
  `TenantScope`, tenant-owned source ID, current configuration revision, and
  opaque reference. The resolver must recheck current membership, source
  ownership/revision, credential binding, and revocation before returning
  material. Never resolve by reference alone, or accept, log, or persist a
  password or connection string in source configuration, audit, or public
  errors. A failed check must happen before provider acquisition.
- Connect with an actual least-privilege database principal granted only
  `SELECT` on the approved schemas/objects. Do not use ownership, admin roles,
  broad reader roles, write/DDL/execute grants, or impersonation rights.
- Require encrypted TDS with certificate-chain and hostname validation. Do
  not use `TrustServerCertificate=yes` or disable certificate checks to
  suppress deployment errors.
- Enforce the pool and byte limits described above and the connector contract's
  query deadline, page/row ceilings, and cancellation lifecycle. Map provider
  failures to the existing stable connector error codes without returning
  driver diagnostics, credential data, SQL parameter values, or connection
  strings.
- Supply DNS, network egress/firewall access, and TLS trust roots through
  deployment configuration. None is embedded in the adapter.

### Linux candidate prerequisites

The candidate stack is `pyodbc` plus Microsoft's ODBC Driver for SQL Server 18
with compatible `unixODBC` installation and driver registration. Verify the
Python ABI, OS/libc release, CPU architecture, driver-manager version, ODBC
driver build, installation procedure, TLS trust configuration, and licensing
for the exact target image. No candidate combination has been installed or
tested here.

### Windows candidate prerequisites

Windows requires a separately installed Microsoft ODBC driver with an
architecture compatible with the Python runtime and application process.
Verify the exact Windows release, Python ABI/architecture, ODBC Driver 18
build, driver registration, TLS trust configuration, installation procedure,
and license/distribution terms. No Windows combination has been installed or
tested here.

`pyodbc` and ODBC Driver 18 remain candidates, not selected dependencies.
Review the pyodbc project license, Microsoft's separately licensed driver
terms, and all transitive/native component notices with legal/lead before any
bundling or redistribution. See the [compatibility matrix](compatibility-matrix.md)
for reference links and review gates.

The resolver and credential authorizer are protocol boundaries, not a concrete
secret manager. Production composition must build `TenantScope` from verified
identity and current membership, provide a durable tenant-qualified source
repository, and atomically revalidate the current source revision and credential
binding before resolving. The provider must not rely on its caller to have
checked a secret reference earlier; a stale or revoked scope/reference must
fail closed before connection acquisition. No durable repository, membership
adapter, credential ownership store, or secret-manager implementation is
claimed by this adapter documentation.

## Version status and evidence

PostgreSQL is unrelated to this adapter. SQL Server 2019, 2022, and 2025,
Python versions allowed by repository metadata (`>=3.11`), Linux/Windows
targets, pyodbc versions, and ODBC Driver 18 builds are **unvalidated
candidates**. No exact patch, edition, cumulative update, operating system,
architecture, or Python runtime is supported or claimed. Azure SQL Database
and Managed Instance are not included in the candidate scope.

Before a support claim, lead/security must select an exact compatibility
target and review authentication, TLS, secret resolution, read-only grants,
identifier allowlists, paging, limits, cancellation, provider pooling, and
capability gaps. Legal/lead must review license and redistribution terms.
Author synthetic cases for that exact target and obtain a separate owner
authorization before tests, builds, DB/container operations, benchmarks, or
CI. Record exact sanitized evidence and limitations after authorized
execution.

Test, build, driver-installation, and database-execution status: **NOT_RUN**.
No external endpoint or SQL Server database was contacted.
