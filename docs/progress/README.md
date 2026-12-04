# Progress board — preview and reporting notes

This directory contains a static GitHub Pages preview and its reporting contract. The owner-authorized v3 preview source is `lead/progress-preview` snapshot `2e51b8fe81200342d1e0146bef5a9d3fea0509b1`, associated with open PR #9. W01 updates are under review on `task/p01-t08`; the branch is not yet the published Pages source. This does not establish that Pages deployment was verified or P01-T08 accepted. See [REPORTING.md](REPORTING.md) for the approved scope, structured record contract, queue behavior, source freshness, evidence checks and limitations.

The browser uses the public GitHub API and raw file endpoints without a token, dependencies, GitHub writes, or test/CI triggers. It loads the embedded snapshot and refreshes while visible every five minutes. It retains cached/published values and surfaces collection errors. The owner controls Pages configuration and publication.

## Current W01 status at documentation checkpoint

Reconciled at 2026-12-04 22:18 UTC from W01 manager checkpoint #11, structured reports #10 and task issues. T01/T02 have 25 points of explicit legacy acceptance. T04 is reviewed at integration SHA `64f160094321eab95d5d635bdd8193cf2c4fccff`; T03 is integrated with a provisioning gap; T07 is integrated with path/docs and authored contract work in progress; T05 is active. T06 waits for T03/T04/T05 integration review, and T09 waits for T03–T08. The browser now derives dependency readiness and displays structured task and worker status; its queue remains a best-effort projection bounded by source freshness and record validation limits in [REPORTING.md](REPORTING.md).

## History: early preview and behavior plan

### Preview v1 — early progress board

Owner-authorized independent preview, Issue #7. Scope did not mark T08 complete. The initial static client read public GitHub issue/PR state, parent comments and the main tree; refreshed on load and every five minutes while visible; and retained last data on failed fetch. At that time there was no accepted weighted baseline, so weighted metrics and unsupported telemetry were unavailable. Parent counts reflected closed/completed issue state, not verified final acceptance; reported worker states were not live. Public API quotas, pagination, report text variations and lack of structured telemetry limited the preview. This preview was intended to be reconciled with T02's approved manifest and evidence in T08.

### Behavior test plan (authored; NOT_RUN)

Historical planned Node coverage: `tools/progress/tests/core.test.mjs` for issue classification, canceled/preview/PR exclusion, exact/truncated tree inventory, report review/staleness, pagination and HTTP errors, and collection pinned to a commit. Historical browser scenarios: synthetic API fixtures for startup, refresh success/failure, stale snapshot, decision alerts, worker evidence links and missing values, injection-safe text, mobile layout, timer/hidden-tab behavior, and disabled refresh during fetch. These are authored plans, not execution evidence. Do not execute them or other tests without personal explicit owner authorization for exact scope/revision.

### Preview v2 — availability and populated first paint

The historical published HTML included an evidence-linked snapshot from main SHA `99cf3f1eceee11ade4e317b1f86467767610590a` and Issue #6 delivery reports. It was readable without JavaScript and was not called live until a successful refresh. `core.js` and `ui.js` became ES modules using `.js` to avoid host `.mjs` MIME assumptions. The browser independently refreshed issue/report and inventory groups, retained last-known values on failure, cached the public snapshot locally, and exposed timestamps/errors. Text-line counts were physical lines in supported tracked text at a pinned SHA, excluding unsupported formats and capped at 25 files. The then-proposed 52 work packages and 1,000 points were from PR #8 and were not yet an accepted denominator. Parent delivery counts and completed issue counts were separate; no weighted completion was inferred. Ten Node tests were authored, including three availability/counting cases; `NOT_RUN`. No deployment or browser behavior verification was claimed. Legacy `.mjs` assets were removed after the HTML switched; those source files were on the preview branch, not main.

### Publish preview (owner action)

Historical setup instructions: Repository Settings → Pages → Deploy from a branch → `lead/progress-preview` → `/docs` → Save, then open `/Dashboard/progress/` or the URL GitHub reports. This is a preview deployment, not accepted release. The connector cannot configure Pages. The v3 delivery later reported that Pages was already enabled; it did not independently verify a deployment.
