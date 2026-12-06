import 'dart:typed_data';

import '../screens/product_dashboard_page.dart';
import '../widgets/dashboard_provenance.dart';
import '../widgets/dashboard_visualizations.dart';
import 'dashboard_v1_contract.dart';

/// The transport owns URL origin, cookies or authorization headers. Client
/// dashboard requests never carry tenant identifiers or credential material.
abstract interface class DashboardV1Transport {
  Future<DashboardJsonResponse> getJson(String path);

  Future<DashboardJsonResponse> postJson(
    String path, {
    required Map<String, Object?> body,
    Map<String, String> queryParameters = const {},
  });

  Future<DashboardBinaryResponse> postBinary(
    String path, {
    required Map<String, Object?> body,
    Map<String, String> queryParameters = const {},
  });
}

abstract interface class DashboardSessionPolicy {
  /// Confirms an authenticated user session is available to the transport.
  /// It must not return or expose tenant identity or credentials to the UI.
  Future<void> requireAuthenticatedSession();
}

abstract interface class DashboardSessionBoundGateway {
  DashboardSessionPolicy get sessionPolicy;
}

abstract interface class DashboardExportSink {
  Future<void> save({
    required Uint8List bytes,
    required String filename,
    required String contentType,
  });
}

class DashboardJsonResponse {
  const DashboardJsonResponse({required this.statusCode, this.body});

  final int statusCode;
  final Map<String, Object?>? body;
}

class DashboardBinaryResponse {
  const DashboardBinaryResponse({
    required this.statusCode,
    required this.bytes,
    this.headers = const {},
  });

  final int statusCode;
  final Uint8List bytes;
  final Map<String, String> headers;
}

/// HTTP adapter for the additive `/api/v1/dashboards` contract.
class DashboardV1Gateway
    implements DashboardScreenGateway, DashboardSessionBoundGateway {
  DashboardV1Gateway({
    required DashboardV1Transport transport,
    required this.sessionPolicy,
    required DashboardExportSink exportSink,
  })  : _transport = transport,
        _exportSink = exportSink;

  final DashboardV1Transport _transport;
  final DashboardExportSink _exportSink;

  @override
  final DashboardSessionPolicy sessionPolicy;

  @override
  Future<DashboardScreenSnapshot> loadDashboard({
    required String dashboardId,
  }) async {
    try {
      await sessionPolicy.requireAuthenticatedSession();
      final path = '/api/v1/dashboards/${Uri.encodeComponent(dashboardId)}';
      final response = await _transport.getJson(path);
      _requireSuccess(response.statusCode, 'dashboardLoadUnavailable');
      final record = DashboardV1LayoutRecord.fromJson(_requireBody(response.body));
      if (record.layout.dashboardId != dashboardId) {
        throw const FormatException('Dashboard response identity mismatch.');
      }
      return await _loadSnapshot(record);
    } on DashboardGatewayException {
      rethrow;
    } catch (_) {
      throw const DashboardGatewayException('dashboardLoadUnavailable');
    }
  }

  Future<DashboardScreenSnapshot> _loadSnapshot(
    DashboardV1LayoutRecord record,
  ) async {
    final kpis = <DashboardKpiWidgetData>[];
    final sourceProvenance = <DashboardScreenProvenance>[];
    DashboardChartWidgetData? chart;
    DashboardTableWidgetData? table;
    String? semanticModelId;
    int? semanticModelRevision;

    for (final tile in record.layout.tiles) {
      final request = DashboardV1VisualizationRequest(
        dashboardId: record.layout.dashboardId,
        widgetId: tile.tileId,
        expectedDashboardRevision: record.revision,
      );
      await sessionPolicy.requireAuthenticatedSession();
      final response = await _transport.postJson(
        request.endpoint,
        body: request.toJson(),
        queryParameters: request.queryParameters,
      );
      _requireSuccess(response.statusCode, 'dashboardLoadUnavailable');
      final visualization = DashboardV1VisualizationResponse.fromJson(
        _requireBody(response.body),
      );
      if (visualization.dashboardId != record.layout.dashboardId ||
          visualization.dashboardRevision != record.revision ||
          visualization.widgetId != tile.tileId ||
          visualization.kpiId != tile.kpiId ||
          visualization.kpiVersion != tile.kpiVersion) {
        throw const FormatException('Visualization revision or widget binding mismatch.');
      }
      if (semanticModelId != null &&
          (semanticModelId != visualization.semanticModelId ||
              semanticModelRevision != visualization.semanticModelRevision)) {
        throw const FormatException('Dashboard tiles use inconsistent model revisions.');
      }
      semanticModelId = visualization.semanticModelId;
      semanticModelRevision = visualization.semanticModelRevision;
      sourceProvenance.addAll(visualization.provenance.map(_screenProvenance));

      switch (tile.visualizationKey) {
        case 'kpi':
          kpis.add(_mapKpi(visualization));
          break;
        case 'chart':
          if (chart != null) throw const FormatException('Multiple charts are unsupported.');
          chart = _mapChart(visualization);
          break;
        case 'table':
          if (table != null) throw const FormatException('Multiple tables are unsupported.');
          table = _mapTable(visualization);
          break;
        default:
          throw const FormatException('Unsupported visualization type.');
      }
    }

    final resolvedChart = chart;
    final resolvedTable = table;
    final modelId = semanticModelId;
    final modelRevision = semanticModelRevision;
    if (resolvedChart == null || resolvedTable == null || modelId == null || modelRevision == null) {
      throw const FormatException('Dashboard layout is missing a required view.');
    }
    return DashboardScreenSnapshot(
      layout: record.layout,
      semanticModelId: modelId,
      semanticModelRevision: modelRevision,
      regions: const [],
      kpis: List.unmodifiable(kpis),
      chart: resolvedChart,
      table: resolvedTable,
      exportProvenance: _exportProvenance(record, resolvedTable, modelId, modelRevision),
      sourceProvenance: sourceProvenance,
    );
  }

  @override
  Future<DashboardScreenSnapshot> applyRegionFilter({
    required DashboardInteractionCommand command,
  }) async {
    if (command.region != null) {
      throw const DashboardGatewayException('dashboardInteractionUnavailable');
    }
    try {
      final request = DashboardV1InteractionRequest.fromCommand(command);
      await sessionPolicy.requireAuthenticatedSession();
      final response = await _transport.postJson(request.endpoint, body: request.toJson());
      _requireSuccess(response.statusCode, 'dashboardInteractionUnavailable');
      final result = _requireBody(response.body);
      if (result['widget_id'] != command.widgetId ||
          result['kpi_id'] != command.kpiId ||
          result['kpi_version'] != command.kpiVersion ||
          result['semantic_model_id'] != command.semanticModelId ||
          result['semantic_model_revision'] != command.semanticModelRevision) {
        throw const FormatException('Interaction result binding mismatch.');
      }
      final updated = await loadDashboard(dashboardId: command.dashboardId);
      if (updated.dashboardRevision != command.expectedDashboardRevision) {
        throw const DashboardGatewayException('dashboardInteractionUnavailable', statusCode: 409);
      }
      return updated;
    } on DashboardGatewayException {
      rethrow;
    } catch (_) {
      throw const DashboardGatewayException('dashboardInteractionUnavailable');
    }
  }

  @override
  Future<void> requestCurrentPageExport({
    required DashboardExportCommand command,
  }) async {
    try {
      final request = DashboardV1ExportRequest.fromCommand(command);
      await sessionPolicy.requireAuthenticatedSession();
      final response = await _transport.postBinary(
        request.endpoint,
        body: request.toJson(),
        queryParameters: {'format': request.format},
      );
      _requireSuccess(response.statusCode, 'dashboardExportUnavailable');
      if (response.bytes.length > 10 * 1024 * 1024) {
        throw const DashboardGatewayException('dashboardExportUnavailable');
      }
      await _exportSink.save(
        bytes: response.bytes,
        filename: _filename(_header(response.headers, 'content-disposition')),
        contentType: _contentType(_header(response.headers, 'content-type')),
      );
    } on DashboardGatewayException {
      rethrow;
    } catch (_) {
      throw const DashboardGatewayException('dashboardExportUnavailable');
    }
  }
}

DashboardKpiWidgetData _mapKpi(DashboardV1VisualizationResponse response) {
  final view = response.view;
  final result = _object(view, 'result');
  if (result['kpi_id'] != response.kpiId ||
      result['kpi_version'] != response.kpiVersion) {
    throw const FormatException('KPI result revision binding is inconsistent.');
  }
  final state = _string(result, 'state');
  final freshness = _string(result, 'freshness');
  if (!const {'current', 'stale', 'unknown', 'unavailable'}.contains(freshness)) {
    throw const FormatException('Unknown KPI freshness state.');
  }
  if ((state == 'unavailable') != (freshness == 'unavailable')) {
    throw const FormatException('KPI availability state is inconsistent.');
  }
  final resultProvenance = _object(result, 'provenance');
  final boundResultProvenance = DashboardV1SemanticProvenance.fromJson(resultProvenance);
  if (!response.provenance.any((item) => _sameProvenance(item, boundResultProvenance))) {
    throw const FormatException('KPI provenance binding is inconsistent.');
  }
  final value = result['value'];
  final visualState = freshness == 'stale' ? 'stale' : state;
  final cell = DashboardVisualizationCell(
    state: _valueState(visualState),
    value: value == null ? null : _scalar(value),
    observedAt: _date(resultProvenance['observed_at']),
  );
  return DashboardKpiWidgetData(
    widgetId: response.widgetId,
    kpiId: response.kpiId,
    kpiVersion: response.kpiVersion,
    labelKey: _string(view, 'label_key'),
    result: cell,
    freshnessKey: 'visualization.state.${freshness == 'stale' ? 'stale' : state}',
    provenance: _visualProvenance(response.provenance, resultProvenance),
  );
}

DashboardChartWidgetData _mapChart(DashboardV1VisualizationResponse response) {
  final view = response.view;
  final points = _list(view, 'points').map((item) {
    final point = _map(item, 'chart point');
    return DashboardChartPoint(
      rowId: _string(point, 'row_id'),
      category: _mapCell(_object(point, 'category')),
      value: _mapCell(_object(point, 'value')),
    );
  }).toList(growable: false);
  final provenance = _visualProvenance(response.provenance, view);
  return DashboardChartWidgetData(
    widgetId: response.widgetId,
    kpiId: response.kpiId,
    kpiVersion: response.kpiVersion,
    labelKey: _string(view, 'label_key'),
    categoryLabelKey: _string(view, 'category_label_key'),
    valueLabelKey: _string(view, 'value_label_key'),
    style: switch (_string(view, 'style')) {
      'bar' => DashboardChartStyle.bar,
      'line' => DashboardChartStyle.line,
      _ => throw const FormatException('Unsupported chart style.'),
    },
    status: _resultStatus(_string(view, 'status')),
    points: List.unmodifiable(points),
    issues: List.unmodifiable(_stringList(view, 'issues')),
    nextCursor: _nullableString(view['next_cursor']),
    provenance: provenance,
  );
}

DashboardTableWidgetData _mapTable(DashboardV1VisualizationResponse response) {
  final view = response.view;
  final columns = _list(view, 'columns').map((item) {
    final column = _map(item, 'table column');
    return DashboardTableColumn(
      fieldId: _string(column, 'field_id'),
      labelKey: _string(column, 'label_key'),
    );
  }).toList(growable: false);
  final rows = _list(view, 'rows').map((item) {
    final row = _map(item, 'table row');
    return DashboardTableRow(
      rowId: _string(row, 'row_id'),
      cells: List.unmodifiable(
        _list(row, 'cells').map((cell) => _mapCell(_map(cell, 'table cell'))),
      ),
    );
  }).toList(growable: false);
  return DashboardTableWidgetData(
    widgetId: response.widgetId,
    kpiId: response.kpiId,
    kpiVersion: response.kpiVersion,
    labelKey: _string(view, 'label_key'),
    status: _resultStatus(_string(view, 'status')),
    columns: List.unmodifiable(columns),
    rows: List.unmodifiable(rows),
    issues: List.unmodifiable(_stringList(view, 'issues')),
    nextCursor: _nullableString(view['next_cursor']),
    provenance: _visualProvenance(response.provenance, view),
  );
}

DashboardVisualizationCell _mapCell(Map<String, Object?> json) {
  final state = _string(json, 'state');
  final value = json['value'];
  return DashboardVisualizationCell(
    state: _valueState(state),
    value: value == null ? null : _scalar(value),
    issueKey: _nullableString(json['issue']),
    observedAt: _date(json['observed_at']),
  );
}

DashboardVisualizationProvenance _visualProvenance(
  List<DashboardV1SemanticProvenance> provenance,
  Map<String, Object?> view,
) {
  final datasetId = _nullableString(view['dataset_id']);
  final sourceId = _nullableString(view['source_id']);
  final datasetRevision = _nullableInt(view['dataset_revision']);
  final sourceRevision = _nullableInt(view['source_revision'], minimum: 1);
  for (final item in provenance) {
    if ((datasetId != null && item.datasetId != datasetId) ||
        (sourceId != null && item.sourceId != sourceId) ||
        (datasetRevision != null && item.datasetRevision != datasetRevision) ||
        (sourceRevision != null && item.sourceRevision != sourceRevision)) {
      throw const FormatException('View provenance binding is inconsistent.');
    }
  }
  return DashboardVisualizationProvenance(
    datasetId: datasetId,
    datasetRevision: datasetRevision,
    sourceId: sourceId,
    sourceRevision: sourceRevision,
    asOf: _date(view['as_of'] ?? view['observed_at']),
    lineageIds: List.unmodifiable(provenance.expand((item) => item.lineageIds).toSet()),
  );
}

DashboardScreenProvenance _screenProvenance(
  DashboardV1SemanticProvenance item,
) =>
    DashboardScreenProvenance(
      modelId: item.modelId,
      modelRevision: item.modelRevision,
      datasetId: item.datasetId,
      datasetRevision: item.datasetRevision,
      sourceId: item.sourceId,
      sourceRevision: item.sourceRevision,
      fieldId: item.fieldId,
      lineageIds: item.lineageIds,
      observedAt: item.observedAt,
      freshnessCheckedAt: item.freshnessCheckedAt,
    );

bool _sameProvenance(
  DashboardV1SemanticProvenance left,
  DashboardV1SemanticProvenance right,
) =>
    left.modelId == right.modelId &&
    left.modelRevision == right.modelRevision &&
    left.datasetId == right.datasetId &&
    left.datasetRevision == right.datasetRevision &&
    left.sourceId == right.sourceId &&
    left.sourceRevision == right.sourceRevision &&
    left.fieldId == right.fieldId &&
    left.lineageIds.join('\u0000') == right.lineageIds.join('\u0000') &&
    left.observedAt == right.observedAt &&
    left.freshnessCheckedAt == right.freshnessCheckedAt;

DashboardExportProvenance? _exportProvenance(
  DashboardV1LayoutRecord record,
  DashboardTableWidgetData table,
  String modelId,
  int modelRevision,
) {
  final provenance = table.provenance;
  final datasetId = provenance.datasetId;
  final datasetRevision = provenance.datasetRevision;
  final sourceId = provenance.sourceId;
  final sourceRevision = provenance.sourceRevision;
  if (datasetId == null ||
      datasetRevision == null ||
      sourceId == null ||
      sourceRevision == null ||
      provenance.lineageIds.isEmpty ||
      provenance.lineageIds.length > 256) {
    return null;
  }
  return DashboardExportProvenance(
    dashboardRevision: record.revision,
    kpiId: table.kpiId,
    kpiVersion: table.kpiVersion,
    modelId: modelId,
    modelRevision: modelRevision,
    datasetId: datasetId,
    datasetRevision: datasetRevision,
    sourceId: sourceId,
    sourceRevision: sourceRevision,
    asOf: provenance.asOf,
    lineageIds: provenance.lineageIds,
    resultStatus: _statusText(table.status),
    hasMore: table.nextCursor != null,
  );
}

Object _scalar(Object value) {
  if (value is! Map<String, Object?>) {
    throw const FormatException('Scalar value must use the tagged wire format.');
  }
  return dashboardScalarFromWire(value);
}

VisualizationValueState _valueState(String value) => switch (value) {
      'value' => VisualizationValueState.value,
      'missing' => VisualizationValueState.missing,
      'null' => VisualizationValueState.nullValue,
      'invalid' => VisualizationValueState.invalid,
      'stale' => VisualizationValueState.stale,
      'unavailable' => VisualizationValueState.unavailable,
      'unsupported' => VisualizationValueState.unsupported,
      _ => throw const FormatException('Unknown visualization value state.'),
    };

VisualizationResultStatus _resultStatus(String value) => switch (value) {
      'complete' => VisualizationResultStatus.complete,
      'partial' => VisualizationResultStatus.partial,
      'unavailable' => VisualizationResultStatus.unavailable,
      _ => throw const FormatException('Unknown visualization result status.'),
    };

String _statusText(VisualizationResultStatus value) => switch (value) {
      VisualizationResultStatus.complete => 'complete',
      VisualizationResultStatus.partial => 'partial',
      VisualizationResultStatus.unavailable => 'unavailable',
    };

Map<String, Object?> _requireBody(Map<String, Object?>? body) {
  if (body == null) throw const FormatException('Response body is missing.');
  return body;
}

Map<String, Object?> _object(Map<String, Object?> object, String key) =>
    _map(object[key], key);

Map<String, Object?> _map(Object? value, String description) {
  if (value is! Map<String, Object?>) throw FormatException('Invalid $description.');
  return value;
}

String _string(Map<String, Object?> object, String key) {
  final value = object[key];
  if (value is! String || value.isEmpty) throw FormatException('Invalid $key.');
  return value;
}

String? _nullableString(Object? value) {
  if (value == null) return null;
  if (value is! String) throw const FormatException('Invalid text field.');
  return value;
}

int? _nullableInt(Object? value, {int minimum = 0}) {
  if (value == null) return null;
  if (value is! int || value < minimum) {
    throw const FormatException('Invalid revision field.');
  }
  return value;
}

List<Object?> _list(Map<String, Object?> object, String key) {
  final value = object[key];
  if (value is! List<Object?>) throw FormatException('Invalid $key.');
  return value;
}

List<String> _stringList(Map<String, Object?> object, String key) {
  final items = _list(object, key);
  if (items.any((item) => item is! String)) throw FormatException('Invalid $key.');
  return List.unmodifiable(items.cast<String>());
}

DateTime? _date(Object? value) {
  if (value == null) return null;
  if (value is! String) throw const FormatException('Invalid timestamp.');
  final parsed = DateTime.tryParse(value);
  if (parsed == null || !parsed.isUtc) throw const FormatException('Invalid timestamp.');
  return parsed;
}

String _filename(String? header) {
  if (header == null) return 'dashboard-export.bin';
  final match = RegExp(r'filename="?([^";]+)').firstMatch(header);
  if (match == null) return 'dashboard-export.bin';
  final raw = match.group(1)!.split(RegExp(r'[/\\]')).last;
  final safe = raw.replaceAll(RegExp(r'[^A-Za-z0-9._-]'), '_');
  return safe.isEmpty || safe == '.' || safe == '..' ? 'dashboard-export.bin' : safe;
}

String? _header(Map<String, String> headers, String name) {
  for (final entry in headers.entries) {
    if (entry.key.toLowerCase() == name) return entry.value;
  }
  return null;
}

String _contentType(String? header) {
  final value = header?.split(';').first.trim().toLowerCase();
  return const {'text/csv', 'application/json'}.contains(value)
      ? value!
      : 'application/octet-stream';
}

void _requireSuccess(int statusCode, String messageKey) {
  if (statusCode < 200 || statusCode >= 300) {
    throw DashboardGatewayException(messageKey, statusCode: statusCode);
  }
}
