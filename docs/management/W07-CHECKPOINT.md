# W07 Security Closure, Integration & Deployment Readiness — manager checkpoint

Checkpoint timestamp: `2026-12-06T10:26:00Z` (UTC; T03 contributions integrated, aggregate review pending).

## Mission and baseline

- Mission tracking issue: [#82](https://github.com/abedkilany/Dashboard/issues/82).
- Canonical report registry: Issue [#10](https://github.com/abedkilany/Dashboard/issues/10).
- Frozen base: `integration/w06-dashboard-builder` at `a3423b1b5271589f174711d3942bf992a01329d2`.
- Integration branch: `integration/w07-integration-deployment`, created from that exact SHA.
- Stacked integration PR: [#83](https://github.com/abedkilany/Dashboard/pull/83), targeting `integration/w06-dashboard-builder`, never `main`.
- Scope version: `DASHBOARD-DEV-v1`; authorized leaf weights total 125 points.
- Start: implementation 775/1,000; final acceptance 25/1,000. Target implementation after all six independently reviewed leaves: 900/1,000.
- W06 is closed. P07-T01–P07-T04 are already complete and receive no new credit. W08/final-readiness execution is out of scope.

## Authorized task ledger and frozen dependency graph

| Leaf | Points | Status | Dependencies | Gate |
|---|---:|---|---|---|
| P08-T01-L01 | 25 | PASS; cumulative review renewed with this aggregate at exact SHA below | P02–P06 and P07-T01–T04 reviewed in prior phases | Server-backed UI/API/metadata/connector/reporting contracts; execution NOT_RUN |
| P08-T02-L01 | 20 | PASS; backend and Windows packaging aggregate reviewed; execution NOT_RUN | P08-T01-L01, P01-T06-L01 | Reproducible package definitions and dependency/license inventory; external legal/toolchain evidence remains OPEN |
| P07-T05-L01 | 15 | PASS; security/quality residual register reviewed; execution NOT_RUN | P07-T01–T04, P08-T01-L01 | W02-DEBT-01–04 remain OPEN; no prior P07 points re-credited |
| P08-T03-L01 | 25 | Three bounded contributions integrated; aggregate exact-SHA review pending | P08-T01-L01, P08-T02-L01, P07-T05-L01 (all PASS) | Architecture, backend dependencies, and client environment boundaries; production target support remains unverified |
| P08-T04-L01 | 20 | Planned | P08-T03-L01, P07-T05-L01 | Start after T03 review |
| P08-T05-L01 | 20 | Planned | P08-T01–T04-L01 | Start after all four preceding P08 leaves reviewed |

Leaf Definition of Done is frozen: required artifact(s) exist at an exact integration SHA; behavior-linked synthetic tests/specifications are authored as applicable; manager source review covers the frozen acceptance criteria, security, interfaces, localization, dependencies and maintainability; residual risks and evidence gaps are explicit; execution remains `NOT_RUN`. Implementation and acceptance are separate. Only an exact-SHA reviewed delivery record can add implementation weight.

## P08-T01-L01 bounded assignments

All three assignments contribute to the same 25-point leaf. File boundaries are disjoint, and no worker may edit outside the listed ownership without manager coordination.

| Worker | Branch / worktree | File ownership | Contract and Definition of Done |
|---|---|---|---|
| `integration_foundation` | `task/w07-p08-t01-api` / `/workspace/w07-workers/integration_foundation` | `src/dashboard_api/main.py`; new `src/dashboard_api/api/dashboard.py`; corresponding focused API specification file(s) only | Compose the dashboard route with existing semantic API; resolve trusted `TenantScope`; call the existing dashboard/interaction/visualization/export services through explicit injectable ports; return stable error codes; absent production dependencies fail closed (503/401), synthetic mode stays explicit and separate. Author denied-tenant, unavailable-dependency, revision/lineage binding and safe-error cases; do not execute. |
| `progress_dashboard` | `task/w07-p08-t01-client` / `/workspace/w07-workers/progress_dashboard` | `apps/dashboard/lib/dashboard_app.dart`, `apps/dashboard/lib/main.dart`, `apps/dashboard/lib/screens/product_dashboard_page.dart`, new `apps/dashboard/lib/services/dashboard_v1_gateway.dart`; `dashboard_v1_contract.dart`; known focused dashboard app/localization specs | Implement a `DashboardScreenGateway` over injected JSON/binary transport and session policy; compose layout plus per-tile views at exact revision; decode supported KPI/chart/table/state/scalar/provenance into typed screen data; send export response through an injected sink. No implicit synthetic default; no tenant ID/secrets in requests; preserve semantic API wire contract and English/Arabic RTL. Author fail-closed config, transport/error, exact revision, lineage/scalar, export-sink and RTL cases; do not execute. Region remains unavailable without an explicit server-returned binding. |
| `acceptance_readiness` | `task/w07-p08-t01-contracts` / `/workspace/w07-workers/acceptance_readiness` | New `docs/architecture/W07-INTEGRATION-CONTRACTS.md`; new `docs/connectors/W07-INTEGRATION-REPORTING.md` | Document exact service composition and connector/reporting handoffs, trusted revision/lineage propagation, fail-closed production dependency boundaries, explicit synthetic-only mode, unchanged semantic API contract, unsupported capabilities and unresolved external prerequisites. Do not select an analytical engine or claim production connectivity. Include reviewable interface tables and traceability to existing contracts. |

Manager-owned revision-binding subcontract: `src/dashboard_api/dashboard/interactions.py`, `src/dashboard_api/dashboard/visualization.py`, `src/dashboard_api/dashboard/exports.py`, `tests/dashboard/test_interactions.py`, and `tests/dashboard/test_exports.py`. It adds an optional internal expected-dashboard-revision guard to interaction/export service boundaries and passes the exact saved revision from visualization into interaction execution. Public API wrappers require the expected revision. Tests authored for current/stale requests, denial before query/export dispatch, and bound export provenance; execution remains `NOT_RUN`.

## Delivery and review ledger

| Workstream | Exact worker head | Manager status | Notes |
|---|---|---|---|
| `acceptance_readiness` — P07-T05 security/quality register | `62af69511479a06e169b9b945b196854656ca86a` | PR #88 merged into W07 as `e646a4e8fa856b546386b77f95d88c8ca8e786fd`; P07-T05 and cumulative T01 reviewed at prior exact SHA; cumulative review renewal pending | New `docs/security/W07-SECURITY-QUALITY-CLOSURE.md` reviews P07-T01–T04 without re-credit, retains W02-DEBT-01–04 OPEN with role owners, and records license, API composition, external authorization and engine-selection residuals. No tests or execution. T03 architecture contribution: PR #92 / worker head `c6608f847eaceb19d3c68d0c831b2a3934fcb508`, integrated as `914eef7983931fb519d00125eac10b69c6de52e8`, file `docs/deployment/W07-DEPLOYMENT-ARCHITECTURE.md`. |
| `integration_foundation` — backend packaging | P08-T01 API `2098ad709aaa90d43032105d4a3511c3c4163cd6`; P08-T02 package `af840fa6ae263eaed9fb3e42a0e8b4cf7428f27e` | PR #89 merged into W07 as `e258619a4049ec6ad8ac8ed392740d76821fd280`; T02 aggregate PASS at prior exact SHA; cumulative review renewal pending | Backend manifests record frozen lock, digest-pinned Linux inputs and proposed Windows service. Inventory covers all 31 lock records with exact `uv.lock` SHA and PyPI metadata; missing Colorama/FastAPI/project license and psycopg-binary conflict remain open. Legal review/notices/SPDX-SBOM unresolved; no build or tests. T03 runtime contribution: PR #93 / worker head `dcfb2c798971cfebfdd8c899621c16b226dad6be`, integrated as `a670d0e0bac7cc24f05f5616d329f8d6350a57cb`, file `packaging/deployment/backend-runtime.toml`. |
| `progress_dashboard` — Windows app packaging | P08-T01 client initial `42c3b3895fd7bf24d873abdc176e2ce310c08815`; composition `24ebc935ee5eb46a2acd72a7e647e5cdfc70b383`; P08-T02 Windows `fd2edb738085099cae5e0e5fc69c87cb1b8c520e` | PR #90 merged into W07 as `383963e27608595d4867d60a5ee366b7b9804fba`; T02 aggregate PASS at prior exact SHA; cumulative review renewal pending | Proposal references the exact Flutter 3.50.2/Dart 3.14.2 Linux pin and 27-entry pub lock. Windows runner/toolchain, installer identity, signing and SDK notices remain unresolved; unknown SDK/listen license metadata is explicit. No build/validation. T03 client contribution: PR #91 / worker head `ee33b1d9d58f7cdb9c02714a67c3425306bf0b6b`, integrated as `b5c3d7fdbc1b76fd852147b873cd068bd8723d1f`, file `apps/dashboard/deployment/client-environments.yaml`. |

Independent W02 debt audit confirms the role owners and OPEN status above. Evidence already present includes source-level tenant/credential ports and synthetic lifecycle specs for DEBT-01; an injected SQL Server DB-API boundary, TLS/read-only checks and candidate dependency documentation for DEBT-02; inherited connector ceilings and best-effort cancellation/cleanup logic for DEBT-03; and normalized metadata/explicit approval/value-state contracts for DEBT-04. Evidence is insufficient to close any: production membership/secret manager/durable transaction composition is unproven; no SQL Server driver/license/target compatibility evidence exists; a never-returning native call can retain a slot and selected-driver cancellation is unverified; dynamic metadata grant revocation and row-policy enforcement are not uniform. The P07-T05 register also keeps all four individually open and assigns no human owner where the source names only a role. Synthetic execution remains `NOT_RUN`.

P08-T02 aggregate review PASS: app and backend manifests tie package inventories to exact locks (27 pub entries, 31 Python lock records), identify versions, hashes, PyPI/pub.dev license metadata, and flag unknown/conflicting items. The Flutter/Dart pin and image digests are for Linux; Windows app runner/toolchain and service host remain proposals without builds. Legal disposition, notices, SPDX/SBOM, Windows signing/identity and install/upgrade evidence remain unresolved. No build, install, validation or license scanning occurred.

Read-only P08-T04 inventory found the documented runnable target is a synthetic local Docker Compose development stack on Linux/amd64. It does not establish on-premises, cloud or hybrid support. Compose supplies Postgres startup health and API process liveness only; its named volume is synthetic and has no backup/restore procedure. No production identity/service composition, TLS/egress or secret-provider setup, analytical engine, Windows backend package, backup retention, RPO/RTO, HA, migration rollout/rollback procedure, persistent audit write path, operational metrics/alerts, incident/on-call/recovery runbook was found. Existing Alembic downgrade is destructive. The three T03 contributions document architecture, backend runtime dependencies, and client configuration, while explicitly marking production support unverified and engine selection deferred. P08-T04 implementation remains gated on aggregate T03 review.

Aggregate T01 peer review confirmed and the client follow-up addressed the client/server composition mismatch: backend `DashboardLayout` accepts empty and multi-tile compositions, and the Flutter snapshot/page now represent and render zero or multiple supported KPI/chart/table tiles. Per-field provenance remains available, and export claims are omitted when a single-table binding is unavailable. Region filtering remains disabled because no trusted dimension binding is returned. The manager renewed T01 review at the current exact W07 head. Production auth/session transport and backend service composition remain explicit injection boundaries and stay unavailable/fail-closed until configured. No tests or other validation were run.

Required evidence for each subcontract: branch and exact head SHA, changed-file list, behavior-to-test mapping, authored-test inventory, `NOT_RUN`, blockers, and model selection/runtime status. P08-T01 has passed aggregate manager review; cumulative review evidence is renewed at the exact current W07 head. P07-T05 has a role-owned residual register but closes none of the prior debts. Each remaining leaf requires its own exact-SHA review before credit.

## W07 worker and model ledger

Three fresh workers were launched for this mission with explicit `gpt-6-luna` model requests. The launch requests were accepted; actual worker runtime identity is not exposed and remains `RUNTIME_UNVERIFIED`. The manager request is `gpt-6-luna` per the lead directive; this session exposes no separate manager model selector or runtime identity, so manager runtime is also `RUNTIME_UNVERIFIED`. No different model is inferred.

| Worker role | Current assignment/status | Model/runtime evidence |
|---|---|---|
| `integration_foundation` | P08-T03-L01 backend runtime contribution delivered and merged; P08-T04 read-only operations inventory supplied | Explicit `gpt-6-luna` launch request accepted; `RUNTIME_UNVERIFIED` |
| `progress_dashboard` | P08-T03-L01 client environment contribution delivered and merged; P08-T04 read-only operations inventory supplied | Explicit `gpt-6-luna` launch request accepted; `RUNTIME_UNVERIFIED` |
| `acceptance_readiness` | P08-T03-L01 architecture contribution delivered and merged | Explicit `gpt-6-luna` launch request accepted; `RUNTIME_UNVERIFIED` |

## Debt, decisions, and execution boundary

W06 confirms that all four debts remain open. The source review below preserves their individual ownership and closure conditions. The accountable owners are operational work roles, not named people; the W02 closeout did not name human owners. No debt is closed by W07 registration or by authored synthetic cases.

| Debt | Accountable role owner(s) | Current impact / evidence gap | Required closure evidence | Current status |
|---|---|---|---|---|
| W02-DEBT-01 | `progress_dashboard` (primary); `acceptance_readiness` (test/evidence review) | Current trusted membership, credential-to-tenant binding, secret resolution, durable tenant-qualified repository behavior, and atomic audit composition have not been demonstrated together in production wiring. Tenant attribution or audit trail can fail. | Reviewed synthetic authorization and transaction regressions for tenant-bound identity, untransferable credentials, secret-safe resolution, tenant-qualified reads/writes, and atomic audit; linked implementation evidence. Production membership, resolver, repository and transaction composition still need review before live operation. | OPEN |
| W02-DEBT-02 | `acceptance_readiness` (primary); `integration_foundation` (adapter review) | SQL Server driver/version/license, TLS, deployment availability and actual target compatibility remain undecided or unverified. The current injected provider is not evidence of supported driver compatibility. | Lead-reviewed driver/license/TLS/deployment decision plus evidence for the exact supported engine/version and deployment environment. Synthetic fixtures alone cannot close actual compatibility. | OPEN |
| W02-DEBT-03 | `integration_foundation` (primary); `acceptance_readiness` (native-driver cleanup evidence) | Provider/source/tenant/global capacity settings may interact; a hung native call may retain a slot/session beyond request cancellation and may not recover or close. | Reviewed cap hierarchy and synthetic cap/timeout/cancel/close cases; authorized exact-engine evidence where native driver cancellation behavior is required. | OPEN |
| W02-DEBT-04 | `progress_dashboard` (policy primary); `integration_foundation` (discovery alignment) | Dynamic metadata grant revocation and row policy are not consistently enforced across operations; absent, unsupported and unavailable states must remain distinct; semantic approval cannot be inferred; missing must remain distinct from zero. | Reviewed synthetic denial and state/approval cases plus catalog/adapter alignment. Production membership, source-grant and revocation revalidation remains required before live metadata access. | OPEN |

These role assignments follow `docs/discovery/w02-operational-gates.md`; they do not name human assignees. Reconfirm them against the W02 source record before any closure claim. Review each debt individually after P08-T01 review. Close only with its specified traceable evidence; otherwise carry forward the named role owner, impact, and resolution condition.

- Analytical engine selection remains deferred; no approval to select one is present.
- The initial local integration tree was exactly the frozen base `a3423b1b5271589f174711d3942bf992a01329d2`. Latest integrated W07 head before this checkpoint documentation update is `a670d0e0bac7cc24f05f5616d329f8d6350a57cb`; it is a development candidate, not a final delivery SHA. T01, T02 and P07-T05 have prior source review, with cumulative exact-SHA evidence renewal required after this checkpoint commit. P08-T03 aggregate review is pending.
- Tests and test discovery, builds, lint/type checks, benchmarks, product CI, deployments, live databases/source connections, real customer data, and engine selection remain prohibited. Synthetic authoring is allowed. Every execution status remains `NOT_RUN`.
- No new performance target is inferred or approved. Existing bounded-query, pagination, cancellation and resource-limit contracts remain in force; any performance-sensitive change must document its synthetic workload and budget without measuring it.
- No central publisher, workflow or displayed progress percentage changes are authorized.

## Next actions

1. Finish aggregate P08-T03 source review at one exact integration SHA; renew cumulative T01, T02 and P07-T05 review evidence at that SHA.
2. Begin P08-T04 operations, backup/restore, upgrade/rollback, monitoring and incident documentation only after T03 review.
3. Begin P08-T05 final integration specifications and evidence review plan only after all four preceding P08 leaves review; keep every execution state `NOT_RUN`.
4. Stop at the W07 delivery gate for lead review.
