# W07 Security Closure, Integration & Deployment Readiness — manager checkpoint

Checkpoint timestamp: `2026-12-06T09:50:00Z` (UTC; T01 follow-up delivery).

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
| P08-T01-L01 | 25 | Follow-up integrated; aggregate exact-SHA review in progress | P02–P06 and P07-T01–T04 reviewed in prior phases | Review the complete integrated leaf before starting dependent implementation |
| P08-T02-L01 | 20 | Preparation only; implementation gated | P08-T01-L01, P01-T06-L01 | Start implementation after T01 review |
| P07-T05-L01 | 15 | Preparation only; implementation gated | P07-T01–T04, P08-T01-L01 | Start implementation in parallel with T02 after T01 review |
| P08-T03-L01 | 25 | Planned | P08-T01-L01, P08-T02-L01, P07-T05-L01 | Start after both prerequisite leaves reviewed |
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
| `acceptance_readiness` — connector/reporting contract docs | `6905fd6bab079ab1b7290c97283ea751e4dd391d` | Source review PASS as a partial P08-T01 subcontract | PR #84 merged into W07 integration as `f819884abc0686b70bc53d86c74d12c7edceec36`. Two docs only; no standalone credit. W02 debt audit complete; read-only P08-T02 Windows packaging/license evidence prep continues. P07-T05 implementation has not started. |
| `integration_foundation` — FastAPI dashboard routes | `2098ad709aaa90d43032105d4a3511c3c4163cd6` | Source review PASS for the bounded route surface; aggregate contract integration pending | PR #85 merged into W07 integration as `a3ec0e78a76ccd010a58f90cded9cfdcd8ee4a3b`. Routes require exact expected revision for interaction, visualization and export, trusted tenant scope and injected services; authored specs remain NOT_RUN. Read-only deployment and operations evidence prep is complete; P08-T03/T04 implementation has not started. |
| `progress_dashboard` — Flutter server-backed gateway | Initial `42c3b3895fd7bf24d873abdc176e2ce310c08815`; composition follow-up `24ebc935ee5eb46a2acd72a7e647e5cdfc70b383` | Initial PR #86 integrated as `90b9df92451256b920c530dd8a0f0468eabd7435`; review fix PR #87 integrated as `400ccb43e6e0d7527c7dd3ca44b22b98f0c62ec6`. Aggregate review is now in progress at the combined SHA. | Client supports zero or multiple KPI/chart/table tiles, validates exact per-tile KPI bindings, and retains field-level lineage/revision/timestamp records. Specs for empty, KPI-only, mixed multi-chart/table mapping and tile rendering remain NOT_RUN. Region binding is still unavailable and disabled; export is disabled unless exactly one table is present. |

Independent W02 debt audit confirms the role owners and OPEN status above. Evidence already present includes source-level tenant/credential ports and synthetic lifecycle specs for DEBT-01; an injected SQL Server DB-API boundary, TLS/read-only checks and candidate dependency documentation for DEBT-02; inherited connector ceilings and best-effort cancellation/cleanup logic for DEBT-03; and normalized metadata/explicit approval/value-state contracts for DEBT-04. Evidence is insufficient to close any: production membership/secret manager/durable transaction composition is unproven; no SQL Server driver/license/target compatibility evidence exists; a never-returning native call can retain a slot and selected-driver cancellation is unverified; dynamic metadata grant revocation and row-policy enforcement are not uniform. Synthetic execution remains `NOT_RUN`.

Read-only P08-T02 preparation found locked versions but no reviewed license/SBOM inventory, Windows desktop runner/installer definition, or backend Windows service package. The app has a machine-readable Flutter pin for Linux x64 (Flutter 3.50.2 / Dart 3.14.2), but no Windows SDK/toolchain pin. Flutter `intl:any` resolves to 0.20.3 in the committed lock; 23 hosted Dart packages have locked versions and hashes but no repository license/notice mapping. Backend `uv.lock` records 31 package versions/hashes but contains no license/SPDX data; no notices or SBOM were found. Container images are pinned by digest and compose targets linux/amd64; this does not define Windows app or backend distribution. These are preparation findings only: P08-T02 implementation has not started.

Read-only P08-T03/T04 preparation found the documented runnable target is a synthetic local Docker Compose development stack on Linux/amd64. It does not establish on-premises, cloud or hybrid support. Compose supplies Postgres startup health and API process liveness only; its named volume is synthetic and has no backup/restore procedure. No production identity/service composition, TLS/egress or secret-provider setup, analytical engine, Windows backend package, backup retention, RPO/RTO, HA, migration rollout/rollback procedure, persistent audit write path, operational metrics/alerts, incident/on-call/recovery runbook was found. Existing Alembic downgrade is destructive. These are preparation findings only; deployment and operations leaves remain gated and NOT_STARTED.

Aggregate T01 peer review confirmed and the client follow-up addressed the client/server composition mismatch: backend `DashboardLayout` accepts empty and multi-tile compositions, and the Flutter snapshot/page now represent and render zero or multiple supported KPI/chart/table tiles. Per-field provenance remains available, and export claims are omitted when a single-table binding is unavailable. Region filtering remains disabled because no trusted dimension binding is returned. Manager review of the complete exact-SHA integration is in progress; no point credit has yet been awarded.

Required evidence for each subcontract: branch and exact head SHA, changed-file list, behavior-to-test mapping, authored-test inventory, `NOT_RUN`, blockers, and model selection/runtime status. Manager will review the complete aggregate against P08-T01-L01 before integration credit. No task is marked complete before that review.

## W07 worker and model ledger

Three fresh workers were launched for this mission with explicit `gpt-6-luna` model requests. The launch requests were accepted; actual worker runtime identity is not exposed and remains `RUNTIME_UNVERIFIED`. The manager request is `gpt-6-luna` per the lead directive; this session exposes no separate manager model selector or runtime identity, so manager runtime is also `RUNTIME_UNVERIFIED`. No different model is inferred.

| Worker role | Current assignment/status | Model/runtime evidence |
|---|---|---|
| `integration_foundation` | P08-T01-L01 API composition subcontract; in progress | Explicit `gpt-6-luna` launch request accepted; `RUNTIME_UNVERIFIED` |
| `progress_dashboard` | P08-T01-L01 Flutter gateway subcontract; in progress | Explicit `gpt-6-luna` launch request accepted; `RUNTIME_UNVERIFIED` |
| `acceptance_readiness` | P08-T01-L01 connector/reporting contract subcontract; in progress | Explicit `gpt-6-luna` launch request accepted; `RUNTIME_UNVERIFIED` |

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
- The initial local integration tree was exactly the frozen base `a3423b1b5271589f174711d3942bf992a01329d2`. Latest integrated W07 head before this checkpoint documentation update is `400ccb43e6e0d7527c7dd3ca44b22b98f0c62ec6`; it is a development candidate, not a final delivery SHA. It includes manager revision guards and the docs, API, and client T01 contributions; aggregate review is being recorded separately at the resulting exact integration SHA.
- Tests and test discovery, builds, lint/type checks, benchmarks, product CI, deployments, live databases/source connections, real customer data, and engine selection remain prohibited. Synthetic authoring is allowed. Every execution status remains `NOT_RUN`.
- No new performance target is inferred or approved. Existing bounded-query, pagination, cancellation and resource-limit contracts remain in force; any performance-sensitive change must document its synthetic workload and budget without measuring it.
- No central publisher, workflow or displayed progress percentage changes are authorized.

## Next actions

1. Complete manager review of P08-T01-L01 at one exact integration SHA and renew cumulative evidence.
2. After T01 review, begin P08-T02-L01 and P07-T05-L01 implementation in parallel; existing packaging/deployment prep is read-only.
4. Follow the dependency graph above, keep all execution states `NOT_RUN`, and stop at the W07 delivery gate for lead review.
