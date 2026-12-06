# W07 connector and reporting handoffs

**Status:** handoff contract for integration and operational reporting. This
document describes how connector, sync, query and semantic evidence should
travel across service boundaries. It does not claim production connectivity,
complete reporting coverage, or an analytical engine selection.

## Connector-to-service handoff

Connectors receive structured server-created requests, a trusted tenant scope,
current source revision, bounded limits and an opaque secret reference. Before
resolving credentials or opening a session, production composition must verify
current tenant membership, source ownership, source revision, credential
binding and revocation. Each operation and page repeats authorization; a page
token is not an authorization grant.

Adapters advertise explicit capabilities such as read-only access, row query,
pagination, cancellation, metadata discovery and incremental sync. A flow may
run only when its required capabilities are declared and current. Unknown or
missing support produces an explicit unsupported outcome. Normalized metadata
retains native type detail alongside logical type, nullability, object
identity and whether row reads are supported. Metadata results are bounded and
do not sample source rows.

Connector responses and failures cross into application services as typed
results or stable error codes. Do not forward driver exception prose,
connection strings, secret references, raw rows in logs, or SQL text as a
client-visible diagnostic. The API returns the established error envelope
(`code`, localization `message_key`, typed `params`, request ID and retryable
flag); clients must not parse backend prose.

## Sync and query reporting handoff

The sync coordinator takes one bounded source page at a time and sends accepted
changes to the separate analytical destination. It does not own credentials,
open a database, or expose a source-write operation. A durable implementation
must atomically commit accepted changes and checkpoint state, enforce
idempotency, and compare the expected revisions. A partial batch is not
success. Cursor progress may be recorded separately from the last fully
completed source watermark; only a validated complete receipt advances
freshness.

Job/result reporting should preserve these distinct facts rather than combine
them into one success flag:

| Evidence | Reporting meaning |
|---|---|
| Operation status | queued/running/complete/partial/failed/cancelled as defined by the owning job contract; partial work is never represented as complete. |
| Source and dataset revisions | Exact revisions read and written; drift or mismatch is an explicit failure/review condition. |
| Checkpoint cursor | Committed sequence position, which may advance during catch-up without advancing completed freshness. |
| Completed watermark | Last fully synchronized source watermark and source observation time. |
| Commit time | UTC time the complete destination state was committed. |
| Result freshness | Current, stale, or unavailable based on the last complete checkpoint; no prior success means unavailable. |
| Lineage | Opaque identifiers that connect result to source, dataset, model/KPI revisions without exposing source data. |

Semantic execution binds its result to the requested KPI ID/version and pinned
semantic model revision. Returned provenance additionally binds dataset/source
revisions, lineage IDs and observation time. The HTTP v1 KPI execute response
retains its established legacy scalar representation; reporting metadata and
new dashboard/export DTOs must not silently alter that wire contract.

## Failures and visible state

Missing authorization, missing providers, unavailable source/destination,
unsupported capability, stale revisions, invalid provider identity,
schema drift, page gaps, limit violations and cancellation must remain
distinguishable through stable safe codes or job outcomes. A failed or partial
operation cannot be reported as a successful refresh. When a prior complete
checkpoint exists, a source outage can preserve that checkpoint and report its
data stale; without one, report unavailable. Missing, null, invalid, stale and
unavailable values remain distinct from a numeric zero or an empty complete
result.

Operational reports should include correlation/request ID, tenant-scoped
opaque resource references, status, timestamps, exact revisions, safe issue
codes and freshness/provenance fields. They should omit secrets, source row
values, unnecessary schema dumps and provider diagnostics. Actor and
security-relevant operation/outcome belong in a separately protected audit
record; audit presence itself must not be inferred from a job report.

## Evidence status and external prerequisites

Repository connector adapters and the sync coordinator have synthetic
contract cases authored; execution is `NOT_RUN`. Fake providers do not show
that any driver is installed, that a named engine/version is compatible, or
that production credential resolution, transactionality, cancellation,
tenant isolation or deployment connectivity works. The connector compatibility
matrix is proposed and unverified. No tests were discovered or run for this
document, and no build, lint, typecheck, benchmark, CI, deployment, live
connection or customer-data access occurred.

Before production reporting can assert these handoffs, external owners must
provide the trusted identity/membership integration, durable authorization and
tenant-scoped metadata stores, secret manager and revocation policy, selected
source engine/version/authentication inventory, owner-approved analytics
engine, atomic destination storage and checkpoint transaction, durable job
state and scheduling, deployment/network/residency configuration, and review
of budgets, audit access, retention and incident ownership. Until those
prerequisites are implemented and independently evidenced, reports describe
synthetic contract expectations only.
