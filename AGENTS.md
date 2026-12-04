# Codex development instructions

Read docs/OPERATING-RULES.md (binding owner directives), docs/CONSTITUTION.md and docs/PHASE-01.md before working. GitHub is source of truth. Codex Manager coordinates three actual workers on small independent tasks within authorized phase scope, reviews deliveries and reports each on GitHub. Use task branches/PRs and phase integration branch; never push implementation directly to main or self-approve acceptance. Continue safe independent work when individual tasks are blocked; use GitHub decision requests only for genuine blockers. Report actual worker availability; do not simulate workers.

English-only initial UI, localization-ready from first code: generated ARB resources, stable message IDs, RTL/LTR and locale formatting. No hardcoded user-facing strings.

Every new or changed function/behavior needs meaningful automated tests. Write and review tests but DO NOT EXECUTE any tests or validation suites without the owner's personal, explicit scoped authorization. No automatic tests on push/PR/schedule, no implicit permissions, no reruns without permission. Prepare manual CI workflows/commands only. GitHub Actions evidence is authoritative only when authorized. Static repository telemetry/reporting may run automatically without executing code tests. Never claim tests passed without evidence; NOT_RUN is valid during development.

Use synthetic data exclusively until development completion, final build and owner-authorized real-data trial. No real customer data, credentials, schema dumps, secrets or customer-specific configuration in this public repository, logs, artifacts or issues. Read-only source access, least privilege, fail-closed authorization and tenant isolation from the start. Never embed credentials in Flutter. No proprietary third-party code/assets.

Every worker delivery: manager posts structured task ID, worker, actual status, commit/PR, timestamps, files, tests written, evidence, blockers; automatic progress/telemetry derives from GitHub. Development progress is independent from test execution and final acceptance. See operating rules for definitions. Deliver limitations and follow-up risks; no scope expansion.

## Mandatory engineering rules
Apply Operating Rules 7–11. Before dispatch, record bounded task contract, dependencies, weight, test-writing requirements and Definition of Done. Maintain actual worker and consolidated manager checkpoints in GitHub with exact SHAs and next steps; update at delivery, blocker, handoff and before context exhaustion. Resume from durable evidence, not chat memory. Schedule only ready independent tasks and avoid overlapping edits. Define and document performance budgets before affected implementation; prepare synthetic benchmarks, never run them without owner authorization. Review modularity, duplication, dependency risks, security, localization, test quality and technical debt; record justified exceptions. No acceptance criteria changes without documented lead approval. Separate implementation completion from final acceptance.

## Model policy
Explicitly select/request owner-designated `Luna 6` (`gpt-6-luna`). Record selection/accepted launch evidence separately from actual runtime verification. If runtime identity is unavailable, mark RUNTIME_UNVERIFIED and proceed when explicit selection/launch is accepted (manager: owner-selected session configuration where known). Do not block solely for missing runtime introspection or claim verified identity. Escalate actual rejection, known mismatch or inability to request the required model. No alternative or fallback without owner's personal explicit instruction. Follow Operating Rules §12 and decision #3.

## Flutter SDK policy
Follow docs/SDK-POLICY.md: latest stable at provisioning, exact shared Flutter/Dart baseline, automatic release metadata monitoring only, controlled isolated upgrades and rollback; owner-only validation authorization.
