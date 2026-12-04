# Dashboard

A database-independent business intelligence platform for organizations with existing operational software. Configurable dashboards and trustworthy analytics without modifying customer systems or writing bespoke application code for every customer.

## Product direction
- Flutter/Dart client; Python/FastAPI backend; PostgreSQL platform metadata; Docker baseline.
- English-only initial UI, localization-ready from inception.
- Modular connectors, schema discovery, verified semantic mapping, dynamic KPIs, configurable dashboard builder.
- Hybrid analytics: controlled read-only live queries and incremental replication to a dedicated analytical store; engine/store not selected.
- Reference products: Power BI (analytical depth), Metabase (integration/usability), Tableau (visualization). No copying proprietary assets/code.
- Universal compatibility is a progressive design objective.

## Development
Read [Owner Operating Rules](docs/OPERATING-RULES.md), [Phase 01](docs/PHASE-01.md), [AGENTS.md](AGENTS.md), and [Project Constitution](docs/CONSTITUTION.md). Codex Manager coordinates three actual workers, publishes every delivery, and supports automated GitHub-derived progress/telemetry. Every function requires real tests authored; only the owner personally authorizes execution. Automatic test execution is prohibited.

Public repository by owner decision. No license grant implied. No real customer data, credentials, connection strings, proprietary customer schema or sensitive configuration. Synthetic fixtures only during development. First real-data trial strictly after development completion and application build, subject to owner approval.
