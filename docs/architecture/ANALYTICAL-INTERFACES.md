# Engine-neutral analytical interfaces

**Task:** `P04-T02-L01` (25 points; W04 Issue #56).  
**Status:** interface contract and synthetic tests authored for manager source review.  
**Engine decision:** **OPEN**. No storage/query engine or engine-specific dependency is selected or introduced.  
**Budget status:** W03 hard operation ceilings are 10 seconds, 10,000 rows, 10 MiB and 1,000 rows/page. Server-supplied limits may lower these ceilings and cannot raise them. W04 performance figures remain **PROPOSED / NOT OWNER-APPROVED / NOT MEASURED**; these safety ceilings are not performance SLOs.

The Python ports live in `src/dashboard_api/analytics/contracts.py`. They define typed request/result models and protocols for an internal analytical store, a structured query executor, and a current authorization provider. They are intentionally ports: no storage adapter, query planner, source connector, service wiring, or production grant issuer is implemented by this task.

## Scope and resource binding

Every access grant is bound to the existing trusted `TenantScope`, one opaque dataset ID, one source ID, and exact source/dataset revisions. Each storage/query call also requires the caller's trusted scope, so the callee can reject a grant from another tenant. A grant names its allowed actions (`read`, `query`, or `write_analytical`) and a server-side authorization revision. A missing, mismatched, or revoked grant must fail closed before storage work. The grant is not self-authenticating: only a server-side authorization port may issue it, and an implementation must recheck current membership, resource ownership, source revision, and revocation when work executes. W02-DEBT-01–04 are not resolved by this type boundary.

Requests cannot select a tenant independently of the grant. Query fields, aggregate operations, predicates and sort orders use validated opaque identifiers and enums; arbitrary SQL or engine dialect text is not part of the request shape. Aggregation state/null semantics must be specified by the query execution task before engine behavior is implemented. Cursor values are opaque and bounded in length. Implementations must bind continuation state to the exact grant scope, dataset/source revision, query shape, ordering, and page size; raw source values and provider diagnostics must not be included in tokens or errors.

`AnalyticsStorage.write_batch` is an internal analytical-destination write port. No source connection, source credential, or source mutation operation is exposed here. A batch is an all-or-none write and returns a receipt for the full row set. `P04-T03-L01` defines synchronization checkpoint advancement and idempotent retry behavior; this interface does not add source extraction. The storage/query engine must fail closed when the authorization component or analytical destination is unavailable.

## Explicit value and result state

`AnalyticsCell` tags every projected value as one of:

| State | Meaning |
|---|---|
| `value` | A scalar is present. Numeric zero and boolean false remain values. |
| `null` | The source/analytical value is explicitly null. |
| `missing` | No value was observed for this field/row. This is not null or zero. |
| `stale` | A prior value may be included, but its freshness is no longer current; it carries an observation timestamp. |
| `unavailable` | No current value can be provided; a stable issue code is required. |
| `unsupported` | The requested field/capability cannot be represented; unsupported capability is explicit. |

The query page separately reports `complete`, `partial`, or `unavailable`. An available page carries a timezone-aware UTC snapshot timestamp. A partial result must carry issue codes; an unavailable result carries no rows or continuation. A complete empty result is valid and distinct from an unavailable result. Every result row must include an explicit cell for each requested output column; omission is a contract violation, not an implicit missing value. Pagination is indicated only by an opaque continuation token. A backend must never silently truncate to fit limits.

## Bounds and cancellation

Each operation receives `AnalyticsOperationControl` with server-supplied positive `deadline_seconds`, maximum rows, serialized bytes, page size, projected fields and predicates, plus one cancellation signal. Deadline, rows, bytes and page size may be lowered but cannot exceed the inherited W03 hard ceilings: 10 seconds, 10,000 rows, 10 MiB and 1,000 rows/page. Limits must be enforced by the operation implementation at each resource boundary. These hard ceilings are safety limits, not approved performance targets; W04 candidate SLOs remain subject to lead/owner review. A caller or provider must propagate cancellation and avoid returning a successful partial result after cancellation. An implementation that cannot settle in-flight work must fence it and report a safe failure rather than claim completion.

For result pages, `encoded_bytes` must equal the UTF-8 byte length of `AnalyticsQueryPage.model_dump_json(exclude={"encoded_bytes"})`. This canonical accounting includes the typed dataset, columns, rows/cells, status/issues, cursor and freshness timestamp, while excluding only the accounting field itself. The boundary recomputes the value and rejects mismatches before applying the 10 MiB ceiling; backend-reported byte counts are not trusted assertions.

The contract validators check action/resource binding, request shape and operation/result bounds. They do not prove current authorization composition, native-operation cancellation, actual database isolation, source immutability, query correctness, or storage transactionality. Those require separate implementation and evidence.

## Synthetic interface test map

`tests/analytics/test_contracts.py` authors cases for:

| Contract area | Cases |
|---|---|
| Value state | Present zero; explicit null; missing; stale value; unavailable; unsupported; invalid state/scalar combinations; non-finite numeric rejection |
| Authorization | Same tenant/resource/revision/action accepted; cross-tenant, changed source revision, or missing write action denied |
| Structured query | Valid typed predicate and aggregate shape accepted; SQL-like field expression rejected; predicate count/page size over server-supplied bounds rejected |
| Storage/read-write | Read and internal analytical write actions separated; over-limit input and partial receipts rejected |
| Query result | Exact inherited row/byte/page ceilings accepted; one-over ceilings, underreported canonical bytes, mismatched dataset and omitted requested cell rejected; partial/unavailable states explicit |
| Cancellation | Pre-cancelled operation raises cancellation before it can return a result |

All names, scopes and values are synthetic. Tests were authored but not executed: **NOT_RUN**. No test discovery, build, lint, typecheck, benchmark, CI, database/container, or live-source operation occurred.
