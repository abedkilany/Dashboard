# ADR-0004: Evaluate the analytical engine before selection

**Status:** Scoped PostgreSQL 17 selection approved for the first isolated synthetic pilot by D-W08-R20-001. Production engine selection remains **OPEN**; this ADR does not claim commercial production approval.

**Task:** `P04-T01-L01` (15 points, immutable; W04 Issue #56).
**Scope baseline:** `DASHBOARD-DEV-v1`; prepared against W04 integration baseline `9a75e79d8be7a4ffedb2f2e5af797a815901cf4a`.
**Related records:** [ADR-0001](0001-analytics-store.md), [ADR-0002](0002-source-read-and-sync.md), [system architecture](../SYSTEM-ARCHITECTURE.md), [security and deployment guidance](../SECURITY-DEPLOYMENT.md), and [W04 quality budgets/evidence plan](../../performance/w04-sync-analytics-quality-evidence.md).

## Context and decision boundary

### Superseding scoped decision — synthetic pilot only

The owner-approved mission D-W08-R20-001 selects PostgreSQL 17 for a separate
analytical database used by the first isolated synthetic pilot. Metadata and
synthetic source databases remain separate, with independent credentials and
roles. This implementation is bounded to the pilot and must preserve
engine-neutral storage, sync, and query interfaces. It does not establish
production workload suitability, scale, universal connector support, or
deployment-mode support. The broader evaluation and production decision gates
below remain in force outside this pilot.

Dashboard requires an analytical data store separate from PostgreSQL platform metadata. It must serve tenant-scoped analytical reads and receive synchronized, approved source data without writing to customer sources. The store must fit eventual on-premises, cloud, and hybrid deployment requirements, but those modes and their support obligations have not yet been validated.

The workload envelope, customer deployment mix, data-residency obligations, source-engine priorities, availability objectives, cost envelope, and operational ownership are not yet sufficiently confirmed to select a product or storage model. The candidate figures in the W04 quality plan and the general performance-budget document remain **proposed, unapproved, and unmeasured**. They are planning inputs only, not engine requirements, SLOs, or evidence that any option meets them.

This record compares storage patterns and defines the information and decision gate needed to choose later. It does not bind the system to a vendor, database, file format, query dialect, managed service, package, or deployment topology. Continue with engine-neutral typed storage, publication, and query interfaces. Do not add an engine dependency or implement engine-specific behavior on the basis of this evaluation.

## Requirements and constraints

### Required invariants

- Keep platform metadata in PostgreSQL and analytical data behind a distinct `AnalyticsStore` boundary.
- Scope every read, write, job, checkpoint, cursor, cache key, and stored object to trusted tenant and source context. Missing or invalid authorization fails closed; no cross-tenant result or state leakage is acceptable.
- Read source data using least-privilege, read-only identities. Dashboard never mutates customer sources.
- Publish sync progress atomically with corresponding durable data progress. Retries must be idempotent; incomplete, stale, missing, null, zero, unsupported, and unavailable states must remain distinguishable.
- Bound queries, pages, bytes, deadlines, concurrency, queues, batches, and retry work. Support cancellation and stable safe errors. Never disguise truncation or timeout as complete data.
- Keep analytical semantics and access contracts independent of a specific engine until the decision gate is passed. Do not silently switch stores or execution modes.
- Use synthetic data for development and evaluation. No live-source evaluation or customer data is authorized by this ADR.

### Unresolved requirements to collect

The lead should obtain representative, non-customer-specific requirements before making a recommendation:

1. **Workload:** expected tenant count and skew, data volume and growth, ingest/change rate, retention, query shapes (aggregates, joins, detail pages), concurrency, freshness needs, and burst/recovery patterns.
2. **Deployment:** which of on-premises, cloud, and hybrid are launch requirements; supported operating systems/architectures; offline or restricted-egress operation; customer-managed versus service-managed operations.
3. **Residency and security:** allowed data locations, encryption/key ownership, identity integration, tenant isolation mechanism, backup/restore and deletion obligations, audit retention, and support access boundaries.
4. **Source/connectors:** prioritized source engines and versions, available change capture/cursor semantics, schema evolution, transaction behavior, and source-load caps.
5. **Availability and recovery:** required service availability, recovery-point and recovery-time objectives, acceptable stale-read behavior, maintenance windows, and upgrade/rollback expectations.
6. **Cost and ownership:** expected infrastructure and operations budget, staffing/on-call capability, vendor support expectations, and whether a managed control plane is acceptable.
7. **Distribution and license:** intended commercial distribution model, redistribution and embedded-use rights, cloud-service terms, transitive dependency obligations, and support/subscription terms.

## Alternatives compared

These are architectural patterns, not a shortlist of approved products. Each requires evaluation against the unresolved requirements above and the same synthetic workload model.

| Pattern | Potential fit | Main costs and risks | Portability and exit considerations |
|---|---|---|---|
| **A. Relational analytical database operated by the deployment owner** | Familiar SQL and transactional controls; may simplify relational joins, access-control integration, backup practices, and small/medium deployments with an existing database operations team. | Row-oriented execution may be less efficient for broad scans and high-volume aggregates; tuning, indexing, vacuum/maintenance, replication, and capacity remain operator responsibilities. Workload contention can affect interactive queries and ingestion. | Standard SQL can help, but query plans, indexing, extensions, partitioning, and procedural features create coupling. Exit requires schema/data export, index/partition recreation, and plan/performance requalification. |
| **B. Self-managed columnar analytical database** | Columnar scans and compression may suit aggregate-heavy workloads; dedicated analytical capacity can isolate query load from metadata and sources. Can be placed on-premises or in a customer cloud account if supported. | Adds a distinct cluster/service to provision, secure, monitor, upgrade, back up, and restore. Ingestion/merge behavior, small updates/deletes, concurrency isolation, and tenant-level access controls vary. Requires specialist operating skills and capacity planning. | SQL dialects, table engines, codecs, replication, and proprietary extensions can bind schemas and queries. Export formats may not preserve indexes, roles, materialized objects, or semantics; migration must include re-ingestion and result parity checks. |
| **C. Managed cloud warehouse or analytical service** | Reduces database patching and capacity operations; elastic compute and managed recovery may fit cloud-hosted deployments with variable analytical demand. | Depends on vendor availability, region/residency, network path, service limits, and ongoing usage pricing. May be unsuitable for air-gapped/on-premises use. Cross-tenant isolation, private connectivity, outbound transfer, and service identities need deployment-specific review. | Vendor SQL, data-loading APIs, IAM, storage layout, and service features can create substantial lock-in. Egress costs and data transfer time affect exit; a tested bulk export and restore route must be demonstrated before adopting vendor-specific behavior. |
| **D. Object storage with an open table format and separate query engine** | Separates durable data files from compute; can support multiple compute options and scale storage independently. May fit hybrid data-residency or customer-owned object-storage models. | Requires coordination among object storage, catalog/metadata service, table format, query engine, compaction, small-file handling, schema evolution, concurrency control, and authorization. Operational complexity can exceed a single database, especially on-premises. | Open formats can improve file portability but do not guarantee semantic or operational portability. Catalog state, transaction logs, partition choices, engine-specific functions, encryption and object-store APIs still need export, replay, and recovery plans. |

**Not evaluated as a leading deployment pattern:** an embedded, per-process analytics engine may be useful for local development or a constrained single-node component, but it is not assumed to provide the shared, durable, tenant-isolated service boundary required here. Reconsider only if collected deployment and concurrency requirements establish a valid use case.

## Comparison criteria and evidence

First apply the hard gates below; an option that fails a gate is not eligible regardless of cost or speed. Compare eligible options using a documented scorecard after owner-approved requirements exist. Do not assign numeric weights or rank a winner from the current unknowns.

| Criterion | Evidence needed before ranking |
|---|---|
| Tenant isolation and authorization | Documented isolation primitives, trusted identity propagation, per-operation authorization, denial behavior, audit coverage, and synthetic cross-tenant cases. Explain residual operator or application responsibility. |
| Read-only source protection and sync correctness | Confirm source remains read-only; show supported ingestion/cursor behavior, atomic publication/checkpoint options, duplicate suppression, retry safety, gap detection, schema evolution, and cancellation/failure recovery. |
| Bounded query and result semantics | Demonstrate enforceable deadlines, row/byte/page bounds, deterministic continuation, cancellation settlement, explicit partial/stale/unavailable status, and no silent truncation. |
| Workload fit | Run a future owner-authorized synthetic comparison using workload shape, tenant skew, query mix, warm/cold behavior, concurrency, ingest rate, and growth recorded in the reviewed W04 plan. Current performance candidates are not approved targets. |
| Deployment and residency fit | Verify supported deployment modes, supported architectures, private networking, restricted-egress/offline operation, data location, encryption, backup, restore, deletion, and upgrade/rollback paths for each target mode. |
| Reliability and operations | Document service dependencies, failure domains, recovery procedures, monitoring, patch cadence, operational skills, support model, and failure/cost behavior under backpressure or outage. |
| Total cost | Estimate compute, storage, network/egress, backup, support/license, and operator effort at agreed low/nominal/high workload scenarios. Separate observed prices from estimates and state assumptions. |
| Licensing and distribution | Review the exact product and full dependency tree, SPDX identifiers and notices, redistribution/embedded-use rights, source-available restrictions if any, cloud-service terms, patent grants, and commercial support terms. Obtain legal review where obligations are unclear. Public repository visibility is not a license choice. |
| Migration and exit | Identify data export/import format, schema and semantic conversion, downtime/dual-write needs, backfill duration, consistency checks, rollback point, egress cost, and an exercised exit path. Portability claims require a synthetic export/import rehearsal, not a format label alone. |
| Ecosystem and compatibility | Verify compatibility with selected source adapters, drivers, supported Python/runtime versions, observability, backup tools, and deployment packaging; inspect dependency maintenance and security response posture. |

### Hard eligibility gates

An option cannot be recommended for adoption unless it can meet tenant isolation and read authorization; maintain the no-source-write guarantee; enforce bounded queries and synchronization; preserve explicit completeness/freshness and missing/null/zero states; support a documented backup/restore and recovery approach; fit an owner-approved deployment and residency target; and pass licensing/distribution review. Any capability requiring an application-only workaround must be identified and threat-reviewed rather than counted as a native guarantee.

## Migration, lock-in, and exit risks

Engine selection creates more than a data-copy cost. Query dialects and type mappings can spread into semantic definitions; ingestion APIs and transaction behavior shape checkpoints; physical layout and indexes affect both workload and recovery; engine-specific authorization can be difficult to reproduce across deployment models. Managed services add IAM, network and egress dependencies. File-based designs add catalog and commit-protocol state. Self-managed systems add operator procedures and version upgrade constraints.

Before adoption, require an exit plan that names the canonical logical schema and serialization, data and metadata export paths, checkpoint handling, expected outage or dual-run period, reconciliation method, encryption/key transition, cost and time envelope, and rollback cut-off. Keep business semantics, tenant authorization, and query contracts outside engine-specific extensions where practical. Treat cross-engine parity as a measured migration exercise with synthetic fixtures; do not claim portability based solely on SQL support or an open file format.

## Decision process and remaining gate

1. **Lead** coordinates requirement collection from product, security, deployment, and operations stakeholders and records unknowns or incompatible constraints.
2. **Lead** proposes a non-binding candidate comparison and recommendation criteria only after requirements and deployment modes are explicit. Include license, total-cost, security, migration/exit, and support evidence.
3. **Owner** approves any material engine/vendor/storage-model choice and associated commercial, residency, cost, or support tradeoffs. The lead's recommendation does not select or authorize adoption.
4. Record the final choice, rejected alternatives, evidence, assumptions, accepted risks, deployment scope, migration/exit plan, and approval in a superseding decision record before implementation introduces an engine dependency or engine-specific publication/query behavior.

**Current decision owner:** the owner has final approval authority for a material engine choice; the lead owns requirements coordination and the non-binding proposal.
**Current gate:** **OPEN — requirements and owner decision are still outstanding.** P04-T02 may define engine-neutral interfaces, but any implementation that binds to a particular engine remains blocked until the owner-approved decision record is available. This ADR alone does not authorize procurement, dependency addition, deployment, or product implementation tied to a candidate.

## Budget and evidence status

The W04 candidate latency, throughput, concurrency, storage, and resource figures are **PROPOSED / NOT OWNER-APPROVED / NOT MEASURED**. They remain hypotheses for review and workload planning only. No option in this ADR is claimed to meet them. Any future approved targets must name their deployment profile and workload; measurement requires the owner's personal, explicit authorization for the exact scope and revision. Until authorized results exist, report measurements as unavailable and execution as **NOT_RUN**.

## Scope and verification record

This is a documentation-only deliverable. It adds no runtime behavior, engine dependency, test file, executable test, or validation evidence. Tests are **N/A / NOT_RUN** for this task. No tests, test discovery, build, lint, type check, benchmark, CI, database/container operation, or live-source operation was performed for this ADR.
