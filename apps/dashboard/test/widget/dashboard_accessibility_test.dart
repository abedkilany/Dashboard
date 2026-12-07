import 'dart:ui' show SemanticsFlag;

import 'package:dashboard/widgets/dashboard_accessibility.dart';
import 'package:dashboard/widgets/dashboard_visualizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:intl/date_symbol_data_local.dart';

const _messages = <String, String>{
  'visualization.type.kpi': 'KPI',
  'visualization.type.table': 'Table',
  'visualization.state.stale': 'Stale',
  'visualization.state.missing': 'Missing',
  'visualization.status.partial': 'Partial results',
  'dashboard.accessibility.focusHint': 'Press Tab to focus this visualization.',
};

String _resolveMessage(String key) => _messages[key] ?? key;

void main() {
  testWidgets(
    'KPI visualization is keyboard focusable and exposes localized status',
    (tester) async {
      final formatter = DashboardLocaleFormatters(const Locale('en'));
      final data = DashboardKpiWidgetData(
        widgetId: 'tile.synthetic-revenue',
        kpiId: 'kpi.synthetic-revenue',
        kpiVersion: 1,
        labelKey: 'Revenue',
        result: DashboardVisualizationCell(
          state: VisualizationValueState.stale,
          value: 1234.5,
          observedAt: DateTime.utc(2026, 12, 1),
        ),
        freshnessKey: 'visualization.state.stale',
        provenance: const DashboardVisualizationProvenance(),
      );

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DashboardKpiWidget(
              data: data,
              resolveMessage: _resolveMessage,
              formatScalar: (_, value) => formatter.number(value as num),
            ),
          ),
        ),
      );

      final region = find.byType(DashboardAccessibilityRegion);
      final semantics = tester.getSemantics(region);
      expect(semantics.label, 'KPI: Revenue');
      expect(semantics.value, 'Stale: 1,234.5');
      expect(semantics.hint, 'Press Tab to focus this visualization.');
      expect(semantics.hasFlag(SemanticsFlag.isFocusable), isTrue);
      expect(semantics.hasFlag(SemanticsFlag.isLiveRegion), isTrue);
      expect(find.text('1,234.5'), findsOneWidget);
      expect(
        Directionality.of(tester.element(find.byType(DashboardKpiWidget))),
        TextDirection.ltr,
      );

      await tester.sendKeyEvent(LogicalKeyboardKey.tab);
      await tester.pump();

      expect(
        tester.getSemantics(region).hasFlag(SemanticsFlag.isFocused),
        isTrue,
      );
    },
  );

  testWidgets('RTL directionality is inherited without hiding chart details', (
    tester,
  ) async {
    final data = DashboardChartWidgetData(
      widgetId: 'tile.synthetic-trend',
      kpiId: 'kpi.synthetic-count',
      kpiVersion: 1,
      labelKey: 'Trend',
      categoryLabelKey: 'Month',
      categoryDimensionId: 'dimension.month',
      valueLabelKey: 'Count',
      style: DashboardChartStyle.line,
      status: VisualizationResultStatus.partial,
      issues: const ['source.incomplete'],
      provenance: DashboardVisualizationProvenance(
        asOf: DateTime.utc(2026, 12, 1),
      ),
      points: [
        DashboardChartPoint(
          rowId: 'row.synthetic',
          category: DashboardVisualizationCell(
            state: VisualizationValueState.value,
            value: 'يناير',
          ),
          value: DashboardVisualizationCell(
            state: VisualizationValueState.value,
            value: 0,
          ),
        ),
      ],
    );

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: DashboardChartWidget(
            data: data,
            resolveMessage: _resolveMessage,
            formatScalar: _formatScalar,
          ),
        ),
        builder: (context, child) => Directionality(
          textDirection: TextDirection.rtl,
          child: child!,
        ),
      ),
    );

    expect(
      Directionality.of(tester.element(find.byType(DashboardChartWidget))),
      TextDirection.rtl,
    );
    expect(find.text('يناير'), findsOneWidget);
    expect(find.text('0'), findsOneWidget);
    expect(find.text('Partial results'), findsOneWidget);
    final region = find.byType(DashboardAccessibilityRegion);
    expect(tester.getSemantics(region).value, 'Partial results');
    expect(tester.getSemantics(region).hasFlag(SemanticsFlag.isLiveRegion), isTrue);
    expect(tester.getSemantics(find.text('يناير')).label, 'يناير');
    expect(tester.getSemantics(find.text('0')).label, '0');
  });

  testWidgets('table headings and tagged values stay discoverable', (
    tester,
  ) async {
    final data = DashboardTableWidgetData(
      widgetId: 'tile.synthetic-orders',
      kpiId: 'kpi.synthetic-orders',
      kpiVersion: 1,
      labelKey: 'Orders',
      status: VisualizationResultStatus.partial,
      issues: const ['source.incomplete'],
      provenance: DashboardVisualizationProvenance(
        asOf: DateTime.utc(2026, 12, 1),
      ),
      columns: const [
        DashboardTableColumn(
          fieldId: 'field.synthetic-count',
          labelKey: 'Order count',
        ),
      ],
      rows: [
        DashboardTableRow(
          rowId: 'row.synthetic',
          cells: [
            DashboardVisualizationCell(
              state: VisualizationValueState.missing,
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
            resolveMessage: _resolveMessage,
            formatScalar: _formatScalar,
          ),
        ),
      ),
    );

    final region = find.byType(DashboardAccessibilityRegion);
    expect(tester.getSemantics(region).label, 'Table: Orders');
    expect(tester.getSemantics(region).value, 'Partial results');
    final columnHeader = tester.getSemantics(find.text('Order count'));
    expect(columnHeader.label, 'Order count');
    expect(columnHeader.hasFlag(SemanticsFlag.isHeader), isTrue);
    expect(tester.getSemantics(find.text('Missing')).label, 'Missing');
  });

  test('number and date formatting use the injected locale', () async {
    await initializeDateFormatting('en');
    await initializeDateFormatting('ar_EG');
    final english = DashboardLocaleFormatters(const Locale('en'));
    final arabic = DashboardLocaleFormatters(const Locale('ar'));

    expect(english.number(1234.5), '1,234.5');
    expect(arabic.number(1234.5), isNot(english.number(1234.5)));
    expect(
      arabic.currency(1234.5, currencyCode: 'USD'),
      isNot(english.currency(1234.5, currencyCode: 'USD')),
    );
    expect(
      arabic.date(DateTime.utc(2026, 12, 1)),
      isNot(english.date(DateTime.utc(2026, 12, 1))),
    );
    expect(
      arabic.dateTime(DateTime.utc(2026, 12, 1, 13, 5)),
      isNot(english.dateTime(DateTime.utc(2026, 12, 1, 13, 5))),
    );
  });
}

String _formatScalar(BuildContext _, Object value) => value.toString();
