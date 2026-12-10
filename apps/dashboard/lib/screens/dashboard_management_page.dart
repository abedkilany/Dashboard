import 'dart:convert';

import 'package:flutter/material.dart';

import '../l10n/generated/app_localizations.dart';
import '../services/dashboard_management_gateway.dart';
import 'product_dashboard_page.dart';

class DashboardManagementPage extends StatefulWidget {
  const DashboardManagementPage({required this.gateway, super.key});

  final DashboardManagementGateway gateway;

  @override
  State<DashboardManagementPage> createState() =>
      _DashboardManagementPageState();
}

class _DashboardManagementPageState extends State<DashboardManagementPage> {
  final _sourceId = TextEditingController(text: 'synthetic-postgres');
  final _sourceName = TextEditingController();
  final _secretReference = TextEditingController();
  final _schemaName = TextEditingController();
  final _objectName = TextEditingController();
  final _catalogPageToken = TextEditingController();
  final _mappingId = TextEditingController();
  final _mappingRevision = TextEditingController();
  final _decisionToken = TextEditingController();
  final _sourceRevision = TextEditingController();
  final _objectId = TextEditingController();
  final _fieldId = TextEditingController();
  final _schemaFingerprint = TextEditingController();
  final _targetId = TextEditingController();
  final _requestId = TextEditingController();
  final _datasetId = TextEditingController();
  final _syncId = TextEditingController();
  final _modelId = TextEditingController();
  final _modelJson = TextEditingController();
  final _kpiId = TextEditingController();
  final _kpiVersion = TextEditingController(text: '1');
  final _kpiJson = TextEditingController();
  final _dashboardId = TextEditingController(text: 'dashboard.default');
  final _dashboardLayoutJson = TextEditingController();
  final _expectedDashboardRevision = TextEditingController();
  Map<String, Object?>? _output;
  String? _failure;
  bool _busy = false;

  @override
  void dispose() {
    for (final controller in [
      _sourceId,
      _sourceName,
      _secretReference,
      _schemaName,
      _objectName,
      _catalogPageToken,
      _mappingId,
      _mappingRevision,
      _decisionToken,
      _sourceRevision,
      _objectId,
      _fieldId,
      _schemaFingerprint,
      _targetId,
      _requestId,
      _datasetId,
      _syncId,
      _modelId,
      _modelJson,
      _kpiId,
      _kpiVersion,
      _kpiJson,
      _dashboardId,
      _dashboardLayoutJson,
      _expectedDashboardRevision,
    ]) {
      controller.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final strings = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(strings.runtimeWorkspace)),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 920),
            child: ListView(
              padding: const EdgeInsetsDirectional.all(24),
              children: [
                Semantics(
                  header: true,
                  child: Text(strings.runtimeWorkspace,
                      style: Theme.of(context).textTheme.headlineMedium),
                ),
                const SizedBox(height: 20),
                _sourceForm(strings),
                const SizedBox(height: 12),
                _discoveryForm(strings),
                const SizedBox(height: 12),
                _mappingForm(strings),
                const SizedBox(height: 12),
                _syncForm(strings),
                const SizedBox(height: 12),
                _semanticForm(strings),
                const SizedBox(height: 12),
                _kpiForm(strings),
                const SizedBox(height: 12),
                _dashboardForm(strings),
                const SizedBox(height: 20),
                OutlinedButton.icon(
                  onPressed: () => Navigator.of(context).pop(true),
                  icon: const Icon(Icons.dashboard),
                  label: Text(strings.runtimeViewResults),
                ),
                if (_failure != null)
                  Semantics(
                    liveRegion: true,
                    child: Text(strings.runtimeOperationFailed),
                  ),
                if (_output != null) ...[
                  Text(strings.runtimeManagementOutput,
                      style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: 8),
                  SelectableText(
                    const JsonEncoder.withIndent('  ').convert(_output),
                    textDirection: TextDirection.ltr,
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _sourceForm(AppLocalizations strings) => _card(
        title: strings.runtimeRegisterSource,
        children: [
          _field(_sourceId, strings.runtimeSourceId),
          _field(_sourceName, strings.runtimeSourceName),
          _field(_secretReference, strings.runtimeSecretReference, obscure: true),
          const SizedBox(height: 12),
          _button(strings.runtimeRegisterSource, _registerSource),
        ],
      );

  Widget _discoveryForm(AppLocalizations strings) => _card(
        title: strings.runtimeDiscoverSource,
        children: [
          _field(_schemaName, strings.runtimeSchemaName),
          _field(_objectName, strings.runtimeObjectName),
          _field(_catalogPageToken, strings.runtimeCatalogPageToken),
          Wrap(
            spacing: 12,
            runSpacing: 8,
            children: [
              _button(strings.runtimeDiscoverSource, _discover),
              _button(strings.runtimeReadCatalog, _catalog),
            ],
          ),
        ],
      );

  Widget _mappingForm(AppLocalizations strings) => _card(
        title: strings.runtimeApproveMapping,
        children: [
          _field(_sourceRevision, strings.runtimeSourceRevision,
              keyboardType: TextInputType.number),
          _field(_objectId, strings.runtimeObjectId),
          _field(_fieldId, strings.runtimeFieldId),
          _field(_schemaFingerprint, strings.runtimeSchemaFingerprint),
          _field(_targetId, strings.runtimeTargetId),
          _field(_requestId, strings.runtimeRequestId),
          _button(strings.runtimeCreateMappingDraft, _createMappingDraft),
          const SizedBox(height: 12),
          _field(_mappingId, strings.runtimeMappingId),
          _field(_mappingRevision, strings.runtimeMappingRevision,
              keyboardType: TextInputType.number),
          _field(_decisionToken, strings.runtimeDecisionToken, obscure: true),
          const SizedBox(height: 12),
          _button(strings.runtimeApproveMapping, _approveMapping),
        ],
      );

  Widget _syncForm(AppLocalizations strings) => _card(
        title: strings.runtimeStartSync,
        children: [
          _field(_datasetId, strings.runtimeDatasetId),
          _field(_syncId, strings.runtimeSyncId),
          Wrap(
            spacing: 12,
            runSpacing: 8,
            children: [
              _button(strings.runtimeStartSync, _startSync),
              _button(strings.runtimeCheckSync, _checkSync),
            ],
          ),
        ],
      );

  Widget _semanticForm(AppLocalizations strings) => _card(
        title: strings.runtimeSaveModel,
        children: [
          _field(_modelId, strings.runtimeModelId),
          _field(_modelJson, strings.runtimeModelJson, multiline: true),
          _button(strings.runtimeSaveModel, _saveModel),
        ],
      );

  Widget _kpiForm(AppLocalizations strings) => _card(
        title: strings.runtimeSaveKpi,
        children: [
          _field(_kpiId, strings.runtimeKpiId),
          _field(_kpiVersion, strings.runtimeKpiVersion,
              keyboardType: TextInputType.number),
          _field(_kpiJson, strings.runtimeKpiJson, multiline: true),
          _button(strings.runtimeSaveKpi, _saveKpi),
        ],
      );

  Widget _dashboardForm(AppLocalizations strings) => _card(
        title: strings.runtimeSaveDashboard,
        children: [
          _field(_dashboardId, strings.runtimeDashboardId),
          _field(_expectedDashboardRevision, strings.runtimeExpectedRevision,
              keyboardType: TextInputType.number),
          _field(_dashboardLayoutJson, strings.runtimeDashboardLayoutJson,
              multiline: true),
          _button(strings.runtimeSaveDashboard, _saveDashboard),
        ],
      );

  Widget _card({required String title, required List<Widget> children}) => Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(title, style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 12),
              ...children,
            ],
          ),
        ),
      );

  Widget _field(
    TextEditingController controller,
    String label, {
    TextInputType? keyboardType,
    bool obscure = false,
    bool multiline = false,
  }) => Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: TextField(
          controller: controller,
          keyboardType: keyboardType,
          obscureText: obscure,
          minLines: multiline ? 3 : 1,
          maxLines: multiline ? 10 : 1,
          autocorrect: false,
          enableSuggestions: false,
          textDirection: TextDirection.ltr,
          decoration: InputDecoration(labelText: label, border: const OutlineInputBorder()),
        ),
      );

  Widget _button(String label, Future<Map<String, Object?>> Function() action) =>
      FilledButton.tonal(
        onPressed: _busy ? null : () => _run(action),
        child: _busy
            ? const SizedBox.square(
                dimension: 18,
                child: CircularProgressIndicator(strokeWidth: 2),
              )
            : Text(label),
      );

  Future<void> _run(Future<Map<String, Object?>> Function() action) async {
    setState(() {
      _busy = true;
      _failure = null;
    });
    try {
      final output = await action();
      if (mounted) setState(() => _output = output);
    } catch (_) {
      if (mounted) setState(() => _failure = 'failed');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<Map<String, Object?>> _registerSource() => widget.gateway.registerSource(
        sourceId: _sourceId.text.trim(),
        displayName: _sourceName.text.trim(),
        secretReference: _secretReference.text.trim(),
      );

  Future<Map<String, Object?>> _discover() async {
    final response = await widget.gateway.discoverSource(
      sourceId: _sourceId.text.trim(),
      schemaName: _schemaName.text.trim(),
      objectName: _objectName.text.trim(),
    );
    final revision = response['revision'];
    final nextToken = response['next_token'];
    if (revision is int) _sourceRevision.text = revision.toString();
    _catalogPageToken.text = nextToken is String ? nextToken : '';
    return response;
  }

  Future<Map<String, Object?>> _catalog() async {
    final response = await widget.gateway.readCatalog(
      sourceId: _sourceId.text.trim(),
      pageToken: _catalogPageToken.text.trim().isEmpty
          ? null
          : _catalogPageToken.text.trim(),
    );
    final nextToken = response['next_token'];
    _catalogPageToken.text = nextToken is String ? nextToken : '';
    return response;
  }

  Future<Map<String, Object?>> _approveMapping() {
    final revision = int.tryParse(_mappingRevision.text.trim());
    if (revision == null || revision < 1) {
      throw const DashboardGatewayException('runtimeManagementUnavailable');
    }
    return widget.gateway.decideMapping(
      mappingId: _mappingId.text.trim(),
      expectedRevision: revision,
      expectedToken: _decisionToken.text,
    );
  }

  Future<Map<String, Object?>> _createMappingDraft() async {
    final sourceRevision = int.tryParse(_sourceRevision.text.trim());
    if (sourceRevision == null || sourceRevision < 1) {
      throw const FormatException('Invalid source revision.');
    }
    if (_requestId.text.trim().isEmpty) {
      _requestId.text = 'mapping-${DateTime.now().toUtc().microsecondsSinceEpoch}';
    }
    final response = await widget.gateway.createMappingDraft(
      sourceId: _sourceId.text.trim(),
      sourceRevision: sourceRevision,
      objectId: _objectId.text.trim(),
      fieldId: _fieldId.text.trim(),
      schemaFingerprint: _schemaFingerprint.text.trim(),
      targetId: _targetId.text.trim(),
      requestId: _requestId.text.trim(),
    );
    final mappingId = response['mapping_id'];
    final revision = response['revision'];
    final token = response['expected_token'];
    if (mappingId is String) _mappingId.text = mappingId;
    if (revision is int) _mappingRevision.text = revision.toString();
    if (token is String) _decisionToken.text = token;
    return response;
  }

  Future<Map<String, Object?>> _startSync() async {
    final response = await widget.gateway.startSync(
      sourceId: _sourceId.text.trim(),
      datasetId: _datasetId.text.trim(),
    );
    final syncId = response['sync_id'];
    if (syncId is String) _syncId.text = syncId;
    return response;
  }

  Future<Map<String, Object?>> _checkSync() => widget.gateway.readSync(
        syncId: _syncId.text.trim(),
      );

  Map<String, Object?> _jsonObject(String value) {
    final decoded = jsonDecode(value);
    if (decoded is! Map || decoded.keys.any((key) => key is! String)) {
      throw const FormatException('Expected a JSON object.');
    }
    return Map<String, Object?>.from(decoded);
  }

  Future<Map<String, Object?>> _saveModel() => widget.gateway.saveSemanticModel(
        modelId: _modelId.text.trim(),
        model: _jsonObject(_modelJson.text),
      );

  Future<Map<String, Object?>> _saveKpi() {
    final version = int.tryParse(_kpiVersion.text.trim());
    if (version == null || version < 1) {
      throw const FormatException('Invalid KPI version.');
    }
    return widget.gateway.saveKpi(
      kpiId: _kpiId.text.trim(),
      version: version,
      definition: _jsonObject(_kpiJson.text),
    );
  }

  Future<Map<String, Object?>> _saveDashboard() {
    final revisionText = _expectedDashboardRevision.text.trim();
    final revision = revisionText.isEmpty ? null : int.tryParse(revisionText);
    if (revisionText.isNotEmpty && (revision == null || revision < 1)) {
      throw const FormatException('Invalid dashboard revision.');
    }
    return widget.gateway.saveDashboard(
      dashboardId: _dashboardId.text.trim(),
      layout: _jsonObject(_dashboardLayoutJson.text),
      expectedRevision: revision,
    );
  }
}
