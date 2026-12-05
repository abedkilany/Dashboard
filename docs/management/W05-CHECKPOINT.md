# W05 Semantic Model & KPIs — manager checkpoint

## Mission and baseline

- Mission issue: [#67](https://github.com/abedkilany/Dashboard/issues/67); canonical route and initial reports on [Issue #10 comment #7447717800](https://github.com/abedkilany/Dashboard/issues/10#issuecomment-7447717800).
- Scope: `DASHBOARD-DEV-v1`; six authorized leaves totaling 125 points.
- Frozen base: `integration/w04-sync-analytics` at `ee1ab61684f9d2d483ba939f1de98d0b6657bf0b`.
- Integration branch: `integration/w05-semantic-kpis`, created directly from the frozen base.
- Starting implementation: 530/1,000. Target after reviewed integration: 655/1,000. Final acceptance stays 25/1,000.
- W04 development CLOSED; final acceptance deferred. Prior stacked implementation PRs remain open and unmerged.
- W02-DEBT-01–04 remain OPEN. No analytic engine selection, live source/DB, real data, W06, main merge or final acceptance.
- Prohibited: tests and test discovery, builds, lint, type checks, benchmarks, product CI, DB/container operations and source access. Tests must be authored and remain `NOT_RUN`.

## Frozen task ledger

| Task | Points | Deliverable | Dependencies | Initial state |
|---|---:|---|---|---|
| P07-T01-L01 | 25 | Tenant isolation, authorization, least privilege and deny-by-default service boundaries | P01-T02-L01, P01-T04-L01, P01-T05-L01 | Manager-reviewed and integrated |
| P05-T01-L01 | 20 | Engine-neutral semantic dimensions, measures, relationships and typed definitions with stable IDs independent of source columns | P03-T02-L01, P04-T02-L01 | Manager-reviewed and integrated |
| P05-T02-L01 | 25 | Dynamic KPI definitions, versioning/compatibility, units, aggregation, filters and ownership | Reviewed P05-T01-L01 | Queued |
| P05-T03-L01 | 20 | Missing, null, invalid, stale, unavailable and zero semantics with provenance | P03-T03-L01, P03-T04-L01, reviewed P05-T01-L01 | Queued |
| P05-T04-L01 | 20 | Stable semantic API/error contract, tenant authorization and localization-ready labels | Reviewed P05-T01-L01, P05-T02-L01, P07-T01-L01 | Queued |
| P05-T05-L01 | 15 | Synthetic semantic/KPI behavior and permission specifications | Reviewed P05-T01-L01 through P05-T04-L01 | Queued |

Task weights and completion criteria are immutable. All functional leaves require meaningful synthetic tests authored and source-reviewed; test execution stays NOT_RUN.

## Prerequisite review

- Repository instructions, operating rules, Constitution, Phase 01, approved roadmap and W04 final checkpoint were read before implementation dispatch.
- The required P01/P03 dependencies are recorded completed in prior phase evidence. W04 records P04-T02-L01 reviewed and integrated, and the frozen base contains the engine-neutral analytics contracts and existing tenant authorization foundation.
- P07-T01-L01 and P05-T01-L01 were dispatched in parallel after this review. Their worktrees are isolated at the exact frozen base.

## Worker and model ledger

Checkpoint time: `2026-12-05T23:37:14Z`.

| Worker | Assignment/status | Requested model | Runtime evidence | Branch / worktree |
|---|---|---|---|---|
| `integration_foundation` | P07-T01-L01 manager-reviewed and integrated | `gpt-6-luna`; explicit launch request accepted | `RUNTIME_UNVERIFIED` | `task/w05-p07-t01` / `/workspace/Dashboard-w05-p07-t01` |
| `progress_dashboard` | P05-T01-L01 manager-reviewed and integrated | `gpt-6-luna`; explicit launch request accepted | `RUNTIME_UNVERIFIED` | `task/w05-p05-t01` / `/workspace/Dashboard-w05-p05-t01` |
| `acceptance_readiness` | Available for next dependency-ready assignment | `gpt-6-luna`; explicit launch request accepted | `RUNTIME_UNVERIFIED` | No worktree/branch until assigned |

Manager model selection and runtime identity are not exposed by this session. No manager `gpt-6-luna` selection is claimed; manager runtime is `RUNTIME_UNVERIFIED`. This does not establish a mismatch or substitute model.

## Progress, reporting and integration

- P07-T01-L01 and P05-T01-L01 were reviewed and integrated at `ef353cb21591693fbf1e7a65b7e44b3a906f0f6b` (45 W05 points). Evidence: [manager review #7447795531](https://github.com/abedkilany/Dashboard/issues/67#issuecomment-7447795531), canonical dashboard reports #7447812506.
- P07-T01 first delivery `81cf9d1e00e9715acf0e6a5d88c928f59bccf859` was returned for scope expansion; follow-up `ebfe8a30b3dbe458c56ea9653d5eb71ecd2f627f` added cross-service least-privilege test coverage and passed review.
- P05-T01-L01 delivery `111087bd1d374e4f498bf6af41e53ee97e994a14` passed source review.

- P07-T01-L01 first delivery `81cf9d1e00e9715acf0e6a5d88c928f59bccf859` received source review and was returned: malformed-input guards were sound, but the three-line production change did not yet demonstrate the 25-point cross-service least-privilege/deny-by-default scope. No credit; worker is revising. Feedback/report: [Issue #10 comment #7447759463](https://github.com/abedkilany/Dashboard/issues/10#issuecomment-7447759463).
- P05-T01-L01 remains in progress on its isolated task branch.

- Current cumulative reviewed checkpoint: 575/1,000 implementation; 25/1,000 final acceptance; W05 reviewed points 45/125.
- Latest reviewed implementation integration head: `ef353cb21591693fbf1e7a65b7e44b3a906f0f6b`; manager checkpoint/reporting-only commits may advance the branch without changing credited W05 behavior. The frozen base remains `ee1ab61684f9d2d483ba939f1de98d0b6657bf0b`.
- Canonical `mission_route`, initial manager checkpoint and all three worker statuses are on Issue #10 comment #7447717800. Follow-up assignment, delivery, review, integration, blocker and status events must be posted there using `docs/progress/REPORTING.md` schema.
- The central publisher and displayed percentage are not modified. The mission issue and stacked PR must track the same branch/base and cumulative reviewed state.
- Every delivery will receive an independent manager source review before integration. P05-T02/T03 start after P05-T01 review. P05-T04 waits for reviewed P05-T01/T02 and P07-T01. P05-T05 waits for reviewed P05-T01 through T04.

## Next actions

1. P05-T02-L01 and P05-T03-L01 are now dependency-ready and will proceed in parallel on isolated branches/worktrees rooted at the reviewed integration head.
2. Review each delivery and authored test source; do not execute tests or other validation.
3. Assign the remaining available worker dynamically as dependencies clear; P05-T04 waits for P05-T01/T02 and P07-T01 review.
4. Keep this checkpoint, Issue #67, Issue #10 records and stacked integration PR synchronized after each material change.
5. Stop only at the W05 delivery gate; no final acceptance is implied.
