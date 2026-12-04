# ADR-0001: Select the analytical store after requirements review

**Status:** Deferred (decision required before analytical-store implementation)

## Context

Dashboard must support analytics over existing enterprise databases while keeping platform metadata in PostgreSQL. A separate analytical store is an accepted architectural constraint, but no workload, deployment matrix, data residency policy, scale requirement, or operations budget is defined well enough to select an engine. Selecting one now would turn an unsupported assumption into a platform constraint.

## Decision

**Deferred.** Keep an `AnalyticsStore` boundary and engine-neutral staging/publication semantics in the architecture. Do not select or imply a specific engine in this ADR. PostgreSQL is the metadata store and is not thereby selected as the analytical engine.

## Options to evaluate

- A separate relational analytical database.
- A columnar/warehouse service managed by the deployment environment.
- A file/table-based analytical store with an appropriate query layer.

No option is selected. Evaluate operational ownership, cloud/on-prem/hybrid support, data residency, workload shape, concurrency, latency, sync semantics, backup/recovery, cost, security and connector compatibility.

## Consequences

- Sync extraction, staging, publication, freshness and lineage contracts must stay engine-neutral until selection.
- Numeric performance targets and workload tests remain proposals until requirements and environment are defined.
- A decision record must include evidence, migration/exit cost and approved deployment modes before implementation binds to an engine.

## Required decision owner and trigger

Lead coordinates requirements gathering; owner approval is required for a material engine choice. Revisit before implementing sync publication or analytical query execution.
