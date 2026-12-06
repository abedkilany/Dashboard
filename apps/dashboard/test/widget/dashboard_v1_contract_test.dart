import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/material.dart';
import 'package:dashboard/dashboard_app.dart';
import 'package:dashboard/screens/product_dashboard_page.dart';
import 'package:dashboard/services/dashboard_v1_contract.dart';

void main() {
  test('production gateway configuration fails closed when absent', () {
    expect(
      () => const DashboardGatewayConfiguration.serverBacked(gateway: null).resolve(),
      throwsA(isA<StateError>()),
    );
  });

  test('synthetic gateway must be selected explicitly through configuration', () {
    expect(
      const DashboardGatewayConfiguration.synthetic().resolve(),
      isA<SyntheticDashboardScreenGateway>(),
    );
  });

  test('v1 layout mapping retains immutable revision and stable tile placement', () {
    final record = DashboardV1LayoutRecord.fromJson({
      'revision': 7,
      'layout': {
        'schema_version': 1,
        'dashboard_id': 'dashboard.orders',
        'title_key': 'dashboard.ordersByRegion',
        'grid_columns': 2,
        'tiles': [
          {
            'tile_id': 'tile.orders-table',
            'visualization_key': 'table',
            'placement': {
              'column': 0,
              'row': 3,
              'column_span': 2,
              'row_span': 1,
            },
          },
        ],
      },
    });

    expect(record.revision, 7);
    expect(record.layout.revision, 7);
    expect(record.layout.tiles.single.tileId, 'tile.orders-table');
    expect(record.layout.tiles.single.row, 3);
  });

  test('v1 layout mapping rejects unsupported schema versions', () {
    expect(
      () => DashboardV1LayoutRecord.fromJson({
        'revision': 1,
        'layout': {
          'schema_version': 2,
          'dashboard_id': 'dashboard.orders',
          'title_key': 'dashboard.ordersByRegion',
          'grid_columns': 2,
          'tiles': <Object?>[],
        },
      }),
      throwsFormatException,
    );
  });

  test('v1 visualization mapping preserves exact revisions, tagged view and lineage', () {
    final response = DashboardV1VisualizationResponse.fromJson({
      'dashboard_id': 'dashboard.orders',
      'dashboard_revision': 7,
      'widget_id': 'tile.orders-table',
      'kpi_id': 'kpi.orders',
      'kpi_version': 3,
      'semantic_model_id': 'model.sales',
      'semantic_model_revision': 4,
      'view': {
        'visualization_key': 'table',
        'widget_id': 'tile.orders-table',
        'kpi_id': 'kpi.orders',
        'kpi_version': 3,
        'rows': [
          {'cells': [
            {'state': 'value', 'value': {r'$scalar': 'decimal', 'value': '4.20'}},
          ]},
        ],
      },
      'provenance': [{
        'model_id': 'model.sales',
        'model_revision': 4,
        'dataset_id': 'dataset.sales',
        'dataset_revision': 0,
        'source_id': 'source.erp',
        'source_revision': 2,
        'field_id': 'field.orders',
        'lineage_ids': ['lineage.orders'],
        'observed_at': '2026-12-06T12:00:00Z',
        'freshness_checked_at': '2026-12-06T12:00:01Z',
      }],
    });

    expect(response.dashboardRevision, 7);
    expect(response.kpiVersion, 3);
    expect(response.semanticModelRevision, 4);
    expect(response.view['rows'], isNotEmpty);
    expect(response.provenance.single.datasetRevision, 0);
    expect(response.provenance.single.lineageIds, ['lineage.orders']);
  });

  test('v1 visualization mapping rejects mismatched provenance binding', () {
    expect(
      () => DashboardV1VisualizationResponse.fromJson({
        'dashboard_id': 'dashboard.orders',
        'dashboard_revision': 7,
        'widget_id': 'tile.orders-table',
        'kpi_id': 'kpi.orders',
        'kpi_version': 3,
        'semantic_model_id': 'model.sales',
        'semantic_model_revision': 4,
        'view': {
          'visualization_key': 'table',
          'widget_id': 'tile.orders-table',
          'kpi_id': 'kpi.orders',
          'kpi_version': 3,
        },
        'provenance': [{
          'model_id': 'model.other',
          'model_revision': 4,
          'dataset_id': 'dataset.sales',
          'dataset_revision': 1,
          'source_id': 'source.erp',
          'source_revision': 2,
          'field_id': 'field.orders',
          'lineage_ids': ['lineage.orders'],
          'observed_at': null,
          'freshness_checked_at': '2026-12-06T12:00:01Z',
        }],
      }),
      throwsFormatException,
    );
  });

  test('typed requests do not serialize tenant identity or secrets', () {
    final command = DashboardInteractionCommand(
      dashboardId: 'dashboard.orders',
      expectedDashboardRevision: 7,
      widgetId: 'tile.orders-table',
      kpiId: 'kpi.orders',
      kpiVersion: 3,
      semanticModelId: 'model.sales',
      semanticModelRevision: 4,
      region: null,
    );
    final mapped = DashboardV1InteractionRequest.fromCommand(command).toJson();
    final interactionRequest = DashboardV1InteractionRequest.fromCommand(command);

    expect(interactionRequest.endpoint, '/api/v1/dashboards/dashboard.orders/interactions');
    expect(mapped['expected_revision'], 7);
    final request = mapped['request'] as Map<String, Object?>;
    expect(request['kpi_version'], 3);
    expect(request['semantic_model_revision'], 4);
    expect(mapped.keys, isNot(contains('tenant_id')));
    expect(mapped.keys, isNot(contains('secret')));
    expect(request.keys, isNot(contains('tenant_id')));
    expect(request.keys, isNot(contains('secret')));

    final exportRequest = DashboardV1ExportRequest.fromCommand(
      const DashboardExportCommand(
        dashboardId: 'dashboard.orders',
        expectedDashboardRevision: 7,
        widgetId: 'tile.orders-table',
        kpiId: 'kpi.orders',
        kpiVersion: 3,
      ),
    );
    final export = exportRequest.toJson();
    expect(exportRequest.endpoint, '/api/v1/dashboards/dashboard.orders/exports');
    expect(exportRequest.format, 'json');
    expect(export['expected_revision'], 7);
    expect(export.keys, isNot(contains('tenant_id')));
    expect(export.keys, isNot(contains('secret')));
  });

  test('region mapping fails closed without a semantic dimension binding', () {
    final command = DashboardInteractionCommand(
      dashboardId: 'dashboard.orders',
      expectedDashboardRevision: 7,
      widgetId: 'tile.orders-table',
      kpiId: 'kpi.orders',
      kpiVersion: 3,
      semanticModelId: 'model.sales',
      semanticModelRevision: 4,
      region: 'region.north',
    );
    expect(
      () => DashboardV1InteractionRequest.fromCommand(command),
      throwsA(isA<StateError>()),
    );
  });

  testWidgets('application keeps generated Arabic localization and RTL direction', (tester) async {
    await tester.pumpWidget(const DashboardApp(locale: Locale('ar')));
    await tester.pumpAndSettle();
    expect(Directionality.of(tester.element(find.byType(ProductDashboardPage))), TextDirection.rtl);
  });
}
