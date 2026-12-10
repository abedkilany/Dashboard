import 'dart:convert';

import '../screens/product_dashboard_page.dart';
import 'dashboard_v1_gateway.dart';

abstract interface class DashboardManagementGateway {
  Future<Map<String, Object?>> registerSource({
    required String sourceId,
    required String displayName,
    required String secretReference,
  });

  Future<Map<String, Object?>> discoverSource({
    required String sourceId,
    String? schemaName,
    String? objectName,
  });

  Future<Map<String, Object?>> readCatalog({
    required String sourceId,
    String? pageToken,
  });

  Future<Map<String, Object?>> decideMapping({
    required String mappingId,
    required int expectedRevision,
    required String expectedToken,
  });

  Future<Map<String, Object?>> createMappingDraft({
    required String sourceId,
    required int sourceRevision,
    required String objectId,
    required String fieldId,
    required String schemaFingerprint,
    required String targetId,
    required String requestId,
  });

  Future<Map<String, Object?>> startSync({
    required String sourceId,
    required String datasetId,
  });

  Future<Map<String, Object?>> readSync({required String syncId});

  Future<Map<String, Object?>> saveSemanticModel({
    required String modelId,
    required Map<String, Object?> model,
  });

  Future<Map<String, Object?>> saveKpi({
    required String kpiId,
    required int version,
    required Map<String, Object?> definition,
  });

  Future<Map<String, Object?>> saveDashboard({
    required String dashboardId,
    required Map<String, Object?> layout,
    int? expectedRevision,
  });
}

/// Authenticated client for the source discovery and sync control plane.
/// Request maps contain source handles and opaque secret references only.
class DashboardV1ManagementGateway implements DashboardManagementGateway {
  const DashboardV1ManagementGateway({
    required DashboardV1Transport transport,
    required DashboardSessionPolicy sessionPolicy,
  })  : _transport = transport,
        _sessionPolicy = sessionPolicy;

  final DashboardV1Transport _transport;
  final DashboardSessionPolicy _sessionPolicy;

  @override
  Future<Map<String, Object?>> registerSource({
    required String sourceId,
    required String displayName,
    required String secretReference,
  }) =>
      _send(
        () => _transport.postJson(
          '/api/v1/sources',
          body: {
            'source_id': sourceId,
            'display_name': displayName,
            'engine': 'postgresql',
            'secret_ref': secretReference,
            'read_only': true,
          },
        ),
      );

  @override
  Future<Map<String, Object?>> discoverSource({
    required String sourceId,
    String? schemaName,
    String? objectName,
  }) {
    final request = <String, Object?>{};
    if (schemaName?.trim().isNotEmpty == true) request['schema_name'] = schemaName!.trim();
    if (objectName?.trim().isNotEmpty == true) request['object_name'] = objectName!.trim();
    return _send(
      () => _transport.postJson(
        '/api/v1/sources/${Uri.encodeComponent(sourceId)}/discover',
        body: request,
      ),
    );
  }

  @override
  Future<Map<String, Object?>> readCatalog({
    required String sourceId,
    String? pageToken,
  }) {
    final path = '/api/v1/sources/${Uri.encodeComponent(sourceId)}/catalog';
    final endpoint = pageToken == null
        ? path
        : '$path?page_token=${Uri.encodeQueryComponent(pageToken)}';
    return _send(() => _transport.getJson(endpoint));
  }

  @override
  Future<Map<String, Object?>> decideMapping({
    required String mappingId,
    required int expectedRevision,
    required String expectedToken,
  }) =>
      _send(
        () => _transport.putJson(
          '/api/v1/mappings/${Uri.encodeComponent(mappingId)}/decision',
          body: {
            'approved': true,
            'expected_revision': expectedRevision,
            'expected_token': expectedToken,
          },
        ),
      );

  @override
  Future<Map<String, Object?>> createMappingDraft({
    required String sourceId,
    required int sourceRevision,
    required String objectId,
    required String fieldId,
    required String schemaFingerprint,
    required String targetId,
    required String requestId,
  }) =>
      _send(
        () => _transport.postJson(
          '/api/v1/mappings',
          body: {
            'source_id': sourceId,
            'source_revision': sourceRevision,
            'object_id': objectId,
            'field_id': fieldId,
            'schema_fingerprint': schemaFingerprint,
            'target_id': targetId,
            'request_id': requestId,
          },
        ),
      );

  @override
  Future<Map<String, Object?>> startSync({
    required String sourceId,
    required String datasetId,
  }) =>
      _send(
        () => _transport.postJson(
          '/api/v1/sources/${Uri.encodeComponent(sourceId)}/sync',
          body: {'dataset_id': datasetId},
        ),
      );

  @override
  Future<Map<String, Object?>> readSync({required String syncId}) =>
      _send(() => _transport.getJson('/api/v1/sync/${Uri.encodeComponent(syncId)}'));

  @override
  Future<Map<String, Object?>> saveSemanticModel({
    required String modelId,
    required Map<String, Object?> model,
  }) =>
      _send(() => _transport.putJson(
            '/api/v1/semantic/models/${Uri.encodeComponent(modelId)}',
            body: model,
          ));

  @override
  Future<Map<String, Object?>> saveKpi({
    required String kpiId,
    required int version,
    required Map<String, Object?> definition,
  }) =>
      _send(() => _transport.putJson(
            '/api/v1/kpis/${Uri.encodeComponent(kpiId)}/versions/$version',
            body: definition,
          ));

  @override
  Future<Map<String, Object?>> saveDashboard({
    required String dashboardId,
    required Map<String, Object?> layout,
    int? expectedRevision,
  }) =>
      _send(() => _transport.putJson(
            '/api/v1/dashboards/${Uri.encodeComponent(dashboardId)}',
            body: {
              'layout': layout,
              'expected_revision': expectedRevision,
            },
          ));

  Future<Map<String, Object?>> _send(
    Future<DashboardJsonResponse> Function() request,
  ) async {
    await _sessionPolicy.requireAuthenticatedSession();
    try {
      final response = await request();
      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw const DashboardGatewayException('runtimeManagementUnavailable');
      }
      final body = response.body;
      if (body == null) return const {};
      // Round trip to an immutable JSON-compatible map for UI display only.
      return Map<String, Object?>.from(jsonDecode(jsonEncode(body)) as Map);
    } on DashboardGatewayException {
      rethrow;
    } catch (_) {
      throw const DashboardGatewayException('runtimeManagementUnavailable');
    }
  }
}
