import 'package:flutter/material.dart';

import 'dashboard_accessibility.dart';

/// Message keys should be resolved with `dashboardMessageResolver` from the
/// active generated localization bundle, optionally composed with a safe
/// semantic label catalog.
typedef VisualizationMessageResolver = String Function(String messageKey);

/// Formatting remains locale-aware and is supplied by the presentation layer.
typedef VisualizationScalarFormatter = String Function(
  BuildContext context,
  Object value,
);

enum VisualizationValueState {
  value,
  missing,
  nullValue,
  invalid,
  stale,
  unavailable,
  unsupported,
}

enum VisualizationResultStatus { complete, partial, unavailable }

enum DashboardChartStyle { bar, line }

class DashboardVisualizationProvenance {
  const DashboardVisualizationProvenance({
    this.datasetId,
    this.datasetRevision,
    this.sourceId,
    this.sourceRevision,
    this.asOf,
    this.lineageIds = const [],
  });

  final String? datasetId;
  final int? datasetRevision;
  final String? sourceId;
  final int? sourceRevision;
  final DateTime? asOf;
  final List<String> lineageIds;
}

class DashboardVisualizationCell {
  DashboardVisualizationCell({
    required this.state,
    this.value,
    this.issueKey,
    this.observedAt,
  }) {
    if (state == VisualizationValueState.value && value == null) {
      throw ArgumentError.value(value, 'value', 'Value state requires a scalar.');
    }
    if ({
          VisualizationValueState.missing,
          VisualizationValueState.nullValue,
          VisualizationValueState.invalid,
          VisualizationValueState.unavailable,
          VisualizationValueState.unsupported,
        }.contains(state) &&
        value != null) {
      throw ArgumentError.value(value, 'value', 'Non-value state cannot carry a scalar.');
    }
    if (state == VisualizationValueState.stale && observedAt == null) {
      throw ArgumentError.value(observedAt, 'observedAt', 'Stale state requires its timestamp.');
    }
  }

  final VisualizationValueState state;
  final Object? value;
  final String? issueKey;
  final DateTime? observedAt;
}

class DashboardKpiWidgetData {
  const DashboardKpiWidgetData({
    required this.widgetId,
    required this.kpiId,
    required this.kpiVersion,
    required this.labelKey,
    required this.result,
    required this.freshnessKey,
    required this.provenance,
  });

  final String widgetId;
  final String kpiId;
  final int kpiVersion;
  final String labelKey;
  final DashboardVisualizationCell result;
  final String freshnessKey;
  final DashboardVisualizationProvenance provenance;
}

class DashboardChartPoint {
  const DashboardChartPoint({
    required this.rowId,
    required this.category,
    required this.value,
  });

  final String rowId;
  final DashboardVisualizationCell category;
  final DashboardVisualizationCell value;
}

class DashboardChartWidgetData {
  DashboardChartWidgetData({
    required this.widgetId,
    required this.kpiId,
    required this.kpiVersion,
    required this.labelKey,
    required this.categoryLabelKey,
    required this.valueLabelKey,
    required this.style,
    required this.status,
    required this.points,
    required this.issues,
    this.nextCursor,
    required this.provenance,
  }) {
    if (points.length > 1000) {
      throw ArgumentError.value(points.length, 'points', 'Rendering input exceeds its bound.');
    }
    _validateStatus(status, issues, provenance, hasRows: points.isNotEmpty);
  }

  final String widgetId;
  final String kpiId;
  final int kpiVersion;
  final String labelKey;
  final String categoryLabelKey;
  final String valueLabelKey;
  final DashboardChartStyle style;
  final VisualizationResultStatus status;
  final List<DashboardChartPoint> points;
  final List<String> issues;
  final String? nextCursor;
  final DashboardVisualizationProvenance provenance;
}

class DashboardTableColumn {
  const DashboardTableColumn({required this.fieldId, required this.labelKey});

  final String fieldId;
  final String labelKey;
}

class DashboardTableRow {
  const DashboardTableRow({required this.rowId, required this.cells});

  final String rowId;
  final List<DashboardVisualizationCell> cells;
}

class DashboardTableWidgetData {
  DashboardTableWidgetData({
    required this.widgetId,
    required this.kpiId,
    required this.kpiVersion,
    required this.labelKey,
    required this.status,
    required this.columns,
    required this.rows,
    required this.issues,
    this.nextCursor,
    required this.provenance,
  }) {
    if (rows.length > 1000) {
      throw ArgumentError.value(rows.length, 'rows', 'Rendering input exceeds its bound.');
    }
    if (rows.any((row) => row.cells.length != columns.length)) {
      throw ArgumentError('Table rows must match the declared column count.');
    }
    _validateStatus(status, issues, provenance, hasRows: rows.isNotEmpty);
  }

  final String widgetId;
  final String kpiId;
  final int kpiVersion;
  final String labelKey;
  final VisualizationResultStatus status;
  final List<DashboardTableColumn> columns;
  final List<DashboardTableRow> rows;
  final List<String> issues;
  final String? nextCursor;
  final DashboardVisualizationProvenance provenance;
}

void _validateStatus(
  VisualizationResultStatus status,
  List<String> issues,
  DashboardVisualizationProvenance provenance, {
  required bool hasRows,
}) {
  if (status == VisualizationResultStatus.complete && issues.isNotEmpty) {
    throw ArgumentError('Complete results cannot include issues.');
  }
  if (status == VisualizationResultStatus.partial && issues.isEmpty) {
    throw ArgumentError('Partial results require an issue.');
  }
  if ((status == VisualizationResultStatus.complete ||
          status == VisualizationResultStatus.partial) &&
      provenance.asOf == null) {
    throw ArgumentError('Available results require a snapshot timestamp.');
  }
  if (status == VisualizationResultStatus.unavailable &&
      (hasRows || issues.isEmpty)) {
    throw ArgumentError('Unavailable results require an issue and no rows.');
  }
}

class DashboardKpiWidget extends StatelessWidget {
  const DashboardKpiWidget({
    required this.data,
    required this.resolveMessage,
    required this.formatScalar,
    super.key,
  });

  final DashboardKpiWidgetData data;
  final VisualizationMessageResolver resolveMessage;
  final VisualizationScalarFormatter formatScalar;

  @override
  Widget build(BuildContext context) {
    final stateText = resolveMessage(_stateMessageKey(data.result.state));
    final displayValue = data.result.state == VisualizationValueState.value ||
            data.result.state == VisualizationValueState.stale
        ? data.result.value == null
            ? stateText
            : formatScalar(context, data.result.value!)
        : stateText;

    return KeyedSubtree(
      key: ValueKey(data.widgetId),
      child: DashboardAccessibilityRegion(
        label: _accessibilityLabel(
          resolveMessage,
          typeKey: 'visualization.type.kpi',
          titleKey: data.labelKey,
        ),
        value: '$stateText: $displayValue',
        hint: resolveMessage('dashboard.accessibility.focusHint'),
        liveRegion: data.result.state != VisualizationValueState.value,
        child: Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Semantics(
                  header: true,
                  child: Text(resolveMessage(data.labelKey)),
                ),
                const SizedBox(height: 8),
                Text(displayValue, style: Theme.of(context).textTheme.headlineSmall),
                if (data.result.state == VisualizationValueState.stale)
                  Text(resolveMessage(data.freshnessKey)),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class DashboardChartWidget extends StatelessWidget {
  const DashboardChartWidget({
    required this.data,
    required this.resolveMessage,
    required this.formatScalar,
    super.key,
  });

  final DashboardChartWidgetData data;
  final VisualizationMessageResolver resolveMessage;
  final VisualizationScalarFormatter formatScalar;

  @override
  Widget build(BuildContext context) {
    final chartValues = data.points.map((point) => point.value).toList(growable: false);

    return KeyedSubtree(
      key: ValueKey(data.widgetId),
      child: DashboardAccessibilityRegion(
        label: _accessibilityLabel(
          resolveMessage,
          typeKey: 'visualization.type.chart',
          titleKey: data.labelKey,
        ),
        value: resolveMessage(_statusMessageKey(data.status)),
        hint: resolveMessage('dashboard.accessibility.focusHint'),
        liveRegion: data.status != VisualizationResultStatus.complete,
        child: Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Semantics(
                  header: true,
                  child: Text(resolveMessage(data.labelKey)),
                ),
                Text(resolveMessage(data.categoryLabelKey)),
                Text(resolveMessage(data.valueLabelKey)),
                Text(resolveMessage(_statusMessageKey(data.status))),
                SizedBox(
                  height: 180,
                  width: double.infinity,
                  child: ExcludeSemantics(
                    child: CustomPaint(
                      painter: _DashboardChartPainter(
                        style: data.style,
                        values: chartValues,
                        color: Theme.of(context).colorScheme.primary,
                      ),
                    ),
                  ),
                ),
                for (final point in data.points)
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 2),
                    child: Row(
                      children: [
                        Expanded(child: _cellContent(context, point.category)),
                        _cellContent(context, point.value),
                      ],
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _cellContent(BuildContext context, DashboardVisualizationCell cell) {
    final value = cell.value;
    if ((cell.state == VisualizationValueState.value ||
            cell.state == VisualizationValueState.stale) &&
        value != null) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(formatScalar(context, value)),
          if (cell.state == VisualizationValueState.stale)
            Text(resolveMessage(_stateMessageKey(cell.state))),
        ],
      );
    }
    return Text(resolveMessage(_stateMessageKey(cell.state)));
  }
}

class DashboardTableWidget extends StatelessWidget {
  const DashboardTableWidget({
    required this.data,
    required this.resolveMessage,
    required this.formatScalar,
    super.key,
  });

  final DashboardTableWidgetData data;
  final VisualizationMessageResolver resolveMessage;
  final VisualizationScalarFormatter formatScalar;

  @override
  Widget build(BuildContext context) {
    return KeyedSubtree(
      key: ValueKey(data.widgetId),
      child: DashboardAccessibilityRegion(
        label: _accessibilityLabel(
          resolveMessage,
          typeKey: 'visualization.type.table',
          titleKey: data.labelKey,
        ),
        value: resolveMessage(_statusMessageKey(data.status)),
        hint: resolveMessage('dashboard.accessibility.focusHint'),
        liveRegion: data.status != VisualizationResultStatus.complete,
        child: Card(
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Semantics(
                  header: true,
                  child: Text(resolveMessage(data.labelKey)),
                ),
                Text(resolveMessage(_statusMessageKey(data.status))),
                SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: Table(
                    defaultColumnWidth: const IntrinsicColumnWidth(),
                    children: [
                      TableRow(
                        children: [
                          for (final column in data.columns)
                            Padding(
                              padding: const EdgeInsets.all(6),
                              child: Semantics(
                                header: true,
                                child: Text(resolveMessage(column.labelKey)),
                              ),
                            ),
                        ],
                      ),
                      for (final row in data.rows)
                        TableRow(
                          children: [
                            for (final cell in row.cells)
                              Padding(
                                padding: const EdgeInsets.all(6),
                                child: _cellContent(context, cell),
                              ),
                          ],
                        ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _cellContent(BuildContext context, DashboardVisualizationCell cell) {
    final value = cell.value;
    if ((cell.state == VisualizationValueState.value ||
            cell.state == VisualizationValueState.stale) &&
        value != null) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(formatScalar(context, value)),
          if (cell.state == VisualizationValueState.stale)
            Text(resolveMessage(_stateMessageKey(cell.state))),
        ],
      );
    }
    return Text(resolveMessage(_stateMessageKey(cell.state)));
  }
}

double? _numericValue(DashboardVisualizationCell cell) {
  if (cell.state != VisualizationValueState.value &&
      cell.state != VisualizationValueState.stale) {
    return null;
  }
  final value = cell.value;
  if (value is num && value is! bool && value.isFinite) {
    return value.toDouble();
  }
  return null;
}

String _stateMessageKey(VisualizationValueState state) => switch (state) {
  VisualizationValueState.value => 'visualization.state.value',
  VisualizationValueState.missing => 'visualization.state.missing',
  VisualizationValueState.nullValue => 'visualization.state.null',
  VisualizationValueState.invalid => 'visualization.state.invalid',
  VisualizationValueState.stale => 'visualization.state.stale',
  VisualizationValueState.unavailable => 'visualization.state.unavailable',
  VisualizationValueState.unsupported => 'visualization.state.unsupported',
};

String _statusMessageKey(VisualizationResultStatus status) => switch (status) {
  VisualizationResultStatus.complete => 'visualization.status.complete',
  VisualizationResultStatus.partial => 'visualization.status.partial',
  VisualizationResultStatus.unavailable => 'visualization.status.unavailable',
};

String _accessibilityLabel(
  VisualizationMessageResolver resolveMessage, {
  required String typeKey,
  required String titleKey,
}) => '${resolveMessage(typeKey)}: ${resolveMessage(titleKey)}';

class _DashboardChartPainter extends CustomPainter {
  const _DashboardChartPainter({
    required this.style,
    required this.values,
    required this.color,
  });

  final DashboardChartStyle style;
  final List<DashboardVisualizationCell> values;
  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    if (values.isEmpty || size.isEmpty) return;
    final numeric = values.map(_numericValue).whereType<double>().toList();
    if (numeric.isEmpty) return;
    final minimum = numeric.reduce((left, right) => left < right ? left : right);
    final maximum = numeric.reduce((left, right) => left > right ? left : right);
    final lower = minimum < 0 ? minimum : 0.0;
    final upper = maximum > 0 ? maximum : 0.0;
    final range = upper == lower ? 1.0 : upper - lower;
    final zeroY = size.height - ((0 - lower) / range * size.height);
    final paint = Paint()
      ..color = color
      ..strokeWidth = 2
      ..style = PaintingStyle.stroke;
    final baseline = Paint()
      ..color = color.withValues(alpha: 0.24)
      ..strokeWidth = 1;
    canvas.drawLine(Offset(0, zeroY), Offset(size.width, zeroY), baseline);
    final step = size.width / values.length;

    if (style == DashboardChartStyle.bar) {
      for (var index = 0; index < values.length; index++) {
        final value = _numericValue(values[index]);
        if (value == null) continue;
        final y = size.height - ((value - lower) / range * size.height);
        final left = index * step + step * 0.15;
        final right = (index + 1) * step - step * 0.15;
        final barPaint = Paint()
          ..color = values[index].state == VisualizationValueState.stale
              ? color.withValues(alpha: 0.45)
              : color;
        final top = y < zeroY ? y : zeroY;
        final bottom = y > zeroY ? y : zeroY;
        canvas.drawRect(
          Rect.fromLTRB(left, top, right, bottom),
          barPaint,
        );
      }
      return;
    }

    final path = Path();
    var hasPrevious = false;
    for (var index = 0; index < values.length; index++) {
      final value = _numericValue(values[index]);
      if (value == null) {
        hasPrevious = false;
        continue;
      }
      final x = (index + 0.5) * step;
      final y = size.height - ((value - lower) / range * size.height);
      if (!hasPrevious) {
        path.moveTo(x, y);
      } else {
        path.lineTo(x, y);
      }
      hasPrevious = true;
      canvas.drawCircle(
        Offset(x, y),
        3,
        Paint()
          ..color = values[index].state == VisualizationValueState.stale
              ? color.withValues(alpha: 0.45)
              : color,
      );
    }
    canvas.drawPath(path, paint);
  }

  @override
  bool shouldRepaint(covariant _DashboardChartPainter oldDelegate) =>
      oldDelegate.style != style || oldDelegate.values != values || oldDelegate.color != color;
}
