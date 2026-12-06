import '../screens/product_dashboard_page.dart';

/// Typed v1 request mappings for the server dashboard boundary. Identity and
/// authorization context are deliberately resolved by the server session.
class DashboardV1InteractionRequest {
  const DashboardV1InteractionRequest({
    required this.dashboardId,
    required this.expectedDashboardRevision,
    required this.widgetId,
    required this.kpiId,
    required this.kpiVersion,
    required this.semanticModelId,
    required this.semanticModelRevision,
    required this.filters,
    required this.drilldown,
    required this.pageSize,
    required this.cursor,
  });

  factory DashboardV1InteractionRequest.fromCommand(
    DashboardInteractionCommand command,
  ) {
    return DashboardV1InteractionRequest(
        dashboardId: command.dashboardId,
        expectedDashboardRevision: command.expectedDashboardRevision,
        widgetId: command.widgetId,
        kpiId: command.kpiId,
        kpiVersion: command.kpiVersion,
        semanticModelId: command.semanticModelId,
        semanticModelRevision: command.semanticModelRevision,
        filters: command.filters,
        drilldown: command.tableDrilldown ?? command.drilldown,
        pageSize: command.pageSize,
        cursor: null, // Filter changes start a new query, never a prior page.
      );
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
  final int pageSize;
  final String? cursor;

  String get endpoint =>
      '/api/v1/dashboards/${Uri.encodeComponent(dashboardId)}/interactions';

  Map<String, Object?> toJson() => {
        'expected_revision': expectedDashboardRevision,
        'request': {
          'widget_id': widgetId,
          'kpi_id': kpiId,
          'kpi_version': kpiVersion,
          'semantic_model_id': semanticModelId,
          'semantic_model_revision': semanticModelRevision,
          'filters': filters.map((item) => item.toJson()).toList(growable: false),
          'drilldown': drilldown,
          'page_size': pageSize,
          'cursor': cursor,
        },
      };
}

class DashboardV1ExportRequest {
  const DashboardV1ExportRequest({
    required this.dashboardId,
    required this.expectedDashboardRevision,
    required this.widgetId,
    required this.kpiId,
    required this.kpiVersion,
    required this.filters,
    required this.drilldown,
    required this.pageSize,
    required this.cursor,
  });

  factory DashboardV1ExportRequest.fromCommand(DashboardExportCommand command) =>
      DashboardV1ExportRequest(
        dashboardId: command.dashboardId,
        expectedDashboardRevision: command.expectedDashboardRevision,
        widgetId: command.widgetId,
        kpiId: command.kpiId,
        kpiVersion: command.kpiVersion,
        filters: command.filters,
        drilldown: command.drilldown,
        pageSize: command.pageSize,
        cursor: command.cursor,
      );

  final String dashboardId;
  final int expectedDashboardRevision;
  final String widgetId;
  final String kpiId;
  final int kpiVersion;
  final List<DashboardFilterSelection> filters;
  final List<String> drilldown;
  final int pageSize;
  final String? cursor;

  String get endpoint =>
      '/api/v1/dashboards/${Uri.encodeComponent(dashboardId)}/exports';

  String get format => 'json';

  Map<String, Object?> toJson() => {
        'expected_revision': expectedDashboardRevision,
        'request': {
          'widget_id': widgetId,
          'filters': filters.map((item) => item.toJson()).toList(growable: false),
          'drilldown': drilldown,
          'page_size': pageSize,
          'cursor': cursor,
        },
      };
}

class DashboardV1VisualizationRequest {
  const DashboardV1VisualizationRequest({
    required this.dashboardId,
    required this.widgetId,
    required this.expectedDashboardRevision,
    this.filters = const [],
    this.drilldown = const [],
    this.pageSize = 100,
    this.cursor,
  });

  final String dashboardId;
  final String widgetId;
  final int expectedDashboardRevision;
  final List<DashboardFilterSelection> filters;
  final List<String> drilldown;
  final int pageSize;
  final String? cursor;

  String get endpoint =>
      '/api/v1/dashboards/${Uri.encodeComponent(dashboardId)}/visualizations';

  Map<String, String> get queryParameters => {
        'expected_revision': expectedDashboardRevision.toString(),
      };

  Map<String, Object?> toJson() => {
        'widget_id': widgetId,
        'filters': filters.map((item) => item.toJson()).toList(growable: false),
        'drilldown': drilldown,
        'page_size': pageSize,
        'cursor': cursor,
      };
}

/// Strict envelope for a server-rendered v1 visualization. `view` is retained
/// as a typed JSON object so tagged values, statuses, cursors, and per-view
/// revision claims pass through unchanged to the dedicated view mapper.
class DashboardV1VisualizationResponse {
  factory DashboardV1VisualizationResponse.fromJson(Map<String, Object?> json) {
    final response = DashboardV1VisualizationResponse._(
      dashboardId: _string(json, 'dashboard_id'),
      dashboardRevision: _positiveInt(json, 'dashboard_revision'),
      widgetId: _string(json, 'widget_id'),
      kpiId: _string(json, 'kpi_id'),
      kpiVersion: _positiveInt(json, 'kpi_version'),
      semanticModelId: _string(json, 'semantic_model_id'),
      semanticModelRevision: _positiveInt(json, 'semantic_model_revision'),
      view: _object(json, 'view'),
      provenance: _parseProvenanceList(json['provenance']),
    );
    if (response.provenance.any((item) =>
        item.modelId != response.semanticModelId ||
        item.modelRevision != response.semanticModelRevision)) {
      throw const FormatException('Visualization provenance binding is inconsistent.');
    }
    if (response.view['widget_id'] != response.widgetId ||
        response.view['kpi_id'] != response.kpiId ||
        response.view['kpi_version'] != response.kpiVersion ||
        !const {'kpi', 'chart', 'table'}.contains(
          response.view['visualization_key'],
        )) {
      throw const FormatException('Visualization view binding is inconsistent.');
    }
    return response;
  }

  const DashboardV1VisualizationResponse._({
    required this.dashboardId,
    required this.dashboardRevision,
    required this.widgetId,
    required this.kpiId,
    required this.kpiVersion,
    required this.semanticModelId,
    required this.semanticModelRevision,
    required this.view,
    required this.provenance,
  });

  final String dashboardId;
  final int dashboardRevision;
  final String widgetId;
  final String kpiId;
  final int kpiVersion;
  final String semanticModelId;
  final int semanticModelRevision;
  final Map<String, Object?> view;
  final List<DashboardV1SemanticProvenance> provenance;
}

class DashboardV1SemanticProvenance {
  DashboardV1SemanticProvenance.fromJson(Map<String, Object?> json)
      : modelId = _string(json, 'model_id'),
        modelRevision = _positiveInt(json, 'model_revision'),
        datasetId = _string(json, 'dataset_id'),
        datasetRevision = _nonNegativeInt(json, 'dataset_revision'),
        sourceId = _string(json, 'source_id'),
        sourceRevision = _positiveInt(json, 'source_revision'),
        fieldId = _string(json, 'field_id'),
        lineageIds = _stringList(json, 'lineage_ids'),
        observedAt = _optionalUtcDate(json, 'observed_at'),
        freshnessCheckedAt = _requiredUtcDate(json, 'freshness_checked_at');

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

List<DashboardV1SemanticProvenance> _parseProvenanceList(Object? value) {
  if (value is! List<Object?>) throw const FormatException('Invalid provenance list.');
  final parsed = value
      .map((item) => DashboardV1SemanticProvenance.fromJson(
            _requiredObject(item, 'provenance item'),
          ))
      .toList(growable: false);
  return List.unmodifiable(parsed);
}

Map<String, Object?> _requiredObject(Object? value, String name) {
  if (value is! Map<String, Object?>) throw FormatException('Invalid $name.');
  return value;
}

String _string(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! String || value.isEmpty) throw FormatException('Invalid $key.');
  return value;
}

int _positiveInt(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! int || value < 1) throw FormatException('Invalid $key.');
  return value;
}

int _nonNegativeInt(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! int || value < 0) throw FormatException('Invalid $key.');
  return value;
}

Map<String, Object?> _object(Map<String, Object?> json, String key) =>
    _requiredObject(json[key], key);

List<String> _stringList(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! List<Object?> || value.any((item) => item is! String)) {
    throw FormatException('Invalid $key.');
  }
  return List.unmodifiable(value.cast<String>());
}

DateTime? _optionalUtcDate(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value == null) return null;
  if (value is! String) throw FormatException('Invalid $key.');
  final parsed = DateTime.tryParse(value);
  if (parsed == null || !parsed.isUtc) throw FormatException('Invalid $key.');
  return parsed;
}

DateTime _requiredUtcDate(Map<String, Object?> json, String key) {
  final parsed = _optionalUtcDate(json, key);
  if (parsed == null) throw FormatException('Invalid $key.');
  return parsed;
}

/// Strict decoder for the existing `DashboardRecord` v1 layout envelope.
/// `revision` is kept separate from schema_version and copied without
/// normalization so stale-revision checks retain the server's exact value.
class DashboardV1LayoutRecord {
  DashboardV1LayoutRecord({required this.revision, required this.layout}) {
    if (revision < 1) throw const FormatException('Invalid dashboard revision.');
  }

  factory DashboardV1LayoutRecord.fromJson(Map<String, Object?> json) {
    final revision = json['revision'];
    final rawLayout = json['layout'];
    if (revision is! int || rawLayout is! Map<String, Object?>) {
      throw const FormatException('Invalid dashboard layout response.');
    }
    if (rawLayout['schema_version'] != 1 ||
        rawLayout['dashboard_id'] is! String ||
        rawLayout['title_key'] is! String ||
        rawLayout['grid_columns'] is! int ||
        rawLayout['tiles'] is! List<Object?>) {
      throw const FormatException('Unsupported dashboard layout v1 shape.');
    }
    final tiles = <DashboardScreenTile>[];
    for (final rawTile in rawLayout['tiles'] as List<Object?>) {
      if (rawTile is! Map<String, Object?> ||
          rawTile['tile_id'] is! String ||
          rawTile['kpi_id'] is! String ||
          rawTile['kpi_version'] is! int ||
          rawTile['visualization_key'] is! String ||
          (rawTile.containsKey('chart_category_dimension_id') &&
              rawTile['chart_category_dimension_id'] != null &&
              rawTile['chart_category_dimension_id'] is! String) ||
          (rawTile.containsKey('filter_dimension_id') &&
              rawTile['filter_dimension_id'] != null &&
              rawTile['filter_dimension_id'] is! String) ||
          (rawTile.containsKey('drilldown_dimension_ids') &&
              rawTile['drilldown_dimension_ids'] is! List<Object?>) ||
          rawTile['placement'] is! Map<String, Object?>) {
        throw const FormatException('Invalid dashboard tile.');
      }
      final placement = rawTile['placement'] as Map<String, Object?>;
      final column = placement['column'];
      final row = placement['row'];
      final columnSpan = placement['column_span'];
      final rowSpan = placement['row_span'];
      if (column is! int || row is! int || columnSpan is! int || rowSpan is! int) {
        throw const FormatException('Invalid dashboard tile placement.');
      }
      tiles.add(DashboardScreenTile(
        tileId: rawTile['tile_id'] as String,
        visualizationKey: rawTile['visualization_key'] as String,
        chartCategoryDimensionId: rawTile['chart_category_dimension_id'] as String?,
        filterDimensionId: rawTile['filter_dimension_id'] as String?,
        drilldownDimensionIds: rawTile['drilldown_dimension_ids'] is List<Object?>
            ? List<String>.unmodifiable(
                (rawTile['drilldown_dimension_ids'] as List<Object?>).map((item) {
                  if (item is! String) throw const FormatException('Invalid drilldown binding.');
                  return item;
                }),
              )
            : const [],
        kpiId: rawTile['kpi_id'] as String,
        kpiVersion: rawTile['kpi_version'] as int,
        column: column,
        row: row,
        columnSpan: columnSpan,
        rowSpan: rowSpan,
      ));
    }
    return DashboardV1LayoutRecord(
      revision: revision,
      layout: DashboardScreenLayout(
        dashboardId: rawLayout['dashboard_id'] as String,
        revision: revision,
        titleKey: rawLayout['title_key'] as String,
        gridColumns: rawLayout['grid_columns'] as int,
        tiles: tiles,
      ),
    );
  }

  final int revision;
  final DashboardScreenLayout layout;
}
