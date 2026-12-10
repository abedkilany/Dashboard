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

/// Exact decimal text retained from the API's `$scalar` JSON encoding.
/// `chartCoordinate` is a display-only projection; labels and exports keep the
/// original decimal text so a double conversion never changes the value.
class DashboardDecimalValue {
  DashboardDecimalValue(this.text) {
    if (!_decimalText.hasMatch(text)) {
      throw ArgumentError.value(text, 'text', 'Decimal scalar text is invalid.');
    }
  }

  static final _decimalText = RegExp(
    r'^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?$',
  );

  final String text;

  bool get isZero {
    final coefficient = text.toLowerCase().split('e').first;
    final digits = coefficient.replaceAll('.', '').replaceAll('-', '');
    return digits.split('').every((digit) => digit == '0');
  }

  double? get chartCoordinate {
    final coordinate = double.tryParse(text);
    if (coordinate == null || !coordinate.isFinite) return null;
    if (!isZero && coordinate == 0) return null;
    return coordinate;
  }

  @override
  String toString() => text;
}

/// Date and datetime wire values remain distinct even though both can be
/// passed to the locale-aware date formatters.
class DashboardDateValue {
  DashboardDateValue(this.isoText) {
    if (!RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(isoText) ||
        !_validCalendarDate(isoText) || DateTime.tryParse(isoText) == null) {
      throw ArgumentError.value(isoText, 'isoText', 'Date scalar text is invalid.');
    }
  }

  final String isoText;
  DateTime get dateTime => DateTime.parse(isoText);

  @override
  String toString() => isoText;
}

class DashboardDateTimeValue {
  DashboardDateTimeValue(this.isoText) {
    if (!isoText.contains('T') ||
        isoText.length < 19 ||
        !_validCalendarDate(isoText.substring(0, 10)) ||
        DateTime.tryParse(isoText) == null) {
      throw ArgumentError.value(isoText, 'isoText', 'Datetime scalar text is invalid.');
    }
  }

  final String isoText;
  DateTime get dateTime => DateTime.parse(isoText);

  @override
  String toString() => isoText;
}

bool _validCalendarDate(String text) {
  final match = RegExp(r'^(\d{4})-(\d{2})-(\d{2})').firstMatch(text);
  if (match == null) return false;
  final year = int.parse(match.group(1)!);
  final month = int.parse(match.group(2)!);
  final day = int.parse(match.group(3)!);
  final date = DateTime.utc(year, month, day);
  return year > 0 && date.year == year && date.month == month && date.day == day;
}

/// Decodes the backend's explicitly tagged scalar wire object without
/// collapsing Decimal/date/datetime into ordinary text.
Object dashboardScalarFromWire(Object wireValue) {
  if (wireValue is! Map<String, Object?> ||
      wireValue.length != 2 ||
      !wireValue.containsKey(r'$scalar') ||
      !wireValue.containsKey('value')) {
    throw ArgumentError('Scalar JSON requires an explicit kind tag.');
  }
  final kind = wireValue[r'$scalar'];
  final value = wireValue['value'];
  return switch (kind) {
    'boolean' when value is bool => value,
    'integer' when value is int => value,
    'float' when value is num && value.isFinite => value.toDouble(),
    'decimal' when value is String => DashboardDecimalValue(value),
    'text' when value is String => value,
    'date' when value is String => DashboardDateValue(value),
    'datetime' when value is String => DashboardDateTimeValue(value),
    _ => throw ArgumentError('Scalar JSON kind and value do not match.'),
  };
}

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
    this.categoryDimensionId,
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
  final String? categoryDimensionId;
  final String valueLabelKey;
  final DashboardChartStyle style;
  final VisualizationResultStatus status;
  final List<DashboardChartPoint> points;
  final List<String> issues;
  final String? nextCursor;
  final DashboardVisualizationProvenance provenance;
}

class DashboardTableColumn {
  const DashboardTableColumn({
    required this.fieldId,
    required this.labelKey,
    this.dimensionId,
    this.dimensionType,
  });

  final String fieldId;
  final String labelKey;
  final String? dimensionId;
  final String? dimensionType;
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
                        Expanded(
                          child: Semantics(
                            container: true,
                            child: _cellContent(context, point.category),
                          ),
                        ),
                        Semantics(
                          container: true,
                          child: _cellContent(context, point.value),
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
  if (value is DashboardDecimalValue) return value.chartCoordinate;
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
