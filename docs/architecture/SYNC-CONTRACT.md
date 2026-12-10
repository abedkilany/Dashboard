# Incremental synchronization contract

**Task:** `P04-T03-L01` (25 points; frozen in [W04 Issue #56](https://github.com/abedkilany/Dashboard/issues/56)).  
**Status:** engine-neutral coordinator, ports, and synthetic cases authored; source review pending. No concrete source sync adapter, durable storage adapter, or live-source behavior is established here. Tests and validation remain **NOT_RUN**.

## Scope and trust boundaries

`src/dashboard_api/analytics/sync.py` coordinates one bounded page from an incremental source into the internal analytical destination. It uses the reviewed `AnalyticsDataset`, `AccessGrant`, and `AnalyticsOperationControl` contracts. It does not select an engine, open a database, hold source credentials, or define a source write operation.

The authorization port must issue and revalidate a grant bound to the caller's trusted tenant scope and exact dataset/source revisions with `WRITE_ANALYTICAL` permission. A concrete `IncrementalChangeReader` must independently use current source membership/credential authorization and the existing read-only connector boundary. W02-DEBT-01 remains open: this port contract does not prove production membership composition, source ownership, or credential binding.

The destination `SyncStorage.commit_batch` operation must atomically write all accepted analytics changes and compare-and-set the checkpoint in one transaction. It must recheck current grant/revocation, tenant, dataset/source revisions and idempotency key inside that transaction. On an identical idempotency key, return the original committed checkpoint with a duplicate marker and zero newly applied changes. A partial receipt is never success. This task defines and uses the transactional port; no production transaction implementation is present.

## Change and checkpoint rules

- Each source change has a stable event ID, a strictly increasing integer sequence, and either a typed upsert row or a delete tombstone. Upserts must match the row ID; deletes carry no row payload.
- A source page binds to one exact dataset and source revision. Its ordered changes must be contiguous from `after_sequence + 1`, and `next_sequence` must equal the final delivered sequence. Its source watermark and `has_more` flag must agree. A gap, regression, malformed page, or revision drift returns a safe issue and commits nothing.
- Identical duplicate event deliveries within a page are normalized to one change. Reuse of an event ID with different content is rejected. Batch idempotency keys are deterministic SHA-256 digests of tenant, dataset/revisions, cursor range, watermark, source observation time, and canonical changes; credentials and raw provider diagnostics are excluded.
- Each call processes at most one source page, bounded by the server-provided `AnalyticsOperationLimits` (inherited maxima: 10 seconds, 10,000 changes/rows, 10 MiB serialized payload and 1,000 changes per page). It also enforces the request byte and per-row field caps. These are safety ceilings; no candidate latency/throughput SLO is adopted here.
- The storage port advances data and `last_sequence` atomically. On an incomplete page it may advance that cursor but must preserve the prior fully synchronized watermark/time. On a complete page, the receipt must bind the completed watermark to the source's UTC `source_as_of` time and a UTC commit time.
- A source observation later than the coordinator's authoritative UTC run/commit time is rejected; clocks must not let a future source timestamp appear fresh. A timeout, cancellation, authorization failure, source outage, destination outage, invalid receipt, source gap, or stale source observation never claims current freshness. The last fully committed checkpoint is retained; stale versus unavailable is reported according to whether a prior completed watermark exists. A lost commit acknowledgment is reconciled by reloading the durable checkpoint before requesting another batch.

`SyncCheckpoint.last_sequence` records committed cursor progress. `complete_through_sequence`, `fresh_source_as_of`, and `fresh_committed_at` describe the last fully synchronized watermark. If a run has only committed part of a source watermark, the outcome is `in_progress` and freshness remains at the prior complete point. Query consumers must only claim the new source time after a complete receipt has been validated.

## Synthetic test inventory

`tests/analytics/test_sync.py` authors deterministic in-memory source, authorization and atomic storage fakes for:

| Behavior | Cases |
|---|---|
| Checkpoint progression and freshness | Two-page catch-up keeps first page incomplete, then marks only final watermark current |
| Retry and interruption | Source outage preserves prior checkpoint; lost destination acknowledgment reconciles persisted cursor on retry without duplicate rows |
| Duplicate and idempotency | Identical repeated event ID in one page is suppressed; conflicting duplicate content is rejected; storage contract requires identical batch replay to apply no rows again |
| Loss and drift | Sequence gap and changed source revision do not commit or advance a checkpoint |
| Stale/unavailable | Regressed or future source observation is rejected; no prior successful watermark reports unavailable; prior complete checkpoint remains visible after source outage |
| Resource bounds and authorization | Over-page-size and over-byte inputs fail before commit; mismatched tenant grant is denied before source read |

All fixtures use synthetic IDs, rows, scopes and timestamps. Fakes exercise coordinator policy only; they cannot prove a database transaction, persistence durability, connector capabilities, or production authorization. Tests were authored and remain **NOT_RUN**. No test discovery, build, lint, typecheck, benchmark, CI, database/container, or live-source operation occurred.

## Remaining evidence and risks

Before production use, implement and review a durable `SyncStorage` transaction with unique idempotency keys, checkpoint CAS, tenant-qualified persistence, and atomic data/checkpoint commit. Implement a supported source change reader with stable monotonic ordering, retention/gap detection, cancellation and current read-only authorization. Review event ID retention/uniqueness, tombstone retention, source clock/watermark guarantees, concurrent worker coordination, schema evolution/resync policy, retries/backoff and recovery after a source retention gap. Measure only after budgets and a representative synthetic environment are reviewed and exact execution is personally authorized by the owner. W02-DEBT-01–04 remain **OPEN** absent distinct reviewed evidence.
