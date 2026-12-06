# Dashboard accessibility and localization contract

**Task:** `P06-T04-L01` (20 points).  
**Status:** implementation and synthetic widget tests authored; source review only.  
**Execution:** **NOT_RUN**. Localization generation, app builds, tests, lint, and type checks were not run.

The ARB resources are manually reflected in the checked-in localization Dart
files for this task. Those Dart files were not produced by running Flutter's
localization generator and must be reconciled during a later authorized
generation workflow.

## Keyboard and assistive technology

`DashboardAccessibilityRegion` provides each KPI, chart, and table with one
keyboard traversal target. Standard Flutter focus traversal (Tab/Shift+Tab)
reaches the region; its focus outline is visible. The region is descriptive,
not an action: no button role, activation intent, or interactive hint is added.
The focused region exposes its localized type and title, a concise state or
result status, and a localized keyboard/screen-reader hint. Partial and
unavailable result states, plus non-current KPI states, are live regions so a
status change can be announced.

The region uses explicit child semantics. Visualization titles and table
column labels are marked as semantic headers. Titles, column/category labels,
status text, and rendered values stay available as descendants for assistive
technology. The custom-painted chart canvas is excluded from semantics because
the same chart points remain listed as readable category/value rows beneath
it. This avoids an empty or duplicate graphic node; it does not remove the
textual data representation. Tables keep their rendered header and cell text
discoverable. A future interactive chart must define meaningful focus and
keyboard navigation for individual data points before adding actions.

No user-facing string is hardcoded in the widget logic. Visualization widgets
continue to resolve stable semantic keys through the
`dashboard_message_resolver.dart` callback. The `visualizationType*`,
`visualizationStatus*`, `visualizationState*`, and
`dashboardAccessibilityFocusHint` ARB identifiers
provide English-first resource entries and Arabic counterparts. The resolver
maps the widgets' dotted built-in keys to getters from the active generated
localization class. Unknown keys can be resolved through the callback's
optional exact-key `semanticLabels` map. If no safe catalog entry exists, the
resolver returns the localized generic visualization label and never echoes
the incoming key. The English and Arabic localization Dart files were
manually synchronized to their ARB resources because generation was
prohibited.

## Locale and directionality

Widget layout relies on Flutter's ambient `Directionality`; directional
alignment and traversal therefore follow either LTR or RTL presentation. The
Arabic locale is listed by the app's localization delegate and
`supportedLocales`; Flutter's standard localization delegates select RTL for
Arabic. Unsupported locales fall back to English. `DashboardApp` accepts an
optional locale override for deterministic synthetic widget coverage.

`DashboardLocaleFormatters` takes an explicit `Locale` and formats numbers,
currency, dates, and date-times with `intl`. Callers should construct it from
the active Flutter locale and inject its formatter through the existing
`VisualizationScalarFormatter` callback. Currency callers must supply the
currency code from the semantic measure; the formatter does not infer a
currency. No process-wide default locale or source-provided format string is
used.

## Synthetic test coverage

`apps/dashboard/test/widget/dashboard_accessibility_test.dart` authors cases
for:

- A stale KPI's localized semantic title, value, hint, focusable/live-region
  flags, child value discoverability, and Tab focus traversal.
- RTL direction inheritance, chart status announcement, and discoverability
  of synthetic Arabic category text, plotted value, and result status while
  decorative plot semantics are omitted.
- Table title/status plus column and missing-cell semantics.
- Locale-injected English/Arabic number, currency, date, and date-time
  formatting.

`apps/dashboard/test/l10n/dashboard_localization_test.dart` covers all dotted
built-in resolver keys in English and Arabic, Arabic locale selection and RTL
direction, unsupported-locale fallback to English, exact-key catalog resolution,
and a credential-shaped synthetic key that must resolve to the generic
label.

These tests are authored and remain **NOT_RUN** pending personal owner
authorization for the exact revision. All fixture content is synthetic.

## Scope limits and residual risks

- This provides the first visualization focus stop and preserves textual
  content; it does not implement chart-point navigation, filter/drill-down
  keyboard interactions, or a full screen-reader usability evaluation.
- The current chart/table component has no interactive actions. If interaction
  is added later, the owning behavior leaf must add action semantics and
  keyboard-specific tests without changing this descriptive focus target into
  a misleading button.
- Generated localization Dart was manually authored to match both ARB
  resources because generation was prohibited. A future controlled
  localization-generation run must reconcile generator output and preserve
  the resolver and Arabic locale coverage.
- W02-DEBT-01–04 remain **OPEN**. No analytical engine, chart dependency, or
  deployment capability was selected by this work.
