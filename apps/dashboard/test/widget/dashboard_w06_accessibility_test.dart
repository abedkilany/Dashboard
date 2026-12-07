import 'dart:ui' show SemanticsFlag;

import 'package:dashboard/widgets/dashboard_accessibility.dart';
import 'package:dashboard/widgets/dashboard_provenance.dart';
import 'package:dashboard/widgets/dashboard_visualizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

const _messages = <String, String>{
  'kpi.orders': 'Orders',
  'table.orders': 'Orders table',
  'dimension.region': 'Region',
  'measure.orders': 'Orders',
  'visualization.type.kpi': 'KPI',
  'visualization.type.table': 'Table',
  'visualization.state.value': 'Value',
  'visualization.state.missing': 'Missing',
  'visualization.state.null': 'Null',
  'visualization.state.invalid': 'Invalid',
  'visualization.state.stale': 'Stale',
  'visualization.state.unavailable': 'Unavailable',
  'visualization.status.partial': 'Partial results',
  'dashboard.accessibility.focusHint': 'Press Tab to focus this visualization.',
  'dashboard.provenance.dashboardRevision': 'Dashboard revision',
  'dashboard.provenance.kpi': 'KPI revision',
  'dashboard.provenance.model': 'Semantic model revision',
  'dashboard.provenance.dataset': 'Dataset revision',
  'dashboard.provenance.source': 'Source revision',
  'dashboard.provenance.asOf': 'Snapshot time',
  'dashboard.provenance.resultStatus': 'Result status',
  'dashboard.provenance.hasMore': 'More results',
  'dashboard.provenance.lineage': 'Lineage',
};

String _resolveMessage(String key) => _messages[key] ?? 'Unknown visualization';
String _resolveArabicMessage(String key) => switch (key) {
  'visualization.state.missing' => 'مفقود',
  'visualization.state.invalid' => 'غير صالح',
  'visualization.state.stale' => 'قديم',
  'visualization.state.unavailable' => 'غير متاح',
  'visualization.status.partial' => 'نتائج جزئية',
  _ => _resolveMessage(key),
};
String _formatScalar(BuildContext context, Object value) => '$value';
String _formatProvenance(BuildContext context, Object value) => '$value';

DashboardVisualizationProvenance _visualizationProvenance() =>
    DashboardVisualizationProvenance(
      datasetId: 'dataset.synthetic',
      datasetRevision: 11,
      sourceId: 'source.synthetic',
      sourceRevision: 4,
      asOf: DateTime.utc(2026, 12, 6, 12),
      lineageIds: const ['lineage.orders'],
    );

DashboardKpiWidgetData _kpiData() => DashboardKpiWidgetData(
  widgetId: 'tile.total',
  kpiId: 'kpi.orders',
  kpiVersion: 3,
  labelKey: 'kpi.orders',
  result: DashboardVisualizationCell(
    state: VisualizationValueState.value,
    value: 0,
  ),
  freshnessKey: 'visualization.state.value',
  provenance: _visualizationProvenance(),
);

DashboardTableWidgetData _tableData() => DashboardTableWidgetData(
  widgetId: 'tile.orders',
  kpiId: 'kpi.orders',
  kpiVersion: 3,
  labelKey: 'table.orders',
  status: VisualizationResultStatus.partial,
  issues: const ['source.incomplete'],
  provenance: _visualizationProvenance(),
  columns: const [
    DashboardTableColumn(fieldId: 'field.order_count', labelKey: 'measure.orders'),
  ],
  rows: [
    DashboardTableRow(
      rowId: 'row.zero',
      cells: [
        DashboardVisualizationCell(
          state: VisualizationValueState.value,
          value: 0,
        ),
      ],
    ),
    DashboardTableRow(
      rowId: 'row.missing',
      cells: [DashboardVisualizationCell(state: VisualizationValueState.missing)],
    ),
    DashboardTableRow(
      rowId: 'row.invalid',
      cells: [
        DashboardVisualizationCell(
          state: VisualizationValueState.invalid,
          issueKey: 'value.invalid',
        ),
      ],
    ),
    DashboardTableRow(
      rowId: 'row.stale',
      cells: [
        DashboardVisualizationCell(
          state: VisualizationValueState.stale,
          value: 12,
          observedAt: DateTime.utc(2026, 12, 5),
        ),
      ],
    ),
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

DashboardExportProvenance _exportProvenance() => DashboardExportProvenance(
  dashboardRevision: 5,
  kpiId: 'kpi.orders',
  kpiVersion: 3,
  modelId: 'model.sales',
  modelRevision: 7,
  datasetId: 'dataset.synthetic',
  datasetRevision: 11,
  sourceId: 'source.synthetic',
  sourceRevision: 4,
  asOf: DateTime.utc(2026, 12, 6, 12),
  lineageIds: const ['lineage.orders', 'lineage.order_count'],
  resultStatus: 'partial',
  hasMore: true,
);

void main() {
  testWidgets(
    'Tab and reverse Tab traverse stable KPI and table focus targets in RTL',
    (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: FocusTraversalGroup(
              child: Directionality(
                textDirection: TextDirection.rtl,
                child: SingleChildScrollView(
                  child: Column(
                    children: [
                      DashboardKpiWidget(
                        data: _kpiData(),
                        resolveMessage: _resolveMessage,
                        formatScalar: _formatScalar,
                      ),
                      DashboardTableWidget(
                        data: _tableData(),
                        resolveMessage: _resolveMessage,
                        formatScalar: _formatScalar,
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      );

      final regions = find.byType(DashboardAccessibilityRegion);
      expect(regions, findsNWidgets(2));
      expect(find.byKey(const ValueKey('tile.total')), findsOneWidget);
      expect(find.byKey(const ValueKey('tile.orders')), findsOneWidget);
      expect(
        Directionality.of(tester.element(find.byType(DashboardTableWidget))),
        TextDirection.rtl,
      );

      await tester.sendKeyEvent(LogicalKeyboardKey.tab);
      await tester.pump();
      expect(tester.getSemantics(regions.first).hasFlag(SemanticsFlag.isFocused), isTrue);
      expect(tester.getSemantics(regions.first).hasFlag(SemanticsFlag.isFocusable), isTrue);

      await tester.sendKeyEvent(LogicalKeyboardKey.tab);
      await tester.pump();
      expect(tester.getSemantics(regions.last).hasFlag(SemanticsFlag.isFocused), isTrue);

      await tester.sendKeyDownEvent(LogicalKeyboardKey.shiftLeft);
      await tester.sendKeyEvent(LogicalKeyboardKey.tab);
      await tester.sendKeyUpEvent(LogicalKeyboardKey.shiftLeft);
      await tester.pump();
      expect(tester.getSemantics(regions.first).hasFlag(SemanticsFlag.isFocused), isTrue);
    },
  );

  testWidgets(
    'RTL table exposes status and all tagged states without collapsing zero',
    (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: Directionality(
              textDirection: TextDirection.rtl,
              child: DashboardTableWidget(
                data: _tableData(),
                resolveMessage: _resolveArabicMessage,
                formatScalar: _formatScalar,
              ),
            ),
          ),
        ),
      );

      expect(find.text('0'), findsOneWidget);
      expect(find.text('مفقود'), findsOneWidget);
      expect(find.text('غير صالح'), findsOneWidget);
      expect(find.text('قديم'), findsOneWidget);
      expect(find.text('12'), findsOneWidget);
      expect(find.text('غير متاح'), findsOneWidget);
      final region = tester.getSemantics(find.byType(DashboardAccessibilityRegion));
      expect(region.label, 'Table: Orders table');
      expect(region.value, 'نتائج جزئية');
      expect(region.hasFlag(SemanticsFlag.isLiveRegion), isTrue);
      expect(find.text('value.invalid'), findsNothing);
      expect(find.text('source.unavailable'), findsNothing);
    },
  );

  testWidgets('provenance display keeps semantic and source revisions visible', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: DashboardProvenanceWidget(
            data: _exportProvenance(),
            resolveMessage: _resolveMessage,
            formatValue: _formatProvenance,
          ),
        ),
      ),
    );

    expect(find.text('kpi.orders@3'), findsOneWidget);
    expect(find.text('model.sales@7'), findsOneWidget);
    expect(find.text('dataset.synthetic@11'), findsOneWidget);
    expect(find.text('source.synthetic@4'), findsOneWidget);
    expect(find.text('lineage.orders, lineage.order_count'), findsOneWidget);
    expect(find.text('dashboard.provenance.source'), findsNothing);
    expect(find.text('Source revision'), findsOneWidget);
    expect(find.text('partial'), findsOneWidget);
    expect(find.text('true'), findsOneWidget);
  });

  test('unknown semantic labels fall back without echoing caller input', () {
    const untrustedKey = 'credential=synthetic-secret';
    expect(_resolveMessage(untrustedKey), 'Unknown visualization');
    expect(_resolveMessage(untrustedKey), isNot(contains(untrustedKey)));
  });
}
