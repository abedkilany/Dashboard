# W07 metadata backup, restore and recovery plan

**Task:** `P08-T04-L01` (20 points), W07 Issue #82.  
**Status:** proposed decision and procedure outline only. There is **no
established production backup, restore, or recovery procedure**. All procedures
and specifications in this document are **NOT_RUN**. This is not a recovery
test, deployment runbook, approved RPO/RTO, retention policy, or production
readiness claim.

## Repository evidence and protected data

The current evidence describes metadata schema and local synthetic setup, not
a deployed service:

- [`docs/POSTGRES-METADATA.md`](../POSTGRES-METADATA.md) describes PostgreSQL
  metadata migrations, tenant RLS, roles, and the separation from customer
  sources and any future analytical store.
- `migrations/versions/0001_tenant_audit_metadata.py` creates the tenant
  registry and audit events; `0002_dashboard_layouts.py` creates dashboard
  current pointers and immutable versioned layout rows.
- [`db/roles.sql`](../../db/roles.sql) declares non-login
  `dashboard_migrator` and `dashboard_app` roles. Runtime app rights are
  narrower than migration rights. Migration connection setup uses
  `DASHBOARD_DATABASE_URL` through an external secret mechanism.
- [`docs/containers/DEV-STACK.md`](../containers/DEV-STACK.md) and
  `docker-compose.yml` describe a synthetic local PostgreSQL volume and
  file-backed bootstrap secret. The API receives no database URL and does not
  connect to Postgres; Compose does not apply migrations. The volume has no
  backup/restore procedure.
- [`docs/deployment/W07-DEPLOYMENT-ARCHITECTURE.md`](../deployment/W07-DEPLOYMENT-ARCHITECTURE.md)
  records that production targets, identity, metadata wiring, analytics
  placement, and operator ownership remain unverified.

### Data inventory and backup boundary

| Data | Current authority / location | Proposed protection boundary | Unknowns |
|---|---|---|---|
| Tenant registry | PostgreSQL metadata schema | Back up with metadata database and migration state; restore only into an isolated authorized target. | Production tenant onboarding and database location are not wired. |
| Audit events | PostgreSQL metadata table, append-only by app-role grants | Include in protected metadata backup; separately decide immutable offsite retention/export so restoring an older snapshot cannot silently erase later security events. | No production audit writer, durable event export, retention, immutability or restore reconciliation. |
| Dashboard heads and layout revisions | PostgreSQL metadata schema; layout revisions are immutable at application-role boundary | Back up with the same metadata consistency point. Preserve revision history and tenant isolation. | Production DB connection is absent; current schema does not include source/mapping lifecycle tables. |
| Alembic migration ledger | Separate `dashboard_migrations` schema | Capture with database backup or retain an independently recorded migration-head inventory tied to backup metadata. Restore schema and ledger consistently. | No production migration runner or migration timing/rollback policy. |
| Source configuration and credentials | Source configs are protocol-level; opaque references point outside application metadata. Raw secret belongs in an external secret provider. | Back up encrypted configuration/reference state according to tenant retention. Protect secret-store backup and keys under the provider's independent policy; do not include plaintext secret material in application backup. | No durable source configuration repository, secret provider, revocation store or production binding; W02-DEBT-01 OPEN. |
| Customer source rows | Customer-managed source systems | Dashboard has read-only access and does not own or back up these systems. Source recovery remains the source owner's responsibility. | No customer data or source connection is present. |
| Analytical data and sync checkpoints | Separate engine-neutral contracts only; engine not selected | After engine approval, define backup of analytical data, catalog/metadata, checkpoints, lineage, and the consistency relationship with platform metadata. | No analytics engine, storage adapter, checkpoint store, location, recovery tool or retention decision. |
| Deployment configuration and package evidence | Repository manifests and future deployment configuration | Preserve exact application SHA, migration heads, image/package digests, sanitized configuration references, and operator decisions with the backup record. Never store secrets in evidence. | No production package/deployment or configuration archive policy exists. |

## Decisions required before setting recovery targets

No numerical RPO, RTO, backup interval, retention duration, or service
availability target is approved in the reviewed repository evidence. Assign
the following decisions before scheduling production backups:

| Decision | Accountable role | Required inputs / decision record | Current state |
|---|---|---|---|
| Business impact and permitted data loss/outage; select RPO and RTO per service/data class | Product owner with lead and operations owner | Tenant and audit criticality, acceptable stale/unavailable behavior, contractual or regulatory needs, dependency recovery times | **Unassigned operations owner; no targets** |
| Backup method, frequency, PITR/WAL coverage, encryption, destination and restore environment | Named PostgreSQL/DBA operator, appointed by manager | Provider/hosting target, DB version, size/change rate, key ownership, network/residency, restore isolation, monitoring | **No production method selected** |
| Retention, deletion, legal hold, immutability and offsite copies | Owner, privacy/security and operations roles | Tenant deletion obligations, audit retention, recovery window, jurisdiction, key lifecycle and access review | **No policy** |
| Migration ownership and schema recovery/forward-fix policy | Backend/migration owner with DBA | Alembic head compatibility, app version rollback compatibility, backups before upgrades, restore cutover and verification | **No production procedure** |
| Analytics data/checkpoint recovery and cross-store consistency | Owner after engine selection, analytics operator and backend owner | Chosen engine, authoritative checkpoint, data-to-checkpoint atomicity, lineage and cross-store snapshot/reconciliation strategy | **Blocked on engine decision** |
| Recovery authorization, access, communications and incident command | Manager assigns incident/on-call owner; security reviews privileged access | Emergency identities, approval path, operator separation, incident record, tenant notification and post-restore access review | **Owner not named** |

RPO describes the maximum acceptable point-in-time data loss; RTO describes
the maximum acceptable time to restore service. Select separate values for
metadata, audit, synchronized analytics and background-job/checkpoint state
only after their criticality and shared dependencies are known. RPO/RTO must
be measurable and tied to an owner-approved target environment. Do not infer
them from the proposed performance budgets or from the local Compose stack.

## Proposed backup procedure outline — NOT_RUN

The following is an architecture outline for a future reviewed operator
procedure, not executable instructions or a configured schedule:

1. **Authorize and scope:** identify target environment, tenant/data class,
   maintenance window, operator, approved backup identity, change ticket and
   exact application/migration revision. Confirm target is not the synthetic
   development volume and that no unapproved source/customer data is copied.
2. **Prepare consistent recovery point:** choose a database-native consistent
   snapshot or base backup plus required WAL/PITR stream after the PostgreSQL
   hosting/version decision. Record database identity, snapshot time, migration
   revision, application revision, encryption/key version, scope, and backup
   verification result. Coordinate a cross-system consistency barrier if
   analytics/checkpoints are introduced.
3. **Protect backup material:** encrypt at rest and in transit using approved
   key management; restrict create/read/restore/delete roles separately; store
   copies in a failure domain separate from the primary; apply approved
   immutability and retention controls. Never put secrets, connection URLs,
   source rows, raw dumps, or private schema details in Git, CI artifacts, or
   issue reports.
4. **Record the recovery manifest:** store safe metadata only: opaque backup ID,
   environment, database major version, snapshot/LSN or provider recovery
   point, migration head, application/image digest, encryption key reference,
   retention expiry, operator, authorization record, and verification status.
   Keep access-controlled backup contents outside the repository.
5. **Verify job outcome:** use provider/database integrity signals and an
   isolated restore rehearsal according to the approved procedure. A
   successful backup API response alone is not restore evidence. If backup
   integrity, WAL continuity, key availability or manifest binding is unknown,
   mark the recovery point unusable and page the named operator.

Backup cadence, storage class, transfer route, encryption algorithm, key
rotation, number of copies and retention period all remain **TBD** and require
owner/operator decision. No command, provider, schedule or backup tool is
selected here.

## Proposed restore and recovery procedure outline — NOT_RUN

1. **Declare and authorize recovery:** incident lead records affected data,
   tenant scope, failure mode, target point, approvals and estimated impact.
   Fence the affected service from writes or fail closed while recovery is in
   progress; prevent concurrent workers from replaying stale jobs.
2. **Choose a validated recovery point:** select the newest usable backup and
   continuous-log point satisfying the approved target. Confirm the backup
   manifest, integrity, encryption-key availability, PostgreSQL major-version
   compatibility and migration/application compatibility before restore.
3. **Restore to isolation first:** restore into a clean, access-restricted
   recovery environment, not over the failed primary. Use dedicated restore
   credentials, prevent customer-facing traffic and source connections, and
   avoid copying credentials into logs or operator shells. Rotate or revoke
   exposed credentials separately if compromise is suspected.
4. **Reconcile schema and application version:** verify Alembic ledger and
   target schema. Prefer a reviewed forward migration or a restore to a
   compatible application/migration pair. Never use the repository's destructive
   downgrade as a production rollback. The downgrade for `0001_tenant_audit`
   drops the entire `dashboard_metadata` schema and all rows; `0002` drops its
   dashboard tables. Both downgrade paths are development-only and have not
   been executed here.
5. **Validate protected state:** perform the evidence plan below using
   synthetic/approved data and owner-authorized procedures. Do not expose
   tenant data during validation. Reconcile audit events newer than the
   restored point from an independent authoritative log if such a log is
   configured; the current repository does not provide one.
6. **Cut over deliberately:** obtain the incident/owner go decision, update
   service endpoints/secrets through approved deployment configuration, enable
   traffic in a controlled sequence, monitor error and audit signals, and
   retain the failed source image/backup until the incident owner authorizes
   disposal. No automatic promotion is implied.
7. **Close and review:** record actual recovery point, elapsed recovery time,
   data-loss window, validation evidence, deviations, and follow-up actions.
   Compare measured RPO/RTO only with previously approved targets; otherwise
   report both as observed values without claiming target compliance.

If only dashboard metadata is restored while an analytics store is later added,
do not claim consistent service until its data, lineage, sync checkpoints,
semantic revisions and freshness are reconciled to compatible source/dataset
revisions. A missing or stale checkpoint must be shown as stale/unavailable;
never silently advance freshness or substitute another engine.

## Restore validation plan — specification only, NOT_RUN

Before production approval, author and independently review a restore exercise
that covers these behaviors in an isolated, authorized environment:

| Validation area | Proposed evidence | Current status |
|---|---|---|
| Backup integrity and point selection | Verify manifest, checksum/provider integrity, key reference and continuous recovery-log coverage; show an intentionally unusable/incomplete point is rejected. | No backup system; **NOT_RUN** |
| Schema and migration consistency | Restored database and migration ledger agree; migration head is compatible with the restored app/package revision; forward migration path is reviewed. | No production migration runner; **NOT_RUN** |
| Tenant isolation and privileges | Required runtime/migrator roles remain separate; missing tenant context denies access; same-tenant reads work only under the trusted context; cross-tenant access is denied after restore. | Authored synthetic cases exist for migration/RLS; restore-specific cases not executed; **NOT_RUN** |
| Audit continuity | Audit rows are preserved, app role cannot update/delete/truncate them, and post-backup security events are reconciled from a separately retained source if configured. | Table grants are source-defined; no independent audit archive or restore rehearsal; **NOT_RUN** |
| Dashboard state | Dashboard head matches an existing immutable revision; revision history and expected-version behavior are preserved; corrupted/inconsistent pointer is detected safely. | Authored synthetic migration/layout cases; **NOT_RUN** |
| Runtime readiness and dependency wiring | API readiness checks required persistent dependencies, not process liveness alone; startup and ongoing dependency failures fail safely. | Current health endpoint is liveness only and API has no metadata DB connection; **NOT_RUN** |
| Recovery objective and cutover | Record selected recovery point, data loss window, restore duration, operator steps and observed deviations, then compare with approved RPO/RTO. | No RPO/RTO or operator; **NOT_RUN** |
| Analytics and sync recovery | Restore data, catalog and checkpoint as one validated state; replay idempotently; preserve lineage and freshness; detect gaps or stale source revisions. | Engine/checkpoint persistence not selected; **NOT_RUN** |

Tests in `tests/test_metadata_migrations.py` are authored for synthetic,
isolated PostgreSQL migration/RLS/dashboard behaviors and remain `NOT_RUN`.
They are not a backup/restore test. This plan adds no test code and does not
authorize execution or database/container operations.

## Retention, upgrades and rollback boundaries

- Define backup retention by data class and jurisdiction before production
  storage. Include expiry/deletion verification, immutable legal-hold rules,
  separation of duties, access logging, encryption-key lifecycle, offsite copy
  protection, and secure disposal. Do not put plaintext credentials in
  backups; secret provider backup and key restore require their own reviewed
  procedure.
- Preserve audit events as append-only application records. A database restore
  can rewind that table; production needs an approved, independently protected
  audit retention/reconciliation strategy before treating it as a complete
  security ledger.
- Before every schema upgrade, record the exact app image/source revision,
  migration head, backup recovery point, and compatibility/rollback decision.
  Apply reviewed forward migrations under the dedicated migration identity.
  Application rollback is allowed only to a version compatible with the
  current schema; schema downgrade is not assumed safe.
- Keep source-system recovery with the customer/source owner. Keep future
  analytics-store backup and exit procedures tied to the engine decision and
  its data/checkpoint consistency contract.

**Known destructive risk:** [`docs/POSTGRES-METADATA.md`](../POSTGRES-METADATA.md)
explicitly warns that the `0001_tenant_audit` downgrade drops all of
`dashboard_metadata`. The isolated migration test fixture permits schema reset
only for a disposable `dashboard_test_<name>` database with explicit opt-in.
Neither capability is a production rollback procedure; no migration or reset
was performed for this assignment.

## Readiness blockers and required assignments

| Blocker | Accountable role needed | Closure evidence |
|---|---|---|
| No named operator owns database backup, restore, retention or incident response. | Manager appoints a named PostgreSQL/operations operator and incident commander. | Accepted responsibility, access boundaries, escalation route, and reviewed procedure for each target environment. |
| RPO/RTO, retention, recovery scope and data location have not been decided. | Owner decides business targets/residency; product and operations roles propose service-specific values. | Explicitly approved targets and retention/deletion record with rationale and impact. |
| Production API does not connect to PostgreSQL; current health is process liveness. | Backend/deployment owner after production auth and runtime composition. | Reviewed DB configuration, migrations, dependency-aware readiness, and failure/recovery evidence. |
| No durable source configuration and audit composition. | `progress_dashboard` primary for W02-DEBT-01; manager assigns a human implementation owner. | W02-DEBT-01 closure evidence and audit retention path before source operation. |
| SQL Server driver/TLS/target support remains open. | `acceptance_readiness` primary with `integration_foundation` support for W02-DEBT-02. | Exact driver/version/license/platform and authorized target compatibility evidence. |
| Provider cancellation/native-call recovery is incomplete. | `integration_foundation` primary; `acceptance_readiness` owns native cleanup evidence for W02-DEBT-03. | Reviewed cap hierarchy and bounded cleanup/recovery evidence; target-driver evidence where needed. |
| Metadata grants and row policy are not uniformly revalidated. | `progress_dashboard` policy primary; `integration_foundation` for W02-DEBT-04 discovery alignment. | Reviewed current grant/revocation and row-policy evidence before live metadata access. |
| Analytics backup and cross-store reconciliation cannot be designed precisely. | Owner for engine choice; subsequent analytics and operations owners. | Owner-approved engine plus data/checkpoint lineage, backup/restore, migration and exit plan. |

All four inherited W02 debts remain **OPEN**. This document does not close,
reassign, or duplicate-credit them. Operations/accountability is not a
production process until named owners and target environments exist.

## Execution state and next review

This document is an architecture and operational decision plan only. Backup,
restore, migration, recovery, validation, retention and incident procedures
are **NOT_RUN**. No tests/discovery, builds, lint, typecheck, CI, benchmark,
database/container operation, deployment, live connection or customer data
was used. No production backup, restore, recovery objective or operator is
claimed. Manager review at an exact integration SHA is required; leaf credit
and owner acceptance remain separate.
