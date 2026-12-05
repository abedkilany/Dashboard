# Phase 01 test and evidence plan

Status: authored plan only; all execution is `NOT_RUN`.

## Frozen scope and revision

| Field | Frozen reference |
|---|---|
| Scope | `DASHBOARD-DEV-v1` |
| Scope manifest | `docs/roadmap/scope-v1.json` (blob SHA `34acb504537b875f323396b1abf58a0566f498f4` at the frozen code snapshot) |
| Code snapshot for this plan | `2dd12126c57918325e67ffcd3337dad9bc1917b1` (`integration/w01-foundation`; T04–T08 behavior sources are unchanged from `9528f3292efac2ededb7f49c53e95521042af17b`) |
| Leaf | `P01-T09-L01` (10 points) |
| Dependencies | Manager-reviewed integrations for `P01-T03-L01` through `P01-T08-L01` |
| Test / final acceptance state | `NOT_RUN` / not granted by this plan |

The plan is specific to the frozen snapshot above. Recheck the branch and scope
manifest before any future run. An authorized run must use an exact full
revision, named suite, owner authorization, and the manual workflow's separate
owner-configured environment approval. This document does not authorize a
command, a workflow dispatch, final acceptance, or Phase 02 work.

T01 and T02 retain their approved grandfathered 25 points in the scope's
legacy map. They are not retested here. Implementation evidence, authored
tests, authorized test results, manager review, and lead acceptance are
separate records; a passing test does not itself grant implementation points
or acceptance.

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
  localization outputs are complete and manager-reviewed in PR #42 at
  integration SHA `2dd12126c57918325e67ffcd3337dad9bc1917b1`. Worker-reported
  setup commands and review are linked in the T03 test row below. Follow only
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

Commands below are proposed future commands, not commands run by this task.
Run only after the repository owner personally authorizes the exact scope,
suite, revision, and invocation. T07's workflow must be dispatched manually
only after a matching owner-authored issue comment and approval through the
`owner-test-authorization` environment.

| Area / scope leaf | Authored coverage and future command | Preconditions / expected evidence |
|---|---|---|
| Flutter shell / `P01-T03-L01` | `cd apps/dashboard && flutter test` (the manual workflow invokes `flutter test apps/dashboard/test`). Two widget cases in `apps/dashboard/test/widget/dashboard_home_page_test.dart` cover localized shell labels, metric accessibility semantics, inherited RTL direction, and sample metric rendering. | Integrated and manager-reviewed at `2dd12126c57918325e67ffcd3337dad9bc1917b1` via PR #42: official Flutter 3.50.2 / Dart 3.14.2, revision `7ba05ddf9b7af365a5d690bd7c42718d74a17a75`, archive SHA-256 `7a625ddf6a3370342e36e9a8b81092150f02455457ba81a17286e1ad0fd71462`, `pubspec.lock`, direct `intl` dependency locked at 0.20.3, and generated localization outputs. Worker-reported setup evidence is `flutter --version`, `flutter pub get`, and `flutter gen-l10n`; `pub get` was repeated after the direct dependency correction. These are setup/artifact commands, not test results. Capture exact SDK/Dart versions, revision, command, exit status, and sanitized logs for future owner-authorized widget tests. See [PR #42](https://github.com/abedkilany/Dashboard/pull/42) and [exact-snapshot manager review](https://github.com/abedkilany/Dashboard/issues/12#issuecomment-7432340084). |
| FastAPI / `P01-T04-L01` | `python -m pytest tests`. `tests/test_api_contract.py` has six cases for liveness/request ID, stable unknown-route errors, validation input redaction, unexpected error redaction/correlation, and settings bounds. | Use repository dependencies pinned by `uv.lock`; synthetic test settings only. The test runner's Python/pytest availability and versions are not established by the workflow. Capture Python/dependency versions, exact revision, command, exit status, and sanitized logs. The `/health` route proves process liveness only. |
| PostgreSQL migration and RLS / `P01-T05-L01` | Included in `python -m pytest tests`; focused authored file: `tests/test_metadata_migrations.py` (six integration cases). | Fresh local `dashboard_test_<name>`, PostgreSQL, `db/roles.sql`, two distinct login URLs, required role grants, and explicit schema-reset opt-in. Evidence should show migration/up-down behavior, role posture, tenant isolation with missing context, and denied cross-tenant writes/DDL/history mutation. Record DB version and safe setup metadata; do not log URLs or credentials. |
| Container smoke C1–C6 / `P01-T06-L01` | Follow `docs/containers/SMOKE-TEST-SPEC.md` using Docker Engine `29.10.1` and Compose `5.8.1`, with `docker compose --project-name dashboard-smoke up --build -d`, `docker compose --project-name dashboard-smoke ps`, and the documented loopback health request; C4 uses `tests/containers/compose-db-unhealthy.override.yaml` and a separate disposable project. Cleanup targets only that synthetic project/volume. | C1 verifies digest pins, frozen uv lock, and file-backed secret reference; C2 DB health and initializer roles; C3 API startup ordering and liveness; C4 dependency startup gate; C5 secret/loopback boundary; C6 records the known ongoing dependency-health limitation. Host tool availability/version verification is unknown and must be evidenced before run. Record CLI versions, project name, per-case outcome, and sanitized logs. No run currently demonstrates these behaviors. |
| Owner-gated test workflow / `P01-T07-L01` | Static workflow contract cases: `node --test tools/ci/tests/manual-workflow.test.mjs` (four cases). Execution capability remains `.github/workflows/manual-tests.yml` only through its `workflow_dispatch` inputs (`suite`, full `revision`, and `authorization_comment_id`); fixed commands are backend `python -m pytest tests` and Flutter `flutter test apps/dashboard/test`. | Before dispatch, owner comment must contain exact grant marker, selected scope, and full revision, authored by repository owner `abedkilany`; the dispatched revision must match the event SHA. The separate `owner-test-authorization` environment must require owner approval. Workflow has no push, pull-request, schedule, or arbitrary-command trigger; authorization uses read-only contents/issues permissions, test job contents-read only, finite 5/30 minute job timeouts, and checkout without persisted credentials. Environment reviewer configuration and main branch protection are external repository settings not verified by this plan. Preserve run URL, SHA, authorized suite, approval evidence, job results, and artifact links. |
| Progress telemetry / `P01-T08-L01` | Static Node suite: `node --test tools/progress/tests/*.test.mjs` (50 cases in this snapshot). Authored files: `core.test.mjs`, `telemetry.test.mjs`, `queue.test.mjs`, `records.test.mjs`, `freshness.test.mjs`, and `ui-contract.test.mjs`. | Uses local fixtures/mocked GitHub fetches and source-text UI contracts; it must not trigger app or workflow tests. Cases cover refresh failure/stale snapshot, sanitized/restricted UI rendering, queue/dependency and manager-review distinctions, worker freshness/checkpoint expiry, report verification, and bounded inventory. Inventory is limited to 40 fetched text files and 200 KB per file; omitted/unsupported sources must remain labeled partial. No Node version is pinned or verified for an eventual host. Record Node version, exact command/SHA, and authored suite result. |

`tests/test_api_contract.py` and `tests/test_metadata_migrations.py` are both
collected by the root backend command. The workflow's `all` suite runs both
fixed backend and Flutter commands only after one matching owner grant for
`all` and the separate environment approval. Do not broaden a grant or retry a
failed run without a new owner grant for the new exact revision/run.

## Dependency closure and evidence flow

The scope manifest makes T09 depend on T03–T08. Before phase-gate review,
record the exact integration SHA and verified manager-review evidence for
each dependency, then map each row above to the actual authored files and any
authorized result artifacts. T03 provisioning, `pubspec.lock`, and generated
localization artifacts are complete and manager-reviewed at `2dd12126` (PR
#42); its two widget tests remain `NOT_RUN` pending exact owner authorization.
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
  separately record `docker compose up` start to DB healthy and API process
  start to first health response. Label these as startup/liveness observations;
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
| T08 inventory boundary | Collector supports bounded text inventory (40 files, 200 KB/file); unsupported/omitted files yield partial evidence, and telemetry does not execute tests. | Retain `complete`/partial flags and limitations in evidence; never present inventory counts as coverage or execution. |
| Dependency/license and final acceptance debt | Existing T05/T06 documentation records dependency/license inventory work open; test authoring and manager review do not settle lead acceptance. | Track debt against its owner/task; reconcile scope leaves and acceptance separately at the gate. |

## Phase gate matrix and current status

| Gate | Evidence required | Snapshot status |
|---|---|---|
| Scope and revision | Approved `DASHBOARD-DEV-v1`, scope manifest, exact integration SHA | Frozen for plan at `2dd12126c57918325e67ffcd3337dad9bc1917b1`; T04–T08 behavior sources remain as reviewed at `9528f3292efac2ededb7f49c53e95521042af17b`; recheck before future run |
| Dependency closure | Manager-reviewed T03–T08 integration records on the same integration revision | Assignment says prerequisites integrated; verify exact leaf records at the eventual gate |
| Authored functional coverage | T03 Flutter widget tests; T04 FastAPI tests; T05 PostgreSQL migration/RLS tests; T06 C1–C6 smoke specification; T07 static workflow contract tests; T08 Node static tests | Authored coverage mapped above; not execution evidence |
| Tool and fixture reproducibility | SDK/lock/generated localization; Python lock; isolated PostgreSQL; Docker/Compose versions; Node/runner versions; synthetic-only setup | T03's pinned Flutter SDK, lockfile, and generated localization are integrated and manager-reviewed. DB and Docker hosts unverified; runner/environment settings external; no behavioral test run |
| Authorized execution | Owner-authored exact scope/suite/full-SHA grant and required manual-workflow environment approval | Not supplied by this plan; no dispatch or execution |
| Test evidence | Per-case results, exact SHA, tool versions, safe logs/artifacts, failures/limitations | `NOT_RUN` for Flutter, FastAPI, PostgreSQL, Compose C1–C6, workflow, and Node suites |
| Final acceptance | Separate lead/owner acceptance record for exact leaf/SHA after evidence review | Not performed; T09 issue remains open until manager review and explicit gate disposition |

This document is authored on top of the frozen code snapshot. No tests,
discovery, builds, database operations, Docker operations, workflow dispatch,
lint, typecheck, validation, or benchmark were run as part of authoring this
plan. T03 worker-reported SDK/package setup commands are recorded above as
delivery evidence; no test execution is reported. All test-execution status
remains `NOT_RUN`.
