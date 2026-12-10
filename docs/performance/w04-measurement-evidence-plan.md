# W04 performance measurement and evidence plan

**Task:** `P04-T06-L01` (25 points; frozen in [W04 Issue #56](https://github.com/abedkilany/Dashboard/issues/56)).  
**Base:** W04 integration commit `a94e4fd16618aafcd22c9669d38addd02a6a770a`.  
**Status:** measurement procedure authored; no performance result or capacity claim is made.  
**Budget status:** values in [P07-T04 quality and evidence plan](w04-sync-analytics-quality-evidence.md) and [candidate performance budgets](../architecture/PERFORMANCE-BUDGETS.md) remain **PROPOSED / NOT OWNER-APPROVED**. They are comparison hypotheses only until the proper lead/owner review records approval. Inherited W03 row, byte, page, and deadline ceilings remain safety bounds; they are not performance SLOs.  
**Execution status:** tests, discovery, builds, lint, typecheck, CI, benchmarks, database/container, and live-source operations are **NOT_RUN**. This document authorizes no execution.

This plan operationalizes the reviewed P07-T04 workload and budget definitions for evidence collection. It does not revise budgets, weights, task scope, the open analytical-engine decision, or P07-T04 quality criteria. It complements the contracts in [P04-T03](../architecture/SYNC-CONTRACT.md), [P04-T04](../connectors/w04-query-safety.md), and the behavior-to-case map from P04-T05 in `tests/analytics/test_sync_query_acceptance.py`. All future dynamic evidence requires the owner's personal, explicit authorization for the exact commit, workload, environment, and command scope before any run.

## Workload specification and versioning

Use deterministic, generated fixtures only. Each workload is a versioned artifact with a stable ID, generator revision, fixed seed, schema description, generation parameters, and a content digest. Store only synthetic data; prohibit customer records, source dumps, credentials, real tenant/source identifiers, or copied production distributions. Record the exact application commit and fixture/generator digest with every result. Keep workload definitions engine-neutral so an eventual storage/query adapter can be compared without silently changing the generated data.

Use the reviewed P07-T04 nominal shape as the common base: 10 synthetic tenants, 10 synthetic source instances, 1,000,000 total synthetic source rows, nominal 1 KiB rows, 2% hourly change rate, monotonic deterministic sequence, and 10:1 skew for one tenant. Include nullable, missing, stale, unsupported, and explicit-zero values; indexed/unindexed filter fields; 1–3 relationship joins; and stable unique keys. Do not claim this model represents all customer workloads.

Run distinct workload profiles and report them separately:

| Profile | Fixed workload and phases | Primary measures |
|---|---|---|
| `query-interactive-v1` | Reviewed 70% cached aggregate, 20% bounded direct aggregate, 10% detail mix. Exercise warm and cold cache as separate populations, empty and populated results, supported filters/joins, and tenant skew. | End-to-end latency, throughput, queue/admission wait, result rows/bytes, errors, cancellations, cache behavior, API/worker/store/source resource use. |
| `query-page-v1` | 100,000-row synthetic ordered result with stable sort ties. Measure first and continuation pages independently at page sizes 1 and 1,000; include explicit over-limit rejection checks at 1,001 and around the 10 MiB inclusive response bound. Never count a rejected request as a successful fast response. | First/subsequent page latency, rows and bytes returned, cursor continuation correctness, rejection counts, resource use, and cancellation completion. |
| `sync-steady-v1` | Baseline snapshot and deterministic 2%/hour changes using the P04-T03 sequence, watermark, checkpoint, and receipt model. Repeat nominal and skewed tenant distribution. | Applied rows/second and rows/minute, source-to-visible lag, checkpoint progress, batch size, source reads/bytes, destination writes/bytes, retries, duplicates suppressed, and source/API/worker/store resources. |
| `sync-recovery-v1` | Inject a declared 10-minute synthetic interruption; exercise restart, retry, lost acknowledgement, duplicate delivery, out-of-order event, source revision drift, and a non-fillable sequence gap. The generator must identify the expected final checkpoint and visible change set before the run. | Time from recovery start to steady state, lag trajectory, checkpoint position, unique applied rows, duplicate application, gap detection, failed/retried work, and queue/resource recovery. Correctness gates apply regardless of speed. |
| `mixed-contention-v1` | Use the reviewed query mix with query concurrency ramp 1→10→25 per source and interactive sessions ramp 25→50→100, with sync active and one 10:1 skew tenant. Include bounded overload/cancellation cases only as controlled synthetic workloads. | Per-tenant and per-source offered/completed/rejected work, latency distribution, fairness, admission/queue depth, saturation, resource use, lag impact, cancellation settlement and recovery. |

For every profile, preserve declared request counts and expected results before the run. Fix seed, ordering, request distribution, network delay model, cache invalidation, and arrival-rate schedule. A workload change gets a new version and digest; do not compare results from different fixture digests as if they were a controlled regression.

## Metric definitions

Publish definitions with each result so aggregations are comparable:

- **End-to-end query latency:** monotonic elapsed time from server request receipt through response serialization and terminal operation settlement. Include queue/admission time in the end-to-end number; publish queue wait separately. For cancellation, record request-to-cancel-settlement time separately. Report first-page and continuation-page latency independently.
- **Percentiles:** compute p50/p95/p99 over completed requests only, with the denominator and sample count. Also report rejected, failed, timed out, and cancelled request counts/rates separately, by stable reason class. Never let fast rejection or early error lower a success percentile. Report the offered load and completion rate alongside every percentile.
- **Query throughput:** completed successful queries and returned rows per wall-clock interval. Report rejected/failed operations separately. Do not count source rows scanned as rows returned.
- **Sync throughput and lag:** committed unique changes per elapsed minute; source-to-visible lag is the interval from the committed source watermark observation time to destination visibility, using UTC timestamps validated against the authoritative run/commit clock. Report incomplete/in-progress watermarks separately from fully synchronized watermarks.
- **Resource use:** collect API process, sync worker, source simulator, metadata store, and analytical store separately where available: CPU time/utilization, peak and time-series resident memory, connection/pool occupancy, queue depth, disk/storage bytes, and bytes read/written. Include sampling interval and instrumentation source. Missing instrumentation is `UNAVAILABLE`, never zero.
- **Source pressure:** for a synthetic source simulator record CPU, IO/read operations, active connections, query concurrency, and request/byte volume. A fast API with elevated source pressure is not evidence of a safe budget result.
- **Correctness and isolation:** record expected versus actual checkpoint, unique change IDs, row counts and digests over synthetic outputs, complete/partial/unavailable state, and denied cross-tenant attempts. No raw rows or values are required in the evidence artifact. Any cross-tenant result, unauthorized checkpoint advance, source mutation, false completeness, duplicate application, or unbounded work is a failed evidence gate, independent of latency.
- **Saturation and recovery:** record configured capacity, offered concurrency, accepted/rejected work, maximum queue depth, time to drain back to baseline after load removal, and any work fenced after cancellation. Label the saturation point; do not hide it inside a mean or omit overloaded intervals.

## Environment and artifact capture

Before an authorized measurement, freeze and capture an environment manifest. A result without this manifest is not reproducible evidence.

- Exact source revision and dirty-tree status; application, generator, and fixture commit/revision and cryptographic digests.
- UTC start/end timestamps; operator; exact personal owner authorization reference; command/configuration identifier and execution scope. Do not include credentials or secret values.
- OS/distribution, kernel, architecture, CPU model/core quota, memory limit, disk type/size, and virtualization/container limits if applicable.
- Runtime, compiler/interpreter, framework, dependency lockfile digest, and instrumentation/tool versions. Capture versions as actually installed; do not substitute latest-version assumptions.
- Service topology and replica/worker count; API/worker sizing; configured per-tenant/per-source limits and queue/pool sizes; analytical and metadata store version/configuration if selected later; source simulator version/configuration.
- Network topology and fixed latency/bandwidth/loss model, cache state and warm/cold method, clock source/synchronization evidence, and any background load.
- Workload profile/version, seed, digest, tenant/source counts, row/field cardinality, skew, request mix, arrival schedule, duration, warm-up duration, concurrency ramp, and expected result/checkpoint digest.
- Raw safe aggregate observations plus formulas, sample counts, sampling cadence, missing-data markers, exclusions, and analysis-script version/digest. Preserve no credentials, SQL parameters, customer data, raw result rows, or sensitive provider logs.

Store the manifest and aggregate evidence together in a revisioned location with access controls and retention defined by the owner. Reference the artifact immutably in the review record. If an artifact cannot be retained or independently read, mark evidence unavailable rather than asserting a result.

## Measurement procedure

Only after explicit owner authorization for the exact scope and revision, use this sequence:

1. Review that the workload, budgets, expected assertions, failure/stop conditions, and environment have a named owner and stable versions. Confirm that any threshold used for acceptance was separately approved; otherwise compare descriptively and label it unapproved.
2. Provision an isolated environment and synthetic source simulator. Verify there is no route, credential, or network path to a live source or customer system. Capture the environment and workload manifest before the first operation.
3. Confirm fixture generation digest and expected row/change/checkpoint totals. Reset stores and queues to a documented clean state for each independent repetition. Record cold-cache runs before any warm-up; do not combine cold and warm samples.
4. Warm the system with a declared, excluded warm-up sequence until a fixed duration/request count is reached. Then execute the fixed arrival schedule and concurrency ramp. Use a monotonic clock for durations and UTC for evidence timestamps.
5. Collect per-operation counters and sampled resource measures throughout. Maintain distinct completed/rejected/failed/timed-out/cancelled classifications. Record saturation and pauses. For sync, capture checkpoint and visible state at each phase boundary; for queries, compare outputs to the precomputed synthetic expectation.
6. Stop immediately on a safety trigger (unexpected source access/mutation, cross-tenant observation, unbounded queue/resource growth, fixture contamination, lost measurement integrity, or operation outside inherited hard bounds). Preserve only safe metadata, label the run aborted, and do not rerun until the cause and authorization are reviewed.
7. Repeat from the documented reset state according to the risk tier below. Summarize repetitions individually and collectively; do not discard outliers. A run with missing instrumentation, clock inconsistency, unexpected workload digest, or incomplete expected state is invalid/inconclusive, not a pass.
8. Compare to a matched baseline only when application commit, workload digest, environment, offered load, cache state, and instrumentation are held constant or documented as a deliberate single-factor change. Report absolute results and change with uncertainty; do not use code inspection or a different workload as a performance baseline.
9. Have an independent reviewer verify the manifest, raw aggregate calculations, correctness gates, and budget status. Record accepted, rejected, or inconclusive evidence with reasons and link the immutable artifact. Keep implementation review, owner budget approval, execution authorization, and evidence acceptance as separate decisions.

This sequence is a future procedure, not an instruction to run it now. Current measurements remain unavailable and benchmark execution remains **NOT_RUN**.

## Risk-based repetition and statistical handling

Choose tier before execution from the highest applicable risk. These repetition counts are methodology suggestions, not performance targets:

| Tier | Use for | Minimum independent repetitions | Minimum observations per repetition |
|---|---|---:|---:|
| A — routine | Stable nominal query/sync profile with no safety-sensitive change | 5 reset-and-run repetitions | At least 1,000 completed query observations per reported percentile; collect sync for at least 10 minutes after warm-up and long enough to observe at least 3 complete watermark cycles. |
| B — elevated | Cold/warm comparisons, tenant skew, concurrency ramps, retry/recovery, pagination boundaries, or any material config/runtime change | 10 reset-and-run repetitions | At least 10,000 completed query observations when reporting p99; at least 10 complete watermark cycles or 30 minutes of steady state, whichever is longer, for sync rate/lag summaries. |
| C — critical | Authorization/isolation boundary, cancellation/fencing, source-protection or checkpoint integrity changes, or a claimed regression with high impact | 10 repetitions per affected boundary/profile and an independent reviewer-selected adversarial seed | At least 10,000 observations for a reported p99 where applicable; at least 10 complete watermark cycles after recovery for recovery claims. Correctness invariants must pass every repetition; performance aggregation cannot waive one failure. |

Use a documented quantile method and preserve the implementation/version. Report per-run percentiles, pooled counts, median and range across independent runs; where sample size supports it, include a confidence interval for tail estimates and the method used. Do not pool unlike tenants, cache states, request types, or failure classes into one opaque percentile. If the planned counts cannot be reached safely, report the sample limitation and mark the performance conclusion inconclusive. More runs are required when variability spans a comparison threshold or confidence interval, but only under the same authorization scope.

## Evidence acceptance and status

An evidence package is eligible for review only when all applicable gates are satisfied:

| Gate | Acceptance evidence | Failure disposition |
|---|---|---|
| Authorization and isolation | Exact owner execution authorization; isolated synthetic environment; no live-source route/credentials; tenant-qualified expected and observed outcomes. | Reject/abort on scope mismatch, source access/mutation, or cross-tenant observation. |
| Reproducibility | Immutable application/workload/environment manifest, digests, seed, arrival schedule, tool versions, reset and warm-up procedure. An independent reviewer can reconstruct the same configuration. | Inconclusive if any material input is absent, mutable, or inconsistent. |
| Measurement integrity | Defined clocks, metric formulas, sample counts, classification of outcomes, instrumentation coverage, and analysis revision. | Inconclusive; missing counters remain unavailable, not zero. |
| Functional safety | Correct expected output/checkpoint digests; no silent truncation, duplicate application, false freshness, unauthorized progress, unbounded queue, or source write; cancellation and failure outcomes correctly classified. | Fail the affected claim regardless of performance. Investigate before any new run. |
| Budget interpretation | Each compared value points to an explicit approved budget and its workload envelope, or is labeled descriptive against a proposed/unapproved candidate. Safety ceilings are distinguished from latency/throughput objectives. | No pass/acceptance claim against an unapproved candidate; request lead/owner decision separately. |
| Statistical sufficiency | Repetition tier met; per-run and pooled counts present; sample sizes support claimed percentiles; no unexplained exclusions or discarded outliers. | Inconclusive; gather more authorized data or narrow the claim. |
| Independent acceptance | Reviewer checks the artifact, calculations, functional gates, and limitations; review outcome and exact artifact digest are recorded. | Keep evidence pending/rejected; do not update acceptance or claim observed performance. |

Report status with one of: `NOT_RUN`, `UNAVAILABLE`, `INCONCLUSIVE`, `REJECTED`, or `ACCEPTED`. `ACCEPTED` means the evidence package passed these integrity/reproducibility gates; it does not approve a product SLO or point weight. A budget becomes approved only through its separate lead/owner decision. Record workload and application revision with every status so future changes do not inherit stale evidence.

## Current inventory and constraints

This leaf adds a written procedure only; it authors no executable benchmark, test, generator, or instrumentation. Existing P04-T05 behavior cases and P04-T03/T04 synthetic test inventories remain authored but **NOT_RUN**. No actual latency, throughput, capacity, source pressure, or resource value is available. No engine is selected; where future adapters expose different telemetry, list unavailable metrics explicitly and retain engine-neutral definitions. W02-DEBT-01–04 remain open absent separate reviewed evidence. W04 task weights and approved SLOs are unchanged.
