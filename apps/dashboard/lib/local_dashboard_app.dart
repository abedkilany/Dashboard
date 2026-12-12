import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'l10n/generated/app_localizations.dart';
import 'screens/local_dashboard_page.dart';
import 'screens/sql_server_connection_page.dart';
import 'services/credential_vault.dart';
import 'services/local_dashboard_database.dart';
import 'services/sql_server_connector.dart';

/// Minimal local-first runtime entry point for the standalone prototype.
class LocalDashboardApp extends StatefulWidget {
  const LocalDashboardApp({super.key});

  @override
  State<LocalDashboardApp> createState() => _LocalDashboardAppState();
}

class _LocalDashboardAppState extends State<LocalDashboardApp> {
  late Future<LocalDashboardDatabase> _database;
  LocalDashboardDatabase? _openedDatabase;
  final CredentialVault _credentialVault = FlutterSecureCredentialVault();
  late final SqlServerConnector _connector =
      SqlServerConnector(credentialVault: _credentialVault);

  @override
  void initState() {
    super.initState();
    _database = LocalDashboardDatabase.open();
  }

  void _retryOpen() {
    setState(() => _database = LocalDashboardDatabase.open());
  }

  @override
  Widget build(BuildContext context) => MaterialApp(
        onGenerateTitle: (context) => AppLocalizations.of(context).appTitle,
        localizationsDelegates: const [
          AppLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        supportedLocales: AppLocalizations.supportedLocales,
        theme: ThemeData(colorSchemeSeed: const Color(0xFF315C9B)),
        home: FutureBuilder<LocalDashboardDatabase>(
          future: _database,
          builder: (context, snapshot) {
            final database = snapshot.data;
            if (database != null) {
              _openedDatabase = database;
              return LocalDashboardPage(
                database: database,
                onConfigureConnection: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => SqlServerConnectionPage(
                      database: database,
                      connector: _connector,
                      credentialVault: _credentialVault,
                    ),
                  ),
                ),
              );
            }
            if (snapshot.hasError) {
              return _LocalDatabaseUnavailablePage(
                onRetry: _retryOpen,
              );
            }
            return const Scaffold(
              body: Center(child: CircularProgressIndicator()),
            );
          },
        ),
      );

  @override
  void dispose() {
    _openedDatabase?.close();
    super.dispose();
  }
}

class _LocalDatabaseUnavailablePage extends StatelessWidget {
  const _LocalDatabaseUnavailablePage({required this.onRetry});

  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final strings = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(strings.appTitle)),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(strings.localStorageUnavailable),
              const SizedBox(height: 16),
              FilledButton.icon(
                onPressed: onRetry,
                icon: const Icon(Icons.refresh),
                label: Text(strings.localRetry),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
