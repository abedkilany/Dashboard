# W08-R19-001 — integrated runtime checkpoint

Checkpoint created: 2026-12-09 (UTC); final manager checkpoint: 2026-12-09 13:25 UTC

## Scope and baseline

Source baseline: `integration/w08-final-readiness` at `fd436669782e35a08323a99e7f261352e8a5657f`.
Task scope version: `D-W08-R19-001-v1`; three equal-weight implementation leaves (1 each). The three leaves are parallel; manager source review and integration depend on all three. This is a mission-specific baseline, not a project-wide progress estimate. No progress dashboard files or historical records are in scope.

Use existing connector/discovery/mapping, KPI/semantic analytics, dashboard layout/visualization/export, auth, migration, localization, and Windows packaging modules. Do not recreate them. Scope is a synthetic runtime with explicit configuration. No production identity provider, analytics engine, public binary, customer data, or real credentials are authorized by this task.

## Contracts and acceptance matrix

| ID | Owner | Contract / measurable completion | Depends on | Tests authored / run |
|---|---|---|---|---|
| D-W08-R19-001-A | Worker A | Wire the real Flutter entrypoint to explicit server origin, concrete transport, session-bound gateway, safe export sink, navigation, and visible setup/error states. Reuse existing APIs. No silent sample fallback. | None | Partial source delivery; tests NOT_AUTHORED / NOT_RUN |
| D-W08-R19-001-B | Worker B | Compose FastAPI with explicit dashboard services, trusted identity/membership and existing authorization; initialize PostgreSQL metadata/migrations/audit with safe secret references; document/configure synthetic local stack. Preserve fail-closed defaults. | None | Partial source delivery; tests NOT_AUTHORED / NOT_RUN |
| D-W08-R19-001-C | Worker C | Connect a documented synthetic Windows client + configured backend/metadata runtime using existing packager; distinguish liveness/readiness; document startup/install steps and notices. | None | Documentation delivered; runtime/packaging implementation blocked |
| D-W08-R19-001-M | Manager | Review delivery against this matrix and source baseline; integrate compatible commits on this phase branch; report exact SHA, lock hash, runbook, unresolved decisions, notices inventory and residual blockers. | A, B, C | Source review complete; full integration/DoD incomplete |

Definition of Done for implementation: traceable code or configuration and authored meaningful tests, manager source review, and integration on the named phase branch. The user explicitly prohibited test execution; the higher-priority session instruction also prohibits adding tests unless requested, so tests are not authored in this run and implementation DoD remains unmet on that criterion. Final acceptance is separate and remains pending owner-authorized test/build/runtime evidence. No build, test, Actions dispatch, or merge to `main` is permitted in this run.

## Worker launch checkpoint

- Manager: `RUNTIME_UNVERIFIED`; this session exposes no model selector or independently verifiable runtime identifier. Workers A/B/C were requested as `gpt-6-luna`, high reasoning; their runtime identities are also unverified.
- Workers A/B/C: requested `gpt-6-luna`, high reasoning. Actual runtime identity unverified.
- All three agents were launched on 2026-12-09 after the checkout was moved to the exact source baseline; initial inspection found the checkout did not contain the source, so work began only after fetching the named integration ref.
- Branch ownership: isolated task branches/worktrees, then reviewed integration into `integration/w08-final-readiness`.
- Tests are not run. Tests authored by a worker do not imply execution or acceptance.

## Delivery and review record

- Worker C (`/root/delivery_runtime`): docs-only commit `b0954bd3c417ab10ed298c2064d694400a449eaa`, authored 2026-12-09T15:18:26+02:00. Manager reviewed and integrated its synthetic Windows delivery gates/runbook. No tests added.
- Worker B (`/root/backend_runtime`): commit `dc694e992203d084c60bc509290aaca77470f73f`, authored 2026-12-09T15:20:43+02:00. Adds trusted-authenticator and service injection ports, a tenant/verified-subject scoped PostgreSQL membership store and migration, plus runtime/Compose documentation. Manager reviewed and integrated; migration was not run.
- Worker A (`/root/flutter_runtime`): commit `2b43dcb8fb9795b4373430b5f0aea5531a304fc3`, authored 2026-12-09T15:22:08+02:00. Adds `dart:io` transport with validated explicit origin, injected token provider, redirect refusal, response caps and HTTPS except loopback; adds localized setup state. Manager reviewed and integrated. It does not select an auth provider or file-save adapter; main remains unconfigured pending those dependencies.
- Integrated snapshot: `e7785367f67b7a3925d8ed636c5c230f6b55d798` on `integration/w08-final-readiness`. Changed paths and task commits are reported on issue #133. Flutter lock SHA-256: `f089c36d48b748252289c9594e183c826c56592723ec942ca93d3e9a0f0585c4`; Python lock SHA-256: `836495254c84a6241299591ed0cb51e8009603f9b91aa616f6fa9c2ef96c4a1d`.
- Tests authored: none, per higher-priority instruction against adding tests without an explicit test request. Tests/builds/Actions/migrations/runtime launch: **NOT_RUN**. No progress dashboard files, `main`, or acceptance evidence were changed.

## Manager inventory at baseline

- Flutter `lib/main.dart` constructs `DashboardGatewayConfiguration.unconfigured()`; the dashboard screen and gateway/session contracts exist, but no real runtime assembly is connected.
- `src/dashboard_api/main.py` defaults to `create_app()` without `DashboardApiServices`; dashboard routes fail closed without services. Existing connector, analytics, dashboard, tenant authorization, PostgreSQL metadata and Alembic modules are to be reused.
- Existing `compose.yaml` is a development DB/API stack, but does not configure application database settings, migration bootstrap, or concrete API service adapters.
- Existing Windows packaging targets `main_preview.dart` and the synthetic preview flow. It is evidence of package plumbing only, not the integrated server-backed application.
- Existing two Flutter screens and backend features are incomplete relative to a full BI product. This task wires existing approved capabilities; it does not claim the broader product is complete. Missing schema setup/discovery and mapping/KPI/dashboard management UI must be surfaced as unavailable where not implemented.

## Current state and next actions

Status: partial implementation integrated; implementation DoD and final acceptance remain incomplete.

1. Select/provide a trusted authentication and session integration and a secret-reference provider; no identity provider or credential path is invented here.
2. Select/provide durable semantic/KPI storage and an analytics query engine, then compose the existing dashboard interaction, visualization, export and source discovery/mapping capabilities.
3. Add a Windows file-save adapter and an operator-configured synthetic backend/metadata runtime with migration/bootstrap and distinct readiness signals.
4. Only after implementation reaches a complete reviewable SHA, obtain separate authorization for exact tests/build/runtime actions. No such action was performed in this task.

