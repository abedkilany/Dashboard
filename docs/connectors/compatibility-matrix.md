# Proposed database engine and driver compatibility matrix

**Status: PROPOSED / UNVERIFIED.** This matrix records candidate combinations
for lead review. It does not claim that any engine, driver, operating system,
Python runtime, package wheel, authentication mode, or adapter is supported.
No version or platform compatibility test was executed for this document.
The source version windows below are candidates only; each remains unvalidated.

## Candidate combinations

| Connector | Candidate source versions | Python package candidate | Native/system driver candidate | Candidate platforms | Current evidence |
|---|---|---|---|---|---|
| PostgreSQL | PostgreSQL 15, 16, 17, and 18. Exact minor releases, editions/forks, and supported window must be checked before selection. | Existing dependency declaration: `psycopg[binary]>=3.2,<4`. No exact package patch version or wheel/platform combination is claimed. | Binary extra may include native `libpq` components. Exact bundled library version and platform wheel availability remain to be inventoried. | Linux and Windows are deployment candidates only. CPU architecture, libc baseline, Python ABI, TLS trust configuration, and wheel availability need verification per release. | No adapter/source connection compatibility evidence. Dependency declaration alone is not evidence of support. |
| Microsoft SQL Server | SQL Server 2019, 2022, and 2025. Exact edition, CU/build, lifecycle status, and deployment availability must be checked before selection. Azure SQL Database and Managed Instance are not included in this candidate row. | `pyodbc` is a candidate only; it is not declared in the repository dependencies. No version is selected or installed. | Microsoft ODBC Driver for SQL Server 18 is a candidate only. Linux additionally needs a compatible `unixODBC` runtime and driver registration; Windows requires a separately installed compatible ODBC driver. Exact runtime, driver build, and architecture pairing are unvalidated. | Linux and Windows are deployment candidates only. Distribution, architecture, Python ABI, driver manager, driver registration, TLS trust roots, and installation paths require per-target review. | A typed policy adapter and concrete injected DB-API/ODBC provider are source-authored; synthetic adapter/provider cases are **NOT_RUN**. No ODBC package or native driver has been adopted, and no live engine/driver connection compatibility evidence exists. |

The repository's Python baseline is `requires-python = ">=3.11"`. That is a
package metadata constraint, not a tested or supported runtime matrix. No
specific Python patch release, operating-system release, CPU architecture,
PostgreSQL minor release, SQL Server CU, or ODBC Driver 18 patch is selected.

## Deployment and licensing prerequisites

| Candidate | Runtime/deployment requirements to verify | License and distribution review |
|---|---|---|
| PostgreSQL + psycopg binary | Verify Python version/ABI and platform wheel availability; exact bundled `libpq` version and native notices; DNS/egress; operator-provided TLS roots and hostname validation; external secret-reference resolution; dedicated least-privilege read-only database role. | Review the selected psycopg distribution's LGPL-3.0-with-PSF-exception terms and notices for bundled native components. Pure Python versus binary distribution remains undecided. Obtain legal review before bundling/redistribution. |
| SQL Server + pyodbc + ODBC Driver 18 | Verify compatible Python/`pyodbc` ABI; install and register `unixODBC` and Microsoft's driver on Linux or install the Microsoft ODBC driver on Windows; validate driver manager configuration; enable encrypted TDS with certificate/hostname validation; resolve secrets externally; use a database principal limited to approved schema/object `SELECT`. | `pyodbc` is MIT-licensed according to its project metadata/source. Microsoft's ODBC driver is separately installed proprietary redistributable software; review its current license and redistribution terms before shipping or bundling. |

Neither candidate supports broad compatibility by implication. Authentication,
TLS, permissions, catalog visibility, SQL dialect differences, result types,
cancellation behavior, package distribution, and pool behavior need a reviewed
target-by-target evidence record.

## Lead review gates

Before any compatibility claim or production support selection:

1. Lead selects exact engine versions/editions, source patch/CU window, Python
   runtime, OS release, architecture, package and native driver versions.
2. Lead/security review authentication, certificate verification, external
   secret resolution, read-only grants, object allowlists, pool ceilings,
   cancellation, and metadata/query capability boundaries.
3. Legal/lead review all Python, native client, driver-manager, and vendor
   driver license and redistribution notices.
4. Define the exact synthetic fixture and compatibility cases for each
   selected combination, then obtain separate owner authorization before any
   test, build, database, container, benchmark, or CI execution.
5. Record exact versions, platform, setup, sanitized evidence, limitations,
   and execution state. Until that evidence and review exist, status remains
   **candidate / unvalidated / not supported**.

## Official references

- PostgreSQL supported-version policy: <https://www.postgresql.org/support/versioning/>
- PostgreSQL downloads and platform packages: <https://www.postgresql.org/download/>
- Psycopg 3 installation and binary package notes: <https://www.psycopg.org/psycopg3/docs/basic/install.html>
- Psycopg project license/source: <https://github.com/psycopg/psycopg/blob/master/LICENSE.txt>
- SQL Server product lifecycle: <https://learn.microsoft.com/lifecycle/products/>
- Microsoft ODBC Driver supported platforms: <https://learn.microsoft.com/sql/connect/odbc/microsoft-odbc-driver-for-sql-server>
- Microsoft ODBC Driver installation (Linux/macOS): <https://learn.microsoft.com/sql/connect/odbc/linux-mac/installing-the-microsoft-odbc-driver-for-sql-server>
- Microsoft ODBC encryption/connection attributes: <https://learn.microsoft.com/sql/connect/odbc/dsn-connection-string-attribute>
- SQLAlchemy SQL Server / pyodbc dialect background: <https://docs.sqlalchemy.org/en/20/dialects/mssql.html#pyodbc>
- pyodbc project source/license: <https://github.com/mkleehammer/pyodbc>
- SQL Server database permissions: <https://learn.microsoft.com/sql/relational-databases/security/permissions-database-engine>

These links are provided as review references, not as evidence that the
candidate combinations work. Source language and versions above are
unvalidated against current vendor release states for this task. Test and
compatibility execution status: **NOT_RUN**. No database, container, driver,
or external endpoint was contacted.
