# W07 packaging, deployment and operations evidence specification

**Task:** `P08-T05-L01` (20 points), W07 Issue #82.  
**Status:** integration specification and evidence requirements only.  
**Execution:** all cases and procedures below are **NOT_RUN**.  
**Support:** no production or platform support claim is made by this document.

This document ties the reviewed W07 package, deployment, and operations
proposals to the evidence required before implementation review or any support
claim. It is a traceability and test-planning artifact, not an operational
procedure. Detailed proposals remain in the referenced contracts; their
contents are not repeated here. No commands are provided for executing
migrations, builds, deployment, monitoring, backup, restore, or incident
response.

## Scope and evidence states

Keep these states separate in reports and release records:

1. **Source definition:** a manifest, contract, or procedure is present and
   reviewed at an exact source SHA.
2. **Authored specification:** a behavior or owner-evidence requirement is
   defined with an identifier and expected evidence.
3. **Executed evidence:** an owner-authorized test, build, inspection, restore
   rehearsal, deployment, or tabletop produced a dated result for the exact
   target and revision.
4. **External owner approval:** a named, accountable owner accepted a license,
   support, service, recovery, or operational decision.

Authored specification never implies execution or approval. For the current
W07 deliverables, source definitions and proposals exist, while builds,
validation, migrations, backup/restore exercises, monitoring exercises,
deployments, live connections, and customer-data use remain **NOT_RUN** or
**NOT_PERFORMED**. The source baseline is synthetic-only. An exact SHA or
passed source review does not change that state.

## Traceability inputs

Use these files as the source contracts for detailed boundaries:

| Area | Source evidence | Current limit |
|---|---|---|
| Python dependencies and Linux package inputs | `packaging/backend/dependencies.toml`, `packaging/backend/licenses.toml`, `packaging/backend/container.toml`, `Dockerfile`, `pyproject.toml`, `uv.lock` | Lock records package versions and hashes; license metadata is not legal approval. Linux container is defined but not built. Windows backend service host is unselected. |
| Flutter deployment configuration | `apps/dashboard/deployment/client-environments.yaml`, `packaging/windows/package.yaml`, `apps/dashboard/pubspec.lock` | Proposed client environment contract and Windows artifact are not built or runtime-wired. |
| Runtime support boundaries | `packaging/deployment/backend-runtime.toml`, `docs/deployment/W07-DEPLOYMENT-ARCHITECTURE.md`, `docs/architecture/W07-INTEGRATION-CONTRACTS.md` | Production identity, networks, TLS, secret provider, service composition, and deployment support remain unconfigured/unverified. No analytics engine is selected. |
| Metadata and migration roles | `docs/POSTGRES-METADATA.md`, `db/roles.sql`, `migrations/` | Schema/role source exists; API has no runtime database connection in the development stack. Compose does not apply migrations. |
| Backup, restore and recovery | `docs/operations/W07-BACKUP-RESTORE-RECOVERY.md` | Proposed procedure only; no production backup system, approved RPO/RTO, or restore rehearsal. |
| Upgrade and rollback | `docs/operations/W07-UPGRADE-ROLLBACK-OPERATIONS.md` | Proposed sequencing only; no production compatibility window or rollback rehearsal. Alembic downgrade is destructive. |
| Monitoring and incident response | `docs/operations/W07-MONITORING-INCIDENT-RESPONSE.md`, `docs/security/W07-SECURITY-QUALITY-CLOSURE.md` | Proposed metrics, alerts, and incident flows only; production sinks, thresholds, and operators are unassigned. |

The only documented runnable deployment target is the synthetic Docker Compose
development stack on Linux/amd64. It binds ports to loopback, stores synthetic
state in a named volume, gates initial API startup on PostgreSQL `pg_isready`,
and probes API process liveness. It does not provide production database
readiness, durable audit, backup, restore, production secret resolution, or
incident operations. The architecture's on-premises, cloud, and hybrid rows
are goals with prerequisites, not supported deployment claims.

## Required behavior and evidence specifications

Every ID below is a required specification. `NOT_RUN` means no execution
evidence is available. Specs that require an external operator or target
environment cannot pass from source inspection alone.

| ID | Scope and expected result | Required evidence and owner | Current status |
|---|---|---|---|
| `W07-PKG-LOCK-01` | Runtime installation consumes the exact reviewed `pyproject.toml`/`uv.lock` pair in frozen mode. The recorded lock SHA and package count match the artifact's build inputs; no floating transitive dependency is introduced. | Owner-authorized isolated build record containing source SHA, lock SHA-256, tool/runtime versions, image digest and reproducible artifact identity; backend packaging owner reviews. | Definition present; build NOT_RUN. |
| `W07-PKG-LICENSE-02` | License metadata inventory covers every direct/transitive lock row at the exact locked version. Unknown and conflicting fields stay explicitly unresolved; reported free-text license is not represented as a verified SPDX expression. | Exact-lock inventory plus current release/source license texts, required notice/attribution bundle, selected SPDX/SBOM output, and written disposition for every unknown/conflict. Distribution/legal reviewer, to be assigned by W07 manager, approves before redistribution. | PyPI metadata inventory exists for 31 rows; legal review, notices and SPDX/SBOM OPEN; no clearance. |
| `W07-REL-IDENTITY-03` | Every proposed release is bound to immutable application commit, backend image/package digest, lock hash, runtime/OS/architecture, config schema/revision, migration head, and approval/change record. Mutable tags alone are not release identity. | Signed or otherwise access-controlled release manifest and verified build provenance from selected runner, reviewed by release/deployment owner. | Release record schema is proposed; no artifact or signing evidence. |
| `W07-CONFIG-FAIL-CLOSED-04` | Missing, invalid, unsupported, or unauthorized production configuration leaves the service/client unavailable; it does not select synthetic mode, another environment, tenant, source or engine implicitly. No client tenant authority or secret value is serialized or bundled. | Focused synthetic specs for missing/invalid environment, absent trusted identity/provider, no tenant/secrets in requests/package, TLS endpoint policy, and no implicit fallback; API/client owners review. | Fail-closed contract is source-defined; focused integration execution NOT_RUN; production wiring absent. |
| `W07-ENV-BOUNDARY-05` | Support status is explicit per on-premises, cloud, and hybrid target. A support claim is permitted only for the exact tested OS/architecture, identity, network, secret, metadata, TLS, configuration and operational profile. | Named customer/deployment environment owner supplies a target matrix and approved requirements; build/integration evidence and external platform prerequisites are reviewed for each target. | All three remain goals/not established; no target owner evidence. |
| `W07-NETWORK-TLS-06` | Only approved ingress and service-to-service routes are enabled. TLS certificate/hostname validation, secret-store/source endpoints, egress restrictions, certificate renewal and private trust are explicit per environment. | Operator-approved network diagram/rules, certificate/trust configuration, service identity and authorized synthetic connectivity/security evidence. | Requirements documented; no production endpoint/rules/certificates or connection evidence. |
| `W07-MIGRATION-ROLE-07` | Migrations are ordered and run only under the separate least-privilege migration identity; application runtime identity cannot perform DDL. API is not promoted to a schema it cannot use. | Reviewed migration/version compatibility record, role/privilege evidence, authorized isolated migration specification covering current schema, upgrade and safe failure behavior; DBA/migration owner signs off. | Source enforces migration login posture and lists revisions; production runner/policy absent; migration specs NOT_RUN. |
| `W07-UPGRADE-CANARY-08` | Release/configuration identity, maintenance window, current/target schema, mixed-version compatibility, stop conditions, canary and operator decision are recorded. Canary is expanded only after dependency readiness and owner-approved acceptance criteria pass. | Compatibility matrix by app/schema version; approved canary plan and maintenance record; target-specific readiness, tenant-safety, log/audit and alert evidence. Deployment operator and backend owner are required. | Proposed sequence exists; no supported compatibility window, canary mechanism or execution. |
| `W07-ROLLBACK-LIMIT-09` | Application rollback occurs only when previous code is compatible with current schema/data. Database rollback uses a reviewed forward fix or approved isolated restore plan; Alembic downgrade is never treated as safe production rollback. | Exact release/schema compatibility record; owner-approved restore/forward-fix choice; synthetic failure/abort and recovery evidence in an isolated target. DBA and incident authority approve. | Destructive downgrade boundary documented; no production rollback or recovery rehearsal. |
| `W07-BACKUP-RESTORE-10` | Metadata and migration ledger recover to a consistent, isolated target; backup integrity, key availability, tenant isolation, audit continuity, dashboard revision history and application/schema compatibility are verified before cutover. | Owner-approved backup frequency, retention, encryption/key ownership, target, RPO/RTO and restore drill. Evidence includes exact backup/recovery point, elapsed time, data-loss interval, integrity checks, operator and approval record. PostgreSQL/operations owner must be named. | Proposal only; no backup system, targets or restore evidence. |
| `W07-READINESS-MONITOR-11` | Process liveness and dependency readiness are distinct. Loss of required identity, metadata, secret, or other required dependency prevents affected work from appearing healthy. Metrics/alerts are bounded and avoid sensitive/high-cardinality tenant, source, user or query data. | Authorized synthetic fault-boundary evidence, defined metrics/thresholds, alert owner/route and delivery records, plus operator review of readiness semantics. | Current health is process liveness; development DB startup check only. Production readiness/metrics/alerts NOT_RUN. |
| `W07-LOG-AUDIT-12` | Operational logs and durable security audit are separate, protected, correlated and retained under an approved policy; they exclude secrets, tokens, SQL parameters, row values and connection strings. Audit-required actions fail closed when required durable audit persistence fails. | Sanitized synthetic examples, access/retention configuration and audit-store transaction evidence; security and operations owners approve. | Request ID and audit schema/source exist; production audit persistence, log sink and policy absent. |
| `W07-INCIDENT-13` | Incident handling covers severity, containment, evidence preservation, communication, credential revocation, restore/cutover decision, customer notification where required, and post-incident review. | Named incident commander/on-call and escalation contacts, environment-specific runbook and approved tabletop record; security and service owner review. | Proposal only; operator/incident owner, response times and exercise evidence absent. |
| `W07-ENGINE-NONCLAIM-14` | No analytical engine is selected or silently substituted by deployment config, package manifests, recovery plans, or tests. | Review exact config and architecture decision state; any later engine selection requires an owner-approved ADR and corresponding support/recovery evidence. | No engine selected; preserved as an explicit non-claim. |

## External owner evidence and decision gates

The following approvals/evidence are outside repository source and must remain
explicitly pending until named:

- **Distribution/legal:** lock-version license review, source license text
  review for unknown/conflicting rows, bundled native component obligations,
  notice/attribution package, SPDX/SBOM format, and redistribution disposition.
- **Release/deployment operator:** supported platform and artifact signing or
  provenance policy, immutable release record, target configuration, network
  and TLS policy, identity and secret-provider composition, production
  readiness criteria, upgrade window and canary stop conditions.
- **PostgreSQL/operations operator:** migration ownership, PostgreSQL target
  version/service, role provisioning, backup method/frequency/retention,
  encryption/key access, isolated restore procedure, data residency, and
  restore exercise.
- **Owner/product/operations:** service-specific RPO/RTO, retention/deletion,
  availability and support commitments, incident communication, on-call
  coverage, and data residency requirements.
- **Security/incident authority:** log/audit access and retention, alert routes,
  severity model, credential revocation and incident-response tabletop.
- **Analytical platform owner:** if later selected, engine/version, data and
  checkpoint consistency, backup/restore/exit design, licensing and target
  compatibility. No such selection is implied by these specs.

No owner silence, test authorization, manager review, artifact hash, or
synthetic result substitutes for these decisions. Any change to an approved
scope, support model, data location, licensing or engine decision requires its
documented owner/lead gate before implementation or a support claim.

## Execution and acceptance record

Current record for this specification:

- Source/specification status: authored for review at one exact commit.
- Package/build/test/migration/deployment/backup/restore/monitoring/incident
  execution: **NOT_RUN**.
- External support, license, RPO/RTO and operational approvals: **OPEN**.
- Live customer/source data or credentials: **NOT_USED**.
- Analytics engine: **NOT_SELECTED**.

When a later owner-authorized run is available, record each case ID, exact
source SHA, selected profile, target OS/architecture and service versions,
operator/approval, tool versions, sanitized evidence link, measured result,
deviation and final status separately. Preserve NOT_RUN for any case not
executed; do not infer coverage from a build, a green liveness endpoint,
source inspection, or another environment's result.
