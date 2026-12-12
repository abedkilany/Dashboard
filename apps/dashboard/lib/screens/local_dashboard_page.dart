import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../l10n/generated/app_localizations.dart';
import '../services/local_dashboard_database.dart';

class LocalDashboardPage extends StatefulWidget {
  const LocalDashboardPage({
    required this.database,
    this.onConfigureConnection,
    super.key,
  });

  final LocalDashboardDatabase database;
  final VoidCallback? onConfigureConnection;

  @override
  State<LocalDashboardPage> createState() => _LocalDashboardPageState();
}

class _LocalDashboardPageState extends State<LocalDashboardPage> {
  final TextEditingController _workspaceController = TextEditingController();
  String? _workspaceName;
  int? _recordCount;
  Map<String, int>? _totals;
  bool _loading = true;
  bool _saving = false;
  String? _statusMessage;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _workspaceController.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final values = await Future.wait<Object>([
        widget.database.loadWorkspaceName(),
        widget.database.loadSyntheticRecordCount(),
        widget.database.loadSyntheticTotalsByCategory(),
      ]);
      if (!mounted) return;
      final name = values[0] as String;
      setState(() {
        _workspaceName = name;
        _workspaceController.text = name;
        _recordCount = values[1] as int;
        _totals = values[2] as Map<String, int>;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _statusMessage = AppLocalizations.of(context).localStorageUnavailable;
      });
    }
  }

  Future<void> _saveWorkspaceName() async {
    final strings = AppLocalizations.of(context);
    setState(() {
      _saving = true;
      _statusMessage = null;
    });
    try {
      await widget.database.saveWorkspaceName(_workspaceController.text);
      if (!mounted) return;
      setState(() {
        _workspaceName = _workspaceController.text.trim();
        _statusMessage = strings.localWorkspaceSaved;
      });
    } on ArgumentError {
      if (!mounted) return;
      setState(() => _statusMessage = strings.localWorkspaceNameInvalid);
    } catch (_) {
      if (!mounted) return;
      setState(() => _statusMessage = strings.localStorageUnavailable);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final strings = AppLocalizations.of(context);
    final numberFormat = NumberFormat.decimalPattern(strings.localeName);
    final workspaceTitle = _workspaceName?.isNotEmpty == true
        ? _workspaceName!
        : strings.welcomeHeading;

    return Scaffold(
      appBar: AppBar(title: Text(strings.appTitle)),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 840),
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : ListView(
                    padding: const EdgeInsetsDirectional.all(24),
                    children: [
                      Semantics(
                        header: true,
                        child: Text(
                          workspaceTitle,
                          style: Theme.of(context).textTheme.headlineMedium,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(strings.localStorageNote),
                      const SizedBox(height: 20),
                      TextField(
                        controller: _workspaceController,
                        maxLength: 80,
                        textInputAction: TextInputAction.done,
                        decoration: InputDecoration(
                          labelText: strings.localWorkspaceNameLabel,
                        ),
                      ),
                      Align(
                        alignment: AlignmentDirectional.centerStart,
                        child: FilledButton.icon(
                          onPressed: _saving ? null : _saveWorkspaceName,
                          icon: _saving
                              ? const SizedBox.square(
                                  dimension: 18,
                                  child: CircularProgressIndicator(strokeWidth: 2),
                                )
                              : const Icon(Icons.save_outlined),
                          label: Text(strings.localSaveWorkspace),
                        ),
                      ),
                      if (widget.onConfigureConnection != null) ...[
                        const SizedBox(height: 12),
                        Align(
                          alignment: AlignmentDirectional.centerStart,
                          child: OutlinedButton.icon(
                            onPressed: widget.onConfigureConnection,
                            icon: const Icon(Icons.storage_outlined),
                            label: Text(strings.localConfigureConnection),
                          ),
                        ),
                      ],
                      if (_statusMessage != null) ...[
                        const SizedBox(height: 12),
                        Semantics(liveRegion: true, child: Text(_statusMessage!)),
                      ],
                      const SizedBox(height: 24),
                      Card(
                        child: ListTile(
                          leading: const Icon(Icons.table_chart_outlined),
                          title: Text(strings.sampleCardLabel),
                          trailing: _recordCount == null
                              ? null
                              : Text(numberFormat.format(_recordCount)),
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(strings.dashboardSampleNotice),
                      if (_totals != null) ...[
                        const SizedBox(height: 16),
                        Semantics(
                          header: true,
                          child: Text(
                            strings.localSyntheticTotalsHeading,
                            style: Theme.of(context).textTheme.titleMedium,
                          ),
                        ),
                        for (final entry in _totals!.entries)
                          ListTile(
                            dense: true,
                            title: Text(entry.key),
                            trailing: Text(numberFormat.format(entry.value)),
                          ),
                      ],
                    ],
                  ),
          ),
        ),
      ),
    );
  }
}
