import 'package:flutter/widgets.dart';

import 'generated/app_localizations.dart';

/// Resolves built-in dashboard semantic keys from the active generated locale.
///
/// Unknown keys fall back to a localized generic label instead of echoing key
/// text that may have come from an untrusted boundary.
String resolveDashboardMessage(
  AppLocalizations messages,
  String messageKey, {
  Map<String, String> semanticLabels = const <String, String>{},
}) {
  final builtIn = switch (messageKey) {
      'visualization.type.kpi' => messages.visualizationTypeKpi,
      'visualization.type.chart' => messages.visualizationTypeChart,
      'visualization.type.table' => messages.visualizationTypeTable,
      'visualization.status.complete' => messages.visualizationStatusComplete,
      'visualization.status.partial' => messages.visualizationStatusPartial,
      'visualization.status.unavailable' => messages.visualizationStatusUnavailable,
      'visualization.state.value' => messages.visualizationStateValue,
      'visualization.state.missing' => messages.visualizationStateMissing,
      'visualization.state.null' => messages.visualizationStateNull,
      'visualization.state.invalid' => messages.visualizationStateInvalid,
      'visualization.state.stale' => messages.visualizationStateStale,
      'visualization.state.unavailable' => messages.visualizationStateUnavailable,
      'visualization.state.unsupported' => messages.visualizationStateUnsupported,
      'dashboard.accessibility.focusHint' => messages.dashboardAccessibilityFocusHint,
      _ => null,
    };
  if (builtIn != null) return builtIn;
  final catalogLabel = semanticLabels[messageKey];
  if (catalogLabel != null && catalogLabel != messageKey) return catalogLabel;
  return messages.dashboardUnknownLabel;
}

/// Builds a message-key callback from the current locale and optional label catalog.
String Function(String) dashboardMessageResolver(
  BuildContext context, {
  Map<String, String> semanticLabels = const <String, String>{},
}) {
  final messages = AppLocalizations.of(context);
  return (messageKey) => resolveDashboardMessage(
    messages,
    messageKey,
    semanticLabels: semanticLabels,
  );
}
