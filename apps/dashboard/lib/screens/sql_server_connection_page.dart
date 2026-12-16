import 'dart:math';
import 'dart:typed_data';

import 'package:flutter/foundation.dart' show defaultTargetPlatform, TargetPlatform;
import 'package:flutter/material.dart';
import 'package:file_selector/file_selector.dart';

import '../l10n/generated/app_localizations.dart';
import '../services/credential_vault.dart';
import '../services/certificate_trust_store.dart';
import '../services/local_dashboard_database.dart';
import '../services/sql_server_connection_profile.dart';
import '../services/sql_server_connector.dart';

class SqlServerConnectionPage extends StatefulWidget {
  const SqlServerConnectionPage({
    required this.database,
    required this.connector,
    required this.credentialVault,
    this.certificateTrustStore,
    super.key,
  });

  final LocalDashboardDatabase database;
  final SqlServerConnector connector;
  final CredentialVault credentialVault;
  final CertificateTrustStore? certificateTrustStore;

  @override
  State<SqlServerConnectionPage> createState() =>
      _SqlServerConnectionPageState();
}

class _SqlServerConnectionPageState extends State<SqlServerConnectionPage> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _hostController = TextEditingController();
  final _portController = TextEditingController(text: '1433');
  final _databaseController = TextEditingController(text: 'master');
  final _usernameController = TextEditingController();
  final _passwordController = TextEditingController();
  final _certificateHostController = TextEditingController();
  final _timeoutController = TextEditingController(text: '12');
  bool _advancedSettingsExpanded = false;
  static final _defaultCertificateTrustStore = CertificateTrustStore();
  CertificateTrustStore get _certificateTrustStore =>
      widget.certificateTrustStore ?? _defaultCertificateTrustStore;
  TrustedCertificateMetadata? _trustedCertificate;
  String? _trustCertificateId;
  String? _trustCertificateFingerprint;
  bool _trustConsentForCurrentBinding = false;
  bool _trustServerCertificate = false;
  List<String> _catalogs = const [];
  List<String> _selectedCatalogs = const [];
  String? _activeCatalog;
  List<SqlServerConnectionProfile> _profiles = const [];
  List<SqlServerTableReference> _tables = const [];
  List<SqlServerColumnReference> _columns = const [];
  List<Map<String, Object?>> _previewRows = const [];
  String? _selectedProfileId;
  String? _selectedStatus;
  SqlServerConnectionProfile? _activeProfile;
  SqlServerTableReference? _selectedTable;
  final Set<String> _selectedColumns = {};
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _loadProfiles();
  }

  @override
  void dispose() {
    _nameController.dispose();
    _hostController.dispose();
    _portController.dispose();
    _databaseController.dispose();
    _usernameController.dispose();
    _passwordController.dispose();
    _certificateHostController.dispose();
    _timeoutController.dispose();
    super.dispose();
  }

  Future<void> _loadProfiles() async {
    try {
      final profiles = await widget.database.loadSqlServerProfiles();
      if (!mounted) return;
      setState(() => _profiles = profiles);
    } catch (error) {
      if (!mounted) return;
      setState(() => _selectedStatus = 'connectionFailed');
    }
  }

  void _selectSavedProfile(String? id) {
    SqlServerConnectionProfile? profile;
    for (final candidate in _profiles) {
      if (candidate.id == id) {
        profile = candidate;
        break;
      }
    }
    setState(() {
      _selectedProfileId = id;
      _activeProfile = null;
      _catalogs = const [];
      _selectedCatalogs = const [];
      _activeCatalog = null;
      _tables = const [];
      _columns = const [];
      _previewRows = const [];
      _selectedTable = null;
      _selectedColumns.clear();
      _selectedStatus = null;
      if (profile == null) {
        _nameController.clear();
        _hostController.clear();
        _portController.text = '1433';
        _databaseController.text = 'master';
        _usernameController.clear();
        _certificateHostController.clear();
        _timeoutController.text = '12';
      } else {
        _nameController.text = profile.name;
        _hostController.text = profile.host;
        _portController.text = profile.port.toString();
        _databaseController.text = profile.database;
        _usernameController.text = profile.username;
        _certificateHostController.text = profile.certificateHostName ?? '';
        _timeoutController.text = profile.connectTimeoutSeconds.toString();
      }
      _passwordController.clear();
      _trustServerCertificate = profile?.trustServerCertificate ?? false;
      _trustCertificateId = profile?.trustCertificateId;
      _trustCertificateFingerprint = profile?.trustCertificateFingerprint;
      _trustConsentForCurrentBinding = profile?.trustCertificateConfirmed ?? false;
      _trustedCertificate = null;
    });
    if (profile?.trustCertificateId case final certificateId?) {
      _loadTrustedCertificate(certificateId, profile!.trustCertificateFingerprint);
    }
  }

  Future<void> _loadTrustedCertificate(String id, String? fingerprint) async {
    try {
      await _certificateTrustStore.resolvePath(
        id,
        expectedFingerprintSha256: fingerprint,
      );
      final metadata = await _certificateTrustStore.metadataFor(id);
      if (mounted && _trustCertificateId == id &&
          _trustCertificateFingerprint == fingerprint) {
        setState(() => _trustedCertificate = metadata);
      }
    } catch (_) {
      if (mounted && _trustCertificateId == id &&
          _trustCertificateFingerprint == fingerprint) {
        setState(() {
          _trustedCertificate = null;
          _trustConsentForCurrentBinding = false;
          _selectedStatus = 'certificateTrustUnavailable';
        });
      }
    }
  }

  Future<void> _importCertificate() async {
    if (_busy) return;
    if (defaultTargetPlatform != TargetPlatform.windows) {
      if (mounted) setState(() => _selectedStatus = 'certificateUnavailable');
      return;
    }
    setState(() => _busy = true);
    try {
      final file = await openFile(acceptedTypeGroups: [
        XTypeGroup(label: AppLocalizations.of(context).sqlServerPemFileType,
            extensions: const ['pem', 'crt', 'cer']),
      ]);
      if (file == null || !mounted) return;
      final length = await file.length();
      if (length <= 0 || length > CertificateTrustStore.maximumPemBytes) {
        throw const FormatException('certificateSizeInvalid');
      }
      final bytes = BytesBuilder(copy: false);
      await for (final chunk in file.openRead()) {
        if (bytes.length + chunk.length > CertificateTrustStore.maximumPemBytes) {
          throw const FormatException('certificateSizeInvalid');
        }
        bytes.add(chunk);
      }
      if (!mounted) return;
      final metadata = await _certificateTrustStore.importPemBytes(bytes.takeBytes());
      if (!mounted) return;
      setState(() {
        _trustedCertificate = metadata;
        _trustServerCertificate = false;
        _trustCertificateId = metadata.id;
        _trustCertificateFingerprint = metadata.fingerprintSha256;
        _trustConsentForCurrentBinding = false;
        _passwordController.clear();
        _selectedStatus = null;
      });
    } catch (_) {
      if (mounted) setState(() => _selectedStatus = 'certificateImportFailed');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _resetCertificate() {
    if (_busy) return;
    setState(() {
      _trustedCertificate = null;
      _trustCertificateId = null;
      _trustCertificateFingerprint = null;
      _trustConsentForCurrentBinding = false;
      _passwordController.clear();
      _activeProfile = null;
      _tables = const [];
      _columns = const [];
      _selectedTable = null;
      _selectedColumns.clear();
      _previewRows = const [];
      _selectedStatus = 'certificateReset';
    });
  }

  String _newProfileId() {
    final random = Random.secure();
    final suffix = List.generate(24, (_) => random.nextInt(16).toRadixString(16))
        .join();
    return 'p_$suffix';
  }

  Future<void> _testAndSave() async {
    if (_busy || !_formKey.currentState!.validate()) return;
    setState(() => _busy = true);
    try {
      await _testAndSaveLocked();
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _testAndSaveLocked() async {
    final strings = AppLocalizations.of(context);
    var profile = SqlServerConnectionProfile(
      id: _selectedProfileId ?? _newProfileId(),
      name: _nameController.text.trim(),
      host: _hostController.text.trim(),
      port: int.parse(_portController.text.trim()),
      database: _databaseController.text.trim().isEmpty ? 'master' : _databaseController.text.trim(),
      username: _usernameController.text.trim(),
      connectTimeoutSeconds: int.parse(_timeoutController.text.trim()),
      certificateHostName: _certificateHostController.text.trim().isEmpty
          ? null
          : _certificateHostController.text.trim(),
      trustCertificateId: _trustCertificateId,
      trustCertificateFingerprint: _trustCertificateFingerprint,
      trustCertificateConfirmed: _trustConsentForCurrentBinding,
      trustServerCertificate: _trustServerCertificate,
    );
    final validationError = profile.validationErrorCode();
    if (validationError != null) {
      setState(() => _selectedStatus = 'connectionFailed');
      return;
    }

    final newPassword = _passwordController.text;
    // A stored credential must never be silently sent to a changed endpoint.
    final original = _profiles.where((item) => item.id == profile.id).firstOrNull;
    bool bindingCurrent = false;
    try {
      bindingCurrent = original != null &&
          original.securityFingerprint == profile.securityFingerprint &&
          await widget.database.hasCurrentSqlServerSecurityBinding(original);
    } catch (_) {
      if (mounted) setState(() => _selectedStatus = 'profileSaveFailed');
      return;
    }
    if (!mounted) return;
    final needsConsent = profile.trustCertificateId != null &&
        (!_trustConsentForCurrentBinding || !bindingCurrent ||
            original?.trustCertificateConfirmed != true);
    if (newPassword.isEmpty && (!bindingCurrent || needsConsent)) {
      setState(() => _selectedStatus = 'passwordNeeded');
      return;
    }
    if (profile.trustServerCertificate && (!bindingCurrent || original?.trustServerCertificate != true)) {
      final approved = await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          title: Text(strings.sqlServerCompatibilityTitle),
          content: Text('${strings.sqlServerCompatibilityWarning}\n\n${profile.host}:${profile.port}'),
          actions: [
            TextButton(onPressed: () => Navigator.pop(context, false), child: Text(strings.localCancel)),
            FilledButton(onPressed: () => Navigator.pop(context, true), child: Text(strings.sqlServerCompatibilityConfirm)),
          ],
        ),
      );
      if (approved != true || !mounted) return;
    }
    if (needsConsent) {
      final metadata = _trustedCertificate;
      if (metadata == null) {
        setState(() => _selectedStatus = 'certificateUnavailable');
        return;
      }
      try {
        await _certificateTrustStore.resolvePath(
          metadata.id,
          expectedFingerprintSha256: profile.trustCertificateFingerprint,
        );
        final latest = await _certificateTrustStore.metadataFor(metadata.id);
        if (!mounted) return;
        if (latest.fingerprintSha256 != metadata.fingerprintSha256 ||
            latest.notAfter != metadata.notAfter) {
          setState(() => _selectedStatus = 'certificateTrustUnavailable');
          return;
        }
      } catch (_) {
        if (mounted) setState(() => _selectedStatus = 'certificateTrustUnavailable');
        return;
      }
      if (!mounted) return;
      final consent = await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          title: Text(strings.sqlServerTrustCertificateTitle),
          content: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(strings.sqlServerTrustCertificateBody),
            const SizedBox(height: 8),
            SelectableText('${metadata.subject}\nSHA-256: ${metadata.fingerprintSha256}\n${metadata.notBefore} – ${metadata.notAfter}\n${profile.host}:${profile.port} / ${profile.database} / ${profile.username}', textDirection: TextDirection.ltr),
          ]),
          actions: [
            TextButton(onPressed: () => Navigator.pop(context, false), child: Text(strings.localCancel)),
            FilledButton(onPressed: () => Navigator.pop(context, true), child: Text(strings.sqlServerTrustCertificateConfirm)),
          ],
        ),
      );
      if (consent != true || !mounted) return;
      profile = SqlServerConnectionProfile(
        id: profile.id, name: profile.name, host: profile.host,
        port: profile.port, database: profile.database, username: profile.username,
        connectTimeoutSeconds: profile.connectTimeoutSeconds,
        certificateHostName: profile.certificateHostName,
        trustCertificateId: profile.trustCertificateId,
        trustCertificateFingerprint: profile.trustCertificateFingerprint,
        trustCertificateConfirmed: true,
      );
    }
    setState(() {
      _busy = true;
      _selectedStatus = null;
      _activeProfile = null;
      _catalogs = const [];
      _selectedCatalogs = const [];
      _activeCatalog = null;
      _tables = const [];
      _columns = const [];
      _selectedTable = null;
      _selectedColumns.clear();
      _previewRows = const [];
    });
    CredentialVaultSnapshot? previousCredentialSnapshot;
    var changedPassword = false;
    var profileCommitted = false;
    var failureStage = 'credentialUnavailable';
    try {
      if (newPassword.isNotEmpty) {
        previousCredentialSnapshot = await widget.credentialVault.captureSnapshot(
          profileId: profile.id,
        );
        changedPassword = true;
        await widget.credentialVault.savePassword(
          profileId: profile.id,
          securityFingerprint: profile.securityFingerprint,
          password: newPassword,
        );
      }
      failureStage = 'connectionFailed';
      await widget.connector.testConnection(profile);
      failureStage = 'profileSaveFailed';
      await widget.database.saveSqlServerProfile(profile);
      profileCommitted = true;
      if (!mounted) return;
      _passwordController.clear();
      await _loadProfiles();
      if (!mounted) return;
      setState(() {
        _selectedProfileId = profile.id;
        _trustConsentForCurrentBinding = profile.trustCertificateConfirmed;
        _activeProfile = profile;
        _selectedStatus = profile.trustServerCertificate ? 'connectedUnverified' : 'connected';
      });
      await _discoverDatabases(profile);
    } catch (error) {
      if (changedPassword && !profileCommitted) {
        try {
          if (previousCredentialSnapshot != null) {
            await widget.credentialVault.restoreSnapshot(
              profileId: profile.id,
              snapshot: previousCredentialSnapshot,
            );
          }
        } catch (_) {
          // Keep the user-facing failure generic; never report credential data.
        }
      }
      if (mounted) {
        setState(() => _selectedStatus = error is SqlServerConnectorException
            ? _safeConnectionStatus(error.code)
            : failureStage);
      }
    }
  }

  Future<void> _runDiscovery(Future<void> Function() operation) async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _selectedStatus = null;
      _previewRows = const [];
    });
    try {
      await operation();
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _discoverDatabases(SqlServerConnectionProfile profile) async {
    try {
      final catalogs = await widget.connector.discoverDatabases(profile);
      final saved = await widget.database.loadSelectedCatalogs(profile.id);
      if (!mounted) return;
      final selected = catalogs.where(saved.contains).toList();
      if (selected.isEmpty && profile.database.toLowerCase() != 'master' &&
          catalogs.contains(profile.database)) {
        selected.add(profile.database);
      }
      setState(() {
        _catalogs = catalogs;
        _selectedCatalogs = selected;
        _activeCatalog = selected.isEmpty ? null : selected.first;
        _tables = const [];
        _columns = const [];
        _selectedTable = null;
        _selectedColumns.clear();
        _previewRows = const [];
      });
      if (_activeCatalog != null) await _discoverTables(profile);
    } catch (error) {
      if (mounted) setState(() => _selectedStatus = error is SqlServerConnectorException
          ? _safeConnectionStatus(error.code) : 'catalogLoadFailed');
    }
  }

  Future<void> _selectCatalogs(SqlServerConnectionProfile profile) async {
    if (_busy) return;
    final strings = AppLocalizations.of(context);
    final selected = _selectedCatalogs.toSet();
    final result = await showDialog<List<String>>(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, update) => AlertDialog(
          title: Text(strings.sqlServerChooseDatabases),
          content: SizedBox(
            width: 480,
            height: 420,
            child: ListView.builder(
              itemCount: _catalogs.length,
              itemBuilder: (context, index) {
                final catalog = _catalogs[index];
                return CheckboxListTile(
                  dense: true,
                  title: Text(catalog),
                  value: selected.contains(catalog),
                  onChanged: (checked) => update(() {
                    if (checked == true) {
                      selected.add(catalog);
                    } else {
                      selected.remove(catalog);
                    }
                  }),
                );
              },
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(context), child: Text(strings.localCancel)),
            FilledButton(
              onPressed: selected.isEmpty ? null : () => Navigator.pop(context, _catalogs.where(selected.contains).toList()),
              child: Text(strings.sqlServerApplyDatabases),
            ),
          ],
        ),
      ),
    );
    if (result == null || !mounted) return;
    await _runDiscovery(() async {
      try {
        await widget.database.saveSelectedCatalogs(profile.id, result);
        if (!mounted) return;
        setState(() {
          _selectedCatalogs = result;
          if (!result.contains(_activeCatalog)) _activeCatalog = result.first;
        });
        await _discoverTables(profile);
      } catch (_) {
        if (mounted) setState(() => _selectedStatus = 'profileSaveFailed');
      }
    });
  }

  Future<void> _discoverTables(SqlServerConnectionProfile profile) async {
    final catalog = _activeCatalog;
    if (!mounted || catalog == null) return;
    setState(() {
      _tables = const [];
      _selectedTable = null;
      _columns = const [];
      _selectedColumns.clear();
      _previewRows = const [];
    });
    try {
      final tables = await widget.connector.discoverTables(profile, catalog: catalog);
      if (!mounted) return;
      setState(() {
        _tables = tables;
        _selectedTable = tables.isEmpty ? null : tables.first;
        _columns = const [];
        _selectedColumns.clear();
        _previewRows = const [];
      });
      final table = _selectedTable;
      if (table != null) await _discoverColumns(profile, table);
    } catch (error) {
      if (mounted) setState(() => _selectedStatus = error is SqlServerConnectorException
          ? _safeConnectionStatus(error.code) : 'tableLoadFailed');
    }
  }

  Future<void> _discoverColumns(
    SqlServerConnectionProfile profile,
    SqlServerTableReference table,
  ) async {
    if (!mounted) return;
    setState(() {
      _selectedTable = table;
      _columns = const [];
      _selectedColumns.clear();
      _previewRows = const [];
    });
    try {
      final columns = await widget.connector.discoverColumns(profile, table, catalog: _activeCatalog);
      if (!mounted) return;
      setState(() {
        _selectedTable = table;
        _columns = columns;
        _selectedColumns
          ..clear()
          ..addAll(columns.take(8).map((column) => column.name));
        _previewRows = const [];
      });
    } catch (error) {
      if (mounted) setState(() => _selectedStatus = error is SqlServerConnectorException
          ? _safeConnectionStatus(error.code) : 'tableLoadFailed');
    }
  }

  Future<void> _readPreview() async {
    final profile = _activeProfile;
    final table = _selectedTable;
    if (profile == null || table == null || _selectedColumns.isEmpty) return;
    setState(() {
      _busy = true;
      _selectedStatus = null;
      _previewRows = const [];
    });
    try {
      final rows = await widget.connector.readPreview(
        profile,
        table: table,
        columns: _selectedColumns.toList(growable: false),
        rowLimit: 100,
        catalog: _activeCatalog,
      );
      if (mounted) {
        setState(() {
          _previewRows = rows;
          _selectedStatus = 'previewLoaded';
        });
      }
    } catch (error) {
      if (mounted) setState(() => _selectedStatus = error is SqlServerConnectorException
          ? _safeConnectionStatus(error.code) : 'previewLoadFailed');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _forgetProfile() async {
    final id = _selectedProfileId;
    if (id == null || _busy) return;
    final certificateId = _profiles
        .where((profile) => profile.id == id)
        .map((profile) => profile.trustCertificateId)
        .firstOrNull;
    final strings = AppLocalizations.of(context);
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(strings.sqlServerForgetConfirmationTitle),
        content: Text(strings.sqlServerForgetConfirmationBody),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: Text(strings.localCancel),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: Text(strings.sqlServerDeleteProfile),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() => _busy = true);
    try {
      // Forget removes every credential envelope for this ID, including
      // legacy or mismatched bindings that are intentionally unreadable.
      await widget.credentialVault.deletePassword(profileId: id);
      await widget.database.deleteSqlServerProfile(id);
      await _loadProfiles();
      if (certificateId != null &&
          !_profiles.any((profile) => profile.trustCertificateId == certificateId)) {
        await _certificateTrustStore.delete(certificateId);
      }
      if (mounted) _selectSavedProfile(null);
      if (mounted) {
        setState(() => _selectedStatus = 'profileDeleted');
      }
    } catch (_) {
      if (mounted) setState(() => _selectedStatus = 'connectionFailed');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  String _safeConnectionStatus(String code) => switch (code) {
        'credentialMissing' => 'passwordNeeded',
        'catalogLimitExceeded' => 'catalogLimitExceeded',
        'networkFailed' => 'networkFailed',
        'connectionTimeout' => 'connectionTimeout',
        'tlsFailed' => 'tlsFailed',
        'nativeTlsUnavailable' => 'nativeTlsUnavailable',
        'loginRejected' => 'loginRejected',
        'databaseUnavailable' => 'databaseUnavailable',
        'permissionDenied' => 'permissionDenied',
        'queryTimeout' => 'queryTimeout',
        'queryFailed' => 'queryFailed',
        'connectionCheckFailed' => 'connectionCheckFailed',
        'credentialUnavailable' => 'credentialUnavailable',
        'profileSaveFailed' => 'profileSaveFailed',
        'certificateTrustUnavailable' => 'certificateTrustUnavailable',
        'certificateTrustConfirmationRequired' => 'certificateTrustConfirmationRequired',
        'certificateFingerprintMissing' => 'certificateTrustUnavailable',
        'certificateFingerprintInvalid' => 'certificateTrustUnavailable',
        _ => 'connectionFailed',
      };

  String _statusText(AppLocalizations strings) => switch (_selectedStatus) {
        'networkFailed' => strings.sqlServerNetworkFailed,
        'connectionTimeout' => strings.sqlServerConnectionTimeout,
        'tlsFailed' => strings.sqlServerTlsFailed,
        'nativeTlsUnavailable' => strings.sqlServerNativeTlsUnavailable,
        'loginRejected' => strings.sqlServerLoginRejected,
        'databaseUnavailable' => strings.sqlServerDatabaseUnavailable,
        'permissionDenied' => strings.sqlServerPermissionDenied,
        'queryTimeout' => strings.sqlServerQueryTimeout,
        'queryFailed' => strings.sqlServerQueryFailed,
        'connectionCheckFailed' => strings.sqlServerConnectionCheckFailed,
        'credentialUnavailable' => strings.sqlServerCredentialUnavailable,
        'profileSaveFailed' => strings.sqlServerProfileSaveFailed,
        'connected' => strings.sqlServerTestPassed,
        'connectedUnverified' => strings.sqlServerCompatibilityConnected,
        'catalogLoadFailed' => strings.sqlServerCatalogLoadFailed,
        'catalogLimitExceeded' => strings.sqlServerCatalogLimitExceeded,
        'connectionFailed' => strings.sqlServerTestFailed,
        'passwordNeeded' => strings.sqlServerPasswordNeeded,
        'tableLoadFailed' => strings.sqlServerTableLoadFailed,
        'previewLoadFailed' => strings.sqlServerPreviewLoadFailed,
        'profileDeleted' => strings.sqlServerProfileDeleted,
        'certificateImportFailed' => strings.sqlServerCertificateImportFailed,
        'certificateTrustUnavailable' => strings.sqlServerCertificateTrustUnavailable,
        'certificateTrustConfirmationRequired' => strings.sqlServerCertificateConsentRequired,
        'certificateReset' => strings.sqlServerCertificateResetNote,
        'certificateUnavailable' => strings.sqlServerCustomCaUnavailable,
        'previewLoaded' => strings.visualizationStatusComplete,
        _ => '',
      };

  @override
  Widget build(BuildContext context) {
    final strings = AppLocalizations.of(context);
    final activeProfile = _activeProfile;
    return Scaffold(
      appBar: AppBar(title: Text(strings.sqlServerSetupHeading)),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 840),
            child: ListView(
              padding: const EdgeInsetsDirectional.all(24),
              children: [
                Text(strings.sqlServerConnectionBody),
                const SizedBox(height: 16),
                if (_profiles.isNotEmpty) ...[
                  DropdownButtonFormField<String>(
                    key: ValueKey(_selectedProfileId),
                    initialValue: _selectedProfileId,
                    decoration: InputDecoration(
                      labelText: strings.sqlServerSavedProfiles,
                    ),
                    items: [
                      DropdownMenuItem<String>(
                        value: null,
                        child: Text(strings.localConfigureConnection),
                      ),
                      for (final profile in _profiles)
                        DropdownMenuItem<String>(
                          value: profile.id,
                          child: Text(profile.name),
                        ),
                    ],
                    onChanged: _busy ? null : _selectSavedProfile,
                  ),
                  const SizedBox(height: 12),
                ],
                Form(
                  key: _formKey,
                  child: Column(
                    children: [
                      _textField(_nameController, strings.sqlServerProfileName),
                      _textField(
                        _hostController,
                        strings.sqlServerHost,
                        textDirection: TextDirection.ltr,
                        keyboardType: TextInputType.url,
                      ),
                      _textField(
                        _portController,
                        strings.sqlServerPort,
                        keyboardType: TextInputType.number,
                        validator: (value) {
                          final port = int.tryParse(value?.trim() ?? '');
                          return port == null || port < 1 || port > 65535
                              ? strings.sqlServerTestFailed
                              : null;
                        },
                      ),
                      _textField(
                        _usernameController,
                        strings.sqlServerUsername,
                        textDirection: TextDirection.ltr,
                      ),
                      _textField(
                        _passwordController,
                        strings.sqlServerPassword,
                        obscureText: true,
                        textDirection: TextDirection.ltr,
                        validator: (value) => value == null ||
                                (value.isEmpty && _selectedProfileId == null)
                            ? strings.sqlServerPasswordNeeded
                            : null,
                      ),
                      if (defaultTargetPlatform == TargetPlatform.windows)
                        CheckboxListTile(
                          contentPadding: EdgeInsets.zero,
                          title: Text(strings.sqlServerCompatibilityMode),
                          subtitle: Text(strings.sqlServerCompatibilitySubtitle),
                          value: _trustServerCertificate,
                          onChanged: _busy ? null : (checked) => setState(() {
                            _trustServerCertificate = checked == true;
                            _activeProfile = null;
                            _catalogs = const [];
                            _selectedCatalogs = const [];
                            _activeCatalog = null;
                            if (_trustServerCertificate) {
                              _trustCertificateId = null;
                              _trustCertificateFingerprint = null;
                              _trustedCertificate = null;
                              _trustConsentForCurrentBinding = false;
                              _certificateHostController.clear();
                            }
                          }),
                        ),
                      ExpansionTile(
                        initiallyExpanded: _advancedSettingsExpanded,
                        onExpansionChanged: (expanded) =>
                            _advancedSettingsExpanded = expanded,
                        title: Text(strings.sqlServerAdvancedSettings),
                        children: [
                          _textField(_databaseController, strings.sqlServerInitialDatabase,
                              validator: (value) => null),
                          Align(
                            alignment: AlignmentDirectional.centerStart,
                            child: Padding(
                              padding: const EdgeInsetsDirectional.only(
                                bottom: 12,
                              ),
                              child: Text(strings.sqlServerTlsRequired),
                            ),
                          ),
                          Align(
                            alignment: AlignmentDirectional.centerStart,
                            child: Padding(
                              padding: const EdgeInsetsDirectional.only(
                                bottom: 12,
                              ),
                              child: Text(defaultTargetPlatform == TargetPlatform.windows
                                  ? strings.sqlServerCustomCaAvailableNote
                                  : strings.sqlServerCustomCaUnavailable),
                            ),
                          ),
                          Align(
                            alignment: AlignmentDirectional.centerStart,
                            child: OutlinedButton.icon(
                              onPressed: _busy || _trustServerCertificate || defaultTargetPlatform != TargetPlatform.windows ? null : _importCertificate,
                              icon: const Icon(Icons.file_open_outlined),
                              label: Text(strings.sqlServerImportCertificate),
                            ),
                          ),
                          if (_trustCertificateId != null)
                            Align(
                              alignment: AlignmentDirectional.centerStart,
                              child: TextButton(
                                onPressed: _busy ? null : _resetCertificate,
                                child: Text(strings.sqlServerResetCertificate),
                              ),
                            ),
                          if (_trustedCertificate != null)
                            SelectableText(
                              '${_trustedCertificate!.subject}\nSHA-256: ${_trustedCertificate!.fingerprintSha256}\n${_trustedCertificate!.notBefore} – ${_trustedCertificate!.notAfter}',
                              textDirection: TextDirection.ltr,
                            ),
                          if (!_trustServerCertificate) _textField(
                            _certificateHostController,
                            strings.sqlServerCertificateHostName,
                            textDirection: TextDirection.ltr,
                            validator: (value) {
                              final host = value?.trim() ?? '';
                              return host.isNotEmpty &&
                                      (host.length > 253 ||
                                          RegExp(r'[\s/\\@]').hasMatch(host))
                                  ? strings.sqlServerTestFailed
                                  : null;
                            },
                          ),
                          _textField(
                            _timeoutController,
                            strings.sqlServerConnectTimeout,
                            keyboardType: TextInputType.number,
                            validator: (value) {
                              final timeout = int.tryParse(value?.trim() ?? '');
                              return timeout == null ||
                                      timeout < 1 ||
                                      timeout > 60
                                  ? strings.sqlServerTimeoutRange
                                  : null;
                            },
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 12),
                Align(
                  alignment: AlignmentDirectional.centerStart,
                  child: FilledButton.icon(
                    onPressed: _busy ? null : _testAndSave,
                    icon: _busy
                        ? const SizedBox.square(
                            dimension: 18,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.security_outlined),
                    label: Text(strings.sqlServerSaveConnect),
                  ),
                ),
                if (_selectedProfileId != null) ...[
                  const SizedBox(height: 8),
                  Align(
                    alignment: AlignmentDirectional.centerStart,
                    child: TextButton.icon(
                      onPressed: _busy ? null : _forgetProfile,
                      icon: const Icon(Icons.delete_outline),
                      label: Text(strings.sqlServerDeleteProfile),
                    ),
                  ),
                ],
                if (_selectedStatus != null) ...[
                  const SizedBox(height: 12),
                  Semantics(
                    liveRegion: true,
                    child: Text(_statusText(strings)),
                  ),
                ],
                if (activeProfile != null) ...[
                  const Divider(height: 32),
                  if (activeProfile.trustServerCertificate)
                    Text(strings.sqlServerCompatibilityConnected, style: TextStyle(color: Theme.of(context).colorScheme.error)),
                  Text('${strings.sqlServerAvailableDatabases}: ${_catalogs.length}',
                      style: Theme.of(context).textTheme.titleMedium),
                  Wrap(spacing: 12, runSpacing: 8, children: [
                    OutlinedButton.icon(
                      onPressed: _busy ? null : () => _runDiscovery(() => _discoverDatabases(activeProfile)),
                      icon: const Icon(Icons.refresh),
                      label: Text(strings.sqlServerRefreshDatabases),
                    ),
                    FilledButton.icon(
                      onPressed: _busy || _catalogs.isEmpty ? null : () => _selectCatalogs(activeProfile),
                      icon: const Icon(Icons.checklist),
                      label: Text(strings.sqlServerChooseDatabases),
                    ),
                  ]),
                  if (_selectedCatalogs.isNotEmpty) ...[
                    const SizedBox(height: 12),
                    Wrap(spacing: 6, runSpacing: 4, children: [
                      for (final catalog in _selectedCatalogs) Chip(label: Text(catalog)),
                    ]),
                    DropdownButtonFormField<String>(
                      key: ValueKey('catalog-$_activeCatalog'),
                      initialValue: _activeCatalog,
                      isExpanded: true,
                      decoration: InputDecoration(labelText: strings.sqlServerActiveDatabase),
                      items: [for (final catalog in _selectedCatalogs) DropdownMenuItem(value: catalog, child: Text(catalog))],
                      onChanged: _busy ? null : (catalog) {
                        if (catalog == null) return;
                        setState(() => _activeCatalog = catalog);
                        _runDiscovery(() => _discoverTables(activeProfile));
                      },
                    ),
                  ],
                  if (_activeCatalog != null) ...[
                  const SizedBox(height: 12),
                  Align(
                    alignment: AlignmentDirectional.centerStart,
                    child: OutlinedButton.icon(
                      onPressed: _busy ? null : () => _runDiscovery(() => _discoverTables(activeProfile)),
                      icon: const Icon(Icons.manage_search_outlined),
                      label: Text('${strings.sqlServerDiscoverTables} (${_tables.length})'),
                    ),
                  ),
                  if (_tables.isEmpty)
                    Padding(
                      padding: const EdgeInsets.only(top: 12),
                      child: Text(strings.sqlServerNoTables),
                    )
                  else ...[
                    const SizedBox(height: 12),
                    DropdownButtonFormField<SqlServerTableReference>(
                      key: ValueKey(_selectedTable),
                      initialValue: _selectedTable,
                      isExpanded: true,
                      decoration: InputDecoration(
                        labelText: strings.sqlServerSelectTable,
                      ),
                      items: [
                        for (final table in _tables)
                          DropdownMenuItem(
                            value: table,
                            child: Text('${table.schema}.${table.name}'),
                          ),
                      ],
                      onChanged: _busy
                          ? null
                          : (table) {
                              if (table != null) {
                                _runDiscovery(() => _discoverColumns(activeProfile, table));
                              }
                            },
                    ),
                    if (_columns.isNotEmpty) ...[
                      const SizedBox(height: 12),
                      Text(
                        strings.sqlServerSelectColumns,
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      for (final column in _columns)
                        CheckboxListTile(
                          dense: true,
                          contentPadding: EdgeInsets.zero,
                          title: Text(column.name),
                          value: _selectedColumns.contains(column.name),
                          onChanged: _busy
                              ? null
                              : (selected) => setState(() {
                                    if (selected == true &&
                                        _selectedColumns.length < 16) {
                                      _selectedColumns.add(column.name);
                                    } else {
                                      _selectedColumns.remove(column.name);
                                    }
                                    _previewRows = const [];
                                  }),
                        ),
                      Align(
                        alignment: AlignmentDirectional.centerStart,
                        child: OutlinedButton.icon(
                          onPressed: _busy || _selectedColumns.isEmpty
                              ? null
                              : _readPreview,
                          icon: const Icon(Icons.preview_outlined),
                          label: Text(strings.sqlServerReadPreview),
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(strings.sqlServerPreviewLimit),
                    ],
                    for (var rowIndex = 0;
                        rowIndex < _previewRows.length;
                        rowIndex++) ...[
                      const Divider(height: 20),
                      for (final entry in _previewRows[rowIndex].entries)
                        SelectableText(
                          '${entry.key}: ${_displayValue(entry.value)}',
                          textDirection: TextDirection.ltr,
                        ),
                    ],
                  ],
                  ],
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _textField(
    TextEditingController controller,
    String label, {
    TextDirection? textDirection,
    TextInputType? keyboardType,
    bool obscureText = false,
    String? Function(String?)? validator,
  }) =>
      Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: TextFormField(
          controller: controller,
          enabled: !_busy,
          textDirection: textDirection,
          keyboardType: keyboardType,
          obscureText: obscureText,
          autocorrect: false,
          enableSuggestions: false,
          enableIMEPersonalizedLearning: !obscureText,
          maxLength: obscureText ? 512 : 253,
          decoration: InputDecoration(labelText: label),
          validator: validator ??
              (value) => value == null || value.trim().isEmpty
                  ? AppLocalizations.of(context).sqlServerTestFailed
                  : null,
        ),
      );

  String _displayValue(Object? value) {
    if (value == null) return '';
    final text = value.toString();
    return text.length <= 240 ? text : '${text.substring(0, 240)}…';
  }
}
