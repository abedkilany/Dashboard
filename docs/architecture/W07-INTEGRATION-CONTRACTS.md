# W07 integration contracts

**Status:** integration guidance and proposed service composition. This document
records existing engine-neutral contracts and their boundaries; it does not
claim a production composition, selected analytical engine, or live connector.
All development and examples remain synthetic.

## Service composition

The product boundary remains a Flutter client calling the versioned FastAPI
JSON API. The server-side composition root is responsible for assembling
trusted identity and tenant membership, current authorization policy, metadata
repositories, connector adapters, the synchronization coordinator, semantic
operations, and dashboard/query services. Internal calls may remain in-process;
the contracts between modules are stable boundaries rather than a requirement
for separate deployable services.

```mermaid
flowchart LR
  UI[Flutter client] -->|/api/v1 JSON| API[FastAPI routes]
  API --> Auth[Trusted identity and tenant policy]
  API --> Meta[Metadata and revision repositories]
  API --> Sem[Semantic and KPI services]
  API --> Dash[Dashboard and query services]
  Sem --> Q[Engine-neutral query port]
  Dash --> Q
  Q --> Store[(Analytical store port)]
  Sync[Sync coordinator] --> Conn[Capability-declared connector]
  Conn -->|bounded read-only source access| Src[(Customer source)]
  Sync -->|analytical destination writes only| Store
```

The diagram is a target integration shape, not evidence that the adapters,
repositories, identity provider, or analytical store have been composed. The
semantic API requires trusted server-installed `TenantScope`, a current
resource policy and tenant-scoped operation providers. Connector operations
require the same trusted scope, a current source revision, per-operation
credential authorization and an authorized secret resolver. Query and sync
ports require grants bound to tenant, dataset, source, exact revisions and
allowed action. No caller-provided tenant ID, source SQL, engine selector, or
secret material is an authority input.

## Handoff sequence and ownership

1. **Register and inspect:** an authorized server workflow stores a
   tenant-qualified source configuration. A connector declares its actual
   capabilities and returns bounded normalized metadata. Discovery does not
   inspect sample rows or infer approved business meaning.
2. **Map and define:** a user reviews source-field mappings and semantic
   definitions. Each approval is explicit and tied to the source/discovery
   revision it reviewed. KPI definitions pin a semantic model revision.
3. **Synchronize or query:** the coordinator reads only approved scope through
   the read-only connector boundary and writes to the analytical destination
   port. Semantic queries use structured identifiers and typed operations;
   arbitrary SQL is not accepted. Eligibility for direct read versus sync
   remains an open policy decision.
4. **Render and explain:** dashboard/query results retain typed value states,
   freshness, observation time and opaque lineage references. The API
   preserves the established `/api/v1/kpis/{kpi_id}/versions/{version}/execute`
   response wire shape, including its legacy scalar JSON representation.
   Internal dashboard DTOs or export formats do not replace that v1 shape.

## Revision and lineage authority

Revisions are scoped to their owning object and are not interchangeable:

| Revision | Authority | Use at integration boundaries |
|---|---|---|
| Source revision | Tenant-scoped source configuration lifecycle | Revalidate source and credential binding on every connector operation; reject stale pages or changed source identity. |
| Discovery snapshot revision | A captured, normalized source metadata snapshot | Anchor reviewed mappings; changed or missing fields require reconciliation before dependent use. |
| Dataset revision | Analytical dataset definition and committed data/checkpoint state | Bind query grants, cursors and sync outcomes to the exact dataset state. |
| Semantic model revision | Immutable typed business model | KPI definitions and returned results must match the pinned model revision. |
| KPI revision | Immutable KPI definition at its ID/version | Execution is authorized and attributed to that exact KPI version. |
| Authorization revision | Current server-issued access grant | Detect policy changes and deny stale or revoked work. |

Execution provenance carries semantic model ID/revision, dataset ID/revision,
source ID/revision, unique opaque lineage IDs and UTC observation time. Result
state remains explicit (`value`, `missing`, `null`, `invalid`, `unavailable`,
and stale/freshness state); zero is a value, not a missing-data substitute.
Connector diagnostics and lineage references must not reveal credentials or
raw source values. These fields support traceability but do not establish that
a real source or destination has been connected.

## Fail-closed production dependencies

Every missing or inconsistent dependency stops the affected operation before
it can return success:

- Missing trusted identity or tenant scope returns an authentication failure;
  absent authorization policy or operation provider returns unavailable.
- Denied or indeterminate authorization, stale/revoked credentials, tenant or
  resource mismatch, source/dataset/model/KPI revision mismatch, or malformed
  provider identity prevents provider work or response publication.
- Unsupported or unknown connector capability is an explicit error or a
  disabled workflow. No alternate engine, connector or behavior is silently
  substituted.
- A source or analytical destination outage, cancellation, limit breach,
  incomplete receipt, sequence gap or schema drift cannot advance a successful
  freshness watermark. Prior complete state may be reported stale; absent
  prior state is unavailable.
- A source is never a write destination. Analytical writes are restricted to
  the separately authorized destination port.

These fail-closed behaviors are contracts and source-level boundary behavior;
they do not prove that production policy, transactions, credentials, or
network paths are installed.

## Synthetic boundary and evidence limits

All repository examples, fixtures and authored fake-provider cases use
synthetic identifiers and values. Existing connector and analytical port
tests are authored but remain `NOT_RUN`; they exercise local contract logic,
not real driver compatibility, production transactions, identity composition,
or source immutability. This document performs no test discovery or execution,
build, lint, typecheck, benchmark, CI, deployment, live connection, or customer
data access. No analytical engine or universal connector set is selected.

## Unresolved prerequisites

Production integration remains contingent on a trusted authentication and
tenant-membership composition; durable tenant-qualified metadata, authorization
and audit stores; a reviewed secret-management and revocation implementation;
an owner-approved analytical engine and transactional sync store; selected
source engines, versions, authentication modes and capability evidence; a
durable worker/job and scheduling policy; deployment/network/residency design;
and reviewed operational limits, recovery and support ownership. The owner
must approve material engine, vendor, residency and commercial decisions.
Until those prerequisites and their evidence are recorded, the integrated
system is a contract design over synthetic boundaries only.

### Final lead correction — saved table projection and paging

On initial load the client requests the persisted table filter dimension only if it is explicitly in that tile's allowed drilldown bindings. This is a per-tile default, not a dashboard-wide filter; the server validates the dimension, semantic model and current query grant. The snapshot retains the single table's effective drilldown for filter dispatch and export, separately from dashboard-wide drilldown. Filter changes always restart at the first page; a dashboard-wide opaque continuation is rejected for multi-tile or KPI-only layouts. Unsupported global filters (including KPI tiles) remain unavailable rather than being silently omitted. No execution evidence is claimed.
