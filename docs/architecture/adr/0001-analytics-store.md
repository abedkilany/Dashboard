# ADR-0001: Select the analytical store after requirements review

**Status:** Scoped selection approved for the isolated synthetic pilot by owner decision D-W08-R20-001. Broader product selection remains deferred.

## Context

Dashboard must support analytics over existing enterprise databases while keeping platform metadata in PostgreSQL. A separate analytical store is an accepted architectural constraint, but no workload, deployment matrix, data residency policy, scale requirement, or operations budget is defined well enough to select an engine. Selecting one now would turn an unsupported assumption into a platform constraint.

## Decision

### Scoped pilot selection (D-W08-R20-001)

For the first isolated synthetic pilot only, use a separately provisioned
PostgreSQL 17 database as the analytical store. It must have independent
database credentials, grants, roles, storage, and lifecycle from platform
metadata. The synthetic PostgreSQL source is a third, separate database. A
single pinned PostgreSQL server may host these isolated databases for local
pilot preparation, with the limitations documented in deployment guidance.
Keep the AnalyticsStore, synchronization, and query ports engine-neutral.
This scoped selection authorizes implementation for the pilot; it does not
establish production suitability, scale, universal connector support, or a
commercial deployment choice.

Production workload, deployment-mode, residency, cost, support, and exit
requirements remain unresolved. Any expansion beyond the isolated synthetic
pilot requires a superseding decision.

### Broader product decision boundary

Keep an `AnalyticsStore` boundary and engine-neutral staging/publication
semantics in the architecture. The pilot choice does not make PostgreSQL a
general analytical-engine requirement.

## Options to evaluate

- A separate relational analytical database.
- A columnar/warehouse service managed by the deployment environment.
- A file/table-based analytical store with an appropriate query layer.

No production option is selected. Evaluate operational ownership, cloud/on-prem/hybrid support, data residency, workload shape, concurrency, latency, sync semantics, backup/recovery, cost, security and connector compatibility.

## Consequences

- Sync extraction, staging, publication, freshness and lineage contracts must stay engine-neutral outside the bounded pilot adapter.
- Numeric performance targets and workload tests remain proposals until requirements and environment are defined.
- A production decision record must include evidence, migration/exit cost and approved deployment modes before implementation binds to a production engine.

## Required decision owner and trigger

Lead coordinates requirements gathering; owner approval is required for a material engine choice. Revisit before implementing sync publication or analytical query execution.
