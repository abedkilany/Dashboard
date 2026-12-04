# Security, deployment, and quality boundaries

**Status: proposed architecture guidance; lead/owner review required.** This document does not claim that the controls below are implemented or verified. It applies the owner-governed rules in [Operating Rules](../OPERATING-RULES.md), especially synthetic-only data, read-only source access, fail-closed tenant authorization, and owner-only test execution.

## Security objectives and trust boundaries

Protect customer source systems, source credentials, tenant data, KPI definitions, platform metadata, audit records, and availability. Treat the public repository and every value supplied by a customer or outside contributor as untrusted. The deployment is a modular application with explicit boundaries between the Flutter client, authenticated API, tenant-scoped application services, connector/query code, platform metadata, customer source databases, and any future analytical store. An analytical engine or store is not selected by this document.

| Boundary | Untrusted input or risk | Required control |
|---|---|---|
| Public repository to build/release | Pull requests, dependency metadata, workflow edits, copied configuration | Never place secrets or customer material in source, issues, logs, fixtures, or artifacts. Review workflow and dependency changes. Do not execute untrusted pull-request code with privileged secrets. Keep deployment credentials unavailable to fork builds. |
| Client to API | Forged tenant IDs, invalid filters, oversized requests, replayed or expired credentials | Authenticate every request; derive tenant and principal from verified identity, never from client-supplied scope alone. Validate type, size, range and allowed operators. Apply request limits and stable error codes without leaking source details. |
| API to tenant data | Cross-tenant object references, confused-deputy queries, unsafe dynamic SQL | Authorize each resource operation using tenant-scoped records. Apply tenant predicates in service and repository layers; use database row-level security where suitable as defense in depth. Fail closed on missing tenant context. Parameterize values and allowlist identifiers/operators. |
| Connector to customer source | Accidental writes, broad scans, expensive or malicious query definitions, credential disclosure | Use dedicated read-only database identities restricted to approved schemas/objects. Enforce statement, row, byte, concurrency and timeout limits; paginate, cancel on disconnect, and apply source-load controls. Do not grant DDL, DML, admin, or privilege-escalation rights. |
| Application to secrets | Leakage through source, client bundles, logs, crash reports, configuration export or process diagnostics | Keep credentials server-side in an approved secret store or protected deployment secret mechanism. Encrypt in transit and at rest where supported; restrict access by service identity and rotate/revoke credentials. Redact secrets from errors and logs. Never embed secrets in Flutter or commit them. |
| Application to audit/logging | Missing accountability or logs becoming a data leak | Record principal, tenant, action, target, outcome, timestamp, and correlation ID for authentication, authorization, credential lifecycle, query execution and administrative changes. Do not log SQL parameter values, row data, tokens, passwords, or connection strings. Restrict and expire logs under an operator-defined retention policy. |

Threats include credential theft, tenant ID tampering, injection, unsafe query expansion, source exhaustion, replay, dependency compromise, malicious public-repository changes, log disclosure and operator misconfiguration. Controls should use least privilege, explicit authorization, bounded work, safe errors, and auditable administration. Security review must also cover denial-of-service through concurrency, large result sets, expensive aggregations, retries and sync backlog. No claim of certification or complete threat coverage is made.

## Read-only source and SQL contract

- Source access is read-only by construction, not merely by application convention: provision a separate source account with only the required `SELECT` rights and narrowly scoped schema/object grants. Verify grants in an approved environment before a source is enabled.
- Never expose a general-purpose SQL console or accept executable SQL from an ordinary user. Represent user-authored analysis as a typed, validated query definition over approved fields and operators.
- Bind all data values as parameters. Identifiers cannot generally be bound, so map table/column identifiers from approved metadata and quote them using the selected driver's rules. Reject unknown identifiers, unsupported expressions, comments, statement separators, DDL/DML, cross-database references, and unapproved functions.
- Enforce per-query deadline, maximum rows/bytes, page size, concurrent query count, and source connection-pool limits. Require pagination for interactive result sets. Propagate cancellation on client disconnect and fail closed when limits cannot be enforced.
- Apply source-side controls as well as application controls: read-only grants, statement timeout, resource governance where available, and schedule/rate limits. Make source-load impact visible to the administrator. Source capabilities differ; unsupported safety controls must be disclosed before enabling that connector.
- Do not rely on a SQL parser or a read-only transaction as the sole protection. Driver/database permissions and query-builder allowlists remain necessary. Never retry an expensive or ambiguous query without a bounded retry policy.

## Tenant isolation, identity, and audit

Tenant scope is assigned from authenticated server-side identity and checked on every data access, including background jobs, exports, cached results, and synchronization checkpoints. Tenant identifiers in a URL or payload are selectors to validate, not authority. Cache keys, object storage paths, job names, logs and rate limits include a verified tenant scope. Avoid shared mutable state that can carry one tenant's data into another request.

Use deny-by-default authorization with explicit roles and action/object checks. Re-check authorization when queued work runs; revocation must prevent later access. Separate platform-operator privileges from tenant administration, require explicit audited elevation for support access, and expose no cross-tenant browsing by default. Isolation failures return generic errors and emit security events without disclosing whether another tenant's object exists.

Audit records should be append-oriented and access-controlled. Record enough metadata to reconstruct who requested an operation and its result, while keeping source values and secrets out. Define retention, deletion, export, and clock synchronization requirements per deployment before production use; the exact retention period is an owner/operator decision and remains open.

## Secrets and public-repository inputs

This repository is public by explicit project policy. Keep synthetic fixtures exclusively. Exclude real data, credentials, private schemas, customer-specific configuration, and proprietary assets from commits, issue comments, workflow logs, build outputs, and generated reports. Scan/review changes for accidental secrets before publishing; if a credential is exposed, revoke it and follow the incident process rather than relying on history deletion.

All public pull-request content, package metadata, filenames, documentation examples, and generated artifacts are attacker-controlled inputs. Pin and review dependencies using lockfiles and license/security review; do not allow a contributor-controlled workflow change to access deployment credentials or write to protected branches. Use least-privilege, short-lived CI tokens where possible. Workflows that execute tests/builds must remain manual-only and gated by recorded owner authorization for the exact scope and revision, under Operating Rule 6. Static repository inventory/reporting can run only if it does not import or execute application code and exposes safe metadata only.

## Network and SDK limits recorded from preflight

The accepted P01-PRE report records that Flutter and Dart executables were unavailable in the cloud worker and official Flutter download endpoints were blocked there. No SDK installation or new network probe was performed for this document. T03 must use a reproducible approved provisioning route or prepare an authorized hosted fallback, then verify the latest official stable release and pin its exact Flutter revision and bundled Dart version per [SDK Policy](../SDK-POLICY.md). Do not infer a usable SDK baseline from this document.

P01-PRE also records repository metadata showing main unprotected; detailed settings inspection was denied. The Phase 01 evidence says T07 must address manual-only workflow availability and main protection; enforce review policy in the meantime and do not bypass repository protections. These are prior evidence and open operational gaps, not newly probed state. Deployment/network egress should be deny-by-default where feasible, with explicit destinations for identity, source systems, package sources, and update metadata. On-premises operators may need proxies or offline package mirrors; these add patch freshness and supply-chain verification work.

## Deployment boundaries

Deployment goals include on-premises, cloud, and hybrid operation. Support and controls must be verified per target environment; this table describes intended responsibility boundaries, not a current support claim.

| Model | Intended boundary | Operator responsibilities and tradeoffs |
|---|---|---|
| On-premises | API, metadata database, secrets, and optionally analytical components run in the customer's controlled environment; source connections can remain on the private network. | Customer owns host hardening, network segmentation, backups, upgrades, secrets service, monitoring and incident response. Egress can be tightly restricted but patch delivery and support access are harder. |
| Cloud | Application services run in a managed cloud account; source connectivity uses customer-approved private connectivity or tightly scoped outbound paths. | Service operator owns cloud identity, network policy, encryption configuration, patching, recovery and monitoring. Customer must approve data location, connectivity and source permissions. Shared responsibility and residency requirements need explicit contracts. |
| Hybrid | Control plane/API and some metadata or processing run in cloud; a customer-side connector/agent or analytical component remains on-premises, as later architecture decisions permit. | Requires mutual authentication, outbound-only agent connectivity where feasible, narrow message contracts, version compatibility, reconnect/backpressure handling and clear data-residency boundaries. Operational complexity and duplicate components increase. |

For every model, separate secrets and encryption keys by environment, limit network paths to required peers, use TLS for service and source connections where supported, and document data location, backups, restore, deletion, upgrade and incident ownership. Do not assume a single deployment profile meets all customer controls. Selecting a cloud vendor, key-management product, analytics engine, or support-access model requires later architecture/owner review.

## Test authority and quality strategy

This architecture work is documentation-only; executable tests are not applicable and execution status is **NOT_RUN**. Future functional work must author meaningful automated positive, negative, boundary and security tests that map to behavior and task IDs. Use synthetic fixtures exclusively until development is complete, a final application build exists, and the owner explicitly authorizes a real-data trial.

Owner authorization is required personally and explicitly before any test, build used as validation, lint/typecheck validation, benchmark, test discovery that executes code, local/hosted CI run, retry, or smoke/integration/E2E run. Authorization is scoped to target revision and run. No push, pull-request, scheduled, dependency-update, or delivery event may trigger application tests automatically. Prepare workflows as manual-only with an explicit authorization record/gate, restricted permissions, timeouts, isolated ephemeral test databases, and synthetic fixtures. Report `NOT_RUN` until evidence exists; authored tests are not passing tests and do not imply acceptance. A gate that cannot technically enforce recorded authorization is a known gap to document for lead/owner review.

Quality review should inspect least privilege, tenant isolation, query bounds, secret handling, failure behavior, dependency/license risk, localization readiness, and maintainability. Static review and safe metadata inventory do not establish runtime security or performance. Acceptance remains distinct from documentation delivery and from test authorship.
