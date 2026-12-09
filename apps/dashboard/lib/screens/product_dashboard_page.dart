import 'package:flutter/material.dart';

import '../l10n/dashboard_message_resolver.dart';
import '../l10n/generated/app_localizations.dart';
import '../widgets/dashboard_accessibility.dart';
import '../widgets/dashboard_provenance.dart';
import '../widgets/dashboard_visualizations.dart';
import '../services/dashboard_management_gateway.dart';
import 'dashboard_management_page.dart';

final _opaqueIdentifier = RegExp(r'^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$');
final _messageKey = RegExp(r'^[A-Za-z][A-Za-z0-9_.-]{0,127}$');

/// Client boundary for the approved dashboard API/service composition.
///
/// Implementations resolve the trusted session and current authorization on
/// the server. Commands intentionally contain no tenant ID, export field grant,
/// query text, or caller-asserted result provenance.
abstract interface class DashboardScreenGateway {
  Future<DashboardScreenSnapshot> loadDashboard({
    required String dashboardId,
    List<DashboardFilterSelection> filters = const [],
    List<String> drilldown = const [],
    int pageSize = 100,
    String? cursor,
  });

  Future<DashboardScreenSnapshot> applyRegionFilter({
    required DashboardInteractionCommand command,
  });

  Future<void> requestCurrentPageExport({
    required DashboardExportCommand command,
  });
}

/// Used by the shell when no verified composition was supplied. It displays
/// the localized unavailable state and never returns synthetic data.
class UnconfiguredDashboardScreenGateway implements DashboardScreenGateway {
  const UnconfiguredDashboardScreenGateway();

  @override
  Future<DashboardScreenSnapshot> loadDashboard({
    required String dashboardId,
    List<DashboardFilterSelection> filters = const [],
    List<String> drilldown = const [],
    int pageSize = 100,
    String? cursor,
  }) =>
      Future.error(const DashboardGatewayException('dashboardLoadUnavailable'));

  @override
  Future<DashboardScreenSnapshot> applyRegionFilter({
    required DashboardInteractionCommand command,
  }) =>
      Future.error(const DashboardGatewayException('dashboardInteractionUnavailable'));

  @override
  Future<void> requestCurrentPageExport({
    required DashboardExportCommand command,
  }) =>
      Future.error(const DashboardGatewayException('dashboardExportUnavailable'));
}

/// Optional opt-in for gateways with an explicit trusted filter binding.
abstract interface class DashboardRegionFilterCapability {
  bool get supportsRegionFilter;
}

class DashboardGatewayException implements Exception {
  const DashboardGatewayException(this.messageKey, {this.statusCode});

  final String messageKey;
  final int? statusCode;
}

class DashboardInteractionCommand {
  DashboardInteractionCommand({
    required this.dashboardId,
    required this.expectedDashboardRevision,
    required this.widgetId,
    required this.kpiId,
    required this.kpiVersion,
    required this.semanticModelId,
    required this.semanticModelRevision,
    this.filters = const [],
    this.drilldown = const [],
    this.tableDrilldown,
    this.pageSize = 100,
    this.cursor,
  }) {
    if (expectedDashboardRevision < 1 ||
        kpiVersion < 1 ||
        semanticModelRevision < 1 ||
        pageSize < 1 ||
        pageSize > 1000 ||
        (cursor?.length ?? 0) > 4096) {
      throw ArgumentError('Dashboard interaction is outside its allowed bounds.');
    }
  }

  final String dashboardId;
  final int expectedDashboardRevision;
  final String widgetId;
  final String kpiId;
  final int kpiVersion;
  final String semanticModelId;
  final int semanticModelRevision;
  final List<DashboardFilterSelection> filters;
  final List<String> drilldown;
  final List<String>? tableDrilldown;
  final int pageSize;
  final String? cursor;
}

class DashboardExportCommand {
  DashboardExportCommand({
    required this.dashboardId,
    required this.expectedDashboardRevision,
    required this.widgetId,
    required this.kpiId,
    required this.kpiVersion,
    this.filters = const [],
    this.drilldown = const [],
    this.pageSize = 100,
    this.cursor,
  }) {
    if (!_opaqueIdentifier.hasMatch(dashboardId) ||
        !_opaqueIdentifier.hasMatch(widgetId) ||
        !_opaqueIdentifier.hasMatch(kpiId) ||
        expectedDashboardRevision < 1 ||
        kpiVersion < 1 ||
        pageSize < 1 ||
        pageSize > 1000 ||
        (cursor?.length ?? 0) > 4096) {
      throw ArgumentError('Dashboard export is outside its allowed bounds.');
    }
  }

  final String dashboardId;
  final int expectedDashboardRevision;
  final String widgetId;
  final String kpiId;
  final int kpiVersion;
  final List<DashboardFilterSelection> filters;
  final List<String> drilldown;
  final int pageSize;
  final String? cursor;
}

/// A typed, caller-selected filter. Dimension identifiers and scalar types
/// come from the server's semantic projection; tenant identity stays server-side.
class DashboardFilterSelection {
  const DashboardFilterSelection({
    required this.dimensionId,
    required this.valueType,
    required this.operator,
    required this.value,
  });

  final String dimensionId;
  final String valueType;
  final String operator;
  final Object? value;

  Map<String, Object?> toJson() => {
        'dimension_id': dimensionId,
        'value_type': valueType,
        'operator': operator,
        'value': value,
      };
}

class DashboardScreenTile {
  const DashboardScreenTile({
    required this.tileId,
    required this.visualizationKey,
    this.kpiId,
    this.kpiVersion,
    this.chartCategoryDimensionId,
    this.filterDimensionId,
    this.drilldownDimensionIds = const [],
    required this.column,
    required this.row,
    required this.columnSpan,
    required this.rowSpan,
  });

  final String tileId;
  final String visualizationKey;
  final String? kpiId;
  final int? kpiVersion;
  final String? chartCategoryDimensionId;
  final String? filterDimensionId;
  final List<String> drilldownDimensionIds;
  final int column;
  final int row;
  final int columnSpan;
  final int rowSpan;
}

/// A display-side projection of the versioned saved layout contract.
class DashboardScreenLayout {
  DashboardScreenLayout({
    required this.dashboardId,
    required this.revision,
    required this.titleKey,
    required this.gridColumns,
    required List<DashboardScreenTile> tiles,
  }) : tiles = List.unmodifiable(tiles) {
    if (!_opaqueIdentifier.hasMatch(dashboardId) ||
        !_messageKey.hasMatch(titleKey) ||
        revision < 1 ||
        gridColumns < 1 ||
        gridColumns > 24 ||
        tiles.length > 100) {
      throw ArgumentError('Dashboard layout is outside its allowed bounds.');
    }
    if (tiles.map((tile) => tile.tileId).toSet().length != tiles.length) {
      throw ArgumentError('Dashboard layout requires stable unique widget identifiers.');
    }
    for (final tile in tiles) {
      final categoryDimensionId = tile.chartCategoryDimensionId;
      final filterDimensionId = tile.filterDimensionId;
      if (!_opaqueIdentifier.hasMatch(tile.tileId) ||
          (tile.kpiId != null && !_opaqueIdentifier.hasMatch(tile.kpiId!)) ||
          !{'kpi', 'chart', 'table'}.contains(tile.visualizationKey) ||
          (tile.kpiId == null) != (tile.kpiVersion == null) ||
          (tile.kpiId != null && tile.kpiId!.isEmpty) ||
          (tile.kpiVersion != null && tile.kpiVersion! < 1) ||
          (categoryDimensionId != null &&
              !_opaqueIdentifier.hasMatch(categoryDimensionId)) ||
          (filterDimensionId != null &&
              !_opaqueIdentifier.hasMatch(filterDimensionId)) ||
          (tile.visualizationKey != 'chart' && categoryDimensionId != null) ||
          tile.drilldownDimensionIds.length > 5 ||
          tile.drilldownDimensionIds.toSet().length !=
              tile.drilldownDimensionIds.length ||
          tile.drilldownDimensionIds.any(
              (dimensionId) => !_opaqueIdentifier.hasMatch(dimensionId)) ||
          tile.column < 0 ||
          tile.row < 0 ||
          tile.columnSpan < 1 ||
          tile.columnSpan > 24 ||
          tile.rowSpan < 1 ||
          tile.rowSpan > 100 ||
          tile.column + tile.columnSpan > gridColumns ||
          tile.row > 10000 ||
          tile.row + tile.rowSpan > 10000) {
        throw ArgumentError('Dashboard tile placement or visualization is invalid.');
      }
    }
    for (var i = 0; i < tiles.length; i++) {
      for (var j = i + 1; j < tiles.length; j++) {
        final left = tiles[i];
        final right = tiles[j];
        final overlaps = left.column < right.column + right.columnSpan &&
            right.column < left.column + left.columnSpan &&
            left.row < right.row + right.rowSpan &&
            right.row < left.row + left.rowSpan;
        if (overlaps) throw ArgumentError('Dashboard tiles must not overlap.');
      }
    }
  }

  final String dashboardId;
  final int revision;
  final String titleKey;
  final int gridColumns;
  final List<DashboardScreenTile> tiles;
}

/// Exact per-field source lineage attached to server rendered visualization
/// responses. The aggregate provenance widget is a display projection; these
/// records retain every field's revision and timestamp unchanged.
class DashboardScreenProvenance {
  const DashboardScreenProvenance({
    required this.modelId,
    required this.modelRevision,
    required this.datasetId,
    required this.datasetRevision,
    required this.sourceId,
    required this.sourceRevision,
    required this.fieldId,
    required this.lineageIds,
    required this.observedAt,
    required this.freshnessCheckedAt,
  });

  final String modelId;
  final int modelRevision;
  final String datasetId;
  final int datasetRevision;
  final String sourceId;
  final int sourceRevision;
  final String fieldId;
  final List<String> lineageIds;
  final DateTime? observedAt;
  final DateTime freshnessCheckedAt;
}

/// A read-only presentation snapshot returned by the authorized service port.
/// Identity and provenance fields are output claims; the server gateway must
/// bind them to the trusted result context before constructing this object.
class DashboardScreenSnapshot {
  DashboardScreenSnapshot({
    required this.layout,
    required this.semanticModelId,
    required this.semanticModelRevision,
    required this.regions,
    required List<DashboardKpiWidgetData> kpis,
    List<DashboardChartWidgetData> charts = const [],
    List<DashboardTableWidgetData> tables = const [],
    required DashboardExportProvenance? exportProvenance,
    List<DashboardFilterSelection> filters = const [],
    List<String> drilldown = const [],
    List<String>? tableDrilldown,
    this.pageSize = 100,
    this.cursor,
    this.filterDimensionId,
    this.filterValueType,
    this.filterLabelKey,
    List<DashboardScreenProvenance> sourceProvenance = const [],
  })  : exportProvenance = exportProvenance,
        kpis = List.unmodifiable(kpis),
        charts = List.unmodifiable(charts),
        tables = List.unmodifiable(tables),
        filters = List.unmodifiable(filters),
        drilldown = List.unmodifiable(drilldown),
        tableDrilldown = List.unmodifiable(tableDrilldown ?? drilldown),
        sourceProvenance = List.unmodifiable(sourceProvenance) {
    final views = <String, String>{
      for (final kpi in kpis) kpi.widgetId: 'kpi',
      for (final chart in this.charts) chart.widgetId: 'chart',
      for (final table in this.tables) table.widgetId: 'table',
    };
    final tileMismatch = layout.tiles.any((tile) {
      if (views[tile.tileId] != tile.visualizationKey) return true;
      final tileKpiId = tile.kpiId;
      if (tileKpiId == null) return false;
      final binding = _kpiForWidget(tile.tileId, kpis, this.charts, this.tables);
      return tileKpiId != binding.kpiId || tile.kpiVersion != binding.kpiVersion;
    });
    if (views.length != kpis.length + this.charts.length + this.tables.length ||
        layout.tiles.length != views.length ||
        tileMismatch) {
      throw ArgumentError('Dashboard layout and rendered widgets do not match.');
    }
    if ((semanticModelId == null) != (semanticModelRevision == null) ||
        kpis.any((kpi) => kpi.kpiId.isEmpty || kpi.kpiVersion < 1) ||
        this.charts.any((item) => item.kpiId.isEmpty || item.kpiVersion < 1) ||
        this.tables.any((item) => item.kpiId.isEmpty || item.kpiVersion < 1) ||
        (exportProvenance != null &&
            (exportProvenance.dashboardRevision != layout.revision ||
                !this.tables.any((item) =>
                    exportProvenance.kpiId == item.kpiId &&
                    exportProvenance.kpiVersion == item.kpiVersion) ||
                exportProvenance.modelId != semanticModelId ||
                exportProvenance.modelRevision != semanticModelRevision))) {
      throw ArgumentError('Dashboard snapshot identity does not match its layout.');
    }
  }

  final DashboardScreenLayout layout;
  String get dashboardId => layout.dashboardId;
  int get dashboardRevision => layout.revision;
  final String? semanticModelId;
  final int? semanticModelRevision;
  final List<String> regions;
  final List<DashboardKpiWidgetData> kpis;
  final List<DashboardChartWidgetData> charts;
  final List<DashboardTableWidgetData> tables;
  final DashboardExportProvenance? exportProvenance;
  final List<DashboardFilterSelection> filters;
  final List<String> drilldown;
  final List<String> tableDrilldown;
  final int pageSize;
  final String? cursor;
  final String? filterDimensionId;
  final String? filterValueType;
  final String? filterLabelKey;
  final List<DashboardScreenProvenance> sourceProvenance;
}

({String kpiId, int kpiVersion}) _kpiForWidget(
  String widgetId,
  List<DashboardKpiWidgetData> kpis,
  List<DashboardChartWidgetData> charts,
  List<DashboardTableWidgetData> tables,
) {
  final kpi = kpis.where((item) => item.widgetId == widgetId);
  if (kpi.isNotEmpty) return (kpiId: kpi.single.kpiId, kpiVersion: kpi.single.kpiVersion);
  final chart = charts.where((item) => item.widgetId == widgetId);
  if (chart.isNotEmpty) return (kpiId: chart.single.kpiId, kpiVersion: chart.single.kpiVersion);
  final table = tables.where((item) => item.widgetId == widgetId);
  if (table.isNotEmpty) return (kpiId: table.single.kpiId, kpiVersion: table.single.kpiVersion);
  throw ArgumentError('Unknown dashboard widget.');
}

/// A deterministic, synthetic-only gateway used by the app shell and specs.
/// Production composition injects a server-backed gateway implementing the
/// same port; this fixture never reads a database or live source.
class SyntheticDashboardScreenGateway
    implements DashboardScreenGateway, DashboardRegionFilterCapability {
  static const dashboardId = 'dashboard.sample';
  static const _modelId = 'model.sample';
  static const _regions = <String>['region.north', 'region.south'];
  static const _regionCounts = <String, int>{
    'region.north': 12,
    'region.south': 8,
  };

  @override
  bool get supportsRegionFilter => true;

  @override
  Future<DashboardScreenSnapshot> loadDashboard({
    required String dashboardId,
    List<DashboardFilterSelection> filters = const [],
    List<String> drilldown = const [],
    int pageSize = 100,
    String? cursor,
  }) async {
    if (dashboardId != SyntheticDashboardScreenGateway.dashboardId) {
      throw StateError('Dashboard unavailable.');
    }
    return _snapshot(region: null, filters: filters);
  }

  @override
  Future<DashboardScreenSnapshot> applyRegionFilter({
    required DashboardInteractionCommand command,
  }) async {
    if (command.dashboardId != SyntheticDashboardScreenGateway.dashboardId ||
        command.expectedDashboardRevision != 1 ||
        command.semanticModelId != _modelId ||
        command.semanticModelRevision != 2 ||
        command.widgetId != 'tile.orders-table' ||
        command.kpiId != 'kpi.orders' ||
        command.kpiVersion != 3 ||
        command.filters.length > 1 ||
        command.filters.any((filter) =>
            filter.dimensionId != 'dimension.region' ||
            filter.valueType != 'text' ||
            filter.operator != 'eq' ||
            !_regions.contains(filter.value))) {
      throw StateError('Dashboard interaction unavailable.');
    }
    return _snapshot(
      region: command.filters.isEmpty ? null : command.filters.single.value as String,
      filters: command.filters,
    );
  }

  @override
  Future<void> requestCurrentPageExport({
    required DashboardExportCommand command,
  }) async {
    if (command.dashboardId != dashboardId ||
        command.expectedDashboardRevision != 1 ||
        command.widgetId != 'tile.orders-table' ||
        command.kpiId != 'kpi.orders' ||
        command.kpiVersion != 3) {
      throw StateError('Dashboard export unavailable.');
    }
  }

  static DashboardScreenSnapshot _snapshot({
    required String? region,
    List<DashboardFilterSelection> filters = const [],
  }) {
    final now = DateTime.utc(2026, 12, 6, 12);
    final visibleRegions = region == null ? _regions : <String>[region];
    final count = region == null
        ? _regionCounts.values.fold<int>(0, (sum, value) => sum + value)
        : _regionCounts[region]!;
    final provenance = DashboardVisualizationProvenance(
      datasetId: 'dataset.sample',
      datasetRevision: 4,
      sourceId: 'source.sample',
      sourceRevision: 2,
      asOf: now,
      lineageIds: const ['lineage.orders', 'lineage.region'],
    );
    final tableProvenance = DashboardExportProvenance(
      dashboardRevision: 1,
      kpiId: 'kpi.orders',
      kpiVersion: 3,
      modelId: _modelId,
      modelRevision: 2,
      datasetId: 'dataset.sample',
      datasetRevision: 4,
      sourceId: 'source.sample',
      sourceRevision: 2,
      asOf: now,
      lineageIds: const ['lineage.orders', 'lineage.region'],
      resultStatus: 'partial',
      hasMore: false,
    );
    final kpi = DashboardKpiWidgetData(
      widgetId: 'tile.orders-kpi',
      kpiId: 'kpi.orders',
      kpiVersion: 3,
      labelKey: 'dashboard.orders',
      result: DashboardVisualizationCell(
        state: VisualizationValueState.value,
        value: count,
      ),
      freshnessKey: 'visualization.state.value',
      provenance: provenance,
    );
    final average = DashboardKpiWidgetData(
      widgetId: 'tile.average-kpi',
      kpiId: 'kpi.average-order',
      kpiVersion: 1,
      labelKey: 'dashboard.averageOrder',
      result: DashboardVisualizationCell(
        state: region == 'region.south'
            ? VisualizationValueState.unavailable
            : VisualizationValueState.value,
        value: region == 'region.south' ? null : 42.5,
        issueKey: region == 'region.south' ? 'source.unavailable' : null,
      ),
      freshnessKey: 'visualization.state.unavailable',
      provenance: provenance,
    );
    final chart = DashboardChartWidgetData(
      widgetId: 'tile.orders-chart',
      kpiId: 'kpi.orders',
      kpiVersion: 3,
      labelKey: 'dashboard.ordersTrend',
      categoryLabelKey: 'dashboard.month',
      categoryDimensionId: 'dimension.month',
      valueLabelKey: 'dashboard.orders',
      style: DashboardChartStyle.bar,
      status: VisualizationResultStatus.partial,
      issues: const ['source.incomplete'],
      provenance: provenance,
      points: [
        DashboardChartPoint(
          rowId: 'row.sample-1',
          category: DashboardVisualizationCell(
            state: VisualizationValueState.value,
            value: 'dashboard.month.jan',
          ),
          value: DashboardVisualizationCell(
            state: VisualizationValueState.value,
            value: 9,
          ),
        ),
        DashboardChartPoint(
          rowId: 'row.sample-2',
          category: DashboardVisualizationCell(
            state: VisualizationValueState.value,
            value: 'dashboard.month.feb',
          ),
          value: DashboardVisualizationCell(
            state: VisualizationValueState.value,
            value: 11,
          ),
        ),
        DashboardChartPoint(
          rowId: 'row.sample-3',
          category: DashboardVisualizationCell(
            state: VisualizationValueState.value,
            value: 'dashboard.month.mar',
          ),
          value: DashboardVisualizationCell(
            state: VisualizationValueState.missing,
          ),
        ),
      ],
    );
    final table = DashboardTableWidgetData(
      widgetId: 'tile.orders-table',
      kpiId: 'kpi.orders',
      kpiVersion: 3,
      labelKey: 'dashboard.ordersByRegion',
      status: VisualizationResultStatus.partial,
      issues: const ['source.incomplete'],
      provenance: provenance,
      columns: const [
        DashboardTableColumn(fieldId: 'field.region', labelKey: 'dashboard.region', dimensionId: 'dimension.region', dimensionType: 'text'),
        DashboardTableColumn(fieldId: 'field.orders', labelKey: 'dashboard.orders'),
      ],
      rows: [
        for (final item in visibleRegions)
          DashboardTableRow(
            rowId: 'row.$item',
            cells: [
              DashboardVisualizationCell(
                state: VisualizationValueState.value,
                value: item,
              ),
              DashboardVisualizationCell(
                state: VisualizationValueState.value,
                value: _regionCounts[item],
              ),
            ],
          ),
        DashboardTableRow(
          rowId: 'row.sample-missing',
          cells: [
            DashboardVisualizationCell(state: VisualizationValueState.missing),
            DashboardVisualizationCell(state: VisualizationValueState.unavailable),
          ],
        ),
      ],
    );
    return DashboardScreenSnapshot(
      layout: DashboardScreenLayout(
        dashboardId: SyntheticDashboardScreenGateway.dashboardId,
        revision: 1,
        titleKey: 'dashboard.ordersByRegion',
        gridColumns: 2,
        tiles: const [
          DashboardScreenTile(tileId: 'tile.orders-kpi', visualizationKey: 'kpi', column: 0, row: 0, columnSpan: 1, rowSpan: 1),
          DashboardScreenTile(tileId: 'tile.average-kpi', visualizationKey: 'kpi', column: 1, row: 0, columnSpan: 1, rowSpan: 1),
          DashboardScreenTile(tileId: 'tile.orders-chart', visualizationKey: 'chart', chartCategoryDimensionId: 'dimension.month', column: 0, row: 1, columnSpan: 2, rowSpan: 1),
          DashboardScreenTile(tileId: 'tile.orders-table', visualizationKey: 'table', filterDimensionId: 'dimension.region', drilldownDimensionIds: const ['dimension.region'], column: 0, row: 2, columnSpan: 2, rowSpan: 1),
        ],
      ),
      semanticModelId: _modelId,
      semanticModelRevision: 2,
      regions: List.unmodifiable(_regions),
      kpis: List.unmodifiable([kpi, average]),
      charts: [chart],
      tables: [table],
      exportProvenance: tableProvenance,
      filters: filters,
      filterDimensionId: 'dimension.region',
      filterValueType: 'text',
      filterLabelKey: 'dashboard.region',
    );
  }
}

class ProductDashboardPage extends StatefulWidget {
  const ProductDashboardPage({
    required this.gateway,
    this.dashboardId = SyntheticDashboardScreenGateway.dashboardId,
    this.onSignOut,
    this.managementGateway,
    super.key,
  });

  final DashboardScreenGateway gateway;
  final String dashboardId;
  final Future<void> Function()? onSignOut;
  final DashboardManagementGateway? managementGateway;

  @override
  State<ProductDashboardPage> createState() => _ProductDashboardPageState();
}

class _ProductDashboardPageState extends State<ProductDashboardPage> {
  late Future<DashboardScreenSnapshot> _snapshotFuture;
  DashboardScreenSnapshot? _snapshot;
  String? _selectedRegion;
  List<String>? _availableRegions;
  String? _messageKey;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _snapshotFuture = widget.gateway.loadDashboard(
      dashboardId: widget.dashboardId,
    );
  }

  @override
  void didUpdateWidget(covariant ProductDashboardPage oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.gateway != widget.gateway || oldWidget.dashboardId != widget.dashboardId) {
      _snapshot = null;
      _availableRegions = null;
      _selectedRegion = null;
      _snapshotFuture = widget.gateway.loadDashboard(
        dashboardId: widget.dashboardId,
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final strings = AppLocalizations.of(context);
    final resolver = dashboardMessageResolver(context, semanticLabels: {
      'dashboard.orders': strings.dashboardOrders,
      'dashboard.averageOrder': strings.dashboardAverageOrder,
      'dashboard.ordersTrend': strings.dashboardOrdersTrend,
      'dashboard.month': strings.dashboardMonth,
      'dashboard.month.jan': strings.dashboardJanuary,
      'dashboard.month.feb': strings.dashboardFebruary,
      'dashboard.month.mar': strings.dashboardMarch,
      'dashboard.ordersByRegion': strings.dashboardOrdersByRegion,
      'dashboard.region': strings.dashboardRegion,
      'app.title': strings.appTitle,
    });
    final formatters = DashboardLocaleFormatters(Localizations.localeOf(context));

    return Scaffold(
      appBar: AppBar(
        title: Text(strings.appTitle),
        actions: [
          if (widget.managementGateway != null)
            IconButton(
              tooltip: strings.runtimeWorkspace,
              onPressed: _openManagement,
              icon: const Icon(Icons.tune),
            ),
          if (widget.onSignOut != null)
            IconButton(
              tooltip: strings.sessionSignOut,
              onPressed: widget.onSignOut,
              icon: const Icon(Icons.logout),
            ),
        ],
      ),
      body: SafeArea(
        child: FutureBuilder<DashboardScreenSnapshot>(
          future: _snapshotFuture,
          builder: (context, state) {
            if (state.hasError) {
              return _safeError(_localizedStatus(
                strings,
                _failureMessageKey(state.error, 'dashboardLoadUnavailable'),
              ));
            }
            if (!state.hasData) {
              return const Center(child: CircularProgressIndicator());
            }
            _snapshot ??= state.data;
            _availableRegions ??= state.data!.regions;
            return _buildDashboard(
              context,
              strings,
              resolver,
              formatters,
              _snapshot!,
              _availableRegions ?? _snapshot!.regions,
            );
          },
        ),
      ),
    );
  }

  Future<void> _openManagement() async {
    final gateway = widget.managementGateway;
    if (gateway == null) return;
    final reload = await Navigator.of(context).push<bool>(
      MaterialPageRoute<bool>(
        builder: (_) => DashboardManagementPage(gateway: gateway),
      ),
    );
    if (reload == true && mounted) {
      setState(() {
        _snapshot = null;
        _snapshotFuture = widget.gateway.loadDashboard(
          dashboardId: widget.dashboardId,
        );
      });
    }
  }

  Widget _buildDashboard(
    BuildContext context,
    AppLocalizations strings,
    VisualizationMessageResolver resolveMessage,
    DashboardLocaleFormatters formatters,
    DashboardScreenSnapshot snapshot,
    List<String> availableRegions,
  ) {
    return FocusTraversalGroup(
      child: LayoutBuilder(
        builder: (context, constraints) {
          final width = constraints.maxWidth > 1240 ? 1240.0 : constraints.maxWidth;
          final contentWidth = width > 40 ? width - 40 : width;
          return Align(
            alignment: AlignmentDirectional.topCenter,
            child: SizedBox(
              width: width,
              child: ListView(
                padding: const EdgeInsetsDirectional.fromSTEB(20, 24, 20, 32),
                children: [
                  Semantics(
                    header: true,
                    child: Text(
                      resolveMessage(snapshot.layout.titleKey),
                      style: Theme.of(context).textTheme.headlineMedium,
                    ),
                  ),
                  const SizedBox(height: 8),
                  if (widget.gateway is SyntheticDashboardScreenGateway)
                    Text(strings.dashboardSampleNotice),
                  const SizedBox(height: 20),
                  _buildFilters(strings, snapshot, availableRegions, resolveMessage),
                  const SizedBox(height: 20),
                  Wrap(
                    spacing: 12,
                    runSpacing: 12,
                    children: [
                      for (final tile in (snapshot.layout.tiles.toList()..sort((a, b) {
                        final rowOrder = a.row.compareTo(b.row);
                        return rowOrder == 0 ? a.column.compareTo(b.column) : rowOrder;
                      })))
                        SizedBox(
                          width: contentWidth <= 760
                              ? contentWidth
                              : (contentWidth - 12 * (snapshot.layout.gridColumns - 1)) *
                                  tile.columnSpan / snapshot.layout.gridColumns,
                          child: _buildTile(
                            tile,
                            snapshot,
                            resolveMessage,
                            _formatScalar(formatters, resolveMessage),
                          ),
                        ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  if (snapshot.exportProvenance != null)
                    DashboardProvenanceWidget(
                      data: snapshot.exportProvenance!,
                      resolveMessage: resolveMessage,
                      formatValue: (context, value) => _formatValue(formatters, context, value),
                    ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  Widget _buildTile(
    DashboardScreenTile tile,
    DashboardScreenSnapshot snapshot,
    VisualizationMessageResolver resolveMessage,
    VisualizationScalarFormatter formatScalar,
  ) => switch (tile.visualizationKey) {
        'kpi' => DashboardKpiWidget(
            data: snapshot.kpis.singleWhere((item) => item.widgetId == tile.tileId),
            resolveMessage: resolveMessage,
            formatScalar: formatScalar,
          ),
        'chart' => DashboardChartWidget(
            data: snapshot.charts.singleWhere((item) => item.widgetId == tile.tileId),
            resolveMessage: resolveMessage,
            formatScalar: formatScalar,
          ),
        'table' => DashboardTableWidget(
            data: snapshot.tables.singleWhere((item) => item.widgetId == tile.tileId),
            resolveMessage: resolveMessage,
            formatScalar: formatScalar,
          ),
        _ => const SizedBox.shrink(),
      };

  Widget _buildFilters(
    AppLocalizations strings,
    DashboardScreenSnapshot snapshot,
    List<String> availableRegions,
    VisualizationMessageResolver resolveMessage,
  ) {
    final canFilter = snapshot.filterDimensionId != null &&
        snapshot.filterValueType == 'text' &&
        availableRegions.isNotEmpty &&
        snapshot.semanticModelId != null &&
        snapshot.semanticModelRevision != null;
    final canExport = snapshot.tables.length == 1;
    return Card(
      child: Padding(
        padding: const EdgeInsetsDirectional.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              snapshot.filterLabelKey == null
                  ? strings.dashboardFilterHeading
                  : resolveMessage(snapshot.filterLabelKey!),
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            DropdownButtonFormField<String?>(
              value: _selectedRegion,
              decoration: InputDecoration(
                labelText: snapshot.filterLabelKey == null
                    ? strings.dashboardRegion
                    : resolveMessage(snapshot.filterLabelKey!),
              ),
              items: [
                DropdownMenuItem<String?>(value: null, child: Text(strings.dashboardAllRegions)),
                for (final region in availableRegions)
                  DropdownMenuItem<String?>(
                    value: region,
                    child: Text(
                      widget.gateway is SyntheticDashboardScreenGateway
                          ? switch (region) {
                              'region.north' => strings.dashboardNorth,
                              'region.south' => strings.dashboardSouth,
                              _ => region,
                            }
                          : region,
                    ),
                  ),
              ],
              onChanged: _busy || !canFilter
                  ? null
                  : (value) => setState(() => _selectedRegion = value),
            ),
            if (!canFilter) ...[
              const SizedBox(height: 8),
              Text(strings.dashboardInteractionUnavailable),
            ],
            if (!canExport) ...[
              const SizedBox(height: 8),
              Text(strings.dashboardExportUnavailable),
            ],
            const SizedBox(height: 8),
            Wrap(
              spacing: 12,
              runSpacing: 8,
              children: [
                FilledButton.icon(
                  onPressed: _busy || !canFilter ? null : () => _applyFilter(snapshot),
                  icon: const Icon(Icons.filter_alt_outlined),
                  label: Text(strings.dashboardApplyFilter),
                ),
                OutlinedButton.icon(
                  onPressed: _busy || !canExport ? null : () => _requestExport(snapshot),
                  icon: const Icon(Icons.download_outlined),
                  label: Text(strings.dashboardExportPage),
                ),
              ],
            ),
            if (_messageKey != null) ...[
              const SizedBox(height: 8),
              Semantics(liveRegion: true, child: Text(_localizedStatus(strings, _messageKey!))),
            ],
          ],
        ),
      ),
    );
  }

  Future<void> _applyFilter(DashboardScreenSnapshot current) async {
    final currentTable = current.tables.single;
    final modelId = current.semanticModelId;
    final modelRevision = current.semanticModelRevision;
    if (modelId == null || modelRevision == null) {
      setState(() => _messageKey = 'dashboardInteractionUnavailable');
      return;
    }
    setState(() {
      _busy = true;
      _messageKey = null;
    });
    try {
      final updated = await widget.gateway.applyRegionFilter(
        command: DashboardInteractionCommand(
          dashboardId: current.dashboardId,
          expectedDashboardRevision: current.dashboardRevision,
          widgetId: currentTable.widgetId,
          kpiId: currentTable.kpiId,
          kpiVersion: currentTable.kpiVersion,
          semanticModelId: modelId,
          semanticModelRevision: modelRevision,
          filters: _selectedRegion == null
              ? const []
              : [
                  DashboardFilterSelection(
                    dimensionId: current.filterDimensionId!,
                    valueType: current.filterValueType!,
                    operator: 'eq',
                    value: _selectedRegion!,
                  ),
                ],
          drilldown: current.drilldown,
          tableDrilldown: current.tableDrilldown,
          pageSize: current.pageSize,
          cursor: null, // Changed predicates invalidate previous query cursors.
        ),
      );
      if (!mounted) return;
      setState(() {
        _snapshot = updated;
        _messageKey = 'dashboard.filterApplied';
      });
    } catch (error) {
      if (!mounted) return;
      setState(() => _messageKey = _failureMessageKey(
            error,
            'dashboardInteractionUnavailable',
          ));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _requestExport(DashboardScreenSnapshot current) async {
    final currentTable = current.tables.single;
    setState(() {
      _busy = true;
      _messageKey = null;
    });
    try {
      await widget.gateway.requestCurrentPageExport(
        command: DashboardExportCommand(
          dashboardId: current.dashboardId,
          expectedDashboardRevision: current.dashboardRevision,
          widgetId: currentTable.widgetId,
          kpiId: currentTable.kpiId,
          kpiVersion: currentTable.kpiVersion,
          filters: current.filters,
          drilldown: current.tableDrilldown,
          pageSize: current.pageSize,
          cursor: current.cursor,
        ),
      );
      if (!mounted) return;
      setState(() => _messageKey = 'dashboard.exportRequested');
    } catch (error) {
      if (!mounted) return;
      setState(() => _messageKey = _failureMessageKey(
            error,
            'dashboardExportUnavailable',
          ));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Widget _safeError(String text) => Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Semantics(liveRegion: true, child: Text(text)),
        ),
      );

  String _failureMessageKey(Object? error, String fallback) =>
      error is DashboardGatewayException ? error.messageKey : fallback;

  String _localizedStatus(AppLocalizations strings, String key) => switch (key) {
        'dashboardLoadUnavailable' => strings.dashboardLoadUnavailable,
        'dashboardInteractionUnavailable' => strings.dashboardInteractionUnavailable,
        'dashboardExportUnavailable' => strings.dashboardExportUnavailable,
        'dashboard.filterApplied' => strings.dashboardFilterApplied,
        'dashboard.interactionUnavailable' => strings.dashboardInteractionUnavailable,
        'dashboard.exportRequested' => strings.dashboardExportRequested,
        'dashboard.exportUnavailable' => strings.dashboardExportUnavailable,
        _ => strings.dashboardUnknownLabel,
      };

  VisualizationScalarFormatter _formatScalar(
    DashboardLocaleFormatters formatters,
    VisualizationMessageResolver resolver,
  ) => (context, value) {
        if (value is num) return formatters.number(value);
        if (value is DashboardDecimalValue) return value.text;
        if (value is DashboardDateValue) return formatters.date(value.dateTime);
        if (value is DashboardDateTimeValue) return formatters.dateTime(value.dateTime);
        if (value is DateTime) return formatters.dateTime(value);
        if (value is bool) {
          final strings = AppLocalizations.of(context);
          return value ? strings.dashboardYes : strings.dashboardNo;
        }
        if (value is String && value.startsWith('dashboard.month.')) {
          return resolver(value);
        }
        return value.toString();
      };

  String _formatValue(
    DashboardLocaleFormatters formatters,
    BuildContext context,
    Object value,
  ) {
    if (value is num) return formatters.number(value);
    if (value is DateTime) return formatters.dateTime(value);
    if (value is bool) return value ? AppLocalizations.of(context).dashboardYes : AppLocalizations.of(context).dashboardNo;
    return value.toString();
  }
}
