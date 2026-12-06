# W07 Operations Monitoring and Incident Response Proposal

**Status: proposal for owner and operations review.** This document defines a
candidate operating contract. It is not an implemented monitoring system,
service-level objective, recovery guarantee, production runbook, or evidence of
deployment readiness. All actions below require environment-specific ownership
and authorization.

## Current evidence and boundaries

The only documented runnable target is the synthetic local Docker Compose
development stack in [`docs/containers/DEV-STACK.md`](../containers/DEV-STACK.md)
and [`compose.yaml`](../../compose.yaml). Its PostgreSQL health check runs
`pg_isready`; its API check calls `/api/v1/health`. The API route is process
liveness only and does not probe PostgreSQL, migrations, authentication, or
dashboard services. Compose waits for PostgreSQL health at initial startup but
does not propagate later database failure into API health. These checks are
not production readiness or availability monitoring.

No production metrics endpoint/exporter, log pipeline, alert rules, pager or
on-call roster, incident command procedure, durable audit write path, backup
and restore procedure, tested RPO/RTO, or migration rollout/rollback runbook
was found in this integration snapshot. The metadata downgrade described in
[`docs/POSTGRES-METADATA.md`](../POSTGRES-METADATA.md) drops the complete
metadata schema and its rows and is restricted to disposable development
databases. Production rollback must not use that downgrade as a recovery
mechanism. No production operations or live connections were exercised.

## Proposed health and readiness signals

Keep liveness distinct from readiness and dependency diagnostics. A health
response must be small, authenticated as appropriate for the deployment,
contain no tenant/source values or secrets, and avoid disclosing internal
topology to unauthenticated callers.

| Signal | Meaning | Candidate behavior |
| --- | --- | --- |
| Liveness | Process can continue running and serve its event loop | Return success while the process is viable. Do not make transient downstream outages restart-loop the API. Existing `/api/v1/health` is liveness only. |
| Readiness | Instance can safely accept the classes of work routed to it | Check required configuration, authenticated metadata-store connectivity, required schema revision, and required service bundle availability. Fail closed for affected work when a required dependency is unavailable. |
| Dependency health | A named dependency is reachable and within its bounded check deadline | Report a sanitized dependency status for operators. Do not expose DSNs, hostnames, tenant IDs, query contents, credentials, or detailed driver errors in public responses. |
| Background-job health | Worker can claim and make bounded progress on its assigned queue | Track last successful progress and backlog age; distinguish paused, idle, blocked, and failed states. No production job system is currently selected. |

Readiness checks must use short deadlines, avoid mutating business data, and
not run expensive source queries. Determine whether readiness is global or
capability-specific before enabling partial service; until then, unavailable
required dependencies should keep the instance out of service. Deployment
owners must decide which dependencies are required for each deployment mode.

## Metrics, logs, and audit handling

### Metrics proposal

Use low-cardinality, bounded metrics with deployment, service, version,
operation class, and outcome labels. Never use tenant IDs, user IDs, source
object names, KPI names, SQL text, filter values, URLs containing identifiers,
or exception messages as labels.

Candidate signals:

- request totals, duration histograms, status class, and timeout/rejection
  counts by bounded route/operation class;
- readiness state and dependency check failures by dependency class;
- database pool utilization, acquisition wait, timeout, and connection errors;
- dashboard interaction and export duration, size bucket, and sanitized
  outcome, without row values or file contents;
- background queue depth/oldest age, retry count, dead-letter count, and
  last-success age, if a job system is later selected;
- authentication/authorization denial counts by stable reason code only;
- process CPU, memory, restart count, and saturation indicators.

Metrics need an approved exporter, scrape or push topology, retention,
aggregation, and access policy before implementation. Avoid unbounded labels
and redact metric exemplars if they could contain request identifiers.

### Logs and audit separation

Operational logs should be structured and allowlisted: timestamp, service and
release version, severity, opaque request/correlation ID, bounded operation
class, duration, result category, and sanitized error code. Exclude access and
refresh tokens, passwords, connection strings, SQL and parameter values, row
samples, source data, private schema details, and full exception chains from
client-visible errors. Restrict log access and define retention and deletion
per deployment.

Security audit events are a separate durable record of actor/principal,
server-resolved tenant, action, target reference, result, timestamp, and
correlation ID, with only the minimum values needed to reconstruct an action.
Audit events must be append-oriented, access-controlled, integrity-protected,
and transactionally coupled to state changes where the service contract
requires it. Keep secrets, query parameters, row content, and raw provider
output out of audit records. Set retention, export, clock synchronization,
legal hold, and deletion behavior by owner/operator decision. The current
metadata audit schema and in-memory service contracts do not establish a
complete production audit path.

## Alerting and escalation proposal

Define thresholds from approved service objectives and a measured baseline;
the values below are alert conditions to configure, not existing alert rules.

| Alert family | Candidate trigger | First response |
| --- | --- | --- |
| Availability | Sustained failed readiness or elevated request failures across the agreed observation window | Confirm impact and recent changes; route traffic away from failed instances where supported. |
| Dependency | Metadata database unavailable, migration/schema mismatch, or pool exhaustion | Check dependency status and capacity; do not run destructive downgrade or ad hoc repair. |
| Latency/saturation | p95/p99 latency, queue age, CPU, memory, or connection waits exceed owner-approved limits | Apply admission controls; protect source systems and preserve bounded work. |
| Data freshness/integrity | Sync lag, stale dashboard data, repeated gaps, or failed audit persistence beyond approved limits | Mark affected views stale/incomplete; stop advancing unsafe checkpoints and preserve evidence. |
| Security | Credential exposure, anomalous authorization denials, suspected cross-tenant access, or audit integrity failure | Invoke security incident process; contain access and preserve sanitized forensic records. |
| Backup/recovery | Backup job missing/failed, restore test overdue/failed, or backup age exceeds approved RPO | Escalate to storage owner; no recovery objective is met until a restore is exercised. |

Every alert needs an accountable service owner, severity, notification route,
deduplication/suppression policy, acknowledgment target, escalation deadline,
runbook link, and recovery/closure evidence. Avoid paging on single noisy
health-check failures. Define severity and response windows before production
use; this proposal does not assign people or create an on-call rotation.

## Incident and recovery procedure proposal

1. **Declare and scope.** The responder records start time, affected service,
   deployment, symptoms, user impact, severity, and incident lead. Use opaque
   incident and correlation IDs. Do not copy customer rows, credentials, or
   private schemas into public issues or general chat.
2. **Stabilize safely.** Reduce or stop unsafe work, disable affected
   capabilities, route away from unhealthy instances, or revoke an exposed
   credential using the approved identity/secret system. Preserve tenant
   isolation and read-only source guarantees; do not bypass authorization.
3. **Preserve evidence.** Capture sanitized logs, metrics, deployment/config
   revision, migration revision, alert history, and relevant audit references
   under access controls. Record time source and integrity/hash where the
   evidence platform supports it. Do not place secrets in incident tickets.
4. **Recover.** Follow the approved dependency-specific runbook. For metadata
   recovery, use a verified backup and a reviewed restore plan; do not use the
   destructive development downgrade. For release rollback, use a known
   compatible artifact and reviewed forward migration/compatibility plan.
   Source or analytics jobs must resume from a committed checkpoint and
   explicitly detect gaps/duplicates before claiming freshness.
5. **Verify and reopen.** Confirm readiness, authorization, tenant isolation,
   data integrity, audit persistence, and freshness using approved synthetic
   checks first. Reopen traffic gradually and watch the agreed error and
   saturation signals. Production verification requires owner authorization
   and environment-specific controls.
6. **Close and learn.** Record impact, timeline, root/contributing causes,
   recovery point/time, data loss or exposure assessment, actions/owners/due
   dates, and follow-up review. Retain evidence per policy. Credential
   exposure requires revocation/rotation and affected-access review; history
   deletion alone is not containment.

Define separate playbooks for suspected tenant-isolation failure, credential
exposure, database outage/corruption, failed migration, source protection or
freshness gap, backup failure, and compromised release artifact. Assign an
incident lead, service owner, security contact, storage/database owner, and
communications owner for each supported deployment. Contacts and escalation
paths remain unassigned.

## SLO and recovery decisions required

No SLO, availability claim, RPO, RTO, backup interval, or restore guarantee is
approved. The owner and operators must fill in the following per deployment
profile before alert thresholds or runbooks are treated as operational:

| Decision | Owner input required |
| --- | --- |
| Service availability and maintenance windows | Target percentage/measurement window, exclusions, user-visible degradation, and maintenance policy |
| Request latency and error budget | Operations in scope, percentile/threshold, measurement source, and budget exhaustion response |
| Freshness objective | Per data class, acceptable stale age, and behavior when sync or source access is delayed |
| RPO | Maximum acceptable loss for metadata, audit, analytics, and queued work separately |
| RTO | Maximum recovery time for API, metadata database, audit path, analytics and source sync separately |
| Backup | Scope, frequency, encryption/key ownership, retention, immutability, location/residency, and deletion policy |
| Restore verification | Restore-test frequency, isolated target, integrity/reconciliation checks, evidence retention, and responsible role |
| Upgrade/rollback | Compatibility window, migration rollout order, rollback artifact, forward-fix boundary, and downgrade prohibition |
| Operations ownership | Primary/backup on-call roles, escalation contacts, severity matrix, support hours, and customer communications |
| Monitoring platform | Approved metrics/log/audit destinations, access controls, retention, alert routing, and incident evidence store |

## Procedure specifications

The following are documentation acceptance specifications only; no operation
or validation was run:

| ID | Expected evidence | Status |
| --- | --- | --- |
| OPS-HEALTH-01 | Liveness and dependency readiness are distinct; required dependency loss safely removes or disables affected service | NOT_RUN |
| OPS-METRICS-02 | Metrics have bounded labels and exclude tenant/user/source identifiers and row/query data | NOT_RUN |
| OPS-LOG-AUDIT-03 | Log and audit flows are distinct, access-controlled, retained per policy, and contain no secrets or source values | NOT_RUN |
| OPS-ALERT-04 | Each approved alert has an owner, severity, threshold, route, escalation, and recovery evidence | NOT_RUN |
| OPS-RECOVERY-05 | Approved synthetic restore/rollback rehearsal meets owner-defined RPO/RTO and integrity checks | NOT_RUN |
| OPS-INCIDENT-06 | Tabletop response covers containment, evidence preservation, communication, recovery, and closure for each incident class | NOT_RUN |

No tests, builds, benchmarks, live sources, or deployments are part of this
proposal. Production implementation and any operational exercise require
separate scope, owner decisions, exact-revision review, and authorization.
