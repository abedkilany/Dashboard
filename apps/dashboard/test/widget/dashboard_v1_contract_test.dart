import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:dashboard/dashboard_app.dart';
import 'package:dashboard/screens/product_dashboard_page.dart';
import 'package:dashboard/services/dashboard_v1_contract.dart';
import 'package:dashboard/services/dashboard_v1_gateway.dart';
import 'package:dashboard/widgets/dashboard_visualizations.dart';

void main() {
  test('production gateway configuration fails closed when absent', () {
    expect(
      () => const DashboardGatewayConfiguration.serverBacked(
        gateway: null,
        sessionPolicy: null,
      ).resolve(),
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
            'kpi_id': 'kpi.orders',
            'kpi_version': 3,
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

  test('v1 layout mapping rejects placements outside the shared grid bounds', () {
    final rowPastLimit = _tile('tile.orders-table', 'table', 0)
      ..['placement'] = {
        'column': 0,
        'row': 9999,
        'column_span': 1,
        'row_span': 2,
      };
    final wideColumn = _tile('tile.orders-table', 'table', 0)
      ..['placement'] = {
        'column': 0,
        'row': 0,
        'column_span': 25,
        'row_span': 1,
      };

    expect(
      () => DashboardV1LayoutRecord.fromJson(_layoutFor([rowPastLimit])),
      throwsArgumentError,
    );
    expect(
      () => DashboardV1LayoutRecord.fromJson(_layoutFor([wideColumn])),
      throwsArgumentError,
    );
  });

  test('v1 layout mapping rejects invalid saved dimension identifiers', () {
    final invalidDimension = Map<String, Object?>.from(
      _tile('tile.orders-table', 'table', 0),
    )..['drilldown_dimension_ids'] = ['dimension.region', 'dimension.region'];

    expect(
      () => DashboardV1LayoutRecord.fromJson(_layoutFor([invalidDimension])),
      throwsArgumentError,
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

  test('export commands reject stale identity and unbounded page selectors', () {
    expect(
      () => DashboardExportCommand(
        dashboardId: 'dashboard.orders',
        expectedDashboardRevision: 0,
        widgetId: 'tile.orders-table',
        kpiId: 'kpi.orders',
        kpiVersion: 3,
      ),
      throwsArgumentError,
    );
    expect(
      () => DashboardExportCommand(
        dashboardId: 'dashboard.orders',
        expectedDashboardRevision: 7,
        widgetId: 'tile.orders-table',
        kpiId: 'kpi.orders',
        kpiVersion: 3,
        pageSize: 1001,
      ),
      throwsArgumentError,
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
      filters: const [
        DashboardFilterSelection(
          dimensionId: 'dimension.region',
          valueType: 'text',
          operator: 'eq',
          value: 'synthetic-west',
        ),
      ],
      drilldown: const ['dimension.region'],
      pageSize: 25,
      cursor: 'cursor.synthetic',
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
      DashboardExportCommand(
        dashboardId: 'dashboard.orders',
        expectedDashboardRevision: 7,
        widgetId: 'tile.orders-table',
        kpiId: 'kpi.orders',
        kpiVersion: 3,
        filters: [
          DashboardFilterSelection(
            dimensionId: 'dimension.region',
            valueType: 'text',
            operator: 'eq',
            value: 'synthetic-west',
          ),
        ],
        drilldown: ['dimension.region'],
        pageSize: 25,
        cursor: 'cursor.synthetic',
      ),
    );
    final export = exportRequest.toJson();
    expect(exportRequest.endpoint, '/api/v1/dashboards/dashboard.orders/exports');
    expect(exportRequest.format, 'json');
    expect(export['expected_revision'], 7);
    final exportContext = export['request'] as Map<String, Object?>;
    expect(exportContext['filters'], [
      {'dimension_id': 'dimension.region', 'value_type': 'text', 'operator': 'eq', 'value': 'synthetic-west'},
    ]);
    expect(exportContext['drilldown'], ['dimension.region']);
    expect(exportContext['page_size'], 25);
    expect(exportContext['cursor'], 'cursor.synthetic');
    expect(export.keys, isNot(contains('tenant_id')));
    expect(export.keys, isNot(contains('secret')));
  });

  test('typed filter mapping preserves server dimension and paging context', () {
    final command = DashboardInteractionCommand(
      dashboardId: 'dashboard.orders',
      expectedDashboardRevision: 7,
      widgetId: 'tile.orders-table',
      kpiId: 'kpi.orders',
      kpiVersion: 3,
      semanticModelId: 'model.sales',
      semanticModelRevision: 4,
      filters: const [
        DashboardFilterSelection(
          dimensionId: 'dimension.region',
          valueType: 'text',
          operator: 'eq',
          value: 'region.north',
        ),
      ],
      drilldown: const ['dimension.region'],
      pageSize: 25,
      cursor: 'cursor.synthetic',
    );
    final request = DashboardV1InteractionRequest.fromCommand(command).toJson()['request'] as Map<String, Object?>;
    expect(request['filters'], [
      {'dimension_id': 'dimension.region', 'value_type': 'text', 'operator': 'eq', 'value': 'region.north'},
    ]);
    expect(request['drilldown'], ['dimension.region']);
    expect(request['page_size'], 25);
    expect(request['cursor'], isNull); // Changed filter starts a new query.
  });

  testWidgets('application keeps generated Arabic localization and RTL direction', (tester) async {
    await tester.pumpWidget(const DashboardApp.synthetic(locale: Locale('ar')));
    await tester.pumpAndSettle();
    expect(Directionality.of(tester.element(find.byType(ProductDashboardPage))), TextDirection.rtl);
  });

  test('server gateway composes typed per-tile v1 views and exact provenance', () async {
    final transport = _DashboardTransport();
    final policy = _DashboardSession();
    final gateway = DashboardV1Gateway(
      transport: transport,
      sessionPolicy: policy,
      exportSink: _DashboardSink(),
    );
    expect(
      DashboardGatewayConfiguration.serverBacked(
        gateway: gateway,
        sessionPolicy: policy,
      ).resolve(),
      same(gateway),
    );
    final snapshot = await gateway.loadDashboard(dashboardId: 'dashboard.orders');

    expect(snapshot.dashboardRevision, 7);
    expect(snapshot.semanticModelRevision, 4);
    expect(snapshot.kpis.single.result.value, isA<DashboardDecimalValue>());
    expect((snapshot.kpis.single.result.value! as DashboardDecimalValue).text, '4.20');
    expect(snapshot.tables.single.provenance.lineageIds, ['lineage.orders']);
    expect(snapshot.exportProvenance!.dashboardRevision, 7);
    expect(snapshot.sourceProvenance.first.fieldId, 'field.orders');
    expect(snapshot.sourceProvenance.first.freshnessCheckedAt, DateTime.utc(2026, 12, 6, 12));
    expect(transport.visualizationRequests, hasLength(3));
    expect(transport.visualizationRequests.every((item) =>
        item.queryParameters['expected_revision'] == '7'), isTrue);
    expect(transport.visualizationRequests.every((item) =>
        !item.body.containsKey('tenant_id') && !item.body.containsKey('secret')), isTrue);
    expect(policy.calls, 4);
    expect(snapshot.charts.single.categoryDimensionId, 'dimension.month');
    expect(snapshot.filterDimensionId, isNull); // KPI cannot accept dashboard-wide filters.
    expect(transport.visualizationRequests.last.body['drilldown'], ['dimension.region']);
    expect(snapshot.tableDrilldown, ['dimension.region']);
  });

  test('server gateway rejects visualization data from a stale layout revision', () async {
    final staleVisualization = _visualizationFor('tile.orders-kpi', 'kpi')
      ..['dashboard_revision'] = 8;
    final transport = _DashboardTransport(
      visualizationRecords: {'tile.orders-kpi': staleVisualization},
    );
    final gateway = DashboardV1Gateway(
      transport: transport,
      sessionPolicy: _DashboardSession(),
      exportSink: _DashboardSink(),
    );

    await expectLater(
      gateway.loadDashboard(dashboardId: 'dashboard.orders'),
      throwsA(isA<DashboardGatewayException>().having(
        (error) => error.messageKey,
        'messageKey',
        'dashboardLoadUnavailable',
      )),
    );
    expect(transport.visualizationRequests, hasLength(1));
  });

  test('server gateway preserves exact filter, drilldown, revision and page cursor context', () async {
    final transport = _DashboardTransport(layoutRecord: _layoutFor([_tile('tile.orders-table', 'table', 0)]));
    final gateway = DashboardV1Gateway(
      transport: transport,
      sessionPolicy: _DashboardSession(),
      exportSink: _DashboardSink(),
    );
    const filters = [
      DashboardFilterSelection(
        dimensionId: 'dimension.region',
        valueType: 'text',
        operator: 'eq',
        value: 'synthetic-west',
      ),
    ];
    final snapshot = await gateway.loadDashboard(
      dashboardId: 'dashboard.orders',
      filters: filters,
      drilldown: const ['dimension.region'],
      pageSize: 23,
      cursor: 'cursor.page.synthetic',
    );
    expect(snapshot.dashboardRevision, 7);
    for (final request in transport.visualizationRequests) {
      expect(request.queryParameters['expected_revision'], '7');
      expect(request.body['filters'], [
        {'dimension_id': 'dimension.region', 'value_type': 'text', 'operator': 'eq', 'value': 'synthetic-west'},
      ]);
      expect(request.body['drilldown'], ['dimension.region']);
      expect(request.body['page_size'], 23);
      expect(request.body['cursor'], 'cursor.page.synthetic');
    }
    await gateway.requestCurrentPageExport(
      command: DashboardExportCommand(
        dashboardId: snapshot.dashboardId,
        expectedDashboardRevision: snapshot.dashboardRevision,
        widgetId: snapshot.tables.single.widgetId,
        kpiId: snapshot.tables.single.kpiId,
        kpiVersion: snapshot.tables.single.kpiVersion,
        filters: snapshot.filters,
        drilldown: snapshot.drilldown,
        pageSize: snapshot.pageSize,
        cursor: snapshot.cursor,
      ),
    );
    final exportRequest = transport.binaryRequests.single.body['request'] as Map<String, Object?>;
    expect(exportRequest['filters'], filters.map((item) => item.toJson()).toList());
    expect(exportRequest['drilldown'], ['dimension.region']);
    expect(exportRequest['page_size'], 23);
    expect(exportRequest['cursor'], 'cursor.page.synthetic');
  });

  test('initial table projection uses saved binding and filter changes reset cursor', () async {
    final transport = _DashboardTransport(layoutRecord: _layoutFor([
      _tile('tile.orders-table', 'table', 0),
    ]));
    final gateway = DashboardV1Gateway(
      transport: transport, sessionPolicy: _DashboardSession(), exportSink: _DashboardSink(),
    );
    final initial = await gateway.loadDashboard(dashboardId: 'dashboard.orders');
    expect(transport.visualizationRequests.single.body['drilldown'], ['dimension.region']);
    expect(initial.filterDimensionId, 'dimension.region');
    expect(initial.tableDrilldown, ['dimension.region']);
    final updated = await gateway.applyRegionFilter(command: DashboardInteractionCommand(
      dashboardId: initial.dashboardId, expectedDashboardRevision: initial.dashboardRevision,
      widgetId: initial.tables.single.widgetId, kpiId: initial.tables.single.kpiId,
      kpiVersion: initial.tables.single.kpiVersion, semanticModelId: initial.semanticModelId!,
      semanticModelRevision: initial.semanticModelRevision!,
      filters: const [DashboardFilterSelection(dimensionId: 'dimension.region',
        valueType: 'text', operator: 'eq', value: 'synthetic-west')],
      tableDrilldown: initial.tableDrilldown, cursor: 'old-query-cursor',
    ));
    expect(updated.cursor, isNull);
    expect(transport.visualizationRequests.last.body['cursor'], isNull);
    expect(updated.tableDrilldown, ['dimension.region']);
  });

  test('multi-tile dashboard never fans a query cursor out to every tile', () async {
    final transport = _DashboardTransport();
    final gateway = DashboardV1Gateway(transport: transport,
      sessionPolicy: _DashboardSession(), exportSink: _DashboardSink());
    await expectLater(gateway.loadDashboard(dashboardId: 'dashboard.orders', cursor: 'one-query-only'),
      throwsA(isA<DashboardGatewayException>()));
    expect(transport.visualizationRequests, isEmpty);
  });

  test('server gateway rejects unbounded page selectors before visualization requests', () async {
    final transport = _DashboardTransport();
    final gateway = DashboardV1Gateway(
      transport: transport,
      sessionPolicy: _DashboardSession(),
      exportSink: _DashboardSink(),
    );

    await expectLater(
      gateway.loadDashboard(dashboardId: 'dashboard.orders', pageSize: 1001),
      throwsA(isA<DashboardGatewayException>()),
    );
    expect(transport.visualizationRequests, isEmpty);
  });

  test('global filter is unavailable when query tiles have mismatched saved bindings', () async {
    final chart = Map<String, Object?>.from(
      _tile('tile.orders-chart', 'chart', 1),
    )..['filter_dimension_id'] = 'dimension.month';
    final kpi = _tile('tile.orders-kpi', 'kpi', 0);
    final table = _tile('tile.orders-table', 'table', 2);
    final tiles = [kpi, chart, table];
    final transport = _DashboardTransport(
      layoutRecord: _layoutFor(tiles),
      visualizationRecords: {
        'tile.orders-kpi': _visualizationFor('tile.orders-kpi', 'kpi'),
        'tile.orders-chart': _visualizationFor('tile.orders-chart', 'chart'),
        'tile.orders-table': _visualizationFor('tile.orders-table', 'table'),
      },
    );
    final gateway = DashboardV1Gateway(
      transport: transport,
      sessionPolicy: _DashboardSession(),
      exportSink: _DashboardSink(),
    );
    final snapshot = await gateway.loadDashboard(dashboardId: 'dashboard.orders');

    expect(snapshot.charts, hasLength(1));
    expect(snapshot.filterDimensionId, isNull);
    final requestsBeforeFilter = transport.visualizationRequests.length;
    await expectLater(
      gateway.loadDashboard(
        dashboardId: 'dashboard.orders',
        filters: const [
          DashboardFilterSelection(
            dimensionId: 'dimension.region',
            valueType: 'text',
            operator: 'eq',
            value: 'synthetic-west',
          ),
        ],
      ),
      throwsA(isA<DashboardGatewayException>()),
    );
    expect(transport.visualizationRequests, hasLength(requestsBeforeFilter));
  });

  test('global filter is rejected before posts when an unbound KPI shares matching table and chart bindings', () async {
    final tiles = [
      _tile('tile.orders-kpi', 'kpi', 0),
      _tile('tile.orders-chart', 'chart', 1),
      _tile('tile.orders-table', 'table', 2),
    ];
    final transport = _DashboardTransport(
      layoutRecord: _layoutFor(tiles),
      visualizationRecords: {
        'tile.orders-kpi': _visualizationFor('tile.orders-kpi', 'kpi'),
        'tile.orders-chart': _visualizationFor('tile.orders-chart', 'chart'),
        'tile.orders-table': _visualizationFor('tile.orders-table', 'table'),
      },
    );
    final gateway = DashboardV1Gateway(
      transport: transport,
      sessionPolicy: _DashboardSession(),
      exportSink: _DashboardSink(),
    );
    final snapshot = await gateway.loadDashboard(dashboardId: 'dashboard.orders');

    expect(snapshot.charts, hasLength(1));
    expect(snapshot.tables, hasLength(1));
    expect(snapshot.filterDimensionId, isNull);
    final requestsBeforeFilter = transport.visualizationRequests.length;
    await expectLater(
      gateway.loadDashboard(
        dashboardId: 'dashboard.orders',
        filters: const [
          DashboardFilterSelection(
            dimensionId: 'dimension.region',
            valueType: 'text',
            operator: 'eq',
            value: 'synthetic-west',
          ),
        ],
      ),
      throwsA(isA<DashboardGatewayException>()),
    );
    expect(transport.visualizationRequests, hasLength(requestsBeforeFilter));
  });

  test('server gateway accepts an API-valid empty layout', () async {
    final gateway = DashboardV1Gateway(
      transport: _DashboardTransport(
        layoutRecord: _layoutFor(const <Map<String, Object?>>[]),
        visualizationRecords: const <String, Map<String, Object?>>{},
      ),
      sessionPolicy: _DashboardSession(),
      exportSink: _DashboardSink(),
    );
    final snapshot = await gateway.loadDashboard(dashboardId: 'dashboard.orders');

    expect(snapshot.layout.tiles, isEmpty);
    expect(snapshot.kpis, isEmpty);
    expect(snapshot.charts, isEmpty);
    expect(snapshot.tables, isEmpty);
    expect(snapshot.semanticModelId, isNull);
    expect(snapshot.exportProvenance, isNull);
  });

  test('server gateway accepts an API-valid KPI-only layout', () async {
    final tile = _tile('tile.orders-kpi', 'kpi', 0);
    final gateway = DashboardV1Gateway(
      transport: _DashboardTransport(
        layoutRecord: _layoutFor([tile]),
        visualizationRecords: {
          'tile.orders-kpi': _visualizationFor('tile.orders-kpi', 'kpi'),
        },
      ),
      sessionPolicy: _DashboardSession(),
      exportSink: _DashboardSink(),
    );
    final snapshot = await gateway.loadDashboard(dashboardId: 'dashboard.orders');

    expect(snapshot.kpis.single.widgetId, 'tile.orders-kpi');
    expect(snapshot.charts, isEmpty);
    expect(snapshot.tables, isEmpty);
    expect(snapshot.exportProvenance, isNull);
  });

  test('legacy unbound chart remains readable as unavailable while other tiles load', () async {
    final legacyChart = Map<String, Object?>.from(
      _tile('tile.legacy-chart', 'chart', 0),
    )..remove('chart_category_dimension_id');
    final gateway = DashboardV1Gateway(
      transport: _DashboardTransport(
        layoutRecord: _layoutFor([legacyChart]),
        visualizationRecords: const <String, Map<String, Object?>>{},
      ),
      sessionPolicy: _DashboardSession(),
      exportSink: _DashboardSink(),
    );

    final snapshot = await gateway.loadDashboard(dashboardId: 'dashboard.orders');

    expect(snapshot.charts.single.status, VisualizationResultStatus.unavailable);
    expect(snapshot.charts.single.categoryDimensionId, isNull);
  });

  test('server gateway preserves multiple chart and table tiles in a mixed layout', () async {
    final tileSpecs = [
      ('tile.orders-kpi', 'kpi'),
      ('tile.orders-chart-a', 'chart'),
      ('tile.orders-chart-b', 'chart'),
      ('tile.orders-table-a', 'table'),
      ('tile.orders-table-b', 'table'),
    ];
    final tiles = [
      for (var index = 0; index < tileSpecs.length; index++)
        _tile(tileSpecs[index].$1, tileSpecs[index].$2, index),
    ];
    final visuals = {
      for (final (tileId, type) in tileSpecs) tileId: _visualizationFor(tileId, type),
    };
    final gateway = DashboardV1Gateway(
      transport: _DashboardTransport(
        layoutRecord: _layoutFor(tiles),
        visualizationRecords: visuals,
      ),
      sessionPolicy: _DashboardSession(),
      exportSink: _DashboardSink(),
    );
    final snapshot = await gateway.loadDashboard(dashboardId: 'dashboard.orders');

    expect(snapshot.kpis.single.kpiVersion, 3);
    expect(snapshot.charts.map((item) => item.widgetId), [
      'tile.orders-chart-a',
      'tile.orders-chart-b',
    ]);
    expect(snapshot.tables.map((item) => item.widgetId), [
      'tile.orders-table-a',
      'tile.orders-table-b',
    ]);
    expect(snapshot.tables.map((item) => item.provenance.lineageIds.single), [
      'lineage.orders',
      'lineage.orders',
    ]);
    expect(snapshot.sourceProvenance, hasLength(tileSpecs.length));
    expect(snapshot.sourceProvenance.every((item) => item.modelRevision == 4), isTrue);
    expect(snapshot.exportProvenance, isNull);
  });

  testWidgets('page renders every supported tile in a mixed repeated layout', (tester) async {
    final tileSpecs = [
      ('tile.orders-kpi', 'kpi'),
      ('tile.orders-chart-a', 'chart'),
      ('tile.orders-chart-b', 'chart'),
      ('tile.orders-table-a', 'table'),
      ('tile.orders-table-b', 'table'),
    ];
    final gateway = DashboardV1Gateway(
      transport: _DashboardTransport(
        layoutRecord: _layoutFor([
          for (var index = 0; index < tileSpecs.length; index++)
            _tile(tileSpecs[index].$1, tileSpecs[index].$2, index),
        ]),
        visualizationRecords: {
          for (final (tileId, type) in tileSpecs)
            tileId: _visualizationFor(tileId, type),
        },
      ),
      sessionPolicy: _DashboardSession(),
      exportSink: _DashboardSink(),
    );
    await tester.pumpWidget(DashboardApp.serverBacked(
      gateway: gateway,
      sessionPolicy: gateway.sessionPolicy,
      dashboardId: 'dashboard.orders',
    ));
    await tester.pumpAndSettle();

    expect(find.byType(DashboardKpiWidget), findsOneWidget);
    expect(find.byType(DashboardChartWidget), findsNWidgets(2));
    expect(find.byType(DashboardTableWidget), findsNWidgets(2));
  });

  test('server denial and unavailable status map to stable localized keys', () async {
    for (final status in [403, 503]) {
      final gateway = DashboardV1Gateway(
        transport: _DashboardTransport(getStatus: status),
        sessionPolicy: _DashboardSession(),
        exportSink: _DashboardSink(),
      );
      await expectLater(
        gateway.loadDashboard(dashboardId: 'dashboard.orders'),
        throwsA(isA<DashboardGatewayException>().having(
          (error) => error.messageKey,
          'messageKey',
          'dashboardLoadUnavailable',
        )),
      );
    }
  });

  test('stale export revision maps safely and export bytes reach injected sink', () async {
    final sink = _DashboardSink();
    final gateway = DashboardV1Gateway(
      transport: _DashboardTransport(binaryStatus: 409),
      sessionPolicy: _DashboardSession(),
      exportSink: sink,
    );
    await expectLater(
      gateway.requestCurrentPageExport(command: _exportCommand()),
      throwsA(isA<DashboardGatewayException>().having(
        (error) => error.messageKey,
        'messageKey',
        'dashboardExportUnavailable',
      ).having((error) => error.statusCode, 'statusCode', 409)),
    );

    final successGateway = DashboardV1Gateway(
      transport: _DashboardTransport(),
      sessionPolicy: _DashboardSession(),
      exportSink: sink,
    );
    await successGateway.requestCurrentPageExport(command: _exportCommand());
    expect(sink.filename, 'orders.csv');
    expect(sink.contentType, 'text/csv');
    expect(sink.bytes, [65, 44, 66]);
  });

  testWidgets('missing app configuration renders unavailable without sample data', (tester) async {
    await tester.pumpWidget(const DashboardApp());
    await tester.pumpAndSettle();
    expect(find.text('Connect to your dashboard service'), findsOneWidget);
    expect(find.text('Sign in'), findsNothing);
    expect(find.textContaining('dataset.sample'), findsNothing);
    await tester.tap(find.text('Open dashboard'));
    await tester.pumpAndSettle();
    expect(find.text('Dashboard is unavailable right now.'), findsOneWidget);
    expect(find.textContaining('dataset.sample'), findsNothing);
  });

  testWidgets('server gateway keeps region filtering disabled without a trusted binding', (tester) async {
    final policy = _DashboardSession();
    final gateway = DashboardV1Gateway(
      transport: _DashboardTransport(),
      sessionPolicy: policy,
      exportSink: _DashboardSink(),
    );
    await tester.pumpWidget(DashboardApp.serverBacked(
      gateway: gateway,
      sessionPolicy: policy,
      dashboardId: 'dashboard.orders',
    ));
    await tester.pumpAndSettle();

    final applyButton = find.ancestor(
      of: find.text('Apply filter'),
      matching: find.byType(FilledButton),
    );
    expect(tester.widget<FilledButton>(applyButton).onPressed, isNull);
    expect(find.text('Unable to apply that filter.'), findsOneWidget);
  });
}

DashboardExportCommand _exportCommand() => DashboardExportCommand(
      dashboardId: 'dashboard.orders',
      expectedDashboardRevision: 7,
      widgetId: 'tile.orders-table',
      kpiId: 'kpi.orders',
      kpiVersion: 3,
    );

class _DashboardSession implements DashboardSessionPolicy {
  int calls = 0;

  @override
  Future<void> requireAuthenticatedSession() async {
    calls++;
  }
}

class _DashboardSink implements DashboardExportSink {
  Uint8List? bytes;
  String? filename;
  String? contentType;

  @override
  Future<void> save({
    required Uint8List bytes,
    required String filename,
    required String contentType,
  }) async {
    this.bytes = bytes;
    this.filename = filename;
    this.contentType = contentType;
  }
}

class _DashboardTransport implements DashboardV1Transport {
  _DashboardTransport({
    this.getStatus = 200,
    this.visualizationStatus,
    this.binaryStatus = 200,
    this.layoutRecord = _layoutRecord,
    Map<String, Map<String, Object?>>? visualizationRecords,
  }) : visualizationRecords = visualizationRecords ?? _visualizations;

  final int getStatus;
  final int? visualizationStatus;
  final int binaryStatus;
  final Map<String, Object?> layoutRecord;
  final Map<String, Map<String, Object?>> visualizationRecords;
  final visualizationRequests = <({String path, Map<String, Object?> body, Map<String, String> queryParameters})>[];
  final binaryRequests = <({String path, Map<String, Object?> body, Map<String, String> queryParameters})>[];
  final putRequests = <({String path, Map<String, Object?> body})>[];

  @override
  Future<DashboardJsonResponse> getJson(String path) async => DashboardJsonResponse(
        statusCode: getStatus,
        body: layoutRecord,
      );

  @override
  Future<DashboardJsonResponse> postJson(
    String path, {
    required Map<String, Object?> body,
    Map<String, String> queryParameters = const {},
  }) async {
    if (path.endsWith('/visualizations')) {
      visualizationRequests.add((path: path, body: body, queryParameters: queryParameters));
      if (visualizationStatus != null) {
        return DashboardJsonResponse(statusCode: visualizationStatus!);
      }
      return DashboardJsonResponse(
        statusCode: 200,
        body: visualizationRecords[body['widget_id'] as String],
      );
    }
    return DashboardJsonResponse(statusCode: 200, body: {
      'widget_id': 'tile.orders-table',
      'kpi_id': 'kpi.orders',
      'kpi_version': 3,
      'semantic_model_id': 'model.sales',
      'semantic_model_revision': 4,
      'page': <String, Object?>{},
      'provenance': <Object?>[],
    });
  }

  @override
  Future<DashboardJsonResponse> putJson(
    String path, {
    required Map<String, Object?> body,
  }) async {
    putRequests.add((path: path, body: body));
    return DashboardJsonResponse(statusCode: 200, body: body);
  }

  @override
  Future<DashboardBinaryResponse> postBinary(
    String path, {
    required Map<String, Object?> body,
    Map<String, String> queryParameters = const {},
  }) async {
    binaryRequests.add((path: path, body: body, queryParameters: queryParameters));
    return DashboardBinaryResponse(
        statusCode: binaryStatus,
        bytes: Uint8List.fromList([65, 44, 66]),
        headers: const {
          'content-disposition': 'attachment; filename="orders.csv"',
          'content-type': 'text/csv',
        },
      );
  }
}

Map<String, Object?> _tile(String tileId, String visualizationKey, int column) => {
      'tile_id': tileId,
      'kpi_id': 'kpi.orders',
      'kpi_version': 3,
      'visualization_key': visualizationKey,
      if (visualizationKey == 'chart') 'chart_category_dimension_id': 'dimension.month',
      if (visualizationKey == 'chart' || visualizationKey == 'table') 'filter_dimension_id': 'dimension.region',
      if (visualizationKey == 'chart') 'drilldown_dimension_ids': ['dimension.region', 'dimension.month'],
      if (visualizationKey == 'table') 'drilldown_dimension_ids': ['dimension.region'],
      'placement': {
        'column': column,
        'row': 0,
        'column_span': 1,
        'row_span': 1,
      },
    };

Map<String, Object?> _layoutFor(List<Map<String, Object?>> tiles) => {
      'revision': 7,
      'layout': {
        'schema_version': 1,
        'dashboard_id': 'dashboard.orders',
        'title_key': 'dashboard.ordersByRegion',
        'grid_columns': tiles.isEmpty ? 1 : tiles.length,
        'tiles': tiles,
      },
    };

Map<String, Object?> _visualizationFor(String tileId, String type) {
  final baseTileId = switch (type) {
    'kpi' => 'tile.orders-kpi',
    'chart' => 'tile.orders-chart',
    'table' => 'tile.orders-table',
    _ => throw ArgumentError.value(type, 'type'),
  };
  final response = Map<String, Object?>.from(_visualizations[baseTileId]!);
  final view = Map<String, Object?>.from(response['view'] as Map<String, Object?>);
  response['widget_id'] = tileId;
  view['widget_id'] = tileId;
  response['view'] = view;
  return response;
}

const _layoutRecord = <String, Object?>{
  'revision': 7,
  'layout': {
    'schema_version': 1,
    'dashboard_id': 'dashboard.orders',
    'title_key': 'dashboard.ordersByRegion',
    'grid_columns': 3,
    'tiles': [
      {
        'tile_id': 'tile.orders-kpi',
        'kpi_id': 'kpi.orders',
        'kpi_version': 3,
        'visualization_key': 'kpi',
        'placement': {'column': 0, 'row': 0, 'column_span': 1, 'row_span': 1},
      },
      {
        'tile_id': 'tile.orders-chart',
        'kpi_id': 'kpi.orders',
        'kpi_version': 3,
        'visualization_key': 'chart',
        'chart_category_dimension_id': 'dimension.month',
        'filter_dimension_id': 'dimension.region',
        'drilldown_dimension_ids': ['dimension.region', 'dimension.month'],
        'placement': {'column': 1, 'row': 0, 'column_span': 1, 'row_span': 1},
      },
      {
        'tile_id': 'tile.orders-table',
        'kpi_id': 'kpi.orders',
        'kpi_version': 3,
        'visualization_key': 'table',
        'filter_dimension_id': 'dimension.region',
        'drilldown_dimension_ids': ['dimension.region'],
        'placement': {'column': 2, 'row': 0, 'column_span': 1, 'row_span': 1},
      },
    ],
  },
};

final _visualizations = <String, Map<String, Object?>>{
  'tile.orders-kpi': {
    'dashboard_id': 'dashboard.orders',
    'dashboard_revision': 7,
    'widget_id': 'tile.orders-kpi',
    'kpi_id': 'kpi.orders',
    'kpi_version': 3,
    'semantic_model_id': 'model.sales',
    'semantic_model_revision': 4,
    'view': {
      'visualization_key': 'kpi',
      'widget_id': 'tile.orders-kpi',
      'kpi_id': 'kpi.orders',
      'kpi_version': 3,
      'label_key': 'dashboard.orders',
      'result': {
        'kpi_id': 'kpi.orders',
        'kpi_version': 3,
        'state': 'value',
        'value': {r'$scalar': 'decimal', 'value': '4.20'},
        'freshness': 'current',
        'invalid_code': null,
        'provenance': _fieldProvenance,
      },
    },
    'provenance': [_fieldProvenance],
  },
  'tile.orders-chart': {
    'dashboard_id': 'dashboard.orders',
    'dashboard_revision': 7,
    'widget_id': 'tile.orders-chart',
    'kpi_id': 'kpi.orders',
    'kpi_version': 3,
    'semantic_model_id': 'model.sales',
    'semantic_model_revision': 4,
    'view': {
      'visualization_key': 'chart',
      'widget_id': 'tile.orders-chart',
      'kpi_id': 'kpi.orders',
      'kpi_version': 3,
      'label_key': 'dashboard.ordersTrend',
      'category_label_key': 'dashboard.month',
      'value_label_key': 'dashboard.orders',
      'category_field_id': 'field.month',
      'category_dimension_id': 'dimension.month',
      'value_field_id': 'field.orders',
      'style': 'bar',
      'dataset_id': 'dataset.sales',
      'source_id': 'source.erp',
      'dataset_revision': 0,
      'source_revision': 2,
      'status': 'complete',
      'issues': <Object?>[],
      'as_of': '2026-12-06T12:00:00Z',
      'next_cursor': null,
      'points': [
        {
          'row_id': 'row.1',
          'category': {'state': 'value', 'value': {r'$scalar': 'text', 'value': 'Jan'}, 'issue': null, 'observed_at': null},
          'value': {'state': 'value', 'value': {r'$scalar': 'integer', 'value': 4}, 'issue': null, 'observed_at': null},
        },
      ],
    },
    'provenance': [_fieldProvenance],
  },
  'tile.orders-table': {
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
      'label_key': 'dashboard.ordersByRegion',
      'dataset_id': 'dataset.sales',
      'source_id': 'source.erp',
      'dataset_revision': 0,
      'source_revision': 2,
      'status': 'complete',
      'issues': <Object?>[],
      'as_of': '2026-12-06T12:00:00Z',
      'next_cursor': null,
      'columns': [
        {'field_id': 'field.region', 'label_key': 'dashboard.region', 'dimension_id': 'dimension.region', 'dimension_type': 'text'},
        {'field_id': 'field.orders', 'label_key': 'dashboard.orders', 'dimension_id': null, 'dimension_type': null},
      ],
      'rows': [
        {
          'row_id': 'row.1',
          'cells': [
            {'state': 'value', 'value': {r'$scalar': 'text', 'value': 'synthetic-west'}, 'issue': null, 'observed_at': null},
            {'state': 'value', 'value': {r'$scalar': 'integer', 'value': 4}, 'issue': null, 'observed_at': null},
          ],
        },
      ],
    },
    'provenance': [_fieldProvenance],
  },
};

const _fieldProvenance = <String, Object?>{
  'model_id': 'model.sales',
  'model_revision': 4,
  'dataset_id': 'dataset.sales',
  'dataset_revision': 0,
  'source_id': 'source.erp',
  'source_revision': 2,
  'field_id': 'field.orders',
  'lineage_ids': ['lineage.orders'],
  'observed_at': '2026-12-06T11:59:00Z',
  'freshness_checked_at': '2026-12-06T12:00:00Z',
};
