# Database connector capability draft

**Status: DESIGN / PROPOSED — NOT IMPLEMENTED OR SUPPORTED.** Prepared for W02-DESIGN-01 under Issue #50. This is a synthetic design input for later lead review; ADR-0003 remains **Deferred**. PostgreSQL and Microsoft SQL Server are prioritized design targets, not customer-derived support commitments. It does not complete P02-T05 or P02-T06 and carries no scope weight.

## Proposed capability matrix

| Area | PostgreSQL (proposal) | Microsoft SQL Server (proposal) |
|---|---|---|
| Version scope | PostgreSQL 15–18, subject to exact minor-version matrix and vendor support-window review before implementation. Exercise current and oldest proposed major. | SQL Server 2019, 2022, and 2025 where available in the deployment environment; exact editions, cumulative updates, and support window require review. Azure SQL Database/Managed Instance are out of scope pending separate validation. |
| Initial authentication | Database username/password using SCRAM-SHA-256; TLS required with certificate/hostname validation. No trust/peer, client cert, cloud IAM, or secret embedded in URL. | SQL username/password only, sent over encrypted TDS with certificate validation. Windows integrated and Microsoft Entra authentication are out of initial scope. Credentials come from secret references managed outside connector configuration. |
| Read-only grant | DBA-created dedicated LOGIN/role, no superuser/CREATEDB/CREATEROLE/BYPASSRLS; grant CONNECT on one database, USAGE on explicitly allowed schemas, SELECT on explicitly allowed tables/views, and default SELECT grants only if desired. No ownership, sequence mutation, function execution unless separately reviewed. | DBA-created dedicated contained/database user, no server/database ownership or role membership with write/admin rights; grant CONNECT and SELECT only on explicitly approved schemas/tables/views. Avoid `db_datareader` if broader-than-approved access; deny/omit write, execute, DDL and impersonation rights. |
| Discovery | Current database plus explicitly allowlisted schemas; list base tables/views and columns, types, nullability, ordinal positions, primary/foreign keys and indexes where permitted. No routine rows/sample values, routines, system catalogs outside required metadata, or cross-database enumeration. | Current database plus explicitly allowlisted schemas; list tables/views, columns/types/nullability/ordinal positions, keys/relationships and indexes through catalog views/metadata APIs under the read-only principal. No routine rows/sample values, server-wide discovery, linked servers, or cross-database enumeration. |
| Query | Parameterized read-only `SELECT`/CTE and bounded aggregation/join/query text supplied by trusted server logic; reject multi-statement, DML/DDL, procedure execution and unapproved identifiers. Capability flags must state unsupported syntax/types. | Parameterized read-only `SELECT`/CTE and bounded aggregation/join under same validation policy; reject batch separators/multiple statements, DML/DDL, `EXEC`, and unapproved identifiers. T-SQL-specific functions/types remain capability-gated. |
| Cancellation/limits | Per-operation client/server deadline, driver cancellation on request cancel/timeout, bounded result streaming and close/drain behavior. Candidate ceiling: 10 s deadline, 10,000 rows, 10 MiB response, 1,000 rows/page. | Same candidate ceilings; use driver query timeout and cancellation APIs, then discard/close connection if cancellation leaves protocol/session state uncertain. Cancellation completion is measured separately from API response. |
| Pooling | Per-source and per-tenant limits; candidate max 5 physical connections per source, total concurrency capped by tenant/source quotas, bounded wait queue and acquisition timeout. No unbounded pool growth. | Same ceilings; account for ODBC driver's own pooling configuration to avoid double/unbounded pooling. |
| Limitations | No universal PostgreSQL compatibility claim; extensions, partition/catalog permissions, unusual types and vendor forks require explicit capability tests. Read-only SELECT can still consume substantial source CPU/IO. | No universal T-SQL or SQL Server-family compatibility claim; edition/cloud variants, collations, temporal/spatial/CLR types, catalog visibility and ODBC/TLS configuration vary. Read-only SELECT can still consume source resources. |

All numerical values are design ceilings inherited from Issue #50 and proposed performance guidance, not measured budgets or approved production guarantees. Enforce fail-closed configuration and stable errors for timeout, result, concurrency, pool, permission, and unsupported-capability outcomes. Never silently truncate a result. Pagination needs deterministic ordering with a unique tie-breaker; reject pagination where a stable key cannot be established.

## Synthetic fixture and behavior-to-case map

Use isolated disposable synthetic databases only, with deterministic schema/data and a dedicated least-privilege login. Tests must never depend on a customer schema, network endpoint, or secret. Keep one normalized logical fixture (`sales` schema: `accounts`, `orders`, `order_lines`, nullable columns, composite key, FK, view, empty table, and seeded synthetic rows) provisioned using engine-specific SQL. Include identifier/type edge cases and deliberately denied objects. Fixtures are proposals; implementation owners define exact versioned scripts and cleanup ownership.

| Behavior / stable mapping | Synthetic cases to author (not run) |
|---|---|
| Version and handshake | Each proposed engine major/minor baseline connects; unsupported major, wrong database, TLS hostname mismatch, invalid credentials and network refusal return stable classified errors without leaking URLs/passwords. |
| Least privilege / isolation | Allowed SELECT succeeds; INSERT/UPDATE/DELETE/DDL/EXEC fail; forbidden schema/object is not discoverable/queryable; absent grants, revoked grants, wrong tenant/source binding and cross-database/catalog enumeration fail closed. |
| Discovery | Tables/views, column order/type/nullability, keys/FKs/index metadata match fixture; empty schema/table, quoted/reserved/mixed-case identifiers, hidden objects and partial catalog permissions behave safely; no row values are fetched. |
| Query safety | Parameterized filter and aggregate return expected synthetic rows; injection-shaped values remain data; multiple statements, comments/batch separators, DML/DDL/procedure calls, unapproved identifiers and malformed SQL are rejected or denied. |
| Bounds and paging | Exact row/byte boundary succeeds, one-over boundary returns explicit limit error (never silent truncation); page size 1,000 boundary and invalid sizes; stable ordering with duplicate sort values; no-key pagination rejected; deep-page work remains bounded. |
| Deadline/cancellation | Query completes within deadline; server delay/lock and caller cancellation signal driver cancellation; cancellation settles and connection is safely reusable or discarded; timeout error distinct from caller-cancelled; concurrent cancellation does not affect another request. |
| Pool/concurrency | At configured pool cap, acquisition is bounded and excess work receives timeout/overload response; tenant/source quotas isolate noisy synthetic caller; returned/failed/cancelled connections do not leak; pool shutdown closes resources. |
| Schema drift and capability flags | Drop/rename/type-change/revoke during discovery/query produces explicit drift/permission error; engine-specific unsupported type/function is declared and rejected predictably. |
| Secret handling | Secret reference resolution is delegated to lifecycle layer; absent/invalid reference fails closed; logs/audit/errors omit secret, connection string and parameter values. |

These are behavior-to-test specifications, not authored executable test cases. Implementation leaves P02-T01 through T05 still require their own meaningful test authoring and review; this draft does not satisfy those definitions of done.

## Driver, license, and deployment prerequisites

- **PostgreSQL candidate:** Python `psycopg` 3 is already present in the platform dependency set, but that fact does not establish a source adapter. Select pure-Python `psycopg` versus `psycopg[binary]` only after packaging, performance, and legal review. Psycopg has an LGPL-3.0-with-PSF-exception licensing model; bundled binary distributions include native `libpq` components whose notices/licenses must also be inventoried. Deployment needs compatible Python wheels/native libraries, TLS CA material, DNS/network egress rules, and secret-manager references. Prefer verified TLS; do not disable certificate checks to work around deployment errors.
- **SQL Server candidate:** SQLAlchemy's `mssql+pyodbc` dialect plus Microsoft's ODBC Driver for SQL Server 18 is a candidate stack, not selected. `pyodbc` is MIT-licensed; Microsoft's ODBC driver is a separately installed, proprietary redistributable subject to its license terms. Linux deployments also require compatible `unixODBC` and driver registration; Windows has separate driver installation/configuration. Pin and inventory exact driver, runtime, architecture, and license notices. Use `Encrypt=yes` and certificate validation; `TrustServerCertificate=yes` is not an acceptable default. Verify licensing/distribution rights with legal/lead before bundling or documenting supported deployment.
- Both engines require operator-provided source firewall/egress access, DNS, TLS trust roots, credential rotation/secret reference integration, and documented connection/pool limits. No driver installation, database provisioning, container operation, or connection test is authorized by this draft.

## Official references

- PostgreSQL supported versions: <https://www.postgresql.org/support/versioning/>
- PostgreSQL role attributes: <https://www.postgresql.org/docs/current/role-attributes.html>
- PostgreSQL privileges: <https://www.postgresql.org/docs/current/ddl-priv.html>
- PostgreSQL SCRAM authentication: <https://www.postgresql.org/docs/current/auth-password.html>
- PostgreSQL TLS: <https://www.postgresql.org/docs/current/ssl-tcp.html>
- PostgreSQL libpq cancellation: <https://www.postgresql.org/docs/current/libpq-cancel.html>
- Psycopg install/licensing notes: <https://www.psycopg.org/psycopg3/docs/basic/install.html>
- SQL Server lifecycle/product support: <https://learn.microsoft.com/lifecycle/products/>
- SQL Server permissions: <https://learn.microsoft.com/sql/relational-databases/security/permissions-database-engine>
- Microsoft ODBC Driver support matrix: <https://learn.microsoft.com/sql/connect/odbc/microsoft-odbc-driver-for-sql-server>
- Microsoft ODBC Driver installation: <https://learn.microsoft.com/sql/connect/odbc/linux-mac/installing-the-microsoft-odbc-driver-for-sql-server>
- Microsoft ODBC encryption options: <https://learn.microsoft.com/sql/connect/odbc/dsn-connection-string-attribute>
- SQLAlchemy SQL Server / pyodbc dialect: <https://docs.sqlalchemy.org/en/20/dialects/mssql.html#pyodbc>
- pyodbc project license/source: <https://github.com/mkleehammer/pyodbc>

Before implementation, re-check source version windows, exact product availability, driver versions/licenses and platform deployment matrices against these authoritative pages. No source was contacted and no version compatibility was executed for this draft.

## Governance and status

This document is a proposed design artifact only. It does not alter ADR-0003's deferred status, select a supported engine/version, change roadmap weights, claim adapter behavior exists, or complete P02-T05/P02-T06. Test execution status: **NOT_RUN**. No tests, test discovery, builds, lint/typechecks, benchmarks, database/container operations, or CI were run for this assignment.
