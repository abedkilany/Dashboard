# Progress reporting and evidence contract

Documentation checkpoint: W01 V4.2 integration candidate, sourced from current main `6682f57928eb06d5c1ff4ec91e89ad13e33b9955` and Arabic preview `c4867bd0e819f1194c3a2bb2dc9a1361f9933c32`. The candidate uses one central project-state snapshot for progress, queue and worker reports while preserving an independent decision inbox. This is not a claim of final lead acceptance or verified Pages deployment.

Current mission evidence baseline: Phase 01 is 100/100 development points, project development is 100/1,000, and final accepted project points are 25/1,000. Applicable application tests are `NOT_RUN`.

## Reporting source registry

`reporting-sources.json` is the versioned configuration shared by the Python publishers and browser clients. W01 currently uses registry Issue #10, manager Issue #11, preview PR #9, integration PR #21, mission leaves P01-T03-L01 through P01-T09-L01, and report branch `reports/owner-inbox`. Browser clients fetch the registry beside their served modules and use the configured report branch for both central snapshot URLs. New missions should update these values and the workflow issue-comment filter together. The publisher accepts comments only from the configured registry and manager issues; the browser's fallback reads only open decision issues plus the configured registry comments. Scope and mission task weights continue to come from `docs/roadmap/scope-v1.json`; the registry does not change project scope or authorize implementation. The issue-comment filter intentionally remains limited to the current W01 issues rather than starting a broad event trigger.

## Current browser source boundary

`ui.js` reads project progress, worker status, queue, inventory and SDK metadata only from the central project-state snapshot. It does not call a browser-side collector or verify progress from GitHub branches, PRs or repository trees. The owner decision path refreshes its own inbox snapshot; its fallback reads only open issues and the configured registry comments, and its record parser accepts `owner_request` records only. The retired browser reconciliation helpers and tests were removed. The dated first-paint snapshot remains visible only with a prominent stale/refreshing notice until the central report has fresh source timestamps. A failed refresh keeps both that notice and the detailed error/freshness line visible.

The `Historical pre V4.2 source checkpoint` sections below preserve earlier queue, inventory and provisioning notes for provenance. Their statements that the preview lacked a queue or that T08 was pending describe earlier revisions and are not current status. The later V4, V4.1 and V4.2 sections document reporting architecture changes after that checkpoint.

## Historical pre V4.2 source checkpoint

## Source and evidence snapshots

At the earlier V3 checkpoint, preview PR #9 was at `2e51b8fe81200342d1e0146bef5a9d3fea0509b1`, against `main` `99cf3f1eceee11ade4e317b1f86467767610590a`. Its source and status are historical; the newer V4.2 candidate consumes the central report and renders the dependency queue, review state and checkpoint freshness described below.

T08 telemetry PR #28, UI PR #31, queue tests PR #34, records tests PR #35, and freshness tests PR #33 are merged into `task/p01-t08`, now at `72aaf31da2fb34350a3a044cbde9652bf6e20557`. Documentation review remains pending in PR #32; all tests remain NOT_RUN. Draft PR #22 points at the current task-branch head and remains open against the preview branch; it is not merged. T08 changes are not integrated into PR #9 or `integration/w01-foundation`; do not describe their queue or freshness behavior as deployed or currently visible in Pages.

Current review references: PR #9 preview head `2e51b8fe81200342d1e0146bef5a9d3fea0509b1` (open, base `main`); PR #22 T08 head `72aaf31da2fb34350a3a044cbde9652bf6e20557` (open draft, base PR #9); PR #21 W01 integration head `f8ca2e3ea995e8d3d14715b5a464cbcea019c414` (open draft, base `main`). PR #32 contains this documentation update and remains open; its base is the current T08 task branch.

The W01 integration branch contains manager-reviewed T03–T07 source integrations. PR #21 is not merged to `main`; its state does not imply final lead acceptance.

## Approved scope and current W01 queue

The approved baseline is `DASHBOARD-DEV-v1`, 52 leaves and 1,000 points, in `main` at `docs/roadmap/scope-v1.json`. The approved legacy map contributes 25 accepted points: 10 for P01-T01-L01 and 15 for P01-T02-L01. Legacy credit is grandfathered and does not need a current W01 manager-review event. No parent issue receives duplicate credit.

Queue evidence below was reconciled from W01 Issue #11, the leaf issues #12–#16, and structured T08 records on #10 at the 23:09 UTC checkpoint. The consolidated exact-SHA manager-review record is [Issue #11 comment 7426724672](https://github.com/abedkilany/Dashboard/issues/11#issuecomment-7426724672); the T08 continuation assignment is [Issue #10 comment 7426767682](https://github.com/abedkilany/Dashboard/issues/10#issuecomment-7426767682). The queue is a dated manager reconciliation; the still-open preview does not yet calculate it.

| Leaf | Evidence-based state | Dependency / next transition |
|---|---|---|
| P01-T01-L01 | Accepted legacy evidence; 10 points | No remaining dependency |
| P01-T02-L01 | Accepted legacy evidence; 15 points | No remaining dependency |
| P01-T03-L01 | Source integrated and manager-reviewed; provisioning debt remains | Review prerequisite is cleared. Flutter lockfile and generated localization output are missing, so T03 earns no new weighted implementation credit yet. |
| P01-T04-L01 | Manager-reviewed and integrated | Six authored behavior tests; no execution. Dependency for T05 is cleared. |
| P01-T05-L01 | Manager-reviewed and integrated | Six authored migration/security cases; no database or test execution. Dependency for T06 is cleared. Dependency/license inventory remains open. |
| P01-T06-L01 | Corrected, manager-reviewed and integrated | Original PR #26 plus `.dockerignore` correction PR #27 are included at the current integration SHA. Smoke specification authored; no build, container start, or test execution. |
| P01-T07-L01 | Manager-reviewed and integrated | Four static workflow contract cases; no workflow dispatch or test execution. Hosted toolchain/dependencies and owner environment/protection setup remain external prerequisites. |
| P01-T08-L01 | In progress | Telemetry, UI, queue/records/freshness tests are merged into the task branch. Documentation review remains pending before preview/W01 integration. |
| P01-T09-L01 | Not started; waiting on T08 | Start after T03–T08 have manager-reviewed integration evidence and dependency closure. |

T03's review satisfies other leaves' manager-review prerequisite while its own reported lockfile/localization debt still prevents weighted completion credit. A manager review, integration record, or worker delivery is not final lead acceptance.

## Weighted implementation, manager review, and acceptance

Structured records are appended to public comments on Issue #10 in fenced `~~~dashboard-report` blocks. Use schema version `1.0`, a stable `report_id` for each event, an ISO-8601 UTC `timestamp_utc`, exact leaf/scope IDs, and safe evidence. Only comments authored by the repository owner and linked to this repository are collected. Report the requested model separately from runtime verification; unavailable runtime identity is `RUNTIME_UNVERIFIED`.

A `manager_review` is a separate report type and never grants implementation points or acceptance by itself. It records `status: "reviewed"`, `scope_id`, `leaf_id`, the exact 40-character `integration_sha`, `integration_ref` such as `integration/w01-foundation`, and an Issue #11 `manager_review_evidence` comment URL. Verification requires the linked Issue #11 comment to be owner-authored, to match the URL and issue, and to contain the literal `MANAGER REVIEW: REVIEWED`, exact leaf ID, and exact integration SHA. The named `integration/*` branch must currently point at that same SHA. In the current publisher, a review is verified as part of validating a matching delivery; a standalone `manager_review` record is not added to the reconciled progress evidence and cannot independently satisfy a queue dependency or produce a `reviewed` queue row.

A weighted implementation delivery is a distinct `type: "delivery"`, `status: "implemented"` record with scope and leaf IDs, PR number, exact PR head SHA, integration SHA, safe owner-comment evidence, `manager_review_status: "reviewed"`, `manager_review_evidence`, and the matching `integration_ref`. The PR/ref must prove integration: either a merged PR whose merge SHA and head SHA match and whose base is `main`, or an open repository-owned `integration/*` PR whose head and branch SHA match and whose base is `main`. The linked, verified manager-review record must match the delivery's scope, leaf, integration SHA, ref, and evidence URL. The verifier emits `verified: true` and `manager_review_verified: true` only after both integration and review checks pass.

The retired V3 browser helper `computeProgress` used these evidence rules; current progress reconciliation runs in the central Python publisher. It credits only verified, manager-reviewed deliveries tied to the approved scope/leaf, a full integration SHA and safe evidence, `status: "implemented"`, and reviewed tests or `not_applicable`. The approved legacy map is the explicit grandfathered exception. A worker status, open PR, review-only record, authored test, or manager approval alone adds no implementation credit.

Acceptance is separate. An `acceptance` record must match the delivery's scope, leaf, and integration SHA and link to an owner-authored comment containing `LEAD ACCEPTANCE`, the exact leaf ID, and the exact SHA. Verified implementation without that separate lead evidence remains implemented but unaccepted. Issue closure, PR merge, and a manager review do not imply acceptance.

The current record parser rejects non-owner comments, URLs outside the repository, invalid JSON, unsupported types, schema versions other than `1.0`, report IDs longer than 180 characters, and unparseable timestamps. The latest timestamp wins for duplicate `(type, report_id)` pairs. It does not validate per-type required fields, status enums, timestamp timezone, canonical worker IDs, or semantic consistency; producer discipline and later verification remain necessary.

## Queue and freshness behavior in T08 source

The current T08 publisher derives task rows from the approved manifest, reconciled progress evidence, and latest worker events. Queue dependencies are met by evidence in the reconciled progress map: an approved legacy mapping or a verified implementation delivery with its matching manager review. A standalone manager-review record does not currently satisfy a dependency. The publisher emits `accepted`, `implemented`, `delivered`, `blocked`, `in_progress`, `ready`, `planned`, and `stale` queue statuses. Its counts structure reserves a `reviewed` counter, but no current branch emits that status. A worker report with status `delivered` or `reviewed` maps to queue status `delivered` until a verified implementation delivery exists. Lead acceptance remains separate: a verified implementation without an exact-SHA acceptance record maps to `implemented`; only the matching accepted record maps to `accepted`.

For W01, the seven P01-T03–T09 leaves use paired manager-review and delivery records. Once the final integration SHA is fixed, refresh each leaf's `manager_review` and `delivery` records to that same exact SHA and integration ref, with matching owner-authored Issue #11 evidence and the PR/ref evidence required above. Those verified pairs appear as `implemented`, not `reviewed`, and do not increase accepted points. Keep final acceptance at the existing 25/1,000 unless separate exact-SHA lead acceptance is recorded. Keep every applicable execution status `NOT_RUN` until authorized evidence exists. A future requirement to show review-only leaves as `reviewed` would need a publisher change and regression coverage before the documentation can claim that behavior.

Worker reports are grouped by task and canonical `worker_id`; only each worker's latest report is retained for the row. Among those per-worker reports, the latest fresh report is selected for status while all observed worker IDs remain visible. At more than 120 minutes old, an assignment/progress, blocked, delivered, or reviewed report is stale and cannot keep the task `in_progress`, `blocked`, or `delivered`. The queue exposes the stale condition instead of treating an old report as current. Fresh manager activity and verified task evidence retain their own precedence.

Manager activity is parsed only from an owner-authored Issue #11 comment headed `W01 manager checkpoint`. `Manager active: <leaf-id>` selects the active task. `Manager active: none` or `clear` clears it. After 120 minutes, an active checkpoint expires; the checkpoint metadata retains its original timestamp and evidence URL with status `expired`. The exact 120-minute boundary is still active; expiry begins after it. Worker comments, future task mentions, and non-owner comments are not manager activity.

These behaviors belong to the T08 source branch under review; the old preview PR #9 does not yet render them. The collection continues to depend on public API pagination, owner comment availability, the reported integration branch, and successful GitHub/raw-file requests. Partial failures retain last-known data with current error information, so a recent collection time alone does not guarantee every section is fresh.

## Inventory and telemetry limits

Main and preview source inventories are pinned to exact SHAs. T08 inventory reads supported tracked text files, excludes generated and vendor paths, skips files larger than 200,000 bytes, and fetches at most 40 eligible files. The recursive tree response is still fetched and parsed in full before that per-file cap applies, so the cap does not bound tree-response memory or size. A truncated Git tree, skipped file, fetch failure, or cap makes the inventory incomplete. Classification and declaration/test counters are conservative line-based estimates, not compiler or complete AST results. Dynamic and parameterized tests may not be identified. Zero, unavailable, partial, and complete are distinct states.

GitHub issue pagination follows only API-host next links and stops at 20 pages (at most 2,000 comments at 100 per page); exceeding that limit fails the group as incomplete. The report registry is a current per-worker/tool/debt/incident snapshot, not a durable event database. Test-run records are claims only: verified execution, pass/fail, and coverage remain unavailable. The preview has no server-side event intake, durable reconciliation ledger, background refresh while hidden, or verified test-run artifact handling. PR/review verification has within-refresh caches but no independent request budget beyond the report/comment input limit. Large trees or many verification requests can still use memory or GitHub rate quota. Public API quotas, pagination/source gaps, unsupported syntax, cached same-SHA results, and network failures limit freshness and completeness.

## Authored tests and execution state

The W01 delivery records report the following authored coverage: T03 has two Flutter widget cases; T04 has six API behavior cases; T05 has six migration/security cases; T06 has an authored C1–C6 smoke specification; T07 has four static workflow contract cases. T08 has the original 19 static test declarations and authored core, telemetry/record, queue, freshness, and UI contract cases; these test files are now in the task branch. All checks are authored only and NOT_RUN. Documentation review remains pending in PR #32. These are inventories of authored checks, not execution evidence.

All application tests, T08 tests, database operations/migrations, builds, container starts, smoke checks, lint, typecheck, validation, benchmarks, and CI/workflow dispatch remain `NOT_RUN` under the owner authorization rule. Dependency lock generation (`uv lock`) is recorded for T05; it is not test execution. No Pages deployment has been independently verified.

## Flutter SDK provisioning debt

T03 reported a pinned baseline of Flutter 3.50.1, revision `ae9b586f34a8443573f82ef57c3bf914a908cbf7`, with bundled Dart 3.14.0. This is a reported target, not an installed SDK observation. The official Flutter release metadata request returned HTTP 403 in the original worker session. At the later manager check, the selected instance still had restricted network policy; no HTTP check was made from that session, and no SDK install is recorded. The check and provisioning status are documented on [Issue #12 comment 7426439697](https://github.com/abedkilany/Dashboard/issues/12#issuecomment-7426439697). The worktree has no `pubspec.lock` and no generated localization output. Those provisioning artifacts remain open debt; no SDK upgrade, doctor, build, or generation run is claimed.

## Earlier preview history

PR #9's v3 delivery reported 19 static test declarations, weighted progress against the approved baseline, separate main/preview inventories, limited legacy elapsed checkpoints, structured reports, historical SDK/debt fields, and last-known refresh behavior. Its delivery did not provide server-side persistence, exact AST coverage, verified test execution, runtime-model verification, or independently verified Pages deployment. Keep this history separate from the unfinished W01 T08 integration.

## Owner-facing Arabic decision inbox (V4)
The published project-control page is Arabic/RTL by default; the commercial product remains English-first under Operating Rule 1. Original detailed telemetry is preserved in the collapsible engineering section (English). The manager must create an explicit GitHub decision issue with a DEC/DR ID or owner-decision label for every genuine owner action, and post the following structured record on #10. Use a concise Arabic summary when possible (English original is retained in the linked issue). Mark status resolved with a newer record for the same request_id and close the issue after documented resolution. Do not label ordinary reviewed/delivered work or worker-only blockers as owner decisions. A decision remains visible until its own issue/record is resolved; unrelated checkpoints cannot hide it. Missing/stale issue or registry data must be shown as unknown rather than a confident all-clear. Never expose secrets. 
~~~dashboard-report
{"schema_version":"1.0","type":"owner_request","report_id":"<stable event identifier>","request_id":"<DEC or DR identifier>","timestamp_utc":"<UTC>","status":"open","issue_number":0,"summary_ar":"<brief Arabic description>","summary":"<original decision summary>"}
~~~
V4 changes presentation only and extends explicit decision collection. Preserve the existing integration and reporting evidence. No tests are executed by this change.

## V4.1 independent decision synchronization
Decision metadata is generated centrally by main's .github/workflows/owner-inbox.yml and tools/progress/publish_owner_inbox.py, published to reports/owner-inbox:owner-inbox.json on issue changes, registry comments and ten-minute reconciliation. The browser reads that small public snapshot every minute; when stale/unavailable, it independently reads only open issues and #10 records. A snapshot older than 30 minutes is not a current all-clear. Failed collection preserves known requests and their original timestamp. Telemetry errors cannot change the decision banner. The separate reporting workflow is explicitly not test CI; all application and collector tests remain NOT_RUN until owner authorization. The workflow writes only to its reporting branch in source, not application branches. GitHub scheduling and delivery may be delayed; the banner reports unknown if neither source succeeds.

## V4.2 — Central project state and review continuity
Main's reporting-only workflow publishes `project-state.json` separately from the decision inbox. The Arabic preview reads both central snapshots; browser-side repository-wide inventory/reconciliation is not used. The publisher verifies latest structured delivery records and manager reviews against PR and integration refs, retains dated prior totals when reconciliation is incomplete, and derives worker status from canonical reports and explicit manager checkpoints. Main, preview and integration inventories remain separate static estimates with partial/unsupported counts identified. The source registry currently selects W01 issues #10/#11 and PRs #9/#21; those source IDs can be updated for future missions, while the workflow issue-comment filter must be updated with new issue IDs. No test execution or product acceptance is implied.
