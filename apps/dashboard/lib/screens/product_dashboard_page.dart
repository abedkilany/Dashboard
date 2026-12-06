import 'package:flutter/material.dart';

import '../l10n/dashboard_message_resolver.dart';
import '../l10n/generated/app_localizations.dart';
import '../widgets/dashboard_accessibility.dart';
import '../widgets/dashboard_provenance.dart';
import '../widgets/dashboard_visualizations.dart';

/// Client boundary for the approved dashboard API/service composition.
///
/// Implementations resolve the trusted session and current authorization on
/// the server. Commands intentionally contain no tenant ID, export field grant,
/// query text, or caller-asserted result provenance.
abstract interface class DashboardScreenGateway {
  Future<DashboardScreenSnapshot> loadDashboard({
    required String dashboardId,
  });

  Future<DashboardScreenSnapshot> applyRegionFilter({
    required DashboardInteractionCommand command,
  });

  Future<void> requestCurrentPageExport({
    required DashboardExportCommand command,
  });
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
    required this.region,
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
  final String? region;
  final int pageSize;
  final String? cursor;
}

class DashboardExportCommand {
  const DashboardExportCommand({
    required this.dashboardId,
    required this.expectedDashboardRevision,
    required this.widgetId,
    required this.kpiId,
    required this.kpiVersion,
  });

  final String dashboardId;
  final int expectedDashboardRevision;
  final String widgetId;
  final String kpiId;
  final int kpiVersion;
}

class DashboardScreenTile {
  const DashboardScreenTile({
    required this.tileId,
    required this.visualizationKey,
    required this.column,
    required this.row,
    required this.columnSpan,
    required this.rowSpan,
  });

  final String tileId;
  final String visualizationKey;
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
    if (revision < 1 || gridColumns < 1 || gridColumns > 24 || tiles.isEmpty || tiles.length > 100) {
      throw ArgumentError('Dashboard layout is outside its allowed bounds.');
    }
    if (tiles.map((tile) => tile.tileId).toSet().length != tiles.length) {
      throw ArgumentError('Dashboard layout requires stable unique widget identifiers.');
    }
    for (final tile in tiles) {
      if (!{'kpi', 'chart', 'table'}.contains(tile.visualizationKey) ||
          tile.column < 0 ||
          tile.row < 0 ||
          tile.columnSpan < 1 ||
          tile.rowSpan < 1 ||
          tile.column + tile.columnSpan > gridColumns) {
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

/// A read-only presentation snapshot returned by the authorized service port.
/// Identity and provenance fields are output claims; the server gateway must
/// bind them to the trusted result context before constructing this object.
class DashboardScreenSnapshot {
  DashboardScreenSnapshot({
    required this.layout,
    required this.semanticModelId,
    required this.semanticModelRevision,
    required this.regions,
    required this.kpis,
    required this.chart,
    required this.table,
    required this.exportProvenance,
  }) {
    final views = <String, String>{
      for (final kpi in kpis) kpi.widgetId: 'kpi',
      chart.widgetId: 'chart',
      table.widgetId: 'table',
    };
    if (views.length != kpis.length + 2 ||
        layout.tiles.length != views.length ||
        layout.tiles.any((tile) => views[tile.tileId] != tile.visualizationKey)) {
      throw ArgumentError('Dashboard layout and rendered widgets do not match.');
    }
    if (kpis.any((kpi) => kpi.kpiId.isEmpty || kpi.kpiVersion < 1) ||
        chart.kpiVersion < 1 ||
        table.kpiVersion < 1 ||
        exportProvenance.dashboardRevision != layout.revision ||
        exportProvenance.kpiId != table.kpiId ||
        exportProvenance.kpiVersion != table.kpiVersion ||
        exportProvenance.modelId != semanticModelId ||
        exportProvenance.modelRevision != semanticModelRevision) {
      throw ArgumentError('Dashboard snapshot identity does not match its layout.');
    }
  }

  final DashboardScreenLayout layout;
  String get dashboardId => layout.dashboardId;
  int get dashboardRevision => layout.revision;
  final String semanticModelId;
  final int semanticModelRevision;
  final List<String> regions;
  final List<DashboardKpiWidgetData> kpis;
  final DashboardChartWidgetData chart;
  final DashboardTableWidgetData table;
  final DashboardExportProvenance exportProvenance;
}

/// A deterministic, synthetic-only gateway used by the app shell and specs.
/// Production composition injects a server-backed gateway implementing the
/// same port; this fixture never reads a database or live source.
class SyntheticDashboardScreenGateway implements DashboardScreenGateway {
  static const dashboardId = 'dashboard.sample';
  static const _modelId = 'model.sample';
  static const _regions = <String>['region.north', 'region.south'];
  static const _regionCounts = <String, int>{
    'region.north': 12,
    'region.south': 8,
  };

  @override
  Future<DashboardScreenSnapshot> loadDashboard({required String dashboardId}) async {
    if (dashboardId != SyntheticDashboardScreenGateway.dashboardId) {
      throw StateError('Dashboard unavailable.');
    }
    return _snapshot(region: null);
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
        (command.region != null && !_regions.contains(command.region))) {
      throw StateError('Dashboard interaction unavailable.');
    }
    return _snapshot(region: command.region);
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

  static DashboardScreenSnapshot _snapshot({required String? region}) {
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
        DashboardTableColumn(fieldId: 'field.region', labelKey: 'dashboard.region'),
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
          cells: const [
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
          DashboardScreenTile(tileId: 'tile.orders-chart', visualizationKey: 'chart', column: 0, row: 1, columnSpan: 2, rowSpan: 1),
          DashboardScreenTile(tileId: 'tile.orders-table', visualizationKey: 'table', column: 0, row: 2, columnSpan: 2, rowSpan: 1),
        ],
      ),
      semanticModelId: _modelId,
      semanticModelRevision: 2,
      regions: List.unmodifiable(_regions),
      kpis: List.unmodifiable([kpi, average]),
      chart: chart,
      table: table,
      exportProvenance: tableProvenance,
    );
  }
}

class ProductDashboardPage extends StatefulWidget {
  const ProductDashboardPage({
    required this.gateway,
    this.dashboardId = SyntheticDashboardScreenGateway.dashboardId,
    super.key,
  });

  final DashboardScreenGateway gateway;
  final String dashboardId;

  @override
  State<ProductDashboardPage> createState() => _ProductDashboardPageState();
}

class _ProductDashboardPageState extends State<ProductDashboardPage> {
  late Future<DashboardScreenSnapshot> _snapshotFuture;
  DashboardScreenSnapshot? _snapshot;
  String? _selectedRegion;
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
      appBar: AppBar(title: Text(strings.appTitle)),
      body: SafeArea(
        child: FutureBuilder<DashboardScreenSnapshot>(
          future: _snapshotFuture,
          builder: (context, state) {
            if (state.hasError) return _safeError(strings.dashboardLoadUnavailable);
            if (!state.hasData) {
              return const Center(child: CircularProgressIndicator());
            }
            _snapshot ??= state.data;
            return _buildDashboard(
              context,
              strings,
              resolver,
              formatters,
              _snapshot!,
            );
          },
        ),
      ),
    );
  }

  Widget _buildDashboard(
    BuildContext context,
    AppLocalizations strings,
    VisualizationMessageResolver resolveMessage,
    DashboardLocaleFormatters formatters,
    DashboardScreenSnapshot snapshot,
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
                  Text(strings.dashboardSampleNotice),
                  const SizedBox(height: 20),
                  _buildFilters(strings, snapshot),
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
                            _formatScalar(formatters, resolver),
                          ),
                        ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  DashboardProvenanceWidget(
                    data: snapshot.exportProvenance,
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
            data: snapshot.chart,
            resolveMessage: resolveMessage,
            formatScalar: formatScalar,
          ),
        'table' => DashboardTableWidget(
            data: snapshot.table,
            resolveMessage: resolveMessage,
            formatScalar: formatScalar,
          ),
        _ => const SizedBox.shrink(),
      };

  Widget _buildFilters(AppLocalizations strings, DashboardScreenSnapshot snapshot) {
    return Card(
      child: Padding(
        padding: const EdgeInsetsDirectional.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(strings.dashboardFilterHeading, style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            DropdownButtonFormField<String?>(
              value: _selectedRegion,
              decoration: InputDecoration(labelText: strings.dashboardRegion),
              items: [
                DropdownMenuItem<String?>(value: null, child: Text(strings.dashboardAllRegions)),
                for (final region in snapshot.regions)
                  DropdownMenuItem<String?>(
                    value: region,
                    child: Text(region == 'region.north' ? strings.dashboardNorth : strings.dashboardSouth),
                  ),
              ],
              onChanged: _busy ? null : (value) => setState(() => _selectedRegion = value),
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 12,
              runSpacing: 8,
              children: [
                FilledButton.icon(
                  onPressed: _busy ? null : () => _applyFilter(snapshot),
                  icon: const Icon(Icons.filter_alt_outlined),
                  label: Text(strings.dashboardApplyFilter),
                ),
                OutlinedButton.icon(
                  onPressed: _busy ? null : () => _requestExport(snapshot),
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
    setState(() {
      _busy = true;
      _messageKey = null;
    });
    try {
      final updated = await widget.gateway.applyRegionFilter(
        command: DashboardInteractionCommand(
          dashboardId: current.dashboardId,
          expectedDashboardRevision: current.dashboardRevision,
          widgetId: current.table.widgetId,
          kpiId: current.table.kpiId,
          kpiVersion: current.table.kpiVersion,
          semanticModelId: current.semanticModelId,
          semanticModelRevision: current.semanticModelRevision,
          region: _selectedRegion,
          pageSize: 100,
        ),
      );
      if (!mounted) return;
      setState(() {
        _snapshot = updated;
        _messageKey = 'dashboard.filterApplied';
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _messageKey = 'dashboard.interactionUnavailable');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _requestExport(DashboardScreenSnapshot current) async {
    setState(() {
      _busy = true;
      _messageKey = null;
    });
    try {
      await widget.gateway.requestCurrentPageExport(
        command: DashboardExportCommand(
          dashboardId: current.dashboardId,
          expectedDashboardRevision: current.dashboardRevision,
          widgetId: current.table.widgetId,
          kpiId: current.table.kpiId,
          kpiVersion: current.table.kpiVersion,
        ),
      );
      if (!mounted) return;
      setState(() => _messageKey = 'dashboard.exportRequested');
    } catch (_) {
      if (!mounted) return;
      setState(() => _messageKey = 'dashboard.exportUnavailable');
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

  String _localizedStatus(AppLocalizations strings, String key) => switch (key) {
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
