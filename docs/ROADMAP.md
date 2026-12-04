# Proposed Development Roadmap

**Status:** proposed baseline for lead review; not approved scope and not authorization to start later phases.  
**Scope version:** `DASHBOARD-DEV-v1-proposed`  
**Baseline source:** `99cf3f1eceee11ade4e317b1f86467767610590a`  
**Project development denominator:** 1,000 proposed leaf points. This denominator becomes usable only after lead approval of this roadmap and its task contracts. Until then, project-wide progress is **unavailable**.  
**Separate assignment accounting:** P01-T02 uses its manager-defined internal 100 delivery points (Worker A 30, B 25, C 45). Those points measure T02 coordination only and are not added to or substituted for the project denominator.

**Pre-baseline legacy:** P01-PRE and the T01/T02 work performed before the first project-wide scope approval/cutover are legacy work. This proposal does not credit any of that work retroactively. Credit against a future approved baseline requires a lead-approved explicit mapping from the legacy evidence and SHA to approved leaf IDs, weights and effective cutover. Until approval and cutover are recorded, project progress remains unavailable.

This plan carries forward the Constitution and Phase 01 boundaries: Flutter/Dart presentation, Python/FastAPI service, PostgreSQL platform metadata, a modular monolith with explicit interfaces, synthetic data during development, and a separate source database and analytical store. Connector coverage is incremental and explicitly supported; universal connectivity is a goal, not a claim. Analytical storage/query engine selection stays open pending requirements and an appropriate decision. Commercialization is separate and unestimated until its scope and acceptance criteria are defined.

## Baseline rules

- Stable phase IDs (`P01`, `P02`, …) and leaf task IDs (`P01-T01-L01`, …) identify work. Descriptions and ownership may be refined without changing an ID's meaning. Retired IDs are never reused.
- Only leaf tasks carry project points. Parent and phase points are the sum of their child leaves, never additional points. The proposed phase totals below sum to 1,000; the individual leaf weights in each phase sum to that phase total.
- Every planned leaf has a positive weight. Weights approximate relative reviewable delivery effort and architectural risk, not elapsed time, lines of code, confidence, or worker count. Larger weights reflect broader integration or security obligations. Phase and leaf weights are proposed, not owner-approved commitments.
- A lead-approved scope version is immutable for progress accounting. Additions, removals, splits, merges, or material acceptance-criteria changes require a new version, written rationale, lead approval, old-to-new ID/weight mapping, and an effective snapshot SHA. Never silently rewrite prior weights or denominator. Preserve completed work's traceable credit only through an explicit mapping; do not count both the retired parent and replacement children.
- P01-PRE and T01/T02 work completed before initial project-baseline approval/cutover is pre-baseline legacy. It receives no retroactive points unless the lead approves an explicit evidence-to-leaf mapping, effective scope version and cutover SHA; no post hoc progress estimate is allowed.
- Dependencies are hard prerequisites unless marked `soft`. A blocked item blocks only its downstream dependents. Unexecuted tests do not by themselves block independent implementation.
- The Definition of Done for every functional behavior leaf includes meaningful automated tests authored and reviewable for that leaf's behavior, including relevant positive, negative, boundary and security cases. Dedicated test-specification leaves add cross-cutting/integration/security coverage and never substitute for each behavior leaf's tests. Documentation-only leaves identify applicable future behavior-to-test specifications and are explicitly marked test N/A where appropriate.
- A leaf is implemented for weighted progress only after a traceable delivery is manager-reviewed and incorporated into the identified integration snapshot, with its applicable tests authored and reviewable. Test execution and final acceptance remain separate states. A delivered but unreviewed leaf is reported as delivered, not implemented.
- Scope ends at development completion and final build/readiness gate. A real-data trial occurs only after development is complete and a final application build exists, and only with the owner's explicit authorization. It is a separate post-development activity, has no points in this development denominator, and is not permission to use real data earlier. Commercialization, pricing, licensing, sales, and support commitments are also outside this baseline and unestimated.

## Proposed phase baseline

| Phase | Proposed points | Purpose | Dependency |
|---|---:|---|---|
| P01 | 100 | Project foundation and architecture | Approved T01/PRE prerequisites; T02 architecture gates the implementation tasks |
| P02 | 130 | Connector framework and first supported source adapters | P01-T02 contracts; P01-T04 backend; P01-T05 metadata; P01-T06 deployment baseline |
| P03 | 105 | Source discovery, business mapping, reconciliation, lineage | P02 connector contracts and safe source access |
| P04 | 130 | Incremental synchronization, analytical storage and bounded query path | P03 approved mappings/lineage; engine decision before implementation that depends on it |
| P05 | 100 | Semantic model and dynamic KPI definitions | P03 mappings and P04 query/storage contracts |
| P06 | 125 | Dashboard builder, visualizations, filters, exports and localization | P05 semantic/KPI APIs; P01-T03 frontend foundation |
| P07 | 100 | Cross-cutting security, tenant isolation, quality and operational hardening | Starts with P01 contracts and runs alongside P02–P06; phase gate requires P02–P06 integration |
| P08 | 110 | End-to-end integration, packaging, deployment modes and operations documentation | P02–P07 deliverables; target deployment claims require evidence |
| P09 | 100 | Development completion, final build, evidence review and release-readiness gate | P01–P08 implementation and authorized evidence plan |
| **Total** | **1,000** | Proposed development scope only | Lead approval required |

P07 is deliberately an explicit phase with its own security/quality deliverables, while security controls also appear as acceptance criteria in connector, mapping, synchronization, API, dashboard and deployment leaves. Those repeated criteria are review gates for the same cross-cutting outcomes; they do not create extra weighted tasks or duplicate P07 credit.

## Leaf scope and weights

### P01 — Project foundation (100 points)

P01 parent deliverables align with [Phase 01](PHASE-01.md). Task parent weights are the sums of these proposed leaves.

For every functional behavior leaf in this phase, its frozen Definition of Done includes meaningful tests authored and reviewable for that leaf. Dedicated test-specification leaves add coverage; they do not replace behavior-leaf tests. P01-PRE and work completed under T01/T02 before the first approved project-baseline cutover are legacy and require an explicit lead-approved mapping for any credit.

| Leaf | Points | Reviewable result | Depends on |
|---|---:|---|---|
| P01-T01-L01 | 10 | Repository and governance baseline, safe public-repository rules, durable task checkpoints and owner-controlled execution policy | P01-PRE |
| P01-T02-L01 | 15 | Reviewed architecture contracts, dependency graph, ADRs, threat/performance strategy and proposed weighted roadmap | P01-T01-L01 |
| P01-T03-L01 | 12 | Minimal accessible Flutter shell, generated ARB localization contract, stable keys, RTL/LTR and locale-formatting readiness; relevant tests authored | P01-T02-L01 |
| P01-T04-L01 | 12 | Minimal typed FastAPI service, stable error codes, configuration boundary and relevant tests authored | P01-T02-L01 |
| P01-T05-L01 | 10 | PostgreSQL metadata schema/migrations, least-privilege roles, isolated test-data strategy and migration tests authored | P01-T02-L01, P01-T04-L01 |
| P01-T06-L01 | 10 | Reproducible container baseline, health/readiness boundaries, synthetic configuration and smoke-test specification authored | P01-T03-L01, P01-T04-L01, P01-T05-L01 |
| P01-T07-L01 | 10 | Manual-only CI test capability and documented protection/gating status; no automated execution | P01-T01-L01 |
| P01-T08-L01 | 11 | Smallest viable GitHub-derived reporting baseline, versioned scope and freshness/reconciliation contract | P01-T01-L01, P01-T02-L01; begin design here |
| P01-T09-L01 | 10 | Phase integration and final evidence plan; acceptance recorded separately from implementation | P01-T03-L01–P01-T08-L01 |

P01-T08 has only the T01/T02 prerequisites shown in its own leaf row; it is independent of T03–T07 and must not gate them. T09 is the integration/evidence gate and can depend on the phase deliverables.

The 15 points for T02 reflect architecture's broad interface and governance risk. T03/T04 carry 12 each because their framework boundaries are independent foundations for every later feature. T08's 11 points cover an ongoing reporting capability rather than only a one-time document. P01 parents remain at the nine task IDs in Phase 01; this leaf breakdown refines planned work and does not change Phase 01 authorization or acceptance.

### P02 — Connector framework and supported source adapters (130 points)

For every functional behavior leaf in this phase, its frozen Definition of Done includes meaningful tests authored and reviewable for that leaf. P02-T05 adds shared fixture, compatibility and cross-connector security coverage; it does not replace adapter and lifecycle behavior tests.

| Leaf | Points | Reviewable result | Depends on |
|---|---:|---|---|
| P02-T01-L01 | 25 | Versioned connector contract, capability declaration, read-only identity, bounded operations, cancellation and stable error mapping | P01-T02-L01, P01-T04-L01, P01-T05-L01 |
| P02-T02-L01 | 20 | Connection lifecycle, secret reference handling, tenant-scoped configuration and audit events | P02-T01-L01, P07-T01-L01 |
| P02-T03-L01 | 25 | First explicitly named relational source adapter and safe metadata/query behavior | P02-T01-L01, P02-T02-L01 |
| P02-T04-L01 | 20 | Second explicitly named relational source adapter, if prioritized by lead-approved requirements | P02-T01-L01, P02-T02-L01 |
| P02-T05-L01 | 20 | Synthetic connector fixtures, compatibility matrix, negative/security cases and test authoring | P02-T03-L01, P02-T04-L01 |
| P02-T06-L01 | 20 | Connector support/limitation documentation and extension review | P02-T03-L01, P02-T04-L01, P02-T05-L01 |

Weights reflect adapter contract and integration effort; adapter-specific tasks remain conditional on an approved support list. A deferred adapter is removed or replaced only via the scope-change procedure.

### P03 — Discovery, mapping and lineage (105 points)

For every functional behavior leaf in this phase, its frozen Definition of Done includes meaningful tests authored and reviewable for that leaf. P03-T05 adds end-to-end discovery/mapping and access-boundary coverage; it does not replace behavior-leaf tests.

| Leaf | Points | Reviewable result | Depends on |
|---|---:|---|---|
| P03-T01-L01 | 20 | Bounded schema/object discovery, pagination, filtering and safe metadata representation | P02-T03-L01 |
| P03-T02-L01 | 20 | Versioned source-to-platform mapping model with explicit user/owner approval state | P03-T01-L01, P01-T05-L01 |
| P03-T03-L01 | 20 | Reconciliation for missing, changed, ambiguous and unavailable fields; missing values remain distinct from zero | P03-T02-L01 |
| P03-T04-L01 | 20 | Column/table lineage, provenance and source schema-change impact records | P03-T02-L01 |
| P03-T05-L01 | 25 | Synthetic discovery/mapping workflows, access-boundary cases, behavioral test specifications and review | P03-T01-L01–P03-T04-L01 |

Weights emphasize approval and reconciliation behavior because names alone do not establish business meaning.

### P04 — Synchronization, analytical storage and query path (130 points)

For every functional behavior leaf in this phase, its frozen Definition of Done includes meaningful tests authored and reviewable for that leaf. Performance budgets and target methodology must be reviewed before affected implementation; P04-T06 evaluates evidence against those earlier targets and does not defer target-setting.

| Leaf | Points | Reviewable result | Depends on |
|---|---:|---|---|
| P04-T01-L01 | 15 | Requirements and decision record for analytical storage/query engine; choice stays open until approved | P03-T02-L01, P03-T04-L01, P07-T04-L01 |
| P04-T02-L01 | 25 | Engine-neutral analytical storage and query interfaces with tenant boundaries | P04-T01-L01, P01-T05-L01; meaningful interface/behavior tests authored and reviewable |
| P04-T03-L01 | 25 | Incremental synchronization checkpoints, retry/idempotency semantics, freshness and schema evolution | P03-T03-L01, P03-T04-L01, P04-T02-L01 |
| P04-T04-L01 | 20 | Bounded query execution, pagination, cancellation, source-load limits and safe failure behavior | P02-T01-L01, P04-T02-L01, P07-T02-L01 |
| P04-T05-L01 | 20 | Synthetic sync/query tests authored for duplicates, gaps, stale data, permission failures and schema drift | P04-T03-L01, P04-T04-L01 |
| P04-T06-L01 | 25 | Measurement/evidence plan for sync, source load, query percentiles, concurrency and resource use against targets set before implementation | P04-T01-L01, P04-T03-L01–P04-T05-L01 |

No engine is selected by this proposal. P07-T04 and P04-T01 establish measurable targets and representative synthetic workloads before affected implementation; proposed targets require lead review and material tradeoffs go to the owner. P04-T06 prepares measurement/evidence against those targets after implementation. No benchmark execution is implied.

### P05 — Semantic model and KPIs (100 points)

For every functional behavior leaf in this phase, its frozen Definition of Done includes meaningful tests authored and reviewable for that leaf. P05-T05 adds cross-KPI and permission scenarios; it does not replace behavior-leaf tests.

| Leaf | Points | Reviewable result | Depends on |
|---|---:|---|---|
| P05-T01-L01 | 20 | Semantic dimensions, measures, relationships and typed definitions independent of source column labels | P03-T02-L01, P04-T02-L01 |
| P05-T02-L01 | 25 | Dynamic KPI definition and versioning contract, including unit, aggregation, filters and ownership | P05-T01-L01 |
| P05-T03-L01 | 20 | Missing, null, invalid, stale and zero-value semantics with provenance | P03-T03-L01, P03-T04-L01, P05-T01-L01 |
| P05-T04-L01 | 20 | Stable semantic API/error contract, tenant authorization and localization-ready labels | P05-T01-L01, P05-T02-L01, P07-T01-L01 |
| P05-T05-L01 | 15 | Synthetic semantic/KPI behavior and permission test specifications, reviewed against requirements | P05-T01-L01–P05-T04-L01 |

Weights reflect dynamic KPI rules and careful data-state semantics; KPI labels/exports must support localization without changing customer-provided text.

### P06 — Dashboard builder and visualization (125 points)

For every functional behavior leaf in this phase, its frozen Definition of Done includes meaningful tests authored and reviewable for that leaf. P06-T06 adds integrated keyboard/accessibility and UI/API cases; it does not replace widget, interaction or export behavior tests.

| Leaf | Points | Reviewable result | Depends on |
|---|---:|---|---|
| P06-T01-L01 | 20 | Dashboard composition, persistence and versioned layout contract | P01-T03-L01, P05-T04-L01 |
| P06-T02-L01 | 25 | Visualization registry and chart/table rendering for supported semantic result types | P06-T01-L01, P05-T01-L01 |
| P06-T03-L01 | 20 | Filters, drill-down and bounded interaction request contract | P06-T02-L01, P04-T04-L01 |
| P06-T04-L01 | 20 | Accessible English-first labels, generated localization resources, RTL/LTR and locale formatting | P01-T03-L01, P05-T04-L01, P06-T02-L01 |
| P06-T05-L01 | 20 | Export behavior and safe metadata/provenance display | P06-T02-L01, P05-T03-L01, P07-T03-L01 |
| P06-T06-L01 | 20 | Synthetic UI/API behavior test specifications, keyboard/accessibility cases and source review | P06-T01-L01–P06-T05-L01 |

Weights reflect the dashboard editor and visualization behavior; no production claim follows from a mock or authored test.

### P07 — Cross-cutting security and quality hardening (100 points)

For every functional behavior leaf in this phase, its frozen Definition of Done includes meaningful tests authored and reviewable for that leaf. P07 adds cross-system security/quality cases and review evidence, not a substitute for tests alongside functional behavior.

| Leaf | Points | Reviewable result | Depends on |
|---|---:|---|---|
| P07-T01-L01 | 25 | Tenant isolation, authorization model, least privilege and deny-by-default checks across service boundaries | P01-T02-L01, P01-T04-L01, P01-T05-L01 |
| P07-T02-L01 | 20 | Source query safety, read-only enforcement, resource limits and abuse/failure handling contracts | P02-T01-L01, P01-T02-L01 |
| P07-T03-L01 | 20 | Secrets references, auditability, safe logs/errors and public-repository/input threat review | P02-T02-L01, P01-T07-L01 |
| P07-T04-L01 | 20 | Quality criteria, synthetic risk-based test plans, performance budget review and evidence gaps established before affected implementation | P01-T02-L01 |
| P07-T05-L01 | 15 | Security/quality review closure or explicitly owned residual-debt records | P07-T01-L01–P07-T04-L01, P08-T01-L01 |

The dedicated P07 weight funds cross-system review and closure. Security acceptance criteria also gate feature leaves but do not earn P07 credit a second time.

### P08 — Integration, packaging, deployment and operations (110 points)

For every functional behavior leaf in this phase, its frozen Definition of Done includes meaningful tests authored and reviewable for that leaf. P08-T05 adds integration test specifications and evidence planning; it does not replace component behavior tests.

| Leaf | Points | Reviewable result | Depends on |
|---|---:|---|---|
| P08-T01-L01 | 25 | Integrated service, UI, metadata, connector and reporting contracts with traceable dependency closure | P02–P06, P07-T01-L01–P07-T04-L01 |
| P08-T02-L01 | 20 | Reproducible packaging/build definition and dependency/license inventory | P08-T01-L01, P01-T06-L01 |
| P08-T03-L01 | 25 | Documented deployment architecture and supported/unsupported boundaries for on-premises, cloud and hybrid | P08-T01-L01, P08-T02-L01, P07-T05-L01 |
| P08-T04-L01 | 20 | Operations, backup/restore, upgrade/rollback, monitoring and incident evidence plan | P08-T03-L01, P07-T05-L01 |
| P08-T05-L01 | 20 | Final integration test specifications and evidence review plan; manual-only owner-authorized execution boundary | P08-T01-L01–P08-T04-L01 |

Weights favor integration and deployment boundaries because those deliverables combine independent layers. Deployment modes remain goals until individually supported by reviewable evidence.

### P09 — Development completion and final readiness gate (100 points)

For every functional behavior leaf in this phase, its frozen Definition of Done includes meaningful tests authored and reviewable for that leaf. P09's evidence and acceptance leaves consolidate review and never substitute for tests required by earlier behavior leaves.

| Leaf | Points | Reviewable result | Depends on |
|---|---:|---|---|
| P09-T01-L01 | 25 | Traceable completion matrix against the approved scope version, including delivered, deferred and blocked leaves | P08-T01-L01–P08-T05-L01 |
| P09-T02-L01 | 20 | Final application build artifact and source/configuration provenance; build is not acceptance evidence unless separately authorized as validation | P08-T02-L01, P08-T03-L01 |
| P09-T03-L01 | 25 | Authorized evidence review, unresolved risk/technical debt disposition and lead acceptance recommendation | P09-T01-L01, P09-T02-L01, applicable owner-authorized evidence |
| P09-T04-L01 | 15 | Owner readiness decision for any separate real-data trial; only after completed development and final build | P09-T01-L01–P09-T03-L01 |
| P09-T05-L01 | 15 | Final acceptance record and next-scope boundary; no acceptance inferred from development percentage | P09-T03-L01, P09-T04-L01 |

P09 contains development gate work only. Conducting the real-data trial itself is post-development, outside these points, and requires a separate owner authorization after the stated prerequisites. A built artifact alone does not establish acceptance.

## Per-leaf weight rationale

Each weight reflects the relative breadth, integration risk and review effort of that named deliverable; it is not a duration estimate. The following task-specific rationale accounts for every proposed leaf weight (all remain unapproved):

| Leaf | Weight rationale |
|---|---|
| P01-T01-L01 | Foundational governance and public-repository safeguards |
| P01-T02-L01 | Broad cross-layer contracts and architecture decisions |
| P01-T03-L01 | UI shell plus localization/accessibility foundation |
| P01-T04-L01 | Backend service and stable error/configuration boundary |
| P01-T05-L01 | Durable metadata, migration and isolation foundation |
| P01-T06-L01 | Reproducible composition across foundation services |
| P01-T07-L01 | Owner-only execution gating and protection review |
| P01-T08-L01 | Persistent cross-project reporting and reconciliation contract |
| P01-T09-L01 | Phase integration, evidence and acceptance separation |
| P02-T01-L01 | Reusable connector boundary governs all adapters |
| P02-T02-L01 | Secure lifecycle and tenant-scoped credential references |
| P02-T03-L01 | First end-to-end source adapter establishes capability |
| P02-T04-L01 | Second adapter adds compatibility breadth |
| P02-T05-L01 | Shared synthetic and adversarial adapter coverage |
| P02-T06-L01 | Support claims and extension guidance require review |
| P03-T01-L01 | Discovery breadth and bounded source metadata handling |
| P03-T02-L01 | Approved mapping model enables semantic interpretation |
| P03-T03-L01 | Reconciliation handles high-risk missing/change states |
| P03-T04-L01 | Provenance and schema impact span source/analytics layers |
| P03-T05-L01 | Cross-workflow and access-boundary evidence |
| P04-T01-L01 | Engine decision and early performance constraints |
| P04-T02-L01 | Shared storage/query boundary limits engine coupling |
| P04-T03-L01 | Incremental correctness, retries and freshness are substantial |
| P04-T04-L01 | Query safety and resource controls protect sources |
| P04-T05-L01 | Cross-path sync/query edge cases and permissions |
| P04-T06-L01 | Evidence method spans throughput, latency and resource budgets |
| P05-T01-L01 | Typed semantic core underpins all analytics |
| P05-T02-L01 | Dynamic KPI rules and versioning add product complexity |
| P05-T03-L01 | Correct null/stale/zero semantics affect trust |
| P05-T04-L01 | API security and localization span semantic surfaces |
| P05-T05-L01 | Cross-definition and permission coverage |
| P06-T01-L01 | Persisted dashboard model and editing lifecycle |
| P06-T02-L01 | Multiple visualization result types and rendering paths |
| P06-T03-L01 | Interactions couple UI, semantics and bounded queries |
| P06-T04-L01 | Accessibility and locale behavior cross all UI labels |
| P06-T05-L01 | Export and provenance add data-exposure risk |
| P06-T06-L01 | Integrated keyboard/accessibility and UI/API coverage |
| P07-T01-L01 | Tenant authorization is a system-wide security gate |
| P07-T02-L01 | Query safety and source-load controls protect customer systems |
| P07-T03-L01 | Secrets, audit and public-input threats span operations |
| P07-T04-L01 | Early quality/performance criteria govern implementation readiness |
| P07-T05-L01 | Cross-layer review and residual-risk closure |
| P08-T01-L01 | Integration reconciles several independent architecture layers |
| P08-T02-L01 | Packaging reproducibility and license inventory affect distribution |
| P08-T03-L01 | Deployment-mode boundaries require substantial evidence and documentation |
| P08-T04-L01 | Operational recovery and incident readiness span lifecycle |
| P08-T05-L01 | End-to-end evidence plan with owner-only execution gates |
| P09-T01-L01 | Full approved-scope reconciliation and deferral accounting |
| P09-T02-L01 | Build artifact provenance and reproducibility boundary |
| P09-T03-L01 | Evidence and residual risk determine readiness recommendation |
| P09-T04-L01 | Real-data authorization gate follows strict prerequisites |
| P09-T05-L01 | Final decision and next-scope boundary remain distinct |

## Dependency graph and sequencing

The roadmap's hard-dependency backbone is:

```text
P01-PRE -> P01-T01 -> P01-T02 -> P01-T03/T04/T05/T06/T07
                 |       |                                    \
                 |       +-> P01-T08 (independent reporting)   +-> downstream ready tasks
                 |       +-> P07 security design (continues across later phases)
                 |       +-> P02 connector contract -> P02 adapters -> P03 discovery/mapping/lineage
                 |                                                              |
                 |                                                              v
                 |                                                     P04 storage/sync/query
                 |                                                              |
                 |                                                              v
                 |                                                        P05 semantics/KPI
                 |                                                              |
                 |                                                              v
                 |                                                        P06 dashboard
                 +-> P01-T09 phase integration after its actual prerequisites

P07 security and quality leaves <-> security-relevant design/implementation in P02–P06
P02–P07 -> P08 integration/package/deployment -> P09 final readiness gate
P09 prerequisites -> separately authorized post-development real-data trial
```

The diagram summarizes hard gates; leaf-level `Depends on` entries are authoritative. `P01-T08-L01` depends only on T01/T02 and is independent of T03–T07; it must not gate unrelated tasks. T08 design should start during T02 as Phase 01 directs. Proposed sequencing adjustment for lead approval: split future T08 delivery into (a) scope/report/checkpoint schema and read-only GitHub event/reconciliation contract in P01 while architecture is being written, then (b) the smallest reporting integration once T01/T02 contracts exist, before downstream implementation is credited. This is a sequencing proposal only; it does not implement T08, change Phase 01 authority, or authorize later work. T03–T07 can proceed independently after their documented prerequisites.

## Performance and quality gates

Before affected implementation, define measurable budgets for dashboard/query latency percentiles, concurrency, source database load, sync throughput and lag, CPU/memory, storage footprint, startup and package size. Each target must name its environment, synthetic workload, metric definition and measurement method and remain marked proposed until lead review; material product tradeoffs go to the owner. Architecture must support bounded queries, pagination, cancellation, batching and resource limits where applicable. Author representative synthetic benchmark/test cases but do not execute any benchmark or validation without the owner's personal, explicit authorization. Report unavailable measurements as unavailable, never as zero or inferred success.

All functional leaves need meaningful tests authored and reviewed with positive, negative, boundary and security cases appropriate to behavior. Record test-authoring readiness independently from test execution (`NOT_RUN` absent actual authorized evidence) and acceptance. Do not use real data during development. No automatic test, build-as-test, lint, typecheck or benchmark execution is authorized by this roadmap.

## Scope approval and progress accounting

The lead must approve the scope version, weights, leaf criteria, dependencies and any phase launch before this becomes an execution baseline. At approval, archive the exact file revision and its Git SHA, record the approval and effective timestamp/cutover SHA, then use that immutable version for reporting. P01-PRE and T01/T02 work performed before this first cutover is legacy: do not credit it retroactively unless the lead explicitly approves an evidence-to-leaf mapping in that approved version. Until approval and cutover are recorded, report the table as proposed only and project percentage unavailable. Phase/task points may be reported as planned proposals, never as delivered or implemented without evidence.

For an approved scope snapshot:

```text
implemented_points = sum(weight of unique approved leaves in manager-reviewed integration snapshot)
development_percent = 100 * implemented_points / approved_denominator
```

Count each leaf once at its current approved effective mapping. Never add parent totals to child leaves. Separate delivered-unreviewed points, blocked/not-started points, applicable test-authoring readiness, execution outcomes and accepted points in the report. A failed or `NOT_RUN` test affects test and acceptance status, not an otherwise reviewed implementation point unless the frozen task contract explicitly makes that evidence part of implementation completion. Reconcile every reported fraction to the exact scope version, source snapshot SHA and evidence set.

Commercialization has no weight or denominator until a separate approved scope is defined. A real-data trial likewise has no development points; it is a gated, separately authorized activity after P09 prerequisites. Changes require the versioning procedure above, not manual percentage edits.
