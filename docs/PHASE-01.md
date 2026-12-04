# Phase 01 — Project Foundation

Goal: reproducible development foundation; no business feature implementation or real data trials. Status: in progress. Nine planned tasks; none accepted at initialization.

| ID | Deliverable | Acceptance criteria |
|---|---|---|
| P01-T01 | Repository/governance | README, constitution, AGENTS, phase plan, safe ignore rules; documentation check and lead approval |
| P01-T02 | Architecture | ADRs, module boundaries, API contract outline, threat model, test strategy; unresolved choices explicitly deferred |
| P01-T03 | Flutter foundation | Minimal accessible shell; pinned SDK; format/analyze/widget smoke test |
| P01-T04 | FastAPI foundation | Minimal app, health endpoint, typed configuration, safe error responses, pinned dependencies, pytest |
| P01-T05 | PostgreSQL metadata | Versioned migrations, test DB isolation, least privilege; migration and rollback tests |
| P01-T06 | Docker baseline | Reproducible local stack, health checks, externalized secrets, synthetic configuration; smoke test |
| P01-T07 | CI automation | Targeted PR checks activated with first code task; consolidate here, manual integration gate, explicit evidence, least-privilege permissions, timeouts; verify main protection or document owner action |
| P01-T08 | Progress | Automatically generated GitHub-derived progress, separate implemented/accepted counts, blockers, test evidence; no manual drift |
| P01-T09 | Phase gate | Verify foundation integration using synthetic fixtures, record evidence and lead acceptance |

Start with T01 only. Each later task is authorized by lead after dependency acceptance. CI must be available from first code-bearing PR, not postponed to T07. Full suite at T09; no real data, no customer source connections. Detailed task contracts and test commands are established before each task begins.
