import 'package:dashboard/widgets/dashboard_provenance.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

String resolveMessage(String key) => key;
String formatValue(BuildContext context, Object value) => '$value';

DashboardExportProvenance provenance() => DashboardExportProvenance(
  dashboardRevision: 9,
  kpiId: 'kpi.orders',
  kpiVersion: 4,
  modelId: 'model.sales',
  modelRevision: 3,
  datasetId: 'dataset.synthetic',
  datasetRevision: 7,
  sourceId: 'source.synthetic',
  sourceRevision: 5,
  asOf: DateTime.utc(2026, 12, 6, 11),
  lineageIds: const ['lineage.orders', 'lineage.measure'],
  resultStatus: 'partial',
  hasMore: true,
);

void main() {
  testWidgets('shows allowlisted revisions, lineage, and page completeness', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: DashboardProvenanceWidget(
            data: provenance(),
            resolveMessage: resolveMessage,
            formatValue: formatValue,
          ),
        ),
      ),
    );

    expect(find.byKey(const ValueKey('dashboard.provenance')), findsOneWidget);
    expect(find.text('kpi.orders@4'), findsOneWidget);
    expect(find.text('model.sales@3'), findsOneWidget);
    expect(find.text('dataset.synthetic@7'), findsOneWidget);
    expect(find.text('source.synthetic@5'), findsOneWidget);
    expect(find.text('lineage.orders, lineage.measure'), findsOneWidget);
    expect(find.text('partial'), findsOneWidget);
    expect(find.text('true'), findsOneWidget);
    expect(find.text('dashboard.provenance.source'), findsOneWidget);
  });

  test('rejects non-UTC or duplicate lineage metadata', () {
    expect(
      () => DashboardExportProvenance(
        dashboardRevision: 1,
        kpiId: 'kpi.orders',
        kpiVersion: 1,
        modelId: 'model.sales',
        modelRevision: 1,
        datasetId: 'dataset.synthetic',
        datasetRevision: 1,
        sourceId: 'source.synthetic',
        sourceRevision: 1,
        asOf: DateTime(2026, 12, 6),
        lineageIds: const ['lineage.one'],
        resultStatus: 'complete',
        hasMore: false,
      ),
      throwsArgumentError,
    );

    expect(
      () => DashboardExportProvenance(
        dashboardRevision: 1,
        kpiId: 'kpi.orders',
        kpiVersion: 1,
        modelId: 'model.sales',
        modelRevision: 1,
        datasetId: 'dataset.synthetic',
        datasetRevision: 1,
        sourceId: 'source.synthetic',
        sourceRevision: 1,
        asOf: DateTime.utc(2026),
        lineageIds: const ['lineage.one', 'lineage.one'],
        resultStatus: 'complete',
        hasMore: false,
      ),
      throwsArgumentError,
    );
  });
}
