# W08-R19-001 — integrated runtime checkpoint

Checkpoint created: 2026-12-09 (UTC)

## Scope and baseline

Source baseline: `integration/w08-final-readiness` at `fd436669782e35a08323a99e7f261352e8a5657f`.
Task scope version: `D-W08-R19-001-v1`; three equal-weight implementation leaves (1 each). The three leaves are parallel; manager source review and integration depend on all three. This is a mission-specific baseline, not a project-wide progress estimate. No progress dashboard files or historical records are in scope.

Use existing connector/discovery/mapping, KPI/semantic analytics, dashboard layout/visualization/export, auth, migration, localization, and Windows packaging modules. Do not recreate them. Scope is a synthetic runtime with explicit configuration. No production identity provider, analytics engine, public binary, customer data, or real credentials are authorized by this task.

## Contracts and acceptance matrix

| ID | Owner | Contract / measurable completion | Depends on | Tests authored / run |
|---|---|---|---|---|
| D-W08-R19-001-A | Worker A | Wire the real Flutter entrypoint to explicit server origin, concrete transport, session-bound gateway, safe export sink, navigation, and visible setup/error states. Reuse existing APIs. No silent sample fallback. | None | NOT_AUTHORED / NOT_RUN (user prohibited tests) |
| D-W08-R19-001-B | Worker B | Compose FastAPI with explicit dashboard services, trusted identity/membership and existing authorization; initialize PostgreSQL metadata/migrations/audit with safe secret references; document/configure synthetic local stack. Preserve fail-closed defaults. | None | NOT_AUTHORED / NOT_RUN (user prohibited tests) |
| D-W08-R19-001-C | Worker C | Connect a documented synthetic Windows client + configured backend/metadata runtime using existing packager; distinguish liveness/readiness; document startup/install steps and notices. | None | Docs-only; NOT_APPLICABLE / NOT_RUN |
| D-W08-R19-001-M | Manager | Review delivery against this matrix and source baseline; integrate compatible commits on this phase branch; report exact SHA, lock hash, runbook, unresolved decisions, notices inventory and residual blockers. | A, B, C | Review only / NOT_RUN |

Definition of Done for implementation: traceable code or configuration and authored meaningful tests, manager source review, and integration on the named phase branch. The user explicitly prohibited test execution; the higher-priority session instruction also prohibits adding tests unless requested, so tests are not authored in this run and implementation DoD remains unmet on that criterion. Final acceptance is separate and remains pending owner-authorized test/build/runtime evidence. No build, test, Actions dispatch, or merge to `main` is permitted in this run.

## Worker launch checkpoint

- Manager: selected `gpt-6-luna`, high reasoning; runtime identity is not independently exposed by the platform.
- Workers A/B/C: requested `gpt-6-luna`, high reasoning. Actual runtime identity unverified.
- All three agents were launched on 2026-12-09 after the checkout was moved to the exact source baseline; initial inspection found the checkout did not contain the source, so work began only after fetching the named integration ref.
- Branch ownership: isolated task branches/worktrees, then reviewed integration into `integration/w08-final-readiness`.
- Tests are not run. Tests authored by a worker do not imply execution or acceptance.

## Manager inventory at baseline

- Flutter `lib/main.dart` constructs `DashboardGatewayConfiguration.unconfigured()`; the dashboard screen and gateway/session contracts exist, but no real runtime assembly is connected.
- `src/dashboard_api/main.py` defaults to `create_app()` without `DashboardApiServices`; dashboard routes fail closed without services. Existing connector, analytics, dashboard, tenant authorization, PostgreSQL metadata and Alembic modules are to be reused.
- Existing `compose.yaml` is a development DB/API stack, but does not configure application database settings, migration bootstrap, or concrete API service adapters.
- Existing Windows packaging targets `main_preview.dart` and the synthetic preview flow. It is evidence of package plumbing only, not the integrated server-backed application.
- Existing two Flutter screens and backend features are incomplete relative to a full BI product. This task wires existing approved capabilities; it does not claim the broader product is complete. Missing schema setup/discovery and mapping/KPI/dashboard management UI must be surfaced as unavailable where not implemented.

## Current state and next actions

Status: implementation in progress; integration and final acceptance pending.

1. Workers deliver isolated commits and checkpoint their exact branch/SHA, changed files, tests authored, and blockers.
2. Manager reviews each diff by source inspection only; tests and validation are neither authored nor executed, and incompatible/unapproved architectural choices remain blocked and documented.
3. Integrate accepted changes on this branch, review final source and dependency/notice evidence, update this checkpoint, then post the final structured report to issue #133. Do not touch progress dashboards or `main`.

