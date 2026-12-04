# ADR-0002: Bound source reads and synchronize approved data separately

**Status:** Proposed guardrails; final eligibility and fallback policy deferred

## Context

The platform needs controlled reads of customer databases and a separately selected analytical store. Direct reads can reduce freshness delay but increase source load and availability coupling. Synchronization can bound dashboard impact and support repeatable analytics, but introduces lag, storage, and schema-drift handling.

## Proposed decision

Preserve both modes behind the query/connector boundary:

- Use sync to the separate analytical store for persistent dashboards and workloads that need stable, reusable performance or source isolation.
- Permit direct reads only for explicitly supported query classes over approved mappings, with a verified read-only identity, bound parameters, allowlisted objects, query time/row/concurrency limits, cancellation, audit correlation, and an operational load budget.
- Do not silently fall back between modes. The selected execution mode and freshness/as-of metadata are visible in query provenance; unavailable or stale data is reported as such.
- Never issue writes to source databases. Only successful publication advances a sync success watermark.

## Deferred details

Direct-read eligibility, freshness SLOs, fallback behavior, incremental cursor requirements, and numeric source-load limits require workload and deployment evidence. The analytical engine and transaction/publication strategy remain deferred under ADR-0001.

## Consequences

The API/query planner must expose safe mode-specific failure and provenance. Connectors declare capabilities rather than implying all engines support identical behavior. Dashboards must handle unavailable, stale, and missing data distinctly from zero.

## Revisit trigger

Lead review before enabling direct query behavior or implementing sync-mode selection in a product flow. Material tradeoffs involving source impact, freshness or cost require owner decision.
