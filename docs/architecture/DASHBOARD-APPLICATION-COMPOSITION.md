# Product dashboard application composition

The dashboard application shell hosts `ProductDashboardPage`, which consumes an injected `DashboardScreenGateway`. The gateway is the application boundary for loading a saved dashboard, applying a bounded filter, and requesting an export of the current page. The screen does not accept tenant identity, query text, field grants, raw provenance, or result identity from UI commands. The server implementation must resolve the trusted session, re-read the saved dashboard and current permissions, validate the dashboard and widget revisions, and bind the result to its trusted semantic and source context before returning a presentation snapshot.

The screen snapshot carries a versioned layout projection with stable tile IDs and visualization keys. The page binds each layout tile to KPI, chart, or table data by widget ID and renders the matching reusable visualization. Its gateway interface keeps layout composition separate from product analytics engines and data transport. Filter and export buttons submit only saved-dashboard selectors and bounded interaction intent; authorization and export field restrictions remain server responsibilities.

`DashboardApp` currently defaults to `SyntheticDashboardScreenGateway` so the application path is visible and reviewable without a live database, source, or analytical engine. Production composition injects an approved server-backed gateway. The synthetic fixture includes numeric and missing/unavailable states, chart and table rows, and provenance for presentation review.

The page uses the active locale's number/date formatters, generated English and Arabic strings, `Directionality`, semantic labels, live status regions, and Flutter focus traversal. The localization files remain English-first with Arabic RTL support. Widget and scalar bounds are enforced at the presentation boundary; server-side authorization and resource limits remain authoritative.

The shared visualization contract decodes the backend's `$scalar` tags through `dashboardScalarFromWire`. Decimal text remains exact for labels and exports; the chart painter converts it to a finite coordinate only for drawing and skips underflow/overflow values rather than plotting them as zero or infinity. Date and datetime wrappers remain distinct and are formatted with the active locale. Native booleans, integers, floats, and text retain their JSON scalar kinds.

Execution statuses for the authored widget specifications: **NOT_RUN**.
