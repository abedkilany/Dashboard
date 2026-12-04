# Manual test execution and repository protection

## Workflow authorization contract

`.github/workflows/manual-tests.yml` has only a `workflow_dispatch` trigger. It has no push, pull request, merge queue, release, or schedule trigger. The authorization job checks that the requested full commit SHA is exactly the dispatched workflow SHA and that the selected suite is one of the fixed choices (`backend`, `flutter`, or `all`). It fetches an issue comment by ID and requires the repository owner `abedkilany` to have authored a comment containing these exact lines:

```text
AUTHORIZE TEST EXECUTION
scope: backend
revision: <40-character commit SHA>
```

Use the requested suite name and exact revision in those lines. Each run must be separately approved in the `owner-test-authorization` GitHub environment. The owner must configure that environment's required reviewer to the repository owner before using the workflow; do not add other reviewers who are not authorized to grant test execution. The protected-environment approval is a second per-run gate and is required even when a matching issue comment exists.

The workflow checks out the authorized revision and invokes only the fixed commands shown in the workflow. A missing test tree/toolchain causes the run to fail; it is not a reason to dispatch against another revision or to broaden scope. Current workflow assumes backend tests at `backend/tests` and Flutter tests at `frontend/test`; update the fixed paths in a reviewed workflow change if the accepted implementation layout differs. It accepts no arbitrary command input. Workflow, environment, or checkout failures do not authorize a retry; obtain a new owner grant for a new run.

The workflow definition cannot verify which people are configured as environment reviewers. If the environment is missing or is not restricted to the owner, the owner must configure it in repository Settings → Environments → `owner-test-authorization` before dispatching. This repository configuration has not been changed by this task.

## Main protection status and owner action

Read-only evidence collected 2026-12-04:

- `GET /repos/abedkilany/Dashboard/branches/main` returned `protected: false` and `protection.enabled: false` (main at `83cb2a3a4453ce9b9ecd8a3fd2145a98ffb00b51`). Main was unprotected at the time of this read.
- The repository rulesets endpoint returned an empty list (`GET /repos/abedkilany/Dashboard/rulesets?includes_parents=true`). No repository ruleset was visible to this connection.
- The branch-protection endpoint for `main` returned HTTP 403, `Resource not accessible by integration`; this connection cannot inspect classic branch protection.

The owner should open repository Settings → Branches and create or confirm a rule targeting `main` that requires pull requests before merging with at least one approving review, dismisses stale approvals after new commits, requires conversation resolution, and blocks force pushes and branch deletion. Do not require test workflow status checks as a merge condition: tests are owner-authorized and must not run automatically. The owner should verify that administrators are also subject to the rule or document any intended bypass. No repository settings were changed.

## Review evidence and execution status

Static contract review checklist:

- Trigger set is exactly `workflow_dispatch`.
- Scope and revision inputs are constrained; arbitrary shell commands are not accepted.
- The authorization job requires an owner-authored grant for the same suite and full revision.
- Test execution is behind the separately owner-configured environment approval.
- Permissions are limited to repository contents and issue-comment reads during authorization; test job receives contents read only.
- Jobs have finite timeouts, checkout disables persisted credentials, and no test workflow was dispatched for this change.

Workflow contract checks are specified here and in the task issue; they are not executable test evidence. Status: `NOT_RUN`. Workflow dispatch, tests, builds, lint, typecheck, validation, and test discovery were not run.
