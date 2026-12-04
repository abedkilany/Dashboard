# Project Constitution

Status: owner-governed baseline, 2026-12-04. [Operating Rules](OPERATING-RULES.md) contain binding owner directives and supersede conflicting earlier instructions.

## Objective
Build a commercial, configurable BI platform for existing enterprise databases. Reference Power BI for analytical capability, Metabase for integration/usability, Tableau for visualization. Universal connector architecture is a progressive goal; document supported engines and limitations.

## Architecture principles
Flutter/Dart presentation; Python/FastAPI backend; PostgreSQL platform metadata; Docker baseline. Separate connector, discovery, mapping, semantic, query/analytics, synchronization and visualization layers. Prefer a modular monolith initially with explicit interfaces; analytical storage/engine selection remains open pending requirements. Support controlled direct reads and incremental synchronization to analytical storage. Source credentials must be read-only, access scoped, queries bounded, and source loads controlled. No writes to customer sources. Never assume column names imply business semantics: mapping approval, reconciliation, lineage, freshness and schema-change handling are required. Dynamic KPI definitions; missing data is not zero. Tenant isolation, authorization, secrets management, auditability and safe failures are cross-cutting. Deployment goals: on-premises, cloud, hybrid; support to be verified separately. English-only first release; localization architecture from inception, including Flutter ARB, stable message keys, RTL/LTR and locale formatting.

## Governance
Owner sets scope and exclusively authorizes test execution; lead defines phase contracts and reviews evidence; Codex Manager coordinates three actual workers, reviews and integrates independent deliveries and reports each on GitHub. Manager continues independent authorized tasks when another is blocked, raises only genuine decision requests. GitHub stores work and drives automatic progress/telemetry. Development, test-writing and final acceptance tracked independently; weighted scope baseline, no manual progress edits. Protected main intended; actual enforcement must be verified. Tests mandatory to author for every functional behavior, execution strictly owner-authorized; GitHub Actions manual-only test workflows, no automatic tests or unauthorized retries. No automatic release or deployment. See operating rules for precise authorization and acceptance.

## Data and public repository
Owner explicitly chose public visibility. No real customer data or credentials, private schema details, sensitive logs, or proprietary customer configuration in repository or CI. Synthetic fixtures only throughout development. Real data trials deferred until development is complete and application built, with owner permission. No open-source license chosen; public visibility does not imply a license. Review dependency licenses before distribution.

## Change control
Document material changes as ADRs and await appropriate owner/lead decision. No scope expansion by Codex. Record blockers and evidence on GitHub; continue independent authorized scope. Project name Dashboard is provisional.

## Engineering governance extensions
Owner approved five additional binding rules in Operating Rules §§7–11: durable manager/worker checkpoints, explicit dependency graph and independent scheduling, frozen task-specific Definition of Done separating implementation and acceptance, measurable performance budgets with synthetic workloads, and maintainable engineering quality with tracked technical debt. These apply from Phase 01 onward. Performance targets must be defined before relevant implementation and reviewed; no benchmark or automated validation execution without personal explicit owner authorization.

## Model selection
The owner designates `Luna 6` (`gpt-6-luna` as reported by Codex) for manager and workers. Explicit accepted model selection is sufficient when runtime identity cannot be inspected; distinguish requested model from verified runtime. Missing runtime introspection alone is non-blocking. Explicit rejection, known mismatch or inability to request the model requires a decision for affected work. Only the owner personally may authorize an alternative. Follow Operating Rules §12 and P01-PRE-DEC-01.
