# Phase 01 test and evidence plan

Status: authored plan only; every proposed command and test remains `NOT_RUN`.

## Frozen scope and revision

| Field | Frozen reference |
|---|---|
| Scope | `DASHBOARD-DEV-v1` |
| Scope manifest | `docs/roadmap/scope-v1.json` (blob SHA `34acb504537b875f323396b1abf58a0566f498f4`) |
| Pre-W3 code/test snapshot | `d44284269262c1c5fef82e8dd03d29f14ee0d48a` on PR #21 ref `integration/w01-foundation` |
| Integrated code/test target | `be8347a2db060a9ddbcf00b72ba10aba4cb7d50f` on manager work branch `integration/w01-final`; PR #21 targets `integration/w01-foundation`, and the docs-inclusive head is in Issue #11 |
| Leaf | `P01-T09-L01` (10 points) |
| Dependencies | Manager-reviewed integrations for `P01-T03-L01` through `P01-T08-L01` |
| Test / final acceptance state | `NOT_RUN` / not granted by this plan |

This proposal is pinned to code/test SHA `be8347a2db060a9ddbcf00b72ba10aba4cb7d50f`. `d44284269262c1c5fef82e8dd03d29f14ee0d48a` is the pre-W3 source snapshot. W1 reporting correction `f069e7e99785c2a786ccbf00968a846b45143902` adds three role-normalization declarations; W1-C5 `8abbbd01cef3000ee7e2ac0ac29ca1bbb89bae80` adds four mission-ledger declarations; W2 adds three UI-contract declarations. The manager-review references at `9528f3292efac2ededb7f49c53e95521042af17b`, `2dd12126c57918325e67ffcd3337dad9bc1917b1`, and `b1ead5d21f380416e0474f1cc5f646e26e788b7a` are historical source-review checkpoints, not the current test target. The current scope manifest blob remains unchanged. An authorized run must use an exact full
revision, named suite, owner authorization, and the manual workflow's separate
owner-configured environment approval. This document does not authorize a
command, a workflow dispatch, final acceptance, or Phase 02 work.

T01 and T02 retain their approved grandfathered 25 points in the scope's
legacy map. They are not retested here. Implementation evidence, authored
tests, authorized test results, manager review, and lead acceptance are
separate records; a passing test does not itself grant implementation points
or acceptance.

The frozen manifest leaves `P01-T09-L01.tests_required` as `null`; that value
is unchanged. Separately, the W01 manager classified test authoring as
`not_applicable` for this leaf because it is an integration/readiness
documentation deliverable with no product behavior. This is a scoped manager
classification, not a claim that the manifest says N/A. Execution remains
`NOT_RUN` for every applicable authored test.

## Synthetic-only preparation

Use only fabricated values, UUIDs, labels, and local disposable resources.
Do not use customer, production, staging, or shared data or credentials.

- Flutter: the current official stable provisioning target is Flutter `3.50.2`,
  revision `7ba05ddf9b7af365a5d690bd7c42718d74a17a75`, with bundled Dart
  `3.14.2`. The Linux x64 archive is
  `stable/linux/flutter_linux_3.50.2-stable.tar.xz`, SHA-256
  `7a625ddf6a3370342e36e9a8b81092150f02455457ba81a17286e1ad0fd71462`.
  Official release metadata, archive documentation, and pub.dev returned HTTP
  200 under enforced unrestricted access on 2026-12-05 ([Issue #12 evidence](https://github.com/abedkilany/Dashboard/issues/12#issuecomment-7432145072)); the earlier
  3.50.1 metadata attempt returned HTTP 403. T03 provisioning and its
  versioned SDK pin, `pubspec.lock`, direct `intl` dependency, and generated
  localization outputs are preserved at integrated code/test target
  `be8347a2db060a9ddbcf00b72ba10aba4cb7d50f`. PR #42 and manager review at
  `2dd12126c57918325e67ffcd3337dad9bc1917b1` are historical delivery evidence.
  Worker-reported setup commands remain separate from widget-test evidence. Follow only
  the official archive/provenance path in `apps/dashboard/SDK-SETUP.md`; no
  mirror, floating channel, or upgrade is in scope. These setup artifacts do
  not constitute widget-test results; execution remains `NOT_RUN` until
  separately authorized for the exact revision.
- PostgreSQL: use a fresh local disposable database named
  `dashboard_test_<name>` and separate migration/app login principals. Apply
  `db/roles.sql`, grant only the documented memberships and `CONNECT`, and
  set `DASHBOARD_TEST_ALLOW_SCHEMA_RESET=1` only for this disposable database.
  The migration fixture resets only the owned metadata schema and version
  table. Use synthetic tenant/event data. Never point the URLs at remote or
  shared databases.
- Compose: copy `.env.example` to a local ignored `.env`, use a synthetic
  password file below `.secrets/` with owner-only permissions, and select a
  fresh disposable project name/volume. Do not put secrets in environment
  values, command arguments, tracked files, logs, or evidence. Ports bind to
  loopback. The stack's API is process-liveness only; it does not connect to
  Postgres or provide dependency readiness.
- T08: use synthetic GitHub fixtures/mocked responses only. The collector is
  read-only; inventory is partial when unsupported files or configured caps
  omit content. Do not publish tokens, private data, or unredacted diagnostics.

## Traceability matrix

Commands below are proposals only, all `NOT_RUN`. The static source inventory at the pinned target is 100 declarations: 2 Flutter + 6 API + 6 migration/RLS + 5 workflow contract + 39 progress Node + 42 progress Python. The 100 count was obtained by source inspection of declaration forms at the pinned code/test target, adding three W1 role-normalization, four W1-C5 mission-ledger and three W2 dashboard regression declarations to the pre-W1 total; no test discovery or execution was run. W10 retired obsolete browser-side reconciliation tests. PR #49 added mission roster/checkpoint coverage; W23/W25 add task-level future/stale worker filtering, mission validation and view assertions. Counts are not execution or measured coverage. T03–T08 test authoring is source-reviewed, with every execution status `NOT_RUN`. Run only after personal owner authorization for exact scope, command, environment, and SHA. T07 workflow dispatch requires a matching owner-authored grant and approval through `owner-test-authorization`.

| Area / scope leaf | Authored coverage and future command | Preconditions / expected evidence |
|---|---|---|
| Flutter shell / `P01-T03-L01` | `flutter test test`. Two widget cases in `apps/dashboard/test/widget/dashboard_home_page_test.dart` cover localized shell labels, metric accessibility semantics, inherited RTL direction, and sample metric rendering. | The command runs with working directory `apps/dashboard`; the exact code/test target is `be8347a2db060a9ddbcf00b72ba10aba4cb7d50f` (historical pre-W3 source snapshot `d44284269262c1c5fef82e8dd03d29f14ee0d48a`). Source/provisioning evidence was delivered historically via PR #42 at `2dd12126c57918325e67ffcd3337dad9bc1917b1`: official Flutter 3.50.2 / Dart 3.14.2, revision `7ba05ddf9b7af365a5d690bd7c42718d74a17a75`, archive SHA-256 `7a625ddf6a3370342e36e9a8b81092150f02455457ba81a17286e1ad0fd71462`, `pubspec.lock`, direct `intl` dependency locked at 0.20.3, and generated localization outputs. Worker-reported setup evidence is `flutter --version`, `flutter pub get`, and `flutter gen-l10n`; `pub get` was repeated after the direct dependency correction. These are setup/artifact commands, not test results. Capture exact SDK/Dart versions, revision, command, exit status, and sanitized logs for future owner-authorized widget tests. See [PR #42](https://github.com/abedkilany/Dashboard/pull/42) and [exact-snapshot manager review](https://github.com/abedkilany/Dashboard/issues/12#issuecomment-7432340084). |
| FastAPI / `P01-T04-L01` | `uv run --locked --extra dev python -m pytest tests`. The manual workflow has the fixed command `python -m pytest tests`. `tests/test_api_contract.py` has six cases for liveness/request ID, stable unknown-route errors, validation input redaction, unexpected error redaction/correlation, and settings bounds. | Use repository dependencies pinned by `uv.lock`; synthetic test settings only. The test runner's Python/pytest availability and versions are not established by the workflow. Capture Python/dependency versions, exact revision, command, exit status, and sanitized logs. The `/health` route proves process liveness only. |
| PostgreSQL migration and RLS / `P01-T05-L01` | Included in `uv run --locked --extra dev python -m pytest tests`; focused authored file: `tests/test_metadata_migrations.py` (six integration cases). | Fresh local `dashboard_test_<name>`, PostgreSQL, `db/roles.sql`, two distinct login URLs, required role grants, and explicit schema-reset opt-in. Evidence should show migration/up-down behavior, role posture, tenant isolation with missing context, and denied cross-tenant writes/DDL/history mutation. Record DB version and safe setup metadata; do not log URLs or credentials. |
| Container smoke C1–C6 / `P01-T06-L01` | `tests/containers/run-smoke.sh --authorized-sha be8347a2db060a9ddbcf00b72ba10aba4cb7d50f` from a clean checkout at the exact code/test target SHA `be8347a2db060a9ddbcf00b72ba10aba4cb7d50f`. | Bash, Git, Python 3.11+, curl, grep/coreutils, Docker Engine 29.10.1 and Compose 5.8.1; access to pull/build pinned linux/amd64 images on a dedicated local disposable Docker context; do not point the Docker CLI at a shared, remote, or production daemon. C1 checks pinned-source assertions and `docker compose config --quiet` (it does not print or inspect a resolved model); C2 DB health and NOLOGIN roles; C3 liveness after dependency startup; C4 unhealthy override blocks API creation; C5 secret mount, no DB/secret API env keys, loopback-only ports; C6 DB health loss while API liveness remains healthy. The runner preflights generated project labels for containers/volumes/networks before cleanup ownership, keeps temp config mode-restricted, rejects dirty or mismatched SHA, and removes only its generated projects/volumes. Do not use `bash -x`. No execution is authorized or recorded. |
| Owner-gated test workflow / `P01-T07-L01` | Static source contract: `node --test tools/ci/tests/manual-workflow.test.mjs` (five cases, including the smoke project collision-preflight contract). Execution capability remains `.github/workflows/manual-tests.yml` only through its `workflow_dispatch` inputs (`suite`, full `revision`, and `authorization_comment_id`); fixed commands are backend `python -m pytest tests` and Flutter `flutter test test`. | Before dispatch, owner comment must contain exact grant marker, selected scope, and full revision, authored by repository owner `abedkilany`; the dispatched revision must match the event SHA. The separate `owner-test-authorization` environment must require owner approval. Its Flutter step uses `working-directory: apps/dashboard` and `flutter test test`; the workflow currently has no SDK or dependency setup, so verify the pinned Flutter 3.50.2 / Dart 3.14.2 toolchain and locked app dependencies are available before authorization. Workflow has no push, pull-request, schedule, or arbitrary-command trigger; authorization uses read-only contents/issues permissions, test job contents-read only, finite 5/30 minute job timeouts, and checkout without persisted credentials. Environment reviewer configuration and main branch protection are external repository settings not verified by this plan. Preserve run URL, SHA, authorized suite, approval evidence, job results, and artifact links. |
| Progress telemetry / `P01-T08-L01` | Node suite: `node --test tools/progress/tests/*.test.mjs` (39 declarations in `core.test.mjs` 4, `owner-inbox.test.mjs` 8, `owner-view.test.mjs` 8, `project-state.test.mjs` 6, `records.test.mjs` 2, `reporting-sources.test.mjs` 1, `ui-contract.test.mjs` 10). Python suite: `uv run --locked --extra dev python -m pytest tools/progress/tests/test_mission_team.py tools/progress/tests/test_owner_inbox_publisher.py tools/progress/tests/test_project_state_publisher.py tools/progress/tests/test_reporting_sources.py` (42 declarations: 13 + 10 + 16 + 3). | Use synthetic fixtures and mocked GitHub API responses; do not provide a GitHub token. W14 added nine publisher evidence cases covering owner records, exact review/PR/ref verification, acceptance separation, queue/dependency/freshness and fail-closed pagination. PR #49 and W23/W25 add mission roster/checkpoint, task-level future/stale filtering, validation and view assertions. Current publisher inventory uses a 150 eligible-text-file cap at 200 KB/file; full recursive tree and uncapped per-resource verification can still affect memory/quota (see R-08-01). Node is not pinned; record `node --version`, Python/uv versions, exact SHA, commands, and per-file results. |

`tests/test_api_contract.py` and `tests/test_metadata_migrations.py` are both
invoked by the root backend command. The six migration cases skip unless the
local guarded PostgreSQL prerequisites and URLs are supplied. The workflow's `all` suite runs fixed backend command `python -m pytest tests` from the repository root and Flutter command `flutter test test` with `working-directory: apps/dashboard`, only after one matching owner grant for `all` and the separate environment approval. The workflow does not provision Python, Flutter, or dependencies. Do not broaden a grant or retry a
failed run without a new owner grant for the new exact revision/run.

## Dependency closure and evidence flow

The scope manifest makes T09 depend on T03–T08. The pre-W3 source snapshot
is `d44284269262c1c5fef82e8dd03d29f14ee0d48a`; the code/test target is
`be8347a2db060a9ddbcf00b72ba10aba4cb7d50f`. Historical T03 provisioning
evidence at `2dd12126` (PR #42) is retained, and its two widget tests remain
`NOT_RUN`. Map any future authorized result to this exact target revision.
T08 telemetry's review or queue state does not constitute final acceptance.
Do not infer passing tests from source review, a merged branch, authored tests,
or an unrun manual workflow.

The evidence bundle for any later authorized execution should identify:

1. Scope ID and exact scope-manifest SHA; integration revision and branch.
2. Owner grant permalink, authorized suite, full SHA, and workflow approval/run
   URL when using GitHub Actions.
3. Tool versions, setup inputs and synthetic resource identifiers, without
   credentials or secret values.
4. Per-suite command, authored test inventory, result counts, exit status,
   sanitized log/artifact links, and limitations or failures.
5. Separate manager review, test execution state, remaining implementation
   debt, and lead acceptance decision. Acceptance must cite the same leaf and
   integration SHA and remain a distinct owner/lead record.

## Provisional workload and measurement proposal

The following is a concrete workload proposal, not a measured or owner-approved
service objective. `API readiness <= 60s` and compressed Flutter artifact
`<= 50MiB` are provisional design budgets only; neither is demonstrated by
this snapshot. The current API route is liveness-only, so the readiness budget
cannot be claimed against it. There is no Flutter build/artifact in this
delivery.

- API/Compose synthetic fixture: create one disposable local PostgreSQL
  database with two fabricated tenants and ten fabricated audit-event rows per
  tenant. Use the documented separate migration/app principals and fresh
  `dashboard_test_<name>` guard for the DB test path. For Compose smoke, use a
  fresh project/volume, the documented synthetic password file, and the same
  fixed two-tenant/20-event fixture only if a later reviewed setup explicitly
  connects the API to metadata; current Compose does not seed or connect this
  data. Keep C1–C6 configuration/startup observations distinct from API
  database-readiness evidence.
- API timing proposal: on one recorded host and pinned runtime, collect ten
  cold starts from a stopped process/container to its first successful
  `/api/v1/health` response, then thirty warm health requests against the same
  live process, recording request start to complete response. For Compose,
  only after separate owner authorization, use the guarded T06 harness at the
  exact authorized SHA and record its DB-health/API-liveness observations;
  do not substitute direct `docker compose` commands. Label these as startup/liveness observations;
  the present API has no dependency-aware readiness endpoint, so it cannot
  produce a true API-readiness measurement. A future readiness probe must be
  specified before using the provisional 60-second budget as an API criterion.
- Flutter artifact proposal: after official SDK/package resolution and a
  future owner authorization for a build, use the current English-only sample
  shell with no customer data, record the release output and its compressed
  archive size (tar.gz), host/OS/architecture, exact SDK/Dart, and source SHA.
  Compare the resulting archive bytes with the provisional 50 MiB design
  budget; it is not a pass/fail threshold until reviewed and approved.

These sample counts and fixture sizes define a reproducible proposal only;
they are not performance limits or acceptance criteria. For any later
measurement, record hardware/OS, tool versions, cold/warm definition, workload
size, sample count, timing boundary, aggregation method and raw synthetic
results. Review representative workloads and numerical thresholds before
benchmark execution. No benchmark, test, build, or performance measurement
was run.

## Risk and debt register

| Item | Current evidence / impact | Owner action or exit condition |
|---|---|---|
| Flutter provisioning and reproducibility | T03 is complete and manager-reviewed via PR #42 at integration SHA `2dd12126c57918325e67ffcd3337dad9bc1917b1`. The official Flutter 3.50.2 / Dart 3.14.2 metadata identifies revision `7ba05ddf9b7af365a5d690bd7c42718d74a17a75` and archive SHA-256 `7a625ddf6a3370342e36e9a8b81092150f02455457ba81a17286e1ad0fd71462`; official endpoint evidence is [Issue #12](https://github.com/abedkilany/Dashboard/issues/12#issuecomment-7432145072). The lockfile and generated localization outputs are integrated and reviewed ([manager review](https://github.com/abedkilany/Dashboard/issues/12#issuecomment-7432340084)). | Keep the verified SDK pin and generated artifacts with the reviewed source. The remaining T03 widget tests require separate owner authorization for the exact scope/revision and remain `NOT_RUN`; no mirror or upgrade. |
| API is not dependency-ready | Health reports process liveness and Compose C6 documents that later DB health loss may not affect API health; API does not currently connect to Postgres. | Keep readiness claims bounded to liveness; design and review dependency-aware readiness before treating the 60s proposal as measurable API readiness. |
| PostgreSQL prerequisites | Migration/RLS cases require an isolated local PostgreSQL instance, bootstrap roles, two login principals and opt-in schema reset. No database was provisioned or contacted. | Provision only a fresh local synthetic database under the documented guard before any authorized run. |
| Compose host prerequisite | Docker Engine `29.10.1` / Compose `5.8.1` are reference targets from official release metadata in `DEV-STACK.md`; no install or binary verification occurred. Other-architecture emulation is unexercised. | Verify exact host tools/architecture and retain safe evidence before authorized C1–C6 run; do not substitute floating versions. |
| Workflow environment / repository protection | Workflow code cannot confirm environment reviewers. Issue #7 records main protection as unprotected in metadata with classic protection inspection denied; owner setup is external. | Owner verifies/configures `owner-test-authorization` reviewer and repository branch protection in settings before dispatch. This plan changes no settings. |
| T08 inventory boundary | Current central publisher fetches at most 150 eligible text files of up to 200 KB each; the recursive tree response is still loaded before that cap, and verification requests have no independent per-refresh budget beyond caching. Pagination is capped at 20 pages per collection. | Retain `complete`/partial flags and limitations in evidence; never present inventory counts as coverage or execution. |
| Dependency/license and final acceptance debt | Existing T05/T06 documentation records dependency/license inventory work open; test authoring and manager review do not settle lead acceptance. | Track debt against its owner/task; reconcile scope leaves and acceptance separately at the gate. |

## Phase gate matrix and current status

| Gate | Evidence required | Snapshot status |
|---|---|---|
| Scope and revision | Approved `DASHBOARD-DEV-v1`, scope manifest, exact integration SHA | Target SHA `be8347a2db060a9ddbcf00b72ba10aba4cb7d50f`; pre-W3 snapshot `d44284269262c1c5fef82e8dd03d29f14ee0d48a`; scope manifest blob `34acb504537b875f323396b1abf58a0566f498f4` |
| Dependency closure | Manager-reviewed T03–T08 integration records on the same integration revision | Assignment says prerequisites integrated; verify exact leaf records at the eventual gate |
| Authored functional coverage | 100 source-reviewed declarations across Flutter, API, migration/RLS, workflow contract, and progress Node/Python suites; T06 C1–C6 shell harness. T09 test authoring is `not_applicable` under W01 manager classification for this docs/readiness-only leaf; the manifest's `tests_required:null` remains unchanged. | Counts are source-only, not test discovery or execution; all T03–T08 execution remains `NOT_RUN`; T06 harness is authored and not run. Do not infer the manager classification from the manifest null value. |
| Tool and fixture reproducibility | SDK/lock/generated localization; Python lock; isolated PostgreSQL; Docker/Compose versions; Node/runner versions; synthetic-only setup | T03's pinned Flutter SDK, lockfile, and generated localization are integrated and manager-reviewed. DB and Docker hosts unverified; runner/environment settings external; no behavioral test run |
| Authorized execution | Owner-authored exact scope/suite/full-SHA grant and required manual-workflow environment approval | Not supplied by this plan; no dispatch or execution |
| Test evidence | Per-case results, exact SHA, tool versions, safe logs/artifacts, failures/limitations | `NOT_RUN` for Flutter, FastAPI, PostgreSQL, Compose C1–C6, workflow, and all progress suites; no tests/builds/lint/type checks/discovery/CI |
| Final acceptance | Separate lead/owner acceptance record for exact leaf/SHA after evidence review | Not performed; T09 issue remains open until manager review and explicit gate disposition |

This document is authored on the PR #21 branch from pre-W3 SHA `d44284269262c1c5fef82e8dd03d29f14ee0d48a`; the integrated code/test target is `be8347a2db060a9ddbcf00b72ba10aba4cb7d50f`; the docs-inclusive PR head is recorded in Issue #11. No tests,
discovery, builds, database operations, Docker operations, workflow dispatch,
lint, typecheck, validation, or benchmark were run as part of authoring this
plan. T03 worker-reported SDK/package setup commands are recorded above as
delivery evidence; no test execution is reported. All test-execution status
remains `NOT_RUN`.
