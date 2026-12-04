# Project Constitution

Status: initial lead baseline, 2026-12-04. Owner decisions supersede proposals through documented changes.

## Objective
Build a commercial, configurable BI platform for existing enterprise databases. Reference Power BI for analytical capability, Metabase for integration/usability, Tableau for visualization. A universal connector architecture is a progressive goal; document supported engines and limitations.

## Architecture principles
Flutter/Dart presentation; Python/FastAPI backend; PostgreSQL platform metadata; Docker baseline. Separate connector, discovery, mapping, semantic, query/analytics, synchronization and visualization layers. Prefer a modular monolith initially with explicit interfaces; analytical storage/engine selection remains open pending requirements. Support controlled direct reads and incremental synchronization to analytical storage. Source credentials must be read-only, access scoped, queries bounded, and source loads controlled. No writes to customer sources. Never assume column names imply business semantics: mapping approval, reconciliation, lineage, freshness and schema-change handling are required. Dynamic KPI definitions; missing data is not zero. Tenant isolation, authorization, secrets management, auditability and safe failures are cross-cutting requirements. Deployment goals: on-premises, cloud, hybrid; implementation support to be verified separately.

## Governance
Owner sets scope and approves material decisions; lead defines task/acceptance and reviews evidence; Codex implements and writes tests; GitHub stores work; GitHub Actions validates. One task at a time unless lead authorizes independent work. Protected main is intended; actual enforcement must be verified. PRs and task-specific checks; phase integration gate; no redundant reruns without cause. A task is accepted only when required checks pass and lead records acceptance. Keep separate implementation/acceptance states. No automatic release or deployment.

## Data and public repository
Owner explicitly chose public visibility. No real customer data or credentials, private schema details, sensitive logs, or proprietary customer configuration in the repository or CI. Synthetic fixtures only throughout development. Real data trials are deferred until development is complete and the application is built, with owner permission. No open-source license chosen; public visibility does not imply a license. Review dependency licenses before distribution.

## Change control
Document proposed material changes as ADRs and await lead/owner approval as applicable. No scope expansion by Codex. Record blockers and evidence on GitHub. Project name Dashboard is provisional.
