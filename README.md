# Dashboard

A database-independent business intelligence platform for organizations with existing operational software. The goal is configurable dashboards and trustworthy analytics without modifying customer systems or writing bespoke application code for every customer.

## Product direction
- Flutter/Dart client; Python/FastAPI backend; PostgreSQL platform metadata; Docker development/deployment baseline.
- Modular database connectors, schema discovery, verified semantic mapping, dynamic KPIs, configurable dashboard builder.
- Hybrid analytics: controlled read-only live queries and incremental replication to a dedicated analytical store. The analytical engine/store is not yet selected.
- Reference products: Power BI (analytical depth), Metabase (integration and usability), Tableau (visualization). No copying proprietary assets or code.
- Support sources progressively; universal compatibility is a design objective, not a claim.

## Development
Start with [Phase 01](docs/PHASE-01.md). Follow [AGENTS.md](AGENTS.md) and [Project Constitution](docs/CONSTITUTION.md).

Public repository by explicit owner decision. No license grant is implied; licensing remains an owner decision. No real customer data, credentials, connection strings, proprietary customer schema or sensitive configuration may be committed. All development and acceptance tests use synthetic fixtures. First real-data trial is strictly after development completion and application build, subject to owner approval.
