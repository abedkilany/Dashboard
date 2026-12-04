# Progress telemetry v3 — reporting contract

Status: W01 P01-T08-L01 implementation is under manager review in PR #22, based on the existing owner-authorized v3 preview at lead/progress-preview SHA 2e51b8fe81200342d1e0146bef5a9d3fea0509b1. The preview branch remains the Pages source; PR #9 is still open. This document does not claim a merge to main or a verified current Pages deployment. The static client reads public GitHub API and raw files without credentials or write permissions; it polls while visible every five minutes, caches the published snapshot locally, and preserves last-known groups when refreshes fail. It does not execute repository code or tests.

The approved baseline is `DASHBOARD-DEV-v1`, 52 leaves / 1,000 points, from `main` `docs/roadmap/scope-v1.json`. The explicit legacy evidence credits 25 points to T01/T02. A delivery report or worker status does not add reviewed implementation or acceptance credit by itself. Project-wide weighted progress is only meaningful against this approved denominator; unresolved test applicability remains unknown until frozen in a task contract. Test execution status stays separate from implementation and acceptance.

## Current W01 queue snapshot

Snapshot reconciled at 2026-12-04 22:36 UTC from the latest W01 manager checkpoint on Issue #11, leaf issue bodies, worker reports and structured records on #10. The browser now derives a task queue from the approved scope graph, latest structured worker reports, verified implementation evidence and the latest explicit manager-active checkpoint. It reports task state from those inputs; it does not establish acceptance or review on its own.

| Leaf | Current evidence-based state | Dependency / next transition |
|---|---|---|
| P01-T01-L01, P01-T02-L01 | Accepted legacy evidence, 25 points total | No remaining dependency |
| P01-T03-L01 | Integrated for downstream review; Flutter lockfile/generation provisioning gap remains | Initial Flutter SDK is absent and official metadata retrieval returned HTTP 403; `pubspec.lock` and generated localization output remain missing |
| P01-T04-L01 | Manager-reviewed and integrated at `64f160094321eab95d5d635bdd8193cf2c4fccff` | T05 is active; full dependency/license inventory remains a follow-up debt |
| P01-T05-L01 | Manager-reviewed and integrated at aa8abc6816e658645bce7982882f7646e086c596 | Six authored tests reviewed, NOT_RUN; dependency/license audit remains open |
| P01-T06-L01 | Not started; blocked by dependencies | Start after manager-reviewed T03, T04 and T05 integrations |
| P01-T07-L01 | Manager-reviewed and integrated through PR #23/#24 at ad7fa32228ad35d908dc86f2723e4a910dd0a4f6; static contract tests authored | Workflow remains dispatch-only and depends on owner grant/environment approval; hosted runner toolchain/dependencies are not set up; no workflow run or settings change |
| P01-T08-L01 | In progress; manager queue/reporting source and worker-authored docs/tests are under review in PR #22 | Integration extends preview source without changing Pages configuration; all authored tests remain NOT_RUN |
| P01-T09-L01 | Not started; blocked by dependencies | Start after manager-reviewed T03–T08 integrations |

T04's reviewed delivery is integrated at 64f160094321eab95d5d635bdd8193cf2c4fccff and T05's at aa8abc6816e658645bce7982882f7646e086c596. T03's source is integrated but its frozen reproducibility requirements are incomplete. T07's manual workflow and four authored static contract cases are integrated at ad7fa32228ad35d908dc86f2723e4a910dd0a4f6; authored test review is complete and execution is NOT_RUN. The hosted runner currently has no toolchain/dependency setup, and owner environment/protection configuration remains outside this task. PR #9 remains the Pages preview source; its open state is not a merged T08 acceptance record. A blocked task does not block independent ready work.

### Queue derivation contract and present gap

Use the approved scope manifest for stable leaf IDs, points and hard dependencies; use the parent/leaf issue contract for frozen task scope; use the latest manager checkpoint on #11 and leaf issue checkpoints for actual owner/status, evidence and next action. Preserve task status separately from test state and final acceptance:

- `planned` has no dispatch evidence; `ready` means every hard dependency has manager-reviewed integration evidence at a traceable SHA.
- `in_progress` requires a current assignment or progress checkpoint; `delivered` means a worker reported delivery and manager review is pending.
- `manager-reviewed implemented` requires source review plus a verified integration record; it is not final acceptance. `blocked` applies only while a hard dependency or decision prevents that leaf from progressing.
- `accepted` requires the separate lead acceptance evidence for the exact scope, leaf and integration SHA. A closed issue, worker report, open PR, or authored test is not acceptance evidence.

`telemetry.js` reads the approved manifest, structured worker records on #10 and explicit `Manager active:` entries in #11 checkpoints. It uses verified delivery evidence for implemented/accepted states and manifest dependencies for planned/ready states. Worker `assigned`/`in_progress`, `delivered`/`reviewed`, and `blocked` states are displayed separately from implementation and acceptance. This is a best-effort queue projection: the parser does not independently validate worker identity or record required fields, and a worker's latest record per task is used. A verified delivery record establishes structural PR/ref evidence for implementation, not manager source review. Manager review remains a separate human checkpoint on W01 Issue #11 and is not independently validated by this parser. A stale or failed source is visibly marked and can leave a last-known queue on screen.

## Structured records on Issue #10

Append one fenced `~~~dashboard-report` JSON object to a public comment on Issue #10 for each assignment, progress checkpoint, delivery, review/integration, blocker, acceptance, SDK observation, debt update, incident or test-run report. Use schema version `1.0`, a stable report ID per event, an ISO-8601 UTC timestamp and actual safe evidence. Never include secrets, credentials, customer data or private schema details. Report the requested model and runtime verification separately; for the current workers, report `gpt-6-luna` as requested and `RUNTIME_UNVERIFIED` where runtime identity is unavailable.

Worker identity is the stable canonical agent ID, such as `/root/p01_t03_flutter`; `task_id` is a stable leaf ID such as `P01-T03-L01`. Use one record per observed worker event. Keep `assigned_at_utc` fixed across updates to that assignment, set `delivered_at_utc` only on delivery, and include the exact current task branch/head SHA and one actionable `next_step`. Recommended lowercase statuses are `assigned`, `in_progress`, `delivered`, `blocked`, and `reviewed`; the parser does not validate this status vocabulary, so producers must use it consistently. `reviewed` means manager review is recorded; it must not be used to imply acceptance.

~~~dashboard-report
{"schema_version":"1.0","type":"worker","report_id":"<stable-event-id>","timestamp_utc":"2026-12-04T22:00:00Z","worker_id":"/root/p01_t03_flutter","task_id":"P01-T03-L01","status":"in_progress","assigned_at_utc":"2026-12-04T21:56:55Z","delivered_at_utc":null,"head_sha":"<40-character-task-head-sha>","next_step":"Complete source review and report exact delivery evidence."}
~~~

For an implementation delivery, report one stable leaf, the exact scope, PR number, exact PR head SHA, and integration SHA. Include `integration_ref` for an open, repository-owned `integration/*` branch. `test_authoring` is `reviewed` or `not_applicable` only after the task's test-authoring work is actually reviewed; record `NOT_RUN` separately for execution. Record `accepted` only in a separate acceptance type with an exact lead acceptance comment URL.

~~~dashboard-report
{"schema_version":"1.0","type":"delivery","report_id":"<stable-event-id>","timestamp_utc":"2026-12-04T22:00:00Z","scope_id":"DASHBOARD-DEV-v1","leaf_id":"P01-T03-L01","status":"implemented","test_authoring":"reviewed","pr_number":19,"head_sha":"<exact-40-character-PR-head>","integration_sha":"<exact-40-character-integration-sha>","integration_ref":"integration/w01-foundation"}
~~~

Other supported types are `acceptance`, `test_run`, `sdk`, `debt`, and `incident`. Keep worker assignment status, implementation record, authored-test review, execution evidence and lead acceptance distinct. Only the repository owner's public issue comments are collected. This is repository-account provenance, not independent proof of a specific agent's identity.

### What the current parser verifies

`telemetry.js` accepts a record only when the comment author is the repository account, the comment URL is under this repository, the JSON parses, schema version is `1.0`, `report_id` is a string of at most 180 characters, type is supported and `timestamp_utc` parses. For a duplicate `(type, report_id)`, the record with the later timestamp replaces the prior one; equal timestamps are resolved by later traversal order. It does not validate per-type required fields, task/status enums, canonical worker IDs, timestamp timezone, or that a correction is semantically compatible. Reuse an ID only to correct the same event; otherwise allocate a new one.

The registry shows the latest record per `worker_id`, `tool`, `debt_id`, or `incident_id`; worker entries are therefore a current per-worker snapshot, not per-task history. A worker reassigned to another task replaces that worker's registry row, while old records remain on #10. The current UI renders `worker_id`, `task_id`, status, report timestamp, and elapsed assigned-to-delivered time when both timestamps parse. It does not validate that elapsed time is nonnegative or that report `head_sha` matches a GitHub ref.

For weighted progress, `computeProgress` validates the approved scope manifest and only credits the explicit legacy map or delivery records marked verified with a matching scope/leaf, full 40-character integration SHA and safe in-repository evidence. `verifyDeliveries` checks a merged PR's merge SHA, head SHA and base `main`, or an open PR from the repository-owned `integration/*` branch whose reported integration SHA equals the branch head. It does not verify manager approval/review events or branch protection. Treat `verified` here as structural PR/ref verification, not manager review. Acceptance is checked separately against an owner-authored issue comment containing `LEAD ACCEPTANCE`, the leaf ID and exact integration SHA.

Test-run reports remain unverified claims. The UI can show the count of reported run records, but `verifiedExecuted`, `verifiedPassed` and `verifiedFailed` remain unavailable; coverage is not measured. Authored test declaration counts are static estimates and never imply execution or pass status.

## Collection, freshness and reconciliation

The page polls every five minutes while visible. Main-page issue/report/inventory groups retain their previous values when a group fails; failed groups add an error and make the source label `Partial refresh`. The page compares its oldest successful main-page group timestamp with a 15-minute threshold for `STALE DATA`. Telemetry separately shows freshness for `scope`, `main`, `preview`, `records`, `activity`, `flutterRelease`, and `progress`, with a 120-minute stale threshold. Embedded and local-storage snapshots remain viewable as last-known data.

Telemetry collection independently attempts the approved scope, main inventory, preview inventory, #10 structured records, legacy activity, and official Flutter stable-release metadata. A successful group updates its own timestamp; some inventory/scope successes reuse data cached at the same SHA, so this timestamp is a successful collection/reconciliation time, not always a new source fetch time. A failed group preserves the previous value and adds a current error; weighted progress is preserved when records or verification fail after a prior value exists. `observedAt` advances for each collection attempt, including partial attempts. The UI shows each telemetry source's freshness, current collection errors and collection time. A cached same-SHA result can refresh its group timestamp without fetching the source again; inspect the source SHA, per-record timestamp, group time and collection error together.

When a feed recovers, reconcile it from GitHub on the next refresh and replace the retained group only after successful fetch and parsing. Errors are current-attempt errors and clear after a later successful attempt; preserve prior values but label partial/error state until then. The issue comment history is append-only; a corrected event uses the same type/report ID with a later timestamp. No server-side event intake, persistent reconciliation ledger, or background refresh while the page is hidden is implemented. The queue is recomputed on each successful client telemetry refresh; manager milestones are recorded manually on #11 and worker/implementation evidence is reconciled from GitHub comments and refs.

The page's legacy elapsed-time panel is parsed from free-text comments on Issue #6 and currently identifies the P01-T02 assignment/delivery checkpoint. It is not actual CPU time or a reliable elapsed duration for current W01 task assignments. Structured worker elapsed time is only the difference between parseable assignment and delivery timestamps in the latest per-worker record; it is not a runtime measurement.

## Inventory and limitations

Main and preview inventories are pinned to exact SHAs. Static source inventory considers up to 40 supported tracked text files, each no larger than 200 KB; unsupported files and excess files limit completeness. Declaration counts are conservative language-specific line estimates, not complete AST analysis. Test declarations are discovered statically; dynamic/parameterized tests require canonical IDs in reviewed manifests. Partial inventories are labeled observed/partial, not complete. File classification and parser coverage can misclassify syntax; zero, unavailable and partial must remain distinct.

The official Flutter release monitor reads public Linux stable-channel metadata and reports the observed Flutter/Dart versions and time. It installs or upgrades nothing. API quotas, incomplete comment history, transient network failures, and unsupported source syntax limit results. The client does not publish, deploy, write to GitHub, or trigger tests. Any Pages configuration is owner-controlled.

## Telemetry v3 delivery evidence (history)

The v3 preview was delivered on `lead/progress-preview` via PR #9 with the approved 52-leaf / 1,000-point denominator and 25 points of explicit T01/T02 legacy credit. It added weighted and per-phase progress, separate main and preview inventories, static source/declaration/test counters, limited legacy elapsed checkpoints, structured records, historical SDK observations, official stable Flutter metadata collection, debt and incident display, and independent collection with last-known fallback. Nineteen test declarations were authored; execution is `NOT_RUN`. No event server, server-side persistent reconciliation, exact AST coverage, test-run verification, or runtime-model verification was delivered. The delivery reported that Pages was already enabled, but deployment was not independently verified. PR #9 remains unmerged in the W01 checkpoint and T08 remains open pending review/integration.
