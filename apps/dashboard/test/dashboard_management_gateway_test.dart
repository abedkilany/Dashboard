import 'dart:typed_data';

import 'package:dashboard/services/dashboard_management_gateway.dart';
import 'package:dashboard/services/dashboard_v1_gateway.dart';
import 'package:flutter_test/flutter_test.dart';

class _Policy implements DashboardSessionPolicy {
  int checks = 0;

  @override
  Future<void> requireAuthenticatedSession() async => checks++;
}

class _Transport implements DashboardV1Transport {
  final requests = <({String method, String path, Map<String, Object?> body})>[];

  DashboardJsonResponse _response() => const DashboardJsonResponse(
        statusCode: 200,
        body: {'state': 'accepted'},
      );

  @override
  Future<DashboardJsonResponse> getJson(String path) async {
    requests.add((method: 'GET', path: path, body: const {}));
    return _response();
  }

  @override
  Future<DashboardJsonResponse> postJson(
    String path, {
    required Map<String, Object?> body,
    Map<String, String> queryParameters = const {},
  }) async {
    requests.add((method: 'POST', path: path, body: body));
    return _response();
  }

  @override
  Future<DashboardJsonResponse> putJson(
    String path, {
    required Map<String, Object?> body,
  }) async {
    requests.add((method: 'PUT', path: path, body: body));
    return _response();
  }

  @override
  Future<DashboardBinaryResponse> postBinary(
    String path, {
    required Map<String, Object?> body,
    Map<String, String> queryParameters = const {},
  }) async =>
      DashboardBinaryResponse(statusCode: 200, bytes: Uint8List(0));
}

void main() {
  test('management calls use confirmed routes and never send tenant selectors', () async {
    final transport = _Transport();
    final policy = _Policy();
    final gateway = DashboardV1ManagementGateway(
      transport: transport,
      sessionPolicy: policy,
    );

    await gateway.registerSource(
      sourceId: 'synthetic-source',
      displayName: 'Synthetic source',
      secretReference: 'secret://pilot/source-1',
    );
    await gateway.discoverSource(
      sourceId: 'synthetic-source',
      schemaName: 'public',
      objectName: 'orders',
    );
    await gateway.readCatalog(sourceId: 'synthetic-source', pageToken: 'next/+');
    await gateway.createMappingDraft(
      sourceId: 'synthetic-source',
      sourceRevision: 2,
      objectId: 'cat2_object',
      fieldId: 'fld1_field',
      schemaFingerprint: 'fp2_schema',
      targetId: 'measure.orders',
      requestId: 'mapping-request-1',
    );
    await gateway.decideMapping(
      mappingId: 'mapping.orders',
      expectedRevision: 3,
      expectedToken: 'decision-token',
    );
    await gateway.startSync(sourceId: 'synthetic-source', datasetId: 'orders');
    await gateway.readSync(syncId: 'sync-1');

    expect(transport.requests.map((item) => item.path), [
      '/api/v1/sources',
      '/api/v1/sources/synthetic-source/discover',
      '/api/v1/sources/synthetic-source/catalog?page_token=next%2F%2B',
      '/api/v1/mappings',
      '/api/v1/mappings/mapping.orders/decision',
      '/api/v1/sources/synthetic-source/sync',
      '/api/v1/sync/sync-1',
    ]);
    expect(transport.requests.first.body, {
      'source_id': 'synthetic-source',
      'display_name': 'Synthetic source',
      'engine': 'postgresql',
      'secret_ref': 'secret://pilot/source-1',
      'read_only': true,
    });
    expect(transport.requests[3].body, {
      'source_id': 'synthetic-source',
      'source_revision': 2,
      'object_id': 'cat2_object',
      'field_id': 'fld1_field',
      'schema_fingerprint': 'fp2_schema',
      'target_id': 'measure.orders',
      'request_id': 'mapping-request-1',
    });
    expect(transport.requests[4].body, {
      'approved': true,
      'expected_revision': 3,
      'expected_token': 'decision-token',
    });
    expect(transport.requests.every((request) => !request.body.containsKey('tenant_id')), isTrue);
    expect(policy.checks, 7);
  });

  test('semantic definitions and dashboard layouts use revisioned PUT contracts', () async {
    final transport = _Transport();
    final gateway = DashboardV1ManagementGateway(
      transport: transport,
      sessionPolicy: _Policy(),
    );
    await gateway.saveSemanticModel(modelId: 'model.sales', model: {'model_id': 'model.sales'});
    await gateway.saveKpi(kpiId: 'kpi.orders', version: 1, definition: {'kpi_id': 'kpi.orders'});
    await gateway.saveDashboard(
      dashboardId: 'dashboard.default',
      layout: {'dashboard_id': 'dashboard.default'},
    );

    expect(transport.requests.map((item) => item.path), [
      '/api/v1/semantic/models/model.sales',
      '/api/v1/kpis/kpi.orders/versions/1',
      '/api/v1/dashboards/dashboard.default',
    ]);
    expect(transport.requests.map((item) => item.method), everyElement('PUT'));
    expect(transport.requests.last.body['expected_revision'], isNull);
  });
}
