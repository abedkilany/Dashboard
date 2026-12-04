# Automatic Progress and Reporting Architecture

**Status:** proposed architecture for lead review; no reporting automation is implemented by this document.  
**Source of truth:** GitHub repository and its reviewed commits, branches, pull requests, issue reports, review evidence and authorized workflow artifacts.  
**Scope baseline:** consume an approved, versioned scope file such as [`DASHBOARD-DEV-v1-proposed`](../ROADMAP.md); while it remains proposed, show project-wide percentage as unavailable.  
**Safety boundary:** inventory and reporting may run as read-only repository telemetry. Reporting must never dispatch, invoke, retry, or indirectly trigger tests, builds, linters, benchmarks, test discovery that executes code, SDK installation, deployment, or real-data access.

## Goals and non-goals

The system derives progress from reviewable GitHub evidence, produces reproducible status and inventory snapshots, and makes stale or partial information visible. It separates development implementation from test-writing readiness, test execution, and final acceptance. A manager can publish a structured worker report after each delivery; periodic reconciliation finds missing, duplicated, stale, or contradictory evidence without requiring manual progress edits.

It does not infer progress from chat, worker claims alone, issue labels alone, line counts, commit volume, test authoring as test success, or test status as implementation status. It does not collect application/customer data or secrets, perform active security probes, or run product code. It does not make acceptance decisions; lead review and owner-only execution authority remain in force.

## Versioned scope input

The reporting collector reads a versioned machine-readable scope document committed in GitHub. The proposed location is `docs/roadmap/scope-v1.json`; this is a schema/design proposal only, and no such file or parser is implemented by this task. [`docs/ROADMAP.md`](../ROADMAP.md) remains the human-readable explanation and review surface. Its phase totals, leaf IDs, weights, criteria and dependencies must match the machine-readable scope manifest exactly. Once approved, the machine-readable file at the approved SHA is the calculation input; any mismatch, missing file or invalid approval metadata makes project progress unavailable until reconciled. No duplicated manual weights may silently diverge.

An approved version must record:

- `scope_id`, semantic version, approval state, approval evidence URL, effective commit SHA/time and denominator;
- stable phase and leaf IDs, positive leaf weights, dependencies and frozen completion criteria;
- explicit exclusions, scope-change history and retired-to-current leaf mapping;
- tests-applicable flag and required evidence references for each leaf.

The proposed scope schema has this shape (illustrative JSON; not an active scope or executable validator):

```json
{
  "schema_version": "1.0",
  "scope_id": "DASHBOARD-DEV-v1-proposed",
  "status": "proposed",
  "human_source": "docs/ROADMAP.md",
  "human_source_sha": "<same-commit-sha-as-scope-file>",
  "approval": {
    "state": "not_approved",
    "evidence_url": null,
    "approved_at_utc": null,
    "effective_cutover_sha": null
  },
  "denominator_points": 1000,
  "legacy_policy": {
    "pre_baseline_ids": ["P01-PRE", "P01-T01", "P01-T02"],
    "retroactive_credit": "requires_explicit_lead_approved_mapping",
    "mapping": []
  },
  "phases": [
    {
      "phase_id": "P01",
      "weight_points": 100,
      "status": "proposed",
      "leaves": [
        {
          "leaf_id": "P01-T08-L01",
          "weight_points": 11,
          "depends_on": ["P01-T01-L01", "P01-T02-L01"],
          "definition_of_done": ["Versioned GitHub-derived report/checkpoint contract", "Freshness and reconciliation rules"],
          "functional_behavior": true,
          "tests_required": true,
          "evidence_requirements": ["Reviewed reporting behavior tests", "Reviewed documentation and source SHA"]
        }
      ]
    }
  ],
  "scope_changes": []
}
```

The production schema must require unique stable IDs, positive integer leaf weights, phase totals equal to the sum of their leaves, project denominator equal to the sum of phase leaves, acyclic dependency references and valid state/evidence fields. Each scope revision gets a new `scope_id`/version and immutable source SHA. The illustrative manifest above is intentionally partial; it is not the complete proposed roadmap export.

P01-PRE and T01/T02 work completed before first project-baseline approval and effective cutover is pre-baseline legacy. Do not credit it retroactively by matching names or status. A lead must explicitly approve a mapping from legacy evidence/SHAs to current leaf IDs and weights, in the approved scope revision, with a cutover SHA. Until both approval and cutover are recorded, project-wide progress remains unavailable. A mapping may not count the same work in both retired and current leaves.

Until approval metadata is present and verifiable, it is a proposed plan: display proposed phase/leaf weights, but set `project_progress.available=false` and provide the reason. Never substitute a guessed denominator. Treat every scope edit as a new version and compare its diff with the last approved version. An unexplained or unapproved change makes weighted progress unavailable for that version and raises a visible scope-baseline error; previously published snapshots remain immutable.

## GitHub collection and reconciliation

### Inputs

Collect only metadata and documentation/code references necessary to report work:

- commits and tree snapshots for the integration branch, assignment branches and pull requests;
- issue/PR bodies, structured delivery comments, review state, merge state and linked evidence;
- test manifests/specification links and authorized workflow run metadata/artifact summaries when present;
- repository file inventory and static source metrics, using documented file classification and parser methods;
- static GitHub Actions/workflow configuration and repository settings metadata when permitted, without dispatching workflows.

Do not collect secrets, credential values, customer data, private source schemas, row data, logs with sensitive values, or arbitrary workflow artifacts. Store links and hashes to authorized evidence instead of copying raw artifacts where feasible.

### Event path and periodic reconciliation

GitHub events (for example push, pull request, review, issue comment, merge, and authorized workflow completion) may enqueue an idempotent metadata refresh. Event handling records the provider event ID, repository, event type, received time and observed source SHA. A unique key such as `(repository_id, provider_event_id)` prevents duplicate processing; entity upserts use stable GitHub IDs plus source commit/scope IDs. Late or out-of-order events cannot overwrite newer source observations without a timestamp/SHA comparison.

An independent periodic reconciliation enumerates current repository/issue/PR state and compares it with the event-derived store. It repairs missed events, identifies deleted or changed links, recalculates aggregates, and records a new snapshot. Reconciliation is read-only and never dispatches Actions. Event processing improves freshness; reconciliation establishes the periodically verified state. Failure in either path produces an explicit error and last-known snapshot age rather than a success-shaped empty report.

### Proposed reporting flow

```mermaid
flowchart LR
    GH[GitHub events and repository state] --> IN[Event intake and idempotent inbox]
    IN --> COL[Read-only GitHub collector]
    REC[Periodic reconciler] --> COL
    GH --> REC
    COL --> SNAP[Immutable snapshot store]
    SNAP --> OUT[Report and dashboard output]
    OUT -. optional GitHub comment publishing .-> PUB[Separate narrow publisher]
    PUB -->|issue-comment write only| GH
```

Event intake stores provider IDs and observed source SHAs before collection. The collector reads allowlisted GitHub metadata. The independent reconciler periodically compares current GitHub state with collected records. Both paths produce versioned snapshots pinned to scope and source SHAs; output reads those immutable snapshots and shows freshness/error state. The optional publisher has a separate identity and only the narrow comment permission described below. This diagram is proposed architecture, not implemented automation.

No workflow trigger in this design may launch a test, build, lint, benchmark, application command or deployment. If GitHub workflow metadata indicates an unauthorized run, report its observed state as a governance exception; do not rerun or cancel it automatically. Owner authorization for a particular run must be recorded separately and scoped to revision, workflow and execution target.

## State model

Maintain orthogonal fields instead of one overloaded status:

| Dimension | States | Meaning |
|---|---|---|
| Work | `planned`, `ready`, `in_progress`, `delivered`, `manager_reviewed_implemented`, `blocked` | Scope and development state. `blocked` includes blocker owner/type and affects only true dependents. |
| Test authoring | `not_applicable`, `not_started`, `in_progress`, `authored`, `reviewed`, `incomplete` | Presence and review quality of required test specifications/tests. `authored` is not execution evidence. |
| Test execution | `not_run`, `authorized_queued`, `running`, `passed`, `failed`, `cancelled`, `inconclusive`, `unauthorized_observed`, `stale` | Actual execution state tied to exact commit, scope, authorization and workflow/run evidence. Default is `not_run`. |
| Acceptance | `not_assessed`, `review_pending`, `accepted`, `rejected`, `deferred` | Separate lead/owner decision and required evidence. It is never derived from development percentage. |
| Collection | `current`, `partial`, `stale`, `error`, `unavailable` | Health and recency of the reporting snapshot itself. |

`manager_reviewed_implemented` requires a unique approved leaf, manager source review, traceable merged/integration evidence at the reported snapshot, and applicable tests authored and reviewable. Test execution is not required for development credit unless a frozen leaf contract says otherwise. Do not mark accepted based only on authored tests or a successful build. Track partial delivery separately from leaf completion and do not credit a parent and its child leaves simultaneously.

## Machine-readable contracts

Examples are illustrative contracts, not executable tooling or an assertion that any worker has completed the task. Timestamps use UTC ISO 8601. SHA fields contain full Git object IDs. Keep schemas versioned so that future incompatible changes require a schema revision.

### Worker delivery report

One report is posted as a structured Issue #6 comment at each delivery, blocker, handoff, and context checkpoint. The manager may add an integrated-review report; it must preserve the worker's original attribution and source SHA. `worker_id` is the canonical stable agent ID recorded in the assignment registry, distinct from task ID and display name; the sample placeholder must be replaced with that ID.

```json
{
  "schema_version": "1.0",
  "report_id": "P01-T02-C:2026-12-04T21:04:00Z:1",
  "task_id": "P01-T02-C",
  "worker_id": "<canonical-stable-worker-id>",
  "worker_name": "Worker C",
  "status": "delivered",
  "model": {
    "requested": "gpt-6-luna",
    "selection": "REQUESTED_ACCEPTED",
    "runtime_verification": "RUNTIME_UNVERIFIED"
  },
  "timestamp_utc": "2026-12-04T21:04:00Z",
  "scope_version": "P01-T02-docs-v1",
  "assignment_weight": {"points": 45, "denominator": 100},
  "base_sha": "99cf3f1eceee11ade4e317b1f86467767610590a",
  "source_commit": "<worker-delivery-commit-sha-or-base-sha-pending-integration>",
  "files": [
    "docs/ROADMAP.md",
    "docs/architecture/AUTOMATIC-PROGRESS-REPORTING.md"
  ],
  "tests": {
    "applicable": false,
    "authored": "not_applicable",
    "execution": "NOT_RUN"
  },
  "evidence": ["<issue-comment-or-commit-url>"],
  "blockers": [],
  "next_step": "Manager source review and integration reconciliation"
}
```

For this documentation-only assignment, executable tests are `N/A` and execution is `NOT_RUN`. Never copy a placeholder commit or evidence URL as if it were observed. If source commit is still the base, state that delivery awaits manager integration; the manager records the actual integration commit later.

### Worker checkpoint

```json
{
  "schema_version": "1.0",
  "checkpoint_id": "P01-T02-C:handoff:2026-12-04T21:30:00Z",
  "task_id": "P01-T02-C",
  "branch": "task/P01-T02-architecture-roadmap",
  "head_sha": "<exact-observed-head-sha>",
  "scope": ["docs/ROADMAP.md", "docs/architecture/AUTOMATIC-PROGRESS-REPORTING.md"],
  "completed": ["<reviewable completed item>"],
  "remaining": ["<remaining review or integration step>"],
  "decisions": ["Future scope remains proposed until lead approval"],
  "dependencies": [],
  "tests_authored": "not_applicable",
  "tests_execution": "NOT_RUN",
  "next_action": "Manager reviews and reconciles the two owned documents"
}
```

Checkpoint history is append-only; a current pointer may identify the most recent checkpoint. Record exact observed branch/head SHA, changed paths, dependencies, decisions, blocker, test state and next action. Do not include secrets, customer information, or full chat transcripts.

### Snapshot/report envelope

```json
{
  "schema_version": "1.0",
  "snapshot_id": "<stable-scope-and-source-snapshot-key>",
  "generated_at_utc": "<timestamp>",
  "scope": {
    "scope_id": "DASHBOARD-DEV-v1-proposed",
    "approval_state": "proposed",
    "scope_commit_sha": "<exact-sha>",
    "denominator": 1000,
    "progress_available": false,
    "unavailable_reason": "Lead approval of proposed baseline is not recorded"
  },
  "source": {
    "repository": "abedkilany/Dashboard",
    "integration_ref": "<observed-ref>",
    "snapshot_sha": "<exact-integration-commit-sha>",
    "last_event_at_utc": "<timestamp-or-null>",
    "last_reconciliation_at_utc": "<timestamp-or-null>"
  },
  "collection": {
    "state": "current",
    "partial_sources": [],
    "errors": [],
    "stale_after_minutes": 120
  },
  "progress": {
    "reviewed_implemented_points": 0,
    "delivered_unreviewed_points": 0,
    "blocked_points": 0,
    "test_authoring_readiness": {"applicable_points": 0, "reviewed_ready_points": 0},
    "test_execution_counts": {"not_run": 0, "passed": 0, "failed": 0, "stale": 0},
    "accepted_points": 0
  },
  "inventory": {
    "snapshot_sha": "<same-or-explicit-source-sha>",
    "state": "unavailable",
    "method_version": "<method-version>",
    "metrics": {}
  }
}
```

The zero values above are structural example values only. A real report distinguishes a measured zero from unavailable/partial data and must not emit zero as a substitute for missing collection or an unapproved denominator.

## Weighted progress and telemetry

For an approved scope and integration snapshot SHA, count unique leaf IDs in each state. Parent totals are computed from leaves. The primary development fraction is reviewed implemented leaf points divided by the approved denominator. Report delivered-unreviewed and blocked points separately. Also report:

- phase and project weighted development completion, with scope version and exact snapshot SHA;
- test-authoring readiness for applicable leaves, as a separate weighted numerator/denominator;
- test execution counts (`NOT_RUN`, authorized queued/running, pass/fail/cancelled/inconclusive/stale) and exact commit/run references;
- acceptance/lead review state separately from development completion;
- dependency readiness, blocker age/owner, actual worker assignment/status, report/checkpoint times;
- whether each value is complete, partial, stale or unavailable.

Only authorized workflow evidence tied to the same task, commit and scope version may change execution status. Duplicate workflow runs are distinct evidence events but are not additive completed tests; use stable test IDs and report latest applicable status plus run history. Coverage is available only from authorized coverage artifacts. Do not infer coverage, tests passed, or performance from file counts or workflow configuration.

Static repository inventory may include tracked files by type and source/test/generated/vendor classification, physical/source line counts with a documented method, language-aware functions/classes/endpoints/migrations/connectors/features where safely parseable, test specifications discovered/authored vs executed, and code/branch/PR activity. Exclude generated/vendor files from primary source metrics; identify parser limitations and mark unsupported measures unavailable. De-duplicate tests by stable test ID and scope/commit. Activity metrics describe activity and never increase weighted completion directly.

## Freshness, stale state and errors

Every published result pins the exact source integration SHA, scope-file SHA/version, event watermark, reconciliation timestamp, inventory method version, and any evidence SHAs. A dashboard refresh creates a new immutable snapshot; it never mutates past evidence. If source SHA advances while collection is incomplete, show both the last complete SHA/time and the newer observed SHA/time, mark the report partial or stale, and avoid presenting old numbers as current.

The illustrative stale threshold is two hours without successful reconciliation. Lead may revise that operational threshold with a documented configuration change; the threshold itself is not a project completion weight. Mark a collection stale when reconciliation exceeds the configured threshold, partial when a source is missing or pagination is incomplete, error when collection fails, and unavailable when the source or permission cannot provide a field. Include last success time, failing source and safe error category. Preserve last known-good values with explicit age/state rather than replacing them with zero or silently omitting the problem.

## Security and public-safe metadata

- Separate the read-only collector from any report publisher. The collector identity has read access only to the required repository/issue/PR metadata; it cannot write comments or contents, dispatch Actions, change settings, approve/merge work, or launch deployments.
- If GitHub comments are the approved report destination, use a separate publisher identity with only repository issue-comment write permission needed to post reports. It has no repository contents, Actions, settings, pull-request review/approval, merge, deployment or workflow-dispatch permissions. If that narrow permission cannot be enforced, keep the publisher disabled and expose the report through an independently approved read-only destination until resolved.
- Do not grant the collector publisher credentials or the publisher collection credentials. Audit both identities and their permission scopes independently; collection continues read-only even if publishing is unavailable.
- Treat issue text, branch names, commits, filenames, workflow metadata and artifacts as untrusted. Escape rendered content, cap payload sizes, use allowlisted metadata fields, and never execute repository scripts to discover status.
- Publish only safe identifiers, statuses, hashes, links, counts, timestamps and non-sensitive error categories. Redact tokens, personal data not needed for accountability, customer details, private schema, source rows and secret-like values before storage/rendering.
- Separate authorization evidence for a test run from observation of the run. Reporting cannot create owner permission or reinterpret broad permission as authorization for another revision, workflow or target.
- Audit collection and publication identities separately, their permission configuration, source snapshot, scope version, transformations and report publication. On authentication or integrity errors, fail closed and surface stale/error state.

## Proposed P01-T08 rollout

For lead review, sequence the smallest viable T08 foundation before broad telemetry: (1) approve/version the scope and report/checkpoint schema; (2) collect GitHub metadata read-only for assignment, delivery, merge and review state; (3) reconcile periodically and show source SHA, last success and stale/error state; (4) calculate approved leaf-weighted implementation plus separate test-writing/execution/acceptance fields; (5) add static inventory and richer activity metrics after method review. This improves early progress visibility without making T08 a blocker for independent tasks. It is a sequencing adjustment proposal only; no code, workflow, settings or automation is created here, and no tests are triggered.

## Limits and open decisions

Lead approval is needed for the project baseline, leaf weights, scope version and proposed T08 sequencing. Operational choices still to settle before implementation include the GitHub event delivery mechanism, report storage/publishing target, reconciliation cadence and stale threshold, safe inventory/parser set, and retention/access policy. Select these within existing least-privilege and no-test-trigger constraints; escalate only if an actual policy or material architecture decision requires owner input. No analytics engine choice is implied. No test execution, SDK installation, application build, CI invocation, deployment, or real-data trial is part of this architecture document.
