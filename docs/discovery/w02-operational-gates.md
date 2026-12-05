# Discovery operational gates and inherited debt

Status: planning only. No live connections, end-to-end execution, benchmark, build, lint, typecheck, CI, database or container operation is authorized. Runtime identity: RUNTIME_UNVERIFIED. All test cases use synthetic fixtures. T05 integration is gated on reviewed completion of P03-T01, T02, T03 and T04.

## Resource ceilings

Apply inherited candidate ceilings to every applicable discovery/query path: maximum 10 seconds per operation, 10,000 returned rows, 10 MiB response payload, and page size no greater than 1,000 rows. Enforce limits server-side, bound/cancel work on deadline, and return stable errors without partial authorization leakage. Test boundary and over-limit behavior synthetically. These are inherited limits, not measured benchmark targets; no performance result is claimed.

## W02-DEBT register

All entries are OPEN; this plan provides no evidence that any debt is resolved. Owners below are accountable roles inferred from the task boundaries and must be confirmed in the W02 source record.

| ID | Owner | Impact | Prerequisite | Resolution condition | Status |
|---|---|---|---|---|---|
| W02-DEBT-01 | Connector contract/adapter owner (P02-T01/T03) | Discovery cannot prove safe bounded metadata reads or consistent cancellation/error semantics across adapters. | Reviewed connector contract and selected adapter behavior. | Contract and adapter regression evidence demonstrates read-only scoped metadata, limits, timeout cancellation and stable errors; review evidence linked. | OPEN |
| W02-DEBT-02 | Metadata/tenant authorization owner (P01-T05/P07-T01) | Cross-tenant discovery/mapping isolation and approval audit cannot be assumed. | Reviewed tenant-scoped metadata model and authorization policy. | Authorized negative tests cover guessed IDs, tokens and approval paths; audit provenance and isolation evidence reviewed. | OPEN |
| W02-DEBT-03 | Discovery/mapping owner (P03-T01/T02) | Reconciliation and lineage cannot rely on stable revision/approval contracts. | T01/T02 contracts delivered and reviewed. | Revisioned discovery and mapping states, explicit approval, stale conflict behavior and provenance tested/reviewed. | OPEN |
| W02-DEBT-04 | Performance/resource owner (P07-T04/P03-T01) | Operational ceilings may not be enforced consistently; latency/capacity remain unmeasured. | Reviewed budgets and bounded implementation; owner authorization required for any measurement run. | 10s/10,000 rows/10 MiB/page<=1000 enforcement evidence reviewed; any target measurement separately authorized, scoped and recorded. | OPEN |

Debt status must be updated only from linked, reviewable evidence; a plan or authored test is not resolution evidence. No debt may be marked resolved from this document alone.
