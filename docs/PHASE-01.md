# Phase 01 — Project Foundation

Goal: reproducible foundation; no business feature implementation or real-data trial. Nine planned parent tasks; none accepted at initialization. Binding policy: [Operating Rules](OPERATING-RULES.md).

| ID | Deliverable | Acceptance criteria |
|---|---|---|
| P01-T01 | Repository/governance | README, constitution, AGENTS, operating rules, phase plan, safe ignore rules; review evidence |
| P01-T02 | Architecture | ADRs, module/API boundaries, threat model, localization contract, test strategy, worker decomposition and weighted baseline; unresolved choices deferred |
| P01-T03 | Flutter foundation | Minimal accessible English-only shell, generated ARB localization, RTL/LTR readiness, pinned SDK, meaningful tests authored |
| P01-T04 | FastAPI foundation | Minimal app, health endpoint, typed configuration, stable error codes, pinned dependencies, tests authored |
| P01-T05 | PostgreSQL metadata | Versioned migrations, test DB isolation, least privilege; migration/rollback tests authored |
| P01-T06 | Docker baseline | Reproducible stack, health checks, externalized secrets, synthetic configuration; smoke tests authored |
| P01-T07 | CI automation | Prepare manual-only scoped test workflows; no push/PR/scheduled testing; owner authorization evidence/gating, least privilege, timeouts; verify protection or document owner action |
| P01-T08 | Automatic progress and telemetry | Begin design early in phase; GitHub-driven structured reports, weighted development/test-writing/acceptance progress, actual worker statuses, blockers, automatic repository inventory and freshness; no manual drift; reporting automation must not run tests |
| P01-T09 | Phase gate | Prepare integration tests and evidence plan; execute only with explicit owner authorization; record acceptance separately from development completion |

Current authorized mission: [W01 — complete Phase 01 foundation](https://github.com/abedkilany/Dashboard/issues/11). P01-T01 and P01-T02 accepted; T03–T09 authorized as one continuous development mission, 75 remaining points. Manager coordinates three actual workers within authorized phase scope; split tasks into small weighted leaves before execution; proceed on independent tasks without requiring test execution or acceptance of unrelated tasks, respecting dependencies. Further phase scope authorization comes from lead/owner, not this plan alone. Establish automatic reporting as early as practical; interim structured reports required from first delivery. No test execution (including CI, retries or integration suite) without personal explicit owner permission. GitHub Actions manual test capability should be prepared early but never dispatched automatically. Synthetic fixtures only. Do not treat NOT_RUN as failed development or accepted work.

## Mandatory foundation extensions (owner-approved)
- T01: review governance rules 7–11 and checkpoint/DoD requirements by source inspection; record initial manager and worker checkpoint format.
- T02: define versioned dependency graph, task contract and weighted baseline, checkpoint schema, Definition of Done, engineering quality criteria, and initial performance-budget methodology and relevant targets (reviewed before affected implementation).
- T03–T06: apply task contracts, checkpoints, module boundaries and quality review; author relevant tests and benchmarks without executing.
- T07: preserve owner-only authorization for all test and benchmark execution.
- T08: derive checkpoint freshness, dependency blockers, actual worker state, technical-debt status and available authorized performance evidence from GitHub; mark unavailable measurements explicitly.
- T09: report implementation completion separately from final acceptance and unresolved technical debt; execute nothing without owner authorization.

## Model governance (rule 12)
T01 records the owner-designated `Luna 6` (`gpt-6-luna`) policy and actual selection evidence. Accepted explicit model requests permit work even if runtime identity is unavailable; report requested and runtime-verified model separately (RUNTIME_UNVERIFIED where appropriate). T08 displays both. Escalate explicit rejection, known mismatch or inability to request; no substitution without owner's personal explicit authorization. Decision #3 resolves the introspection-only blocker.

## Preflight and SDK baseline
Before T01, complete P01-PRE (GitHub issue #2): real cloud/GitHub manager and worker capability probes, no app tests. Resolve any essential capability or model limitation before dependent development. T03 provisions latest official stable Flutter and bundled Dart pinned per [SDK policy](SDK-POLICY.md); T08 automatically shows SDK release metadata and upgrade status without installing or testing anything.

### P01-PRE lead closure
Accepted with recorded limitations; [consolidated evidence](https://github.com/abedkilany/Dashboard/issues/2#issuecomment-7423777630), [probe PR #4](https://github.com/abedkilany/Dashboard/pull/4) closed unmerged. GitHub branch/write/PR and independent three-worker delivery demonstrated. Flutter/Dart executables unavailable and official download endpoints blocked in cloud; T03 must resolve approved reproducible provisioning or prepare authorized hosted fallback. Reverify official latest stable at provisioning; no SDK version accepted on report alone. T07 must address manual-only workflow availability and main protection (metadata unprotected; detailed inspection denied); enforce review policy meanwhile and do not bypass repository protections. Manager session selection evidence unavailable; owner explicitly selects Luna 6 in Codex; report runtime unverifiable accurately. No app tests run; preflight is outside nine phase parent tasks. T01 authorization was the historical preflight decision, now superseded by W01.

## W01 continuous delivery
T01 and T02 accepted and credited 25/1000 points in the approved [scope v1](roadmap/scope-v1.json). W01 authorizes the remaining seven P01 leaves as one mission. Manager autonomously schedules ready independent tasks, reviews and integrates on `integration/w01-foundation`, and immediately reallocates workers; no per-task lead approval. T08 reuses the lead preview on PR #9 and structured registry #10. Stop only at the W01 terminal delivery gate, genuine all-work blocker, or checkpointed platform handoff. Final acceptance and Phase 02 authorization remain separate; owner-only test execution unchanged. See issue #11 for complete scope and constraints.
