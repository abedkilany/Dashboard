import 'package:dashboard/l10n/generated/app_localizations.dart';
import 'package:dashboard/screens/dashboard_management_page.dart';
import 'package:dashboard/services/dashboard_management_gateway.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class _NoopGateway implements DashboardManagementGateway {
  @override
  Future<Map<String, Object?>> registerSource({
    required String sourceId,
    required String displayName,
    required String secretReference,
  }) async => {};

  @override
  Future<Map<String, Object?>> discoverSource({
    required String sourceId,
    String? schemaName,
    String? objectName,
  }) async => {};

  @override
  Future<Map<String, Object?>> readCatalog({
    required String sourceId,
    String? pageToken,
  }) async => {};

  @override
  Future<Map<String, Object?>> createMappingDraft({
    required String sourceId,
    required int sourceRevision,
    required String objectId,
    required String fieldId,
    required String schemaFingerprint,
    required String targetId,
    required String requestId,
  }) async => {};

  @override
  Future<Map<String, Object?>> decideMapping({
    required String mappingId,
    required int expectedRevision,
    required String expectedToken,
  }) async => {};

  @override
  Future<Map<String, Object?>> startSync({
    required String sourceId,
    required String datasetId,
  }) async => {};

  @override
  Future<Map<String, Object?>> readSync({required String syncId}) async => {};

  @override
  Future<Map<String, Object?>> saveSemanticModel({
    required String modelId,
    required Map<String, Object?> model,
  }) async => {};

  @override
  Future<Map<String, Object?>> saveKpi({
    required String kpiId,
    required int version,
    required Map<String, Object?> definition,
  }) async => {};

  @override
  Future<Map<String, Object?>> saveDashboard({
    required String dashboardId,
    required Map<String, Object?> layout,
    int? expectedRevision,
  }) async => {};
}

void main() {
  testWidgets('source setup defaults to the synthetic PostgreSQL fixture ID', (tester) async {
    await tester.pumpWidget(MaterialApp(
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: DashboardManagementPage(gateway: _NoopGateway()),
    ));

    await tester.pumpAndSettle();
    final sourceIdField = tester.widgetList<TextField>(find.byType(TextField)).first;
    expect(sourceIdField.controller?.text, 'synthetic-postgres');
  });
}
