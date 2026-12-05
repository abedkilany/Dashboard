# P04-T05-L01 synthetic sync/query acceptance coverage

Status: cases authored; execution and validation are **NOT_RUN** under the owner-only gate.

The cross-interface suite uses only synthetic source, authorization, and destination ports. It composes the reviewed sync and bounded-query services without a database or live source.

| Acceptance behavior | Case or existing suite | Evidence asserted |
|---|---|---|
| Multi-page sync remains incomplete until the source watermark is reached | `test_two_phase_sync_publishes_paginated_query_snapshot_without_state_collapse` in `tests/analytics/test_sync_query_acceptance.py` | First page retains sequence 2 with complete-through 0; final page advances both sequence and complete-through to 3. |
| Query during incomplete sync reports partial/incomplete state | Same case | `PARTIAL` and `INCOMPLETE_SOURCE` are visible before final synchronization. |
| Complete synchronized rows are queryable with opaque service cursors across pages | Same case | Rows a/b/c appear once, in stable sort order, across three pages; cursor ends on final page. |
| Missing, explicit null, numeric zero, stale and unavailable values stay distinct | Same case | Row a retains the separate value states and relevant stale/unavailable issues. |
| Lost commit acknowledgment retries from durable checkpoint without duplicate row application | `test_lost_commit_ack_retry_and_idempotent_replay_keep_query_rows_unique` | First response is unavailable; next source read starts at sequence 1; replay receipt is duplicate with zero applied changes; query returns one row. |
| Caller interruption before commit preserves checkpoint and allows retry at the same position | `test_cancelled_source_read_preserves_checkpoint_and_retry_reuses_position` | Checkpoint and commit request remain at sequence 1 after cancellation; retry reads after 1 and commits sequence 2. |
| Tenant denial precedes query dispatch to shared destination | `test_cross_tenant_query_denial_never_dispatches_to_shared_destination` | Tenant B is denied with no executor request; tenant A still reads its own row. |
| Sync duplicate events, conflicting duplicates, sequence gaps, revision drift, stale/future source times, page/byte bounds, source/destination unavailability, and sync authorization | `tests/analytics/test_sync.py` | Existing focused sync cases; retained here as mapped coverage and not duplicated. |
| Query authorization/revocation, cursor binding/tampering/expiry, pagination progress, row/page/byte/deadline limits, cancellation/fencing, concurrency admission, tenant-scoped source admission, and safe failures | `tests/analytics/test_query_execution.py` | Existing focused query cases, including the non-settling cancellation and cross-tenant same-source-ID cases; retained here as mapped coverage and not duplicated. |

No performance budgets are measured by this suite. No tests, test discovery, build, lint, type check, benchmark, CI, database, container, or live-source operation was run for this task.
