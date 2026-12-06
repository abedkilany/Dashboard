import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:dashboard/dashboard_app.dart';
import 'package:dashboard/screens/product_dashboard_page.dart';
import 'package:dashboard/widgets/dashboard_visualizations.dart';

class RecordingDashboardGateway extends SyntheticDashboardScreenGateway
    implements DashboardRegionFilterCapability {
  RecordingDashboardGateway() : _fixture = SyntheticDashboardScreenGateway();

  final SyntheticDashboardScreenGateway _fixture;
  DashboardInteractionCommand? interaction;
  DashboardExportCommand? export;

  @override
  bool get supportsRegionFilter => true;

  @override
  Future<DashboardScreenSnapshot> loadDashboard({
    required String dashboardId,
    List<DashboardFilterSelection> filters = const [],
    List<String> drilldown = const [],
    int pageSize = 100,
    String? cursor,
  }) => _fixture.loadDashboard(
        dashboardId: dashboardId,
        filters: filters,
        drilldown: drilldown,
        pageSize: pageSize,
        cursor: cursor,
      );

  @override
  Future<DashboardScreenSnapshot> applyRegionFilter({required DashboardInteractionCommand command}) {
    interaction = command;
    return _fixture.applyRegionFilter(command: command);
  }

  @override
  Future<void> requestCurrentPageExport({required DashboardExportCommand command}) async {
    export = command;
    await _fixture.requestCurrentPageExport(command: command);
  }
}

void main() {
  testWidgets('application composes versioned layout with KPI, chart, table and provenance', (tester) async {
    await tester.pumpWidget(const DashboardApp.synthetic());
    await tester.pumpAndSettle();

    expect(find.byType(DashboardKpiWidget), findsNWidgets(2));
    expect(find.byType(DashboardChartWidget), findsOneWidget);
    expect(find.byType(DashboardTableWidget), findsOneWidget);
    expect(find.textContaining('dataset.sample'), findsOneWidget);
    expect(find.textContaining('Missing'), findsWidgets);
    expect(find.textContaining('Unavailable'), findsWidgets);
  });

  testWidgets('filter and export submit bounded selectors through the gateway', (tester) async {
    final gateway = RecordingDashboardGateway();
    await tester.pumpWidget(DashboardApp(
      gatewayConfiguration: DashboardGatewayConfiguration.synthetic(gateway: gateway),
      dashboardId: SyntheticDashboardScreenGateway.dashboardId,
    ));
    await tester.pumpAndSettle();

    await tester.tap(find.byType(DropdownButtonFormField<String?>));
    await tester.pumpAndSettle();
    await tester.tap(find.text('North').last);
    await tester.pumpAndSettle();

    await tester.tap(find.text('Apply filter'));
    await tester.pumpAndSettle();
    expect(gateway.interaction, isNotNull);
    expect(gateway.interaction!.dashboardId, SyntheticDashboardScreenGateway.dashboardId);
    expect(gateway.interaction!.expectedDashboardRevision, 1);
    expect(gateway.interaction!.widgetId, 'tile.orders-table');
    expect(gateway.interaction!.kpiVersion, 3);
    expect(gateway.interaction!.pageSize, lessThanOrEqualTo(1000));
    expect(gateway.interaction!.filters.single.dimensionId, 'dimension.region');
    expect(gateway.interaction!.filters.single.valueType, 'text');
    expect(gateway.interaction!.filters.single.value, 'region.north');
    expect(gateway.interaction!.drilldown, isEmpty);
    expect(gateway.interaction!.toString(), isNot(contains('tenant')));

    await tester.tap(find.text('Request current page export'));
    await tester.pumpAndSettle();
    expect(gateway.export, isNotNull);
    expect(gateway.export!.expectedDashboardRevision, 1);
    expect(gateway.export!.widgetId, 'tile.orders-table');
    expect(gateway.export!.filters.single.dimensionId, gateway.interaction!.filters.single.dimensionId);
    expect(gateway.export!.filters.single.value, gateway.interaction!.filters.single.value);
    expect(gateway.export!.pageSize, gateway.interaction!.pageSize);
  });

  testWidgets('screen supports Arabic RTL direction and keyboard traversal', (tester) async {
    await tester.pumpWidget(const DashboardApp.synthetic(locale: Locale('ar')));
    await tester.pumpAndSettle();

    expect(Directionality.of(tester.element(find.byType(ProductDashboardPage))), TextDirection.rtl);
    expect(find.byType(FocusTraversalGroup), findsWidgets);
    await tester.sendKeyEvent(LogicalKeyboardKey.tab);
    expect(FocusManager.instance.primaryFocus, isNotNull);
  });
}
