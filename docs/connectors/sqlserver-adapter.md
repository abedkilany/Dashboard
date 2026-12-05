# SQL Server adapter implementation boundary

Status: **implementation authored; adapter support is not tested or claimed**.
No SQL Server database, network endpoint, or ODBC driver was contacted by this
work. The adapter advertises its implemented contract capabilities in code;
deployment support still requires lead/security review, source-version review,
authorized synthetic compatibility evidence, and an owner-approved test run.

`SqlServerAdapter` accepts only a JSON encoding of the structured
`SqlServerSelect` request produced by trusted server query-building logic. It
quotes identifiers only after syntax checks and exact allowlist membership,
binds predicate values separately, adds a configured unique key to ordering,
and limits offset/fetch page bounds. It passes a byte budget and query timeout
to the session driver, which must enforce them incrementally while fetching.
The page-size-plus-one probe produces an
explicit continuation token; exceeding the row or byte ceiling returns a
stable connector error rather than silently truncating a completed result.
`discover_columns` reads catalog metadata for allowlisted objects only and
does not sample table rows.

The `SqlServerSessionProvider` is an explicit integration boundary. A future
deployment implementation must resolve `SourceIdentity.secret_ref` through
the approved secret mechanism, enforce the supplied `PoolConfig` and bounded
acquisition timeout, configure an actual read-only SQL principal, and discard
sessions whose TDS state is uncertain after cancellation. Query deadlines,
driver cancellation, and session close are enforced by the adapter contract.
The provider must honor pool concurrency/size/overflow settings; the policy
layer passes these settings but does not implement a concrete pool. Pool
implementation and cancellation behavior need their own reviewed tests.

## Optional deployment prerequisites

No Python ODBC package or native driver was added to project dependencies.
An eventual deployment candidate is `pyodbc` with Microsoft's ODBC Driver for
SQL Server 18 and compatible `unixODBC` registration on Linux. Windows has a
separate driver installation and architecture matrix. Operators must verify
the exact driver/runtime versions and licensing/distribution rights before
deployment. Configure encrypted TDS with certificate and hostname validation;
do not enable `TrustServerCertificate` to bypass TLS validation. Provide DNS,
egress/firewall access, trust roots, and credentials through external secret
references only. No support claim follows from these prerequisites.

The adapter intentionally does not implement Windows integrated or Microsoft
Entra authentication, Azure SQL variants, arbitrary SQL text, routines,
cross-database discovery, or unallowlisted objects. It has no live integration
evidence and no production performance measurements. Test status: **NOT_RUN**.
