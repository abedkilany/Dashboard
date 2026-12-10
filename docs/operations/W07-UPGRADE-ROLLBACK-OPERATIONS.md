# Backend upgrade, rollback and recovery operations

**Status:** proposed operator procedure; no production procedure is currently
implemented or validated. This document establishes decision gates and an
evidence checklist. It does not authorize database, deployment, recovery, or
customer-data operations. See [PostgreSQL metadata baseline](../POSTGRES-METADATA.md),
[synthetic development stack](../containers/DEV-STACK.md), and the
[deployment architecture](../deployment/W07-DEPLOYMENT-ARCHITECTURE.md) for
implemented boundaries and deployment prerequisites.

## Evidence boundary

The repository currently defines a synthetic Linux/amd64 Docker Compose
development stack, pinned Python and uv images, a frozen Python lock, a local
PostgreSQL volume, and ordered Alembic source revisions. Compose does not wire
the API to PostgreSQL or run migrations; its database health gate checks only
that PostgreSQL accepts connections. The API health route is process liveness.
These source definitions are not production install, readiness, upgrade,
backup, restore, or rollback evidence. All operational steps below are
proposals until an operator, supported environment, and authorized evidence
are assigned.

## Release and configuration identity

Every proposed installation should be tied to an immutable release record
containing at least:

- application source commit and immutable backend artifact/image digest;
- exact Python dependency lock identity and digest;
- target OS, architecture, Python runtime, PostgreSQL server version, and
  supported API/schema compatibility window;
- configuration schema/version and non-secret configuration revision;
- the currently installed metadata schema revision and the target revision;
- named deployment operator, database operator, approver, change window, and
  recovery owner.

Do not promote a mutable tag or an unreviewed lockfile. Store secret values
only in the environment's approved secret service; identify them by reference
and version. Keep environment-specific values separate between development,
staging, and production. Configuration must not select an arbitrary tenant or
source. The production identity, TLS, secret provider, configuration delivery,
and credential rotation mechanisms are not established in the current dev
stack.

Before production packaging, the operator must record and review the target
environment support decision. The existing pinned Linux/amd64 container is a
development artifact. On-premises, cloud, and hybrid deployment support remain
unverified; Windows service packaging is not defined by the current backend
container.

## Pre-change decision gate

Do not schedule a production change until the named operator has documented
all of the following:

1. Affected application/API and PostgreSQL versions, schema revision, source
   compatibility range, tenant scope, expected outage, and approved change
   window.
2. A tested backup/restore path for platform metadata, including backup
   consistency, encryption/key access, retention, restore destination, and
   evidence from a recent restore rehearsal. Record owner-approved RPO and
   RTO; these values are not defined in the repository.
3. A migration plan showing each ordered schema revision, its locking and
   runtime impact, compatibility with currently deployed API versions, and a
   forward-fix approach. The present revisions are `0001_tenant_audit` then
   `0002_dashboard_layouts`; migration execution is a separate DBA action
   using the non-superuser `dashboard_migrator` identity, not the API role.
4. A maintenance/canary sequence, tenant-safe synthetic verification plan,
   stop conditions, operator communications, monitoring/alert owner, and a
   named decision-maker for abort and recovery.
5. Confirmation that secrets, database TLS, private network routes, audit/log
   access and required runtime identities are configured by reviewed
   environment-specific mechanisms.

If any gate is missing, defer the change. Do not infer readiness from a green
process-liveness check or a successful database socket check.

## Proposed install and migration sequence

1. Select the approved immutable artifact and its configuration revision.
   Record source SHA, image digest, lock digest, current/target schema
   revision, target platform, and approvals in the change record.
2. Confirm the deployment and database operators, maintenance window, current
   health/alert state, restore point, and rollback decision authority.
   Application writes should be quiesced or otherwise controlled according
   to an environment-approved consistency plan before any incompatible schema
   transition.
3. Verify the restore point and recovery route before applying a migration.
   A backup is not a recovery plan until its restore has been rehearsed and
   its target is isolated from the source environment.
4. Apply reviewed migrations in order with the dedicated migration identity.
   Record the migration revision before and after the change. Never run schema
   changes through the application role, an admin/superuser login, or an
   unreviewed deployment startup hook.
5. Confirm schema/API compatibility from the reviewed compatibility matrix.
   The repository does not establish a supported mixed-version window or
   migration locking budget; these must be decided before using a rolling
   upgrade.
6. Start or update one approved canary instance, verify its readiness against
   required dependencies (once a real readiness probe exists), inspect
   sanitized logs/metrics/audit evidence, and enforce the approved stop
   conditions. Only then may the named operator continue the remaining
   instances.
7. Close the maintenance window only after the operator confirms service
   readiness, migration state, tenant isolation, audit/log delivery, alerts,
   and recovery point. Record unresolved issues and the decision to continue,
   hold, or recover.

The current Compose stack does not implement this sequence: it does not wire
the API database URL, run a migration job, provide dependency readiness, or
perform a canary. Its startup ordering covers only the synthetic local DB
healthcheck.

## Compatibility and rollout policy

Maintain a release-by-schema compatibility table before each upgrade. It must
state which API releases can read and write each schema revision, whether
concurrent old/new API instances are safe, and which migration steps are
expand-only versus contract/destructive. No compatibility window or canary
mechanism is currently established.

Prefer a reviewed expand, deploy, migrate/use, then contract sequence only when
the schema change is proven backward-compatible and the exact rollback path is
documented. Keep destructive column/table removal out of the same release
that begins using the replacement. If compatibility cannot be shown, use an
approved maintenance window with writes stopped and a restore-based recovery
plan rather than assuming an application-only rollback is safe.

## Rollback limits and recovery

Application rollback is permissible only if the previous application version
is compatible with the schema revision and data written after the upgrade.
An image revert alone cannot reverse a schema or data change. Do not run an
Alembic downgrade against durable or production metadata as a normal rollback:
`0001_tenant_audit` drops the complete `dashboard_metadata` schema and its
rows; `0002_dashboard_layouts` drops the dashboard tables it introduced. The
documented downgrade boundary is disposable development data only
([PostgreSQL metadata baseline](../POSTGRES-METADATA.md)).

If a migration or canary fails:

1. Stop rollout and preserve sanitized logs, migration identity, timestamps,
   request correlation IDs, alert context, and the change record. Do not copy
   secret values or customer rows into tickets or artifacts.
2. Have the named incident/recovery authority choose among a compatible
   application revert, a forward fix, or restore to a separately controlled
   database. Do not select a path solely because it is faster.
3. Before restore, record the target backup, expected data-loss interval,
   tenant impact, RPO/RTO decision, destination isolation, and the authority
   approving the recovery. Reconcile writes made after the selected backup
   using an approved procedure; none is currently defined.
4. Verify restored metadata and application/schema compatibility before
   reconnecting service traffic. Preserve the failed environment until the
   incident owner approves disposal and evidence retention.
5. Document outcome, data integrity, customer/operator communications,
   follow-up actions, and whether credentials, certificates, or access grants
   need rotation or revocation.

These are proposed controls, not an implemented recovery system. Backup
automation, restore drills, point-in-time recovery, reconciliation after
restore, and RPO/RTO targets remain unresolved.

## Operational monitoring and incident gates

Before production use, define service and database health signals, readiness
behavior, error and latency thresholds, saturation and storage alerts, audit
delivery monitoring, log retention/access, on-call coverage, escalation
contacts, incident severity, credential revocation, evidence preservation,
and post-incident review. Keep audit records separate from ordinary
operational logs and redact credentials, query values and source data.

Current source provides a process liveness route, a PostgreSQL `pg_isready`
development healthcheck and request IDs. It does not provide production
metrics, log aggregation, alert routing, a dependency readiness probe,
durable application audit composition, or an incident response service.
Security review explicitly leaves the production log pipeline, durable audit
repository, and incident/revocation process unresolved. Assign an accountable
operator before making service or recovery commitments.

## Open operator decisions

- Supported production OS, architecture, PostgreSQL version and hosting mode.
- Named service, database, security, backup, incident, and change-approval
  operators.
- Backup frequency, retention, encryption keys, offsite policy, restore
  destination, restore-test interval, RPO, and RTO.
- Migration maintenance policy, lock/downtime budget, compatibility windows,
  canary health gates, and forward-fix/restore decision authority.
- Production readiness criteria, alert thresholds, log/audit retention and
  access, on-call coverage, incident severity and notification path.
- Evidence location, retention, approval records, and customer communication
  responsibilities for a recovery event.

No tests, migration, database operation, backup, restore, deployment, or live
connection was performed in authoring this proposal. Those actions require
separate owner authorization and a target-specific run plan.
