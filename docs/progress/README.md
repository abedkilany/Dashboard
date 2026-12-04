# Progress board — preview and reporting notes

The current Pages preview remains open draft PR #9 on `lead/progress-preview` at `2e51b8fe81200342d1e0146bef5a9d3fea0509b1`. It is not merged and its deployment has not been independently verified. The separate W01 integration snapshot is `f8ca2e3ea995e8d3d14715b5a464cbcea019c414` in draft PR #21; it is not merged to `main` and does not imply final lead acceptance.

T08 is still in progress. Telemetry PR #28, UI PR #31, queue tests PR #34, and records tests PR #35 are merged to `task/p01-t08` at `81aecd86d9b7817aa90f64f7412aa1671c0c3d68`. Freshness-test PR #33 remains open; test and documentation review is pending. All tests are authored only and NOT_RUN. Draft PR #22 targets the Pages preview but is not merged. These changes are not yet in the Pages source or W01 integration. T03–T07 have manager-reviewed source integrations; T03 still has Flutter provisioning debt that blocks its weighted implementation credit. T09 waits for reviewed T03–T08 integration. The current reconciled queue, approved scope, reporting/verification rules, freshness behavior, inventory caps, authored-test inventory, and SDK debt are documented in [REPORTING.md](REPORTING.md).

The site uses public GitHub API and raw-file endpoints without a token or repository writes. It refreshes while visible and retains last-known data when a collection fails. These behaviors do not make the page a verified live queue: the current preview source does not implement T08's dependency-aware queue or current manager-review verification. Public API limits, partial data, static source analysis, and cached snapshots are documented in the reporting contract.

All authored project and T08 checks remain `NOT_RUN`. No test, build, lint, typecheck, validation, benchmark, workflow dispatch, container startup, or SDK installation is claimed. The Flutter version in the T03 manifest is a target only; Flutter/Dart provisioning, `pubspec.lock`, and generated localization output remain unresolved.

## Preview history

### Preview v1 — early progress board

The initial independent preview read public GitHub issue/PR state, parent comments and the main tree. It refreshed on load and every five minutes while visible and retained last-known values on failure. There was no approved weighted baseline, so weighted metrics were unavailable; parent completion reflected issue state rather than verified final acceptance.

### Preview v2 — populated first paint

The historical snapshot was pinned to main SHA `99cf3f1eceee11ade4e317b1f86467767610590a` and showed evidence from Issue #6. The browser independently refreshed report and inventory groups, retained last-known values, and exposed timestamps/errors. Static text-line counting was capped at 25 files at that time. Ten Node tests were authored; execution was `NOT_RUN`. The 52 work-package / 1,000-point proposal was not then an approved denominator.

### Preview v3 — weighted reporting

PR #9 added the approved 52-leaf / 1,000-point denominator, 25 points of explicit T01/T02 legacy credit, weighted/per-phase totals, separate inventories, static source/declaration/test estimates, structured records, SDK/debt reporting, and independent last-known refresh behavior. Nineteen test declarations were authored; execution remains `NOT_RUN`. PR #9 remains unmerged and does not contain the newer W01 manager-review queue contract under review for T08.

## Historical publication instructions

Pages configuration is owner-controlled. The prior setup was Settings → Pages → Deploy from a branch → `lead/progress-preview` → `/docs`; the connector cannot configure Pages. These instructions do not establish that Pages is currently enabled or that a deployment was verified.
