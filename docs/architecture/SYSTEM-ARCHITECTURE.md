# System Architecture

**Status:** Proposed architecture contract for P01-T02. Binding project constraints are repeated below; interfaces and sequencing remain proposed until lead review. No analytics engine or universal connector set is selected here.

## Purpose and scope

Dashboard is a configurable BI platform for existing enterprise databases. This document describes the proposed modular-monolith boundary for the Flutter/Dart client, Python/FastAPI service, PostgreSQL platform metadata, source database connectors, and a separately selected analytical store. It defines responsibilities and interface shapes for discovery through dashboards while deferring implementation details and material choices that lack requirements.

This is a design artifact only. It does not authorize application implementation, SDK installation, access to real data, or test execution. Development uses synthetic data only. Source systems are never modified by Dashboard.

## Status vocabulary

- **Accepted constraint** means a binding owner or lead constraint already recorded in project governance.
- **Proposed** means an architecture recommendation for lead review; it is not an implementation authorization or an accepted technology choice.
- **Deferred** means evidence or an owner/lead decision is needed before selection.

## System context

```mermaid
flowchart LR
  User[Analyst / dashboard author] --> Flutter[Flutter client\nDart]
  Flutter -->|versioned HTTPS JSON API| API[FastAPI application\nmodular monolith]
  API --> Meta[(PostgreSQL\nplatform metadata)]
  API --> Conn[Connector adapters]
  Conn -->|scoped read-only queries| Source[(Customer source DBs)]
  Conn -->|bounded extract / sync| Sync[Sync coordinator]
  Sync --> Analytics[(Separate analytical store\nengine deferred)]
  API --> Query[Query / analytics service]
  Query --> Analytics
  Query -. controlled direct-read mode .-> Conn
```

**Accepted constraints:** Flutter/Dart is the presentation platform; Python/FastAPI is the backend; PostgreSQL stores platform metadata; source access is read-only and least-privilege; no source writes; analytics storage/engine is separate and not yet selected; localization, tenant isolation, authorization, secrets, auditability, and safe failure are cross-cutting. Deployment intent includes cloud, on-premises, and hybrid, with support to be verified separately.

**Proposed topology:** begin as a modular monolith with explicit internal interfaces and one deployable API boundary. Keep connector drivers behind adapters. Use background workers for long-running discovery and synchronization where needed, communicating through a durable job abstraction. Do not introduce a distributed service boundary until scale, isolation, or deployment requirements justify it.

## Module boundaries

| Module | Owns | Must not own |
|---|---|---|
| Flutter presentation | Navigation, dashboard authoring/viewing, interaction state, accessibility, localized display, API client | Credentials for customer sources, direct database access, business rule authority |
| API / application layer | Authentication context, request validation, authorization, orchestration, pagination/cancellation, stable HTTP contract | Connector-specific SQL, raw source credentials in responses, presentation strings |
| Identity and tenant policy | Principal-to-tenant context, resource authorization, policy checks | User interface concerns or inferred tenant identity from client-supplied IDs |
| Metadata repository | Tenants, connection references, grants, schema snapshots, approved mappings, semantic definitions, jobs, dashboard definitions, lineage and audit references | Customer source rows or analytical fact/dimension data |
| Connector registry/adapters | Engine-specific connection and query capabilities, metadata inspection, parameter binding, safe read-only operations | KPI meaning, dashboard layout, permission policy decisions |
| Discovery | Orchestrating schema/catalog inspection; normalized, versioned discovery snapshots | Automatically declaring business semantics from names or types |
| Mapping | Proposed and approved links from discovered fields to semantic concepts; validation, reconciliation, lineage | Silent mapping approval or conversion of missing values to zero |
| Semantic/KPI | Typed business entities, measures, dimensions, filters, aggregation and KPI definitions | Driver-specific connection management or client-side KPI computation as authority |
| Query/analytics | Validated semantic query planning, bounded execution, result shape, cancellation and provenance | Arbitrary client-provided SQL; unbounded source scans |
| Sync coordinator | Job lifecycle, watermarks, retries, checkpoints, freshness and schema drift reporting | Writes to source systems or claims of freshness without evidence |
| Dashboard service | Dashboard, visualization, filter and layout definitions; query binding | Duplicated KPI logic or raw credentials |
| Localization contract | Stable message keys and parameters for client-rendered labels; locale-aware formatting rules | Translating or mutating customer-entered source values |
| Audit and observability | Security-relevant events, request/job correlation, operational metrics with safe metadata | Secrets, customer rows, or sensitive schema dumps in logs |

These are logical ownership boundaries, not required Python package names. Internal calls can remain in-process. Persisted data and external API contracts should be versioned independently of module layout.

## Core data and control flows

### Connection registration and discovery

1. An authenticated administrator submits connection metadata through the API; the client never connects to the source itself.
2. The service validates tenant ownership and requested capabilities. Secret material is stored through an approved secret mechanism and referenced from metadata; the mechanism remains a deployment decision.
3. The connector adapter verifies the configured read-only identity and allowed scope using a non-mutating operation.
4. Discovery runs as a bounded job, inspects allowed catalogs, and emits a normalized snapshot with stable object/field identifiers, native type hints, source engine/version when available, and capture time.
5. The snapshot is stored as platform metadata. Discovery does not infer or approve semantic meaning. Failures return stable codes and safe diagnostics.

### Mapping and semantic approval

1. A mapping proposal references a specific discovery snapshot and includes source object/field, candidate semantic concept, type compatibility, and provenance.
2. A qualified user reviews, edits, and explicitly approves the mapping. Approval records actor, timestamp, source snapshot version, and rationale where required by policy.
3. Re-discovery creates a new version; changed or missing fields mark dependent mappings for review. Prior definitions remain traceable. No silent remapping.
4. KPI definitions reference typed measures, dimensions, filters, null/missing behavior, and mapping versions. Missing or unavailable data remains distinct from numeric zero.

### Query and dashboard rendering

1. The Flutter client requests a dashboard definition and its data through authenticated, tenant-scoped API routes.
2. The dashboard service resolves only authorized dashboard and semantic objects. The query service validates filters, selected fields, aggregation, row limits, timeouts, and cancellation.
3. The planner executes against the approved analytical store when that dataset is available. A controlled direct-read path may be used only for explicitly supported queries, using the source read-only identity, allowlisted mapped objects, parameterized statements, and resource limits.
4. Results include a typed schema, rows or aggregate values, freshness/as-of metadata, lineage/reference IDs, and null semantics; API responses omit credentials and unnecessary source detail.
5. Flutter renders values, labels, dates, numbers and currency using locale-aware formatting. User-facing messages resolve through stable localization keys, not backend prose.

### Synchronization

1. An authorized user or schedule submits a sync request; the API creates a tenant-scoped job and returns an operation identifier.
2. The coordinator uses the selected adapter to extract only approved and authorized mapped data in bounded batches. Source access remains read-only.
3. A staging boundary in the separate analytical store validates the batch before publication. Transactional publication/rollback mechanics depend on the chosen engine and are deferred.
4. The job records its watermark, row/batch counts when safe, start/end times, schema version, status and structured error code. Failed or partial work is visible as such and does not advance a success watermark.
5. Dependent dashboards expose last successful sync/freshness and mapping or schema review state.

## Internal contracts

The following are proposed typed contracts, not code-level signatures. IDs are opaque, tenant-scoped identifiers. Timestamps use UTC instants; user locale is a presentation concern.

| Contract | Request/result boundary | Key invariant |
|---|---|---|
| `ConnectorAdapter` | `capabilities()`, `validate_read_only(connection_ref, scope)`, `inspect(scope) -> DiscoverySnapshot`, `read_page(approved_query, cursor, limits) -> Page` | Adapter declares actual engine capabilities; no advertised universal support; no source mutation; secret values never cross into a client DTO |
| `DiscoveryService` | `start(connection_id, scope) -> JobRef`; `get_snapshot(snapshot_id) -> DiscoverySnapshot` | Every snapshot is versioned, attributable and bounded; failure is explicit |
| `MappingService` | `propose(snapshot_id, proposals)`, `approve(mapping_id, expected_version, actor)`, `list_for_semantic_model(model_id)` | Approval is explicit and version-checked; source lineage is retained |
| `SemanticService` | `validate_model(model) -> ValidationReport`; `get_kpi(kpi_id, version) -> KpiDefinition` | Types, units, null behavior and mapping versions are explicit |
| `QueryService` | `execute(tenant, semantic_query, limits, cancellation) -> QueryResult` | Query is authorization-checked, parameterized, bounded, cancellable and traceable |
| `SyncService` | `start(dataset_id, mode) -> JobRef`; `get_job(job_id) -> SyncJob` | Only approved scope is extracted; checkpoints and freshness advance only on successful publication |
| `DashboardService` | `get_dashboard(id)`, `save_dashboard(expected_version, definition)` | Tenant authorization and optimistic concurrency apply; dashboard references semantic IDs, not SQL |

Adapters should expose capability flags (for example, catalog inspection, incremental cursor support, cancellation, parameterized reads) so workflows can be disabled or constrained where a driver lacks a capability. Exact engine coverage and capability requirements are deferred until source requirements are collected.

## External HTTP API contract

**Proposed:** `/api/v1` JSON endpoints over HTTPS; JSON request/response schemas; bearer/session authentication mechanism chosen by deployment requirements. OpenAPI is the source for generated client types when the implementation phase is authorized. No stable route list is frozen here; initial resource groups are `/connections`, `/discovery-jobs`, `/schema-snapshots`, `/mappings`, `/semantic-models`, `/kpis`, `/queries`, `/sync-jobs`, and `/dashboards`.

- All resource access is authorized against the server-resolved tenant context. A supplied tenant/resource ID is never sufficient authorization.
- Mutations use explicit resource versions (`If-Match` or equivalent expected-version field) and return a conflict code on stale writes.
- Collections use bounded pagination. Query/sync/discovery work returns an operation ID for status polling; clients may cancel where supported.
- Query requests name semantic entities and typed filters, not arbitrary SQL. Maximum rows, execution time, request size, and per-tenant concurrency are policy limits to be defined before implementation.
- API error envelopes are stable and machine-readable. Client copy comes from localization resources; backend messages are diagnostics, not UI keys.
- Additive optional response fields are compatible within v1. Breaking semantic or shape changes require a new API version or documented migration policy.

### Error envelope and stable codes

Proposed envelope:

```json
{
  "error": {
    "code": "QUERY_LIMIT_EXCEEDED",
    "message_key": "errors.query.limitExceeded",
    "params": {"limit": 5000},
    "request_id": "opaque-correlation-id",
    "retryable": false
  }
}
```

`message_key` and `params` support client localization. The code is the compatibility contract; clients must not parse backend `detail` strings. `request_id` is safe to show/copy for support. Sensitive diagnostics remain in access-controlled logs with secret and row-value redaction.

| Stable code (proposed) | Suggested HTTP status | Meaning |
|---|---:|---|
| `AUTHENTICATION_REQUIRED` | 401 | No valid authenticated principal |
| `ACCESS_DENIED` | 403 | Principal lacks access to the requested operation/resource |
| `RESOURCE_NOT_FOUND` | 404 | Resource absent or intentionally concealed by authorization policy |
| `VALIDATION_FAILED` | 422 | Request fields or semantic definition fail validation |
| `VERSION_CONFLICT` | 409 | Expected resource version is stale |
| `CONNECTION_UNAVAILABLE` | 503 | Configured source/analytics endpoint unavailable |
| `CONNECTOR_CAPABILITY_UNSUPPORTED` | 422 | Requested operation is not supported by this adapter |
| `DISCOVERY_FAILED` | 502 | Bounded metadata inspection failed |
| `MAPPING_REVIEW_REQUIRED` | 409 | Schema drift invalidated or suspended an approved mapping |
| `QUERY_LIMIT_EXCEEDED` | 422 | Query exceeds configured rows, cost, or time policy |
| `QUERY_CANCELLED` | 409 | Query was cancelled before completion |
| `SYNC_FAILED` | 500 | Sync job failed; details available through safe job status |
| `RATE_LIMITED` | 429 | Principal/tenant rate or concurrency limit reached |
| `INTERNAL_ERROR` | 500 | Unexpected failure; return correlation ID only |

Exact status mapping, retry rules, code catalog ownership and whether concealed resources share `404` are **proposed** and require API/security review. Codes are illustrative stable identifiers, not implemented behavior.

## Localization and client contract

**Accepted constraint:** first release interface text is English, but localization is designed from inception. Flutter owns user-visible text through generated ARB resources with stable message IDs, typed placeholders/plurals, and locale-aware formatters. API returns codes, keys and parameters rather than user-facing English prose. KPI, chart, report and export system labels use localization resources; customer-entered data is preserved unchanged. Layout supports LTR and RTL, Unicode, and locale-specific date/number/currency formats. No language expansion or translated customer data is implied by this contract.

## Security and operational invariants

- Source credentials are read-only, least-privilege and scope-limited; Dashboard sends no write operations to customer databases.
- The server enforces tenant isolation and authorization for metadata, source reads, analytic data, jobs, dashboards, and logs. Tenant context comes from a trusted principal.
- SQL is generated from validated semantic objects with bound values, allowlists and resource ceilings; arbitrary client SQL is not accepted.
- Secrets are externalized and access-controlled; never embed them in Flutter, API responses, repository content, or logs.
- Public repository fixtures and examples remain synthetic. Discovery artifacts and logs are minimized and scrubbed.
- Cross-cutting audit records identify actor, tenant, operation, target reference, outcome, and correlation ID without recording credentials or customer row values.
- Background work is tenant-scoped, bounded, observable and idempotent where practical. Retries cannot silently duplicate published data or claim success after a partial failure.
- Deployment-specific network paths, identity, secret storage, backup, and tenant isolation controls require a separate security/deployment design.

## Deferred decisions and required evidence

| Decision | Status | Evidence or owner needed |
|---|---|---|
| Analytical engine, storage model, and staging/publication mechanism | Deferred | Workload/scale, deployment constraints, data residency, cost/operations, connector requirements; see [ADR-0001](adr/0001-analytics-store.md) |
| Direct read vs sync eligibility and fallback policy | Proposed with guardrails; final policy deferred | Query class, source impact budgets, freshness needs, availability and audit requirements; see [ADR-0002](adr/0002-source-read-and-sync.md) |
| Initial supported source engines and adapter capability matrix | Deferred | Prioritized customer engine inventory, versions, auth modes and required operations; see [ADR-0003](adr/0003-connector-support.md) |
| Authentication/session protocol and identity provider integration | Deferred | Deployment and enterprise identity requirements |
| Secret management and key rotation mechanism | Deferred | Cloud/on-prem/hybrid deployment requirements and security review |
| Worker/job queue and scheduling technology | Deferred | Expected workload, reliability and deployment constraints |
| Numeric row/time/cost/concurrency budgets and query-plan thresholds | Deferred | Proposed workload model and reviewed performance budgets before affected implementation |
| API authentication, error status mapping and rate-limit details | Proposed contract; implementation specifics deferred | Security and client integration review |

## Quality and verification plan (future work)

No executable tests are part of this architecture assignment. For implementation tasks, author behavior-linked automated tests before delivery and keep execution `NOT_RUN` until the owner personally authorizes a specific scope and revision. At minimum, future specifications should cover:

- tenant-crossing access attempts for every resource family fail closed;
- read-only connector identity and query path reject mutation or unapproved objects;
- SQL values are bound, limits and cancellation apply, and malformed/oversized query requests fail safely;
- discovery snapshots are bounded/versioned and unsupported capabilities are explicit;
- mapping approval is version-checked, schema drift suspends dependent execution, and missing values remain distinct from zero;
- sync checkpoints/watermarks advance only after successful publication and partial failures remain visible;
- API codes and parameters remain stable while Flutter resolves localized strings and RTL/locale formats correctly;
- dashboard filters and saved definitions cannot bypass semantic authorization.

Tests are not authored or run by this document. These are future behavior-to-test specifications only.
