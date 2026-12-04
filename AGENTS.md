# Codex development instructions

Read docs/CONSTITUTION.md and docs/PHASE-01.md before working. GitHub is the source of truth. Work only on the explicitly assigned task; stop if requirements conflict or a new architectural decision is needed. Use a task branch and pull request; never merge or push implementation directly to main. Do not start the next task without lead authorization.
 
Every code task includes deterministic automated tests for its acceptance criteria, including relevant negative/security cases. Run only affected checks locally if available; report commands/results. GitHub Actions is the final automated acceptance authority. Do not rerun unrelated passing checks, skip failures, weaken assertions, or claim unexecuted checks passed. Full integration suites are run at designated phase/release gates. If a runner is unavailable, mark NOT_RUN and explain.

Use synthetic data exclusively until the final built application is ready for the owner-authorized real-data trial. No real customer data, credentials, schema dumps, secrets or customer-specific configuration in this public repository, logs, artifacts or issues. Use read-only source access, least privilege, fail-closed authorization and tenant isolation from the start. Never embed credentials in Flutter. No proprietary third-party code/assets.

Deliver PR URL, commit SHA, changed files, test commands/results, limitations and follow-up risks. Do not self-approve. Do not make unrelated changes. Keep the task and progress evidence truthful; implementation complete is not acceptance.
