# W07 deployment architecture and support boundaries

**Task:** `P08-T03-L01` (25 points), W07 Issue #82.  
**Status:** architecture proposal and evidence inventory only. Production
support for on-premises, cloud, and hybrid targets is **UNVERIFIED**. No
analytical engine or cloud/vendor product is selected. This document does not
claim a deployment has been built, configured, connected, or operated.

## Current evidence and support matrix

The repository describes one concrete target: a synthetic local development
stack on Docker Compose, pinned to `linux/amd64` images. It does not supply
production deployment definitions. The Compose specification and smoke cases
remain authored only; no build, container start, health observation, database
operation, or deployment was run for this task.

| Target | Intended topology | Repository evidence | Status and prerequisites before a support claim |
|---|---|---|---|
| **Local synthetic development** | FastAPI container plus local PostgreSQL metadata container and local synthetic file-backed bootstrap secret. | `docs/containers/DEV-STACK.md`, `docker-compose.yml`, `Dockerfile`, `.env.example`. Image references are digest-pinned and explicitly `linux/amd64`; ports bind to loopback. Host Docker Engine/Compose versions are documented but not installed or validated by this architecture record. | The only documented runnable target, for synthetic development only. Not a supported production profile, and not executed here. Database health is a startup dependency only; the API health route is process liveness and the application does not connect to the database. |
| **On-premises** | Customer-operated API and workers in a controlled network; customer-operated metadata database; read-only egress from connector workers to approved source databases; separate analytical destination after engine selection. | General deployment intent in `docs/CONSTITUTION.md` and proposed topology in `docs/architecture/SYSTEM-ARCHITECTURE.md`. No on-premises manifest, network policy, installation procedure, identity integration, source connector compatibility matrix, or operations evidence. | **Unverified.** Requires a specific OS/architecture and container or service package, network/firewall and DNS plan, enterprise identity and tenant mapping, TLS/CA lifecycle, secret-store integration, metadata and audit persistence, chosen engine, backups/recovery, monitoring, upgrades and operator ownership. |
| **Cloud** | Tenant-aware API behind controlled ingress; private API, metadata, worker, source-connector and analytical paths in an owner-approved cloud account/region. | No cloud provider, region, network topology, identity/secret service, infrastructure-as-code, image registry, deployment workflow or cloud operations procedure is selected in the inspected files. | **Unverified.** Requires owner-approved provider/region and residency, ingress and private network design, trusted identity, managed or self-operated metadata/analytics decisions, KMS/secret-manager policy, TLS, logging/audit retention, backup and restore, availability and incident ownership, plus exact image/package provenance. |
| **Hybrid** | API/control plane in one environment and customer sources or data plane in another; private, explicitly allowed connector paths and governed data movement. | Hybrid is an accepted deployment goal to investigate, but no site-to-site/private-link topology, connectivity support, data-residency decision, or end-to-end connector evidence is present. | **Unverified.** Requires reviewed site-to-site networking, routing and egress policy, DNS, certificate trust, identity federation and tenant propagation, data-flow/residency approval, source load controls, failure/reconnect handling, and chosen analytics placement. No cross-boundary availability or latency claim is supported. |

No mode is certified or production-supported by the candidate designs. Operating
system, architecture, installation package, exact service dependencies, and
service-level targets must be documented per mode before implementation or
support claims.

## Proposed logical topology

The topology below shows trust and data boundaries, not a deployment template.
Internal services may remain a modular monolith until scale or isolation
requirements justify separate service processes. Long-running work requires a
durable job mechanism, which remains a selection prerequisite.

```mermaid
flowchart LR
  C[Flutter client] -->|HTTPS / versioned JSON| I[Ingress / API boundary]
  I --> A[FastAPI application]
  A --> IdP[Trusted identity and membership]
  A --> M[(PostgreSQL platform metadata)]
  A --> S[Semantic and dashboard services]
  A --> Q[Query service]
  Q --> X[(Analytical destination: engine undecided)]
  W[Durable worker / job runner: undecided] --> K[Connector adapters]
  K -->|TLS, allowlisted, read-only| DB[(Customer sources)]
  K --> X
  A --> V[Secret manager: undecided]
  W --> V
  A --> AU[Audit and operational events]
  W --> AU
```

### Security and data ownership boundaries

- **Client:** Flutter holds user session material only as defined by the
  selected authentication design. It never holds customer database
  credentials, chooses its authoritative tenant, or connects directly to a
  customer source. The client sends resource identifiers and typed user
  intent; the server resolves authorization.
- **Ingress and API:** TLS terminates at a reviewed ingress/API trust boundary.
  The server verifies a principal, derives current tenant membership, checks
  action/resource permission, validates request bounds and assigns a request
  correlation ID. P08-T01 currently provides injected trust/service ports and
  fail-closed behavior; it does not provide production authentication,
  session transport, or service wiring.
- **Metadata:** PostgreSQL is the platform metadata technology, but the
  Compose-local database is not connected to the API. Production metadata
  access needs a server-held database identity, tenant isolation, migration
  owner, transactional audit and backup/restore plan. Metadata contains
  tenant-qualified source references, grants, snapshots, approved mappings,
  semantic definitions, jobs, dashboard definitions, lineage references and
  audit metadata. It must not contain source row sets or plaintext source
  credentials.
- **Identity and tenant policy:** derive tenant scope from trusted identity and
  current membership, never a caller-supplied tenant ID. Recheck authorization
  for requests, pages, queued jobs, exports and secret resolution. A
  background job carries an opaque tenant/resource binding and must revalidate
  current authority at execution time; an enqueue-time check alone is not
  enough.
- **Connectors:** connector workers use a distinct read-only identity for
  each approved source scope. Metadata visibility and row-query authorization
  are separate grants. The adapter must bind credentials to tenant, source and
  source revision; parameterize values; allowlist identifiers; bound results;
  and report unsupported capabilities explicitly. Dashboard does not write
  to customer sources.
- **Analytics:** source extraction may write only to a separately authorized
  analytical destination. Its engine, transaction semantics, location,
  encryption, backup and residency are undecided. Query and sync grants bind
  tenant, dataset, source and exact revisions. Results retain model/dataset/
  source lineage, observation time, freshness and explicit missing/null/
  unavailable states.
- **Audit and telemetry:** record actor/tenant, action, target reference,
  outcome, timestamp and correlation ID in a protected audit path. Keep
  credentials, source row values, connection strings, raw SQL parameters and
  unnecessary schema dumps out of logs and reports. Retention, access and
  export policy are deployment decisions.

## Network, TLS and secret flows

The intended flow is least-privilege and service-initiated:

1. The client reaches only an approved ingress/API endpoint over HTTPS. A
   deployment must define certificate issuance, renewal, trusted hostnames,
   TLS policy, request size and rate limits, and whether ingress-to-API traffic
   is also encrypted.
2. The API reaches identity/membership, metadata, secret and audit services
   through approved private endpoints. Use workload/service identity where
   supported. Do not pass tenant authority through mutable client headers or
   application-wide environment values.
3. A connector resolves an opaque secret reference only after current
   tenant/source/revision authorization. Secret material is delivered to the
   connector process or driver through a narrowly scoped in-memory/runtime
   mechanism and never returned to Flutter, written into metadata, or logged.
   Rotation/revocation must invalidate future operations. The local Compose
   file-backed secret is only a synthetic Postgres bootstrap password, not a
   production secret-manager design.
4. Connector-to-source traffic uses TLS with certificate and hostname
   validation when the source supports it, and source-side read-only grants.
   Network policy permits only declared endpoints/ports. Source egress,
   credentials and row access are tenant scoped and server controlled.
5. Sync writes flow from the connector worker to the selected analytical
   destination over an approved protected path. Data residency and deletion
   obligations follow the approved data placement. Analytics must not silently
   fall back to another store or to an unbounded source query.

These are required design controls, not claims that TLS, identity federation,
secret management, network segmentation, revocation, or an analytics path are
configured in any current environment.

## Operational data paths

### Registration and discovery

An administrator submits a source reference through the authenticated API. The
API stores tenant-qualified configuration and an opaque credential reference.
An authorized, bounded background job resolves current policy and credentials,
uses the connector's allowlisted metadata query, and stores a versioned schema
snapshot with source revision and capture time. Discovery reads metadata only;
it does not sample source rows or auto-approve mappings. A changed source
revision or schema marks dependent mappings for review rather than silently
remapping them.

### Synchronization

An authorized request or schedule creates a durable tenant-scoped job. The
worker reads approved mapped scope in bounded pages using a read-only source
identity, then writes a validated batch to a staging/publish boundary in the
separate analytics destination. Data and checkpoint advancement must be
atomic and idempotent. Freshness advances only after a complete validated
receipt. On cancellation, source/destination outage, sequence gap, schema
drift, limit breach or ambiguous commit, the job reports an explicit error or
partial state and preserves the last complete watermark. A durable worker,
queue, scheduler, destination adapter and recovery mechanism are not present
in the current Compose baseline.

### Query, dashboard and export

The authenticated API resolves a dashboard and semantic/KPI revisions for the
current tenant. It dispatches only a bounded structured query with a current
authorization grant to the selected analytics destination (or to an explicitly
reviewed, supported read-only source path). Results include exact revisions,
typed value states, freshness and lineage references. Exports derive rows and
lineage from that server-bound result; the client cannot assert provenance or
tenant identity. Missing dependencies or stale authorization fail closed.

## Deployment prerequisites and ownership

| Area | Prerequisite before a target is enabled | Current evidence/state |
|---|---|---|
| Platform and package | Exact OS release, architecture, container/runtime or service package, Flutter client distribution, Python runtime, native dependencies, package digest/signing and supported upgrade path. | Docker recipe targets digest-pinned `linux/amd64` for synthetic dev; Windows app/service package and production packages remain proposals. No application image/artifact was built by this task. |
| Identity and tenant lifecycle | Selected identity provider/session protocol, trusted subject-to-tenant membership source, user and service identities, revocation, background-job reauthorization, break-glass procedure. | P08-T01 defines fail-closed injectable interfaces. No production identity, membership, session, or service identity is configured. W02-DEBT-01 remains open. |
| Metadata and migrations | Production PostgreSQL endpoint/role separation, TLS, tenant context, migration ownership and timing, durable audit, backup, restore and recovery procedure. | Compose's DB is synthetic; API has no database URL/runtime connection and migrations are not run by Compose. DB liveness does not equal application readiness. |
| Source connectors | Prioritized engine/version/auth inventory, read-only principal and scope grants, metadata-vs-row grants, TLS and network route, driver/license/platform compatibility, per-tenant/source limits, cancellation/cleanup evidence. | PostgreSQL and SQL Server adapter contracts/source exist; compatibility matrix is proposed/unverified. SQL Server ODBC driver is not selected/installed. W02-DEBT-02–04 remain open. |
| Secrets and cryptography | Secret provider, encryption/key ownership and rotation, reference binding/revocation, certificate trust/renewal and break-glass access. | Local file-backed bootstrap secret is synthetic only. No production secret provider, TLS setup or key lifecycle is wired. |
| Analytics placement | Owner-approved engine and data location, tenant isolation, atomic publication/checkpoints, query authorization, encryption, backup/restore, migration/export and exit strategy. | No analytical engine/store or production adapter is selected. ADR-0001/0004 remain deferred. |
| Jobs and operations | Durable queue/scheduler, idempotent retries, per-tenant quotas, dead-letter/recovery handling, health/readiness, metrics/alerts, log/audit retention, incident/on-call ownership and approved SLO/RPO/RTO. | Current API health is process liveness only; no runtime metadata dependency or job service is wired. No production monitoring, recovery, or operator ownership evidence. |
| Compliance and location | Approved data residency, retention/deletion, support access, encryption and applicable legal/regulatory controls per customer deployment. | No cloud region, on-prem data-control standard, hybrid data-flow approval, or compliance certification is established. |

## Explicit non-claims

- The local Compose file is not an on-premises, cloud, or hybrid deployment
  recipe and is not production-ready. Its volume contains synthetic development
  state and has no backup/restore procedure.
- A container digest pin, a source contract, or a `docker compose` health
  declaration does not prove a successful build, compatible host, secure
  configuration, application database readiness, or operational availability.
- The platform is not established as Windows-server capable. Windows Flutter
  and backend toolchains, packages, installers, signing, and supported host
  prerequisites remain unresolved.
- No connector or source version is claimed supported. No SQL Server native
  driver compatibility or live source connection is evidenced.
- No analytics engine, cloud vendor/region, TLS endpoint, identity provider,
  secret manager, service-to-service network route, deployment automation,
  backup system, recovery objective, or performance SLO is selected or
  verified.
- The only data authorized by this architecture work is synthetic. No customer
  data, live credentials, database connection, deployment, or operational
  environment was used.

## Evidence and status

The documented local baseline and inherited contracts are architecture and
source artifacts only. The smoke specification is authored and `NOT_RUN`; no
test discovery or execution, build, lint, typecheck, benchmark, CI, database,
container, live connector, or deployment activity occurred. This file is the
only artifact for this worker assignment. P08-T03 review and integration at an
exact SHA are still required; implementation points and owner acceptance are
not claimed.
