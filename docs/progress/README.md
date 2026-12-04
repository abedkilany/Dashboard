# Progress board — preview and reporting notes

This directory contains a static GitHub Pages preview and its reporting contract. The current v3 source is the unmerged `lead/progress-preview` snapshot `2e51b8fe81200342d1e0146bef5a9d3fea0509b1` associated with PR #9. It is not evidence of a verified deployment or completed P01-T08. See [REPORTING.md](REPORTING.md) for the approved scope, structured record contract, current W01 queue snapshot, source behavior, freshness, evidence checks and limitations.

The browser uses the public GitHub API and raw file endpoints without a token, dependencies, GitHub writes, or test/CI triggers. It loads the embedded snapshot and refreshes while visible every five minutes. It retains cached/published values and surfaces collection errors. The owner controls Pages configuration and publication.

## Current W01 status at documentation checkpoint

Reconciled at 2026-12-04 22:06 UTC from main SHA `83cb2a3a4453ce9b9ecd8a3fd2145a98ffb00b51`, manager checkpoint on Issue #11 and newer task reports. T01/T02 have 25 points of explicit legacy acceptance. T03, T04 and T07 have worker deliveries pending manager review. T08 is in progress; this assignment updates reporting docs only. T05 waits for manager-reviewed T04 integration; T06 waits for manager-reviewed T03/T04/T05; T09 waits for manager-reviewed T03–T08. The browser currently does not calculate this dependency queue; the dated table in [REPORTING.md](REPORTING.md) is a manual reconciliation from GitHub task/checkpoint evidence.

## History: early preview and behavior plan

### Preview v1 — early progress board

Owner-authorized independent preview, Issue #7. Scope did not mark T08 complete. The initial static client read public GitHub issue/PR state, parent comments and the main tree; refreshed on load and every five minutes while visible; and retained last data on failed fetch. At that time there was no accepted weighted baseline, so weighted metrics and unsupported telemetry were unavailable. Parent counts reflected closed/completed issue state, not verified final acceptance; reported worker states were not live. Public API quotas, pagination, report text variations and lack of structured telemetry limited the preview. This preview was intended to be reconciled with T02's approved manifest and evidence in T08.

### Behavior test plan (authored; NOT_RUN)

Historical planned Node coverage: `tools/progress/tests/core.test.mjs` for issue classification, canceled/preview/PR exclusion, exact/truncated tree inventory, report review/staleness, pagination and HTTP errors, and collection pinned to a commit. Historical browser scenarios: synthetic API fixtures for startup, refresh success/failure, stale snapshot, decision alerts, worker evidence links and missing values, injection-safe text, mobile layout, timer/hidden-tab behavior, and disabled refresh during fetch. These are authored plans, not execution evidence. Do not execute them or other tests without personal explicit owner authorization for exact scope/revision.

### Preview v2 — availability and populated first paint

The historical published HTML included an evidence-linked snapshot from main SHA `99cf3f1eceee11ade4e317b1f86467767610590a` and Issue #6 delivery reports. It was readable without JavaScript and was not called live until a successful refresh. `core.js` and `ui.js` became ES modules using `.js` to avoid host `.mjs` MIME assumptions. The browser independently refreshed issue/report and inventory groups, retained last-known values on failure, cached the public snapshot locally, and exposed timestamps/errors. Text-line counts were physical lines in supported tracked text at a pinned SHA, excluding unsupported formats and capped at 25 files. The then-proposed 52 work packages and 1,000 points were from PR #8 and were not yet an accepted denominator. Parent delivery counts and completed issue counts were separate; no weighted completion was inferred. Ten Node tests were authored, including three availability/counting cases; `NOT_RUN`. No deployment or browser behavior verification was claimed. Legacy `.mjs` assets were removed after the HTML switched; those source files were on the preview branch, not main.

### Publish preview (owner action)

Historical setup instructions: Repository Settings → Pages → Deploy from a branch → `lead/progress-preview` → `/docs` → Save, then open `/Dashboard/progress/` or the URL GitHub reports. This is a preview deployment, not accepted release. The connector cannot configure Pages. The v3 delivery later reported that Pages was already enabled; it did not independently verify a deployment.
