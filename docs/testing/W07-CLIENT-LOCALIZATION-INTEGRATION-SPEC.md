# W07 Client Localization and Integration Specification

**Status: authored specification; NOT_RUN.** These cases describe synthetic
client-side acceptance behavior. They do not establish production transport,
identity, session-provider, deployment, security, accessibility, or backend
integration evidence. Execute only with separate owner authorization for the
exact revision and an explicitly synthetic transport/session fixture.

## Scope and baseline contract

The Flutter client supports a synthetic gateway only when explicitly selected.
Missing configuration resolves to an unavailable gateway; a server-backed
configuration requires an injected dashboard gateway and the same injected
session policy bound to that gateway. Environment configuration must not
contain tenant identifiers, session tokens, passwords, or client secrets.
The backend derives tenant authority from the authenticated server session.

The v1 route contract used by these specifications is:

- `GET /api/v1/dashboards/{dashboard_id}` to obtain the saved layout and exact
  dashboard revision;
- `POST /api/v1/dashboards/{dashboard_id}/visualizations?expected_revision=N`
  for each supported tile, preserving exact dashboard, widget, KPI, semantic
  model and provenance bindings;
- `POST /api/v1/dashboards/{dashboard_id}/interactions` with
  `expected_revision` and typed request in `request`;
- `POST /api/v1/dashboards/{dashboard_id}/exports?format=json` with
  `expected_revision` and typed request in `request`.

The client never infers semantic field/dimension bindings. Region filtering
remains unavailable unless a trusted, explicit dimension binding is supplied
by a reviewed API contract. Unsupported visualization keys and malformed
typed values fail closed with localized messages. Exact revision values and
source/model provenance are displayed or passed through without substitution.

Supported locales are English and Arabic. English is the first-release default
when locale is not selected or supported. Arabic presentation must use the
generated Arabic localization resources and RTL layout direction. All
assertions below use deterministic synthetic values and fake/in-memory
transports only; no customer or live service data is allowed.

## Synthetic fixtures

| Fixture | Deterministic contents |
| --- | --- |
| `CFG-EMPTY` | No environment profile, endpoint, gateway, transport or session policy. |
| `CFG-INVALID` | Selected profile with missing endpoint, non-HTTPS URL, invalid trust-policy reference, or missing session provider. |
| `SESSION-OK` | Fake authenticated session policy and transport. Requests are recorded with headers/body but never use real tokens. |
| `SESSION-FAIL` | Fake session acquisition failure, expired session, revoked session, or unauthorized response. |
| `DASH-MIXED` | Layout revision 12 with two KPI tiles, two charts and two tables. Tile bindings use deliberately distinct widget IDs, KPI versions, semantic model IDs/revisions and source revisions. |
| `DASH-EMPTY` | Valid saved layout revision 3 with an empty tile list. |
| `DASH-KPI` | Valid layout with two KPI tiles only, using different KPI and model revisions. |
| `VIZ-LINEAGE` | Typed table and chart view objects containing tagged scalar/cell states and two lineage provenance records with distinct field/source revisions. |
| `VIZ-MALFORMED` | Unsupported visualization key; missing required binding; inconsistent widget/KPI/model revision; malformed scalar tag; or provenance model/revision mismatch. |
| `EXPORT-BYTES` | Fake successful export response with bytes `synthetic-export`, a fixed filename and JSON content type; no file content resembles customer data. |
| `EXPORT-STALE` | Fake HTTP 409 stale dashboard revision response. |

## Acceptance cases

Each row is an authored future test case and remains **NOT_RUN**.

| ID | Fixture / action | Expected assertions | Status |
| --- | --- | --- | --- |
| CLI-ENV-01 | Build app with `CFG-EMPTY` and no explicit gateway configuration. | App shows localized unavailable state; no sample tile or synthetic KPI is rendered and no transport request is made. | NOT_RUN |
| CLI-ENV-02 | Select server-backed mode with absent gateway, transport, or session policy. | Configuration is rejected or remains unavailable; app does not fall back to synthetic data. The configured gateway must be bound to the exact configured session-policy instance. | NOT_RUN |
| CLI-ENV-03 | Use `CFG-INVALID` for on-prem, cloud and hybrid profiles. | Each invalid profile stays unavailable; reject insecure endpoint/trust configuration; do not perform implicit discovery or cross-origin redirect. | NOT_RUN |
| CLI-SESSION-04 | Use `SESSION-FAIL` for login failure, expiry, revocation and 401/403 responses. | Stable localized session/authorization state is shown; no sample data is rendered; protected requests stop until a fresh approved session is injected. | NOT_RUN |
| CLI-TENANT-05 | Inspect all requests recorded by `SESSION-OK`, including errors and export. | No tenant ID, tenant selector, client secret, access token, refresh token, password or connection string appears in URL, query, JSON body, logs/diagnostic strings or exported metadata. Session credential handling is limited to the injected transport policy. | NOT_RUN |
| CLI-GET-REV-06 | Load a dashboard through `GET` with `dashboard_revision=12`. | Snapshot carries exact revision 12; all subsequent tile visualization calls use `expected_revision=12`. No revision is synthesized or replaced by a cached value. | NOT_RUN |
| CLI-TILES-MIX-07 | Load `DASH-MIXED`; return a visualization response for every tile. | Render all six supported tiles in layout order. Each tile keeps its own widget ID, KPI ID/version, semantic model ID/revision, dashboard revision, view status/cursor, source revisions and provenance; one tile’s bindings never bleed into another. | NOT_RUN |
| CLI-TILES-EMPTY-08 | Load `DASH-EMPTY`. | Render an empty dashboard state without requiring a KPI, chart or table; preserve dashboard revision 3. | NOT_RUN |
| CLI-TILES-KPI-09 | Load `DASH-KPI`. | Render both KPI tiles; no chart/table is required. Preserve each KPI version and model revision independently. | NOT_RUN |
| CLI-LINEAGE-10 | Decode `VIZ-LINEAGE` with scalar states including value, null, missing and unavailable plus multiple provenance records. | Preserve tagged scalar type/state and exact values; keep every field-level lineage entry, model/dataset/source IDs and revisions, lineage IDs and timestamps. No scalar state is converted to zero or dropped. | NOT_RUN |
| CLI-MALFORMED-11 | Decode each `VIZ-MALFORMED` response. | Reject only the malformed/unsupported response with a stable localized unavailable/error state; never show stale or fabricated values as a successful visualization. | NOT_RUN |
| CLI-REGION-12 | Trigger a region-filter control when no trusted dimension binding is available. | Control is disabled or reports an explicit localized unsupported state before user action; no interaction or export request is sent with an inferred filter/dimension ID. | NOT_RUN |
| CLI-INTERACTION-13 | Submit a supported interaction against dashboard revision 12 using `SESSION-OK`. | Request body includes `expected_revision: 12` and exact widget/KPI/model version bindings; it omits tenant identity and unbound filters. Server response binding is checked before updating the tile. | NOT_RUN |
| CLI-STALE-14 | Submit interaction and export from revision 12, then return `EXPORT-STALE` / 409. | Map stable conflict code to localized stale-dashboard state; preserve displayed snapshot/revision, do not retry with a newer revision implicitly, and require explicit reload before another revision-bound action. | NOT_RUN |
| CLI-EXPORT-15 | Export a supported table with revision 12 using `EXPORT-BYTES`. | Request includes `expected_revision: 12` and only trusted widget/filter data; injected export sink receives exact response bytes, safe filename and content type. UI does not invent a successful export if sink rejects. | NOT_RUN |
| CLI-LOCALE-16 | Run the same unavailable, forbidden, conflict, malformed-response and export-sink failure cases with locale unset and English selected. | English is the first-release fallback and selected English message keys resolve; semantic values/IDs/revisions are not localized or mutated. | NOT_RUN |
| CLI-RTL-17 | Run the same states with Arabic locale and synthetic mixed dashboard. | Arabic generated strings appear for all state/error labels; `Directionality` is RTL, layout remains readable in RTL, actions remain reachable, and IDs, numeric revision values and scalar data retain their exact underlying meaning. | NOT_RUN |
| CLI-RTL-18 | Render LTR and RTL snapshots for `DASH-MIXED`, `VIZ-LINEAGE` and an export failure. | Layout direction changes with locale without changing tile order, request binding, provenance, scalar state, expected revision or sink payload. | NOT_RUN |
| CLI-ERROR-19 | Return stable API errors for 401, 403, 404, 409, 422 and 503 plus transport timeout. | Map only stable status/error codes to corresponding localized message keys; do not expose server stack, source details, tenant existence or secrets. | NOT_RUN |

## Future evidence required

Before claiming a production client integration, collect exact-SHA review of
the actual transport/session composition and environment policy; synthetic
authorized execution evidence for the cases above; API contract evidence for
trusted filter bindings and every tile DTO; a documented Windows session
provider/login/callback and certificate-trust policy; and owner-reviewed
configuration delivery, token lifecycle, logging/redaction, export handling,
and locale/RTL behavior. Live connectivity, customer data, production identity,
production deployment and release evidence are separate scoped activities and
are not claimed by this specification.

No implementation changes are included. No tests, test discovery, builds,
lint, typecheck, benchmarks, CI, deployment, or live service connections were
run. No P08-T05 points are claimed pending aggregate manager review.
