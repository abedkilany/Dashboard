import 'package:dashboard/widgets/dashboard_visualizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

String resolveMessage(String key) => key;
String formatScalar(BuildContext context, Object value) => 'value:$value';

DashboardVisualizationProvenance provenance() =>
    DashboardVisualizationProvenance(
      datasetId: 'dataset.synthetic',
      datasetRevision: 4,
      sourceId: 'source.synthetic',
      sourceRevision: 3,
      asOf: DateTime.utc(2026, 12, 6, 11),
      lineageIds: const ['lineage.synthetic'],
    );

void main() {
  testWidgets('KPI widget preserves stable widget identity and numeric zero', (
    tester,
  ) async {
    final data = DashboardKpiWidgetData(
      widgetId: 'tile.revenue',
      kpiId: 'kpi.revenue',
      kpiVersion: 2,
      labelKey: 'kpi.revenue',
      result: DashboardVisualizationCell(
        state: VisualizationValueState.value,
        value: 0,
      ),
      freshnessKey: 'visualization.state.current',
      provenance: provenance(),
    );

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: DashboardKpiWidget(
            data: data,
            resolveMessage: resolveMessage,
            formatScalar: formatScalar,
          ),
        ),
      ),
    );

    expect(find.byKey(const ValueKey('tile.revenue')), findsOneWidget);
    expect(find.text('value:0'), findsOneWidget);
    expect(find.text('visualization.state.missing'), findsNothing);
  });

  testWidgets('missing KPI value displays its state without formatting a number', (
    tester,
  ) async {
    final data = DashboardKpiWidgetData(
      widgetId: 'tile.orders',
      kpiId: 'kpi.orders',
      kpiVersion: 1,
      labelKey: 'kpi.orders',
      result: DashboardVisualizationCell(state: VisualizationValueState.missing),
      freshnessKey: 'visualization.state.current',
      provenance: provenance(),
    );

    await tester.pumpWidget(
      MaterialApp(
        home: DashboardKpiWidget(
          data: data,
          resolveMessage: resolveMessage,
          formatScalar: (context, value) => fail('missing value was formatted'),
        ),
      ),
    );

    expect(find.text('visualization.state.missing'), findsOneWidget);
    expect(find.text('value:0'), findsNothing);
  });

  testWidgets('chart widget displays partial status and keeps stale point marked', (
    tester,
  ) async {
    final data = DashboardChartWidgetData(
      widgetId: 'tile.trend',
      kpiId: 'kpi.revenue',
      kpiVersion: 3,
      labelKey: 'chart.revenue',
      categoryLabelKey: 'dimension.month',
      categoryDimensionId: 'dimension.month',
      valueLabelKey: 'measure.revenue',
      style: DashboardChartStyle.line,
      status: VisualizationResultStatus.partial,
      issues: const ['source.incomplete'],
      provenance: provenance(),
      points: [
        DashboardChartPoint(
          rowId: 'row.current',
          category: DashboardVisualizationCell(
            state: VisualizationValueState.value,
            value: 'January',
          ),
          value: DashboardVisualizationCell(
            state: VisualizationValueState.value,
            value: 0,
          ),
        ),
        DashboardChartPoint(
          rowId: 'row.stale',
          category: DashboardVisualizationCell(
            state: VisualizationValueState.value,
            value: 'February',
          ),
          value: DashboardVisualizationCell(
            state: VisualizationValueState.stale,
            value: 12,
            observedAt: DateTime.utc(2026, 12, 1),
          ),
        ),
      ],
    );

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: DashboardChartWidget(
            data: data,
            resolveMessage: resolveMessage,
            formatScalar: formatScalar,
          ),
        ),
      ),
    );

    expect(find.byKey(const ValueKey('tile.trend')), findsOneWidget);
    expect(find.text('visualization.status.partial'), findsOneWidget);
    expect(find.text('value:0'), findsOneWidget);
    expect(find.text('value:12'), findsOneWidget);
    expect(find.text('visualization.state.stale'), findsOneWidget);
  });

  testWidgets('table widget keeps tagged unavailable cells and does not invent zero', (
    tester,
  ) async {
    final data = DashboardTableWidgetData(
      widgetId: 'tile.details',
      kpiId: 'kpi.orders',
      kpiVersion: 1,
      labelKey: 'table.orders',
      status: VisualizationResultStatus.partial,
      issues: const ['source.incomplete'],
      provenance: provenance(),
      columns: const [
        DashboardTableColumn(fieldId: 'field.count', labelKey: 'measure.count'),
      ],
      rows: [
        DashboardTableRow(
          rowId: 'row.unavailable',
          cells: [
            DashboardVisualizationCell(
              state: VisualizationValueState.unavailable,
              issueKey: 'source.unavailable',
            ),
          ],
        ),
      ],
    );

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: DashboardTableWidget(
            data: data,
            resolveMessage: resolveMessage,
            formatScalar: formatScalar,
          ),
        ),
      ),
    );

    expect(find.byKey(const ValueKey('tile.details')), findsOneWidget);
    expect(find.text('visualization.state.unavailable'), findsOneWidget);
    expect(find.text('value:0'), findsNothing);
  });
}
