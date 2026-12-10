# W04 query safety boundary

**Task:** `P07-T02-L01` (20 points, frozen in [Issue #56](https://github.com/abedkilany/Dashboard/issues/56)).  
**Status:** implementation and synthetic tests authored; tests and all validation remain **NOT_RUN**. This note describes the current source boundary; it is not a claim of production authorization composition or live-source verification.

## Request and authorization boundary

- Connector queries are typed structured requests. PostgreSQL maps only the supported filter operators, allowlisted identifiers, server-owned unique-key order and bound values into generated `SELECT` statements. SQL Server accepts only `SqlServerSelect`, generates a parameterized `SELECT`, and binds values separately. Raw SQL and caller-supplied SQL fragments are not accepted.
- Both adapters validate source identity, engine, read-only marker, typed tenant scope shape, nonblank subject and positive integer source revision before provider work. The tenant scope must already have come from trusted server authentication and current membership resolution; its shape alone grants no access.
- PostgreSQL checks credential authorization for the exact scope/source/reference and asks the secret resolver to recheck scope/source/revision/reference before returning connection data. The SQL Server provider looks up the configured endpoint by tenant/source, checks the exact credential reference, resolves it against the requested revision, and verifies an effective read-only SQL principal.
- PostgreSQL executes inside a read-only transaction and emits only server-generated SELECT/metadata statements. SQL Server exposes only its generated SELECT through a fetch-only session boundary and verifies read-only database permissions before returning a session.
- Authorization/provider failures fail closed and are mapped to stable codes. Secret, connection string, SQL parameter and row contents are not included in public error details.

The current verified scope type does not itself establish current membership or durable source ownership. Production wiring and transactional metadata/audit composition remain open under W02-DEBT-01. No evidence here closes any W02 debt.

## Resource bounds

Each connector boundary revalidates the `ConnectorLimits` model instead of trusting an instance that could have bypassed Pydantic checks through `model_construct`. The inherited hard ceilings remain 10 seconds per operation, 10,000 rows, 10 MiB serialized response, and 1,000 rows per page. Callers may lower those values; malformed or raised ceilings fail as `CONNECTOR_INVALID_REQUEST` before opening a source session.

A SQL Server string filter value is additionally limited to 4,096 Unicode code points, matching the existing PostgreSQL per-value guard; non-finite floating-point values are rejected by both adapters' request validation. The 4,096-code-point value is a **proposed local abuse bound**, not an owner-approved business/SLO target. Revisit it with the reviewed request contract before treating it as a cross-product requirement.

Rows and serialized response bytes are separately checked. A row/page/byte excess returns an explicit result-limit outcome; the adapter does not report a truncated result as complete. Deadlines, cancellation and provider/session cleanup retain their existing connector contracts.

## Synthetic source-review cases

The new cases assert that malformed tenant/source context, boolean/zero revisions and over-ceiling forged limits fail before provider or credential resolution; a boundary-sized SQL Server filter value is accepted while an over-bound value and non-finite numeric value are rejected. Existing connector synthetic cases cover parameter binding, identifier allowlists, raw write-query rejection, denied credentials, stale source revision, exact row/byte boundaries, cancellation, timeout and read-only SQL Server principal behavior. They are authored only; none were executed for this task.
