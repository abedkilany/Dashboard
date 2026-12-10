# W07 Security Closure, Integration & Deployment Readiness — manager checkpoint

Checkpoint timestamp: `2026-12-06T14:15:30Z`.
- Current integration head: `a268e6b3af1859a3d56e01b55d9de0dec0569aa4`.
- The exact final integration SHA and its six matching leaf review/delivery records are published in the canonical registry after integration.
Manager status: W07 development closed by lead after final source review. Tracking issue #82; stacked PR #83 remains open and unmerged.

Current reviewed W07 progress: 125/125 mission points.

## Scope and progress accounting

| Measure | Recorded value |
|---|---:|
| Authorized W07 leaf scope | 125/125 points |
| Corrective work | 0 additional points |
| Project implementation | 900/1,000 (90%) |
| Final acceptance | 25/1,000 |

The six authorized leaves total 125 points: P08-T01-L01 (25), P08-T02-L01
(20), P07-T05-L01 (15), P08-T03-L01 (25), P08-T04-L01 (20), and P08-T05-L01
(20). Corrections do not alter this ledger. P07-T01 through P07-T04 remain
completed historical work and receive no new credit. Final acceptance remains
separate from implementation and awaits lead evidence for the exact final
integration SHA.

## Six-leaf delivery and review ledger

All six leaves are independently reviewed at the exact final integration SHA
recorded by the canonical Issue #10 and Issue #11 events. Their worker cases,
builds, deployments, and operations remain `NOT_RUN`.

| Leaf | Points | Manager review | Evidence focus |
|---|---:|---|---|
| P08-T01-L01 | 25 | manager-reviewed implemented | Integrated UI/API/service contracts, strict HTTP JSON decoding, saved dimension bindings, trusted tenant scope, exact revision, lineage, fail-closed production boundaries, English and Arabic RTL. |
| P08-T02-L01 | 20 | manager-reviewed implemented | Reproducible package definitions, dependency/license inventory, Windows runner source and toolchain prerequisite matrix; legal and toolchain release decisions remain open. |
| P07-T05-L01 | 15 | manager-reviewed implemented | Security/quality closure review; W02-DEBT-01–04 individually remain OPEN and P07-T01–T04 receive no re-credit. |
| P08-T03-L01 | 25 | manager-reviewed implemented | On-premises, cloud and hybrid architecture boundaries and explicit external dependencies; production support remains unverified. |
| P08-T04-L01 | 20 | manager-reviewed implemented | Backup/restore, upgrade/rollback, monitoring and incident response procedures are proposals; execution remains NOT_RUN. |
| P08-T05-L01 | 20 | manager-reviewed implemented | Final integration specification inventory and evidence review plan; every authored test and execution remains NOT_RUN. |

The exact-SHA review includes manager review of the corrective streams:

- `progress_dashboard`, branch `fix/w07-flutter-gateway-config`, delivered at
  `a6c73ea0a926935510874d2661319ba2457521c5`.
- `integration_foundation`, branch `task/w07-http-json-validation`, delivered
  at `258054ed04c550f2f4c95287967163aa8318b1cd`.
- `acceptance_readiness`, branch
  `task/w07-visualization-export-correction`, delivered at
  `3a31926053b99b94bf7aa745d3a0650d4dd076ab`.
- Manager Windows runner and prerequisite work: integration commit
  `27b2e09b8e6fb9e7bd2a7c9ed7785044cd275b62`.

The manager reviewed each corrective delivery independently before integrating
it. API decoding was integrated before the visualization/export service
correction. No worker was credited for changes outside the six authorized
leaves.

## Worker and model record

The three authorized worker roles and latest status are:

| Role | Corrective delivery | Status |
|---|---|---|
| `integration_foundation` | P08-T01-L01 reviewed implemented; Strict HTTP JSON decoding and positive/negative API specifications. | delivered |
| `progress_dashboard` | P08-T01-L01 reviewed implemented; Explicit synthetic `sessionPolicy` initialization, constructor review, and Flutter configuration/localization regression specifications. | delivered |
| `acceptance_readiness` | P08-T01-L01 reviewed implemented; Saved chart/filter/drilldown bindings, exact client interaction/export context, and real-service integration specifications. | delivered |

The requested model is `gpt-6-luna` for the manager and workers, as directed in
the W07 operating request. Prior launch requests were accepted. The runtime
does not expose a verifiable model identity for this manager context or the
worker turns; runtime status is `RUNTIME_UNVERIFIED`. No model identity is
invented.

## Windows build readiness

The source runner and CMake inputs are in `apps/dashboard/windows/`; the
version requirements and release gates are detailed in
[`W07-WINDOWS-PACKAGING.md`](../build/W07-WINDOWS-PACKAGING.md). The source is
prepared against the pinned Flutter Windows template structure. No generator,
Windows toolchain install, CMake configure, application build, or package
operation was run.

| Component | Recorded requirement | Unresolved before build |
|---|---|---|
| Flutter | 3.50.2, revision `7ba05ddf9b7af365a5d690bd7c42718d74a17a75`; bundled Dart 3.14.2. | Windows archive hash and provenance approval; repository evidence currently pins Linux x64 only. |
| Dart | Use the Dart 3.14.2 bundled with pinned Flutter. | No separate Dart install. |
| Visual Studio | Flutter setup requires the `Desktop development with C++` workload (`Microsoft.VisualStudio.Workload.NativeDesktop`). | Exact Visual Studio/Build Tools release and component manifest. |
| CMake | Runner declares minimum 3.14 and C++17. | Exact approved CMake version. |
| Windows SDK | Required by the MSVC Windows desktop runner. | Exact approved Windows SDK version. |
| Target | Windows x64 Release. | First authorized build and confirmation of actual artifact path remain pending. |

Build blockers are the missing Windows SDK archive hash/provenance and exact
Visual Studio, CMake, and Windows SDK pins. Separate gates block installer
construction (format, identity, install/upgrade policy), signed distribution
(certificate and timestamp policy), redistribution (license/legal review and
notices), and useful production operation/deployment (approved production
session/service composition and deployment target). A compile does not resolve
those release gates.

## Residual debts and owner decisions

W02-DEBT-01 through W02-DEBT-04 remain individually `OPEN`. Current owners are
work roles from the operating record, not named people:

| Debt | Accountable role(s) | Impact and required closure evidence |
|---|---|---|
| W02-DEBT-01 | `progress_dashboard` primary; `acceptance_readiness` evidence review | Production membership, credential-to-tenant binding, secret resolution, tenant-qualified persistence and atomic audit composition remain unproven. Close only with reviewed evidence for those boundaries and the specified synthetic authorization/transaction regressions. |
| W02-DEBT-02 | `acceptance_readiness` primary; `integration_foundation` adapter review | SQL Server driver/version/license, TLS and deployment compatibility remain undecided or unverified. Requires lead-reviewed driver/license/TLS decision and exact target evidence. |
| W02-DEBT-03 | `integration_foundation` primary; `acceptance_readiness` native-driver evidence | Hung native calls may retain a capacity slot/session and cancellation/close behavior is unverified. Requires cap/timeout/cancel/close evidence and exact-engine evidence where required. |
| W02-DEBT-04 | `progress_dashboard` policy primary; `integration_foundation` discovery alignment | Dynamic grant revocation, row policy, unavailable/unsupported/absent distinctions and semantic approval remain incomplete. Requires reviewed synthetic denial/state cases and production grant/revocation evidence. |

Named human owners have not been supplied for those four debts. No debt is
closed by this checkpoint. No analytical engine, cloud provider, Windows
installer format, package identity, signing certificate, or production target
is selected. Each owner decision is explicit in
[`W07-WINDOWS-PACKAGING.md`](../build/W07-WINDOWS-PACKAGING.md) or the W07
security/deployment records.

## Regression and execution state

Corrective specifications include:

- `apps/dashboard/test/dashboard_app_configuration_regression_test.dart` —
  synthetic construction, fail-closed production startup, English state and
  Arabic RTL.
- `tests/dashboard/test_dashboard_json_http_specification.py` — dashboard
  save, interaction, visualization and export JSON compatibility, Decimal
  precision, dates/datetimes, duplicate keys, safe errors and OpenAPI.
- `tests/dashboard/test_visualization_export_service_integration_specification.py`
  — persisted category binding, unbound-chart fail-closed behavior, authorized
  filters/drilldown, sibling tile behavior and export page context using the
  actual service contracts.
- Updated Flutter client contract/page and backend interaction/visualization
  regression specifications cover revision, filters, drilldown, cursor,
  pagination and filter type compatibility.

All cases are `NOT_RUN`. No test discovery or execution, builds, lint, type
checks, benchmarks, product CI, deployments, live databases or source
connections, customer data, or analytical-engine selection occurred. The
Windows runner and deployment procedures remain unbuilt/unexecuted.

## Lead review gate

W07 stops here with manager status `awaiting_lead_review`. PR #83 remains open
and draft against `integration/w06-dashboard-builder`; it is not merged to
`main`. W08 and final-readiness execution have not started. Central project
progress must reconcile from the canonical structured records to 900/1,000
implementation and 25/1,000 acceptance without warnings; the final Issue #82
delivery note records that verification result.

## Final lead development closure

Reviewed product head `a268e6b3af1859a3d56e01b55d9de0dec0569aa4`. Lead corrected strict integer token normalization, saved per-table initial projection, distinct effective table selection for export, single-query cursor scope and filter cursor reset, invalid KPI regression fixture, additional HTTP and service/client specifications, and canonical checkpoint structure. No new scope or points. All execution remains NOT_RUN. W07 development CLOSED; implementation 900/1000, final acceptance 25/1000. Windows source runner exists; actual approved Windows Flutter archive hash, VS/CMake/SDK pins, synthetic/production composition decisions and separate owner authorization remain gates before first build. Installer/signing/legal distribution and production identity/provider dependencies remain separate; W02-DEBT-01–04 OPEN. No engine selected, no live data or main merge. PR #83 remains open/unmerged; no final-readiness execution authorized.
