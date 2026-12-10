# W04 Sync and analytics quality budgets and evidence plan

**Task:** `P07-T04-L01` (20 points, immutable; Issue #56)  
**Scope:** `DASHBOARD-DEV-v1`; prepared from W03 baseline `012a120d77dc691abe43b8cec1fd86df8ece14d0`.  
**Status:** proposed candidates for manager/lead review; not owner-approved, not measured, and not acceptance criteria. All measurements and execution evidence are **NOT_RUN / unavailable**. This plan does not select an analytical engine or authorize test/benchmark execution.

This focused plan applies alongside [the general performance budget methodology](../architecture/PERFORMANCE-BUDGETS.md), [the P04 roadmap contracts](../ROADMAP.md#p04--synchronization-analytical-storage-and-query-path-130-points), the inherited [W03 discovery ceilings](../discovery/w02-operational-gates.md#resource-ceilings), and the frozen [W04 mission contract](https://github.com/abedkilany/Dashboard/issues/56). It refines candidate workloads for synchronization and analytics; it does not amend any task weight, dependency, or acceptance contract.

## Quality criteria for affected behavior

Review source and authored synthetic cases against these measurable criteria before implementation is treated as review-ready:

- **Tenant/source/revision safety:** every operation uses trusted tenant and source scope, and the authorized source/schema revision; mismatched, stale, revoked, or missing authorization is denied before reading or committing data. No cross-tenant rows, cursors, checkpoints, or errors reveal another tenant's existence or contents.
- **Source immutability:** query and sync paths issue no source mutations. Query inputs are structured and allowlisted; caller-provided SQL or identifiers are not executable input. Source credentials remain read-only.
- **Bounded work:** each operation has server-enforced deadline, rows, bytes, page size, concurrency, queue, retry, and batch limits. Inherited discovery ceilings remain at most 10 seconds, 10,000 returned rows, 10 MiB inclusive response payload, and 1,000 rows per page unless a separately approved contract changes them. Cancellation stops or safely fences work; timeouts do not imply success.
- **Deterministic continuation:** pages and sync checkpoints are stable for a fixed source revision and ordering. Invalid, cross-tenant, stale-revision, or replay-conflicting continuations fail safely. Retries are idempotent; a checkpoint advances only with corresponding durable data progress.
- **Explicit data state:** distinguish present value, missing, null, invalid, stale, unavailable, unsupported, incomplete, and numeric zero. Never silently truncate, convert an error/absence to zero, or present incomplete results as complete. Expose freshness and partial/unavailable status.
- **Safe failure and audit:** stable reason codes, sanitized client errors and logs; no SQL, credentials, secret references, or source values in errors. Preserve an auditable outcome for denied, cancelled, failed, and committed operations without leaking payloads.
- **Maintainable boundary:** engine-neutral contracts keep storage and query interfaces typed, tenant-scoped, cancelable, and bounded. Connector-specific capability differences are explicit; no unsupported capability is inferred from an empty result.

These are source-review and future synthetic-case criteria, not evidence that existing implementation meets them. Dynamic membership/grant composition, durable repository transactionality, and live connector behavior remain unproven; W02-DEBT-01–04 remain **OPEN** unless separately closed with reviewed evidence.

## Candidate budgets

Values below are starting candidates only. Lead review is required before affected implementation, and owner review is needed for material business tradeoffs. Hard safety limits and performance goals are separate: a workload outside its offered-load envelope must be rejected/backpressured safely rather than force a target. No engine is selected.

| Path / metric | Candidate target (proposed) | Qualification and safety ceiling |
|---|---|---|
| Bounded API query | p95 ≤ 5 s; p99 ≤ 8 s among completed requests; ≤ 0.5% timeout/error at stated load | End-to-end server time. Hard deadline ≤ 10 s. At most 10,000 rows and 10 MiB response, max 1,000 rows/page, inherited from W03. Reject over-limit requests with stable errors; never return a silently truncated “success.” |
| Paginated query | first-page p95 ≤ 3 s; continuation-page p95 ≤ 2 s | At most 25 concurrent sessions; continuation binds tenant, source, revision, query fingerprint and stable ordering. Page byte cap remains 10 MiB inclusive. |
| Incremental sync | sustained ≥ 20,000 synthetic rows/min/worker; p95 source-to-visible lag ≤ 5 min under nominal workload | Candidate capacity only. Record source CPU/IO/connections and bytes read; apply per-source/tenant concurrency, queue and batch bounds. No catch-up target overrides source protection. |
| Sync recovery | return to nominal lag within 15 min after a 10 min synthetic interruption | Candidate only; require no missing or duplicated committed changes across retry/restart and no checkpoint advancement past uncommitted data. Report unrecoverable gaps explicitly. |
| Concurrency/isolation | 20 simultaneous query operations/source and 100 interactive sessions overall; p95 latency increase ≤ 1% versus a matched single-tenant control | Compare identical query mix and deployment. Zero cross-tenant leakage is an absolute correctness gate, not a percentile. Enforce fair tenant limits under skew. |
| Service resource envelope | ≤ 1 vCPU and 1 GiB API/worker memory per 100 active sessions at nominal mix; queue remains bounded and drains after load returns to nominal | Candidate sizing hypothesis. Report API, sync workers, source DB, metadata DB and analytical storage separately; include peak memory, CPU, queue depth and pool occupancy. |
| Storage growth | ≤ 2 GiB metadata per 100 synthetic tenants, excluding query history, source replicas and backups | Planning candidate only. Measure stored rows/bytes and retention assumptions; no retention policy is approved here. Analytics data footprint must be reported separately once an engine is selected. |
| Startup/package | API ready ≤ 60 s after process start | General candidate from performance baseline; not a W04 blocker or measured result. Flutter package size is outside this leaf's immediate workload. |

Latency percentiles apply only at the declared workload, after warm-up, with environment and offered load held constant. Report rejected, cancelled, timed-out, failed, and completed operations separately so that fast failures cannot make latency look better. Include both warm and cold cache. Treat zero leakage, no source writes, bounded memory/queue, and no false completeness as release-blocking invariants regardless of latency target.

## Representative synthetic workload model

Use deterministic generated data only. No customer rows, schema dumps, credentials, production identifiers, or live source systems. Workload generator and fixture revision must be recorded before an authorized run.

**Nominal mixed workload:** 10 synthetic tenants, 10 source instances, 1,000,000 total source rows (100,000/source), 1 KiB mean row payload, 2% changed per hour, deterministic monotonic change sequence, stable synthetic primary keys, and 10% skew where one tenant has 10 times the median activity. Use a declared, engine-neutral relational shape with indexed and unindexed filter fields, 1–3 join relationships, nullable fields, absent fields, stale revisions, unsupported object markers, and explicit numeric zero values. Include deterministic checkpoint positions and change events for insert/update/delete or tombstone semantics as supported by the reviewed interface.

**Query mix:** 70% cached dashboard aggregates, 20% bounded direct aggregate queries over indexed/unindexed filters and 1–3 joins, and 10% paginated detail reads. Detail result distributions: 1, 1,000, and 10,000 rows; response payload cases immediately below, exactly at, and above 10 MiB; page sizes 1, 1,000, and 1,001. Synthetic timing distributions and network delays should be fixed and seeded. Query variants include cold/warm cache, stable sort ties, empty result, zero, null/missing, stale and unavailable data.

**Sync mix:** baseline snapshot followed by 2% hourly changes; include duplicate delivery, out-of-order event, retry after timeout, interruption before/after durable write, restart from checkpoint, source revision drift, missing object, and deliberately unfillable sequence gap. Inject bounded pauses and backpressure so source load response can be assessed. Do not simulate a live source by connecting to an actual database.

**Contention and adversarial mix:** ramp 1→10→25 concurrent queries/source and 25→50→100 interactive sessions; include one noisy tenant, unauthorized tenant/source/revision attempts, expired/replayed cursor/checkpoint, oversized request, queue saturation, cancellation, worker failure, and slow/non-cooperative synthetic provider. Every denial should be checked for safe output and no data mutation. Synthetic workload IDs and tenant IDs must be visibly fictitious.

## Risk-ranked evidence plan

Rank reflects potential impact and current uncertainty, not measured likelihood.

| Rank | Risk / failure mode | Required evidence before any corresponding claim | State now |
|---:|---|---|---|
| 1 — Critical | Tenant/source/revision authorization gap leaks rows or advances another tenant's cursor/checkpoint | Source review plus authored synthetic positive and denial cases at each boundary; demonstrate zero cross-tenant rows/state and safe non-oracular errors. Production membership/grant wiring and durable transaction composition need distinct review. | NOT_RUN; W02-DEBT-01 OPEN |
| 2 — Critical | Query injection or accidental source write alters source or bypasses row bounds | Review allowlisted structured query interface and read-only credential boundary; synthetic hostile input, mutation attempt, exact row/byte/deadline boundary and over-limit cases; prove no write and no partial sensitive response. | NOT_RUN; query safety task P07-T02 pending |
| 3 — High | Retry/checkpoint ordering loses or duplicates data, or reports false freshness | Synthetic crash/restart at each persistence boundary, duplicate/out-of-order delivery, gaps, retries and revision drift; assert idempotence, atomic durable progress, explicit stale/incomplete state, and checkpoint cannot outrun committed rows. | NOT_RUN; sync implementation pending |
| 4 — High | Cancellation/timeout leaves native work, queue slots, connections or memory unbounded | Synthetic cooperative and non-cooperative provider cases; bound deadline, cancellation settlement, slot/connection release or fencing, queue depth, peak memory and subsequent recovery. Connector/native-driver evidence remains separate where fakes cannot establish it. | NOT_RUN; W02-DEBT-03 OPEN |
| 5 — High | Payload/result limits are bypassed by pagination, wide rows or serialization overhead | Test rows and serialized bytes independently, inclusive 10 MiB and over-limit cases, max/over-max pages, stable ordering and tenant/revision-bound continuation; require explicit limit error and no misleading partial success. | NOT_RUN; inherited limits identified above |
| 6 — Medium | Missing/null/unsupported/stale states collapse into zero or complete freshness | Synthetic fixtures cover each distinct state and transitions through sync/query; assert zero stays a valid value, absence is not inferred from a partial page, and freshness/partial markers survive projection. | NOT_RUN; P03 semantics inherited |
| 7 — Medium | Performance target is reached only on warm cache or by overloading source/one tenant | Reproducible cold/warm, skew and concurrency runs; collect p50/p95/p99, offered load, errors, source CPU/IO/connections, API/worker CPU/peak memory, queue, lag, bytes and storage. Compare matched control and record saturation. | NOT_RUN; no performance observed |

For all evidence, retain safe aggregates and exact revision only after a personal, explicit owner authorization for the exact execution scope. Include commit SHA, workload/fixture revision, authorization reference, UTC run time, platform/OS, runtime/dependency versions, CPU/memory sizing, source simulator settings, network latency, cache condition, concurrency ramp, raw metric definitions, results and limitations. Do not retain secrets or synthetic payloads that resemble customer data. Test and benchmark execution remains prohibited absent that authorization; this document does not request or imply it.

## Availability and safe failure semantics

- Apply admission control before work starts. If a tenant/source cap, queue, deadline, row/byte bound, or unsupported capability is reached, return a stable typed outcome and safe retry guidance where appropriate. Do not wait in an unbounded queue.
- Cancellation and timeout are terminal for the request from the caller's perspective. Report whether work was stopped, settled, or fenced; do not claim rollback of external/native work without evidence. Any uncertain side effect blocks checkpoint advancement and is surfaced as unresolved/incomplete.
- A sync pause or source outage preserves the last committed checkpoint and prior data with an explicit freshness/stale marker. A gap, schema drift, or ambiguous absence must not silently advance freshness. Recovery is idempotent and reports irrecoverable gaps.
- During analytical-store unavailability, fail closed for writes/checkpoint commits; reads may serve last committed data only when the response clearly marks its as-of revision/time and stale status. If policy cannot safely serve stale data, return unavailable. Never mix tenant snapshots or silently switch engines/stores.
- On partial query results, either return a typed partial result with explicit completeness, continuation and freshness metadata if the contract allows it, or fail with a stable error. Do not disguise truncation or timeout as a complete result.
- Log correlation ID, tenant-safe internal identifier, operation, stable reason, duration, and bounded resource counters; redact SQL text, row values, credentials and secret references. Errors must not reveal whether another tenant's source/object exists.

## Test/evidence inventory and checkpoint

This is a documentation-only planning change. No product behavior changes, so no automated test file is added by this leaf. Future implementation tasks must author meaningful synthetic tests mapped to their behaviors; this leaf's future evidence inventory is the risk-ranked plan above. Existing general test inventory and test plans remain in force. **Tests authored in this change: none. Tests discovered/run: none. Test execution, discovery, build, lint, typecheck, benchmark, CI, database, container and live-source operations: NOT_RUN.**

**Remaining gates:** manager source review of this document and the frozen W04 contract; lead review of proposed budgets; owner review if a material tradeoff is required. P07-T02-L01 and P04-T01-L01 remain blocked on manager review. Proposed values must not be represented as approved targets or observed performance. No W02 debt is closed by this plan.
