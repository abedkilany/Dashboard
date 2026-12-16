import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import '../lib/l10n/generated/app_localizations.dart';
import '../lib/screens/sql_server_connection_page.dart';
import '../lib/services/credential_vault.dart';
import '../lib/services/certificate_trust_store.dart';
import '../lib/services/local_dashboard_database.dart';
import '../lib/services/sql_server_connection_profile.dart';
import '../lib/services/sql_server_connector.dart';

void main() {
  setUpAll(sqfliteFfiInit);

  testWidgets('certificate consent precedes connection and endpoint changes require password', (tester) async {
    final vault = _MemoryCredentialVault();
    var connectionAttempts = 0;
    Future<SqlServerSession> openSession({
      required SqlServerConnectionProfile profile,
      required String password,
      required SqlServerConnectionPolicy policy,
      required Duration connectionTimeout,
      required Duration queryTimeout,
    }) async {
      connectionAttempts++;
      return _FakeSqlServerSession();
    }

    final directory = await Directory.systemTemp.createTemp('dashboard_trust_widget_');
    final database = await LocalDashboardDatabase.open(
      databaseFactory: databaseFactoryFfiNoIsolate,
      databasePath: p.join(directory.path, 'workspace.sqlite3'),
    );
    addTearDown(() async {
      await tester.pumpWidget(const SizedBox.shrink());
      await database.close();
      await directory.delete(recursive: true);
    });
    final profile = SqlServerConnectionProfile(
      id: 'p_trust_test', name: 'Trusted source', host: 'sql.example.test',
      database: 'Analytics', username: 'reader', trustCertificateId: 'a' * 32,
      trustCertificateFingerprint: 'b' * 64, trustCertificateConfirmed: false,
    );
    await database.saveSqlServerProfile(profile);
    await vault.savePassword(profileId: profile.id, securityFingerprint: profile.securityFingerprint, password: 'synthetic-password');
    final trustStore = _FakeCertificateTrustStore();
    await tester.pumpWidget(MaterialApp(
      localizationsDelegates: const [
        AppLocalizations.delegate, GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
      ],
      supportedLocales: AppLocalizations.supportedLocales,
      home: SqlServerConnectionPage(
        database: database,
        connector: SqlServerConnector(credentialVault: vault, sessionFactory: openSession,
            certificateTrustStore: trustStore),
        credentialVault: vault,
        certificateTrustStore: trustStore,
      ),
    ));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Saved connections'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Trusted source').last);
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Test and save connection'));
    await tester.tap(find.text('Test and save connection'));
    await tester.pumpAndSettle();
    expect(connectionAttempts, 0);
    expect(find.textContaining('Enter a password'), findsOneWidget);
    await tester.enterText(find.widgetWithText(TextFormField, 'Password'), 'synthetic-password');
    await tester.ensureVisible(find.text('Test and save connection'));
    await tester.tap(find.text('Test and save connection'));
    await tester.pumpAndSettle();
    expect(find.text('Trust this certificate authority?'), findsOneWidget);
    expect(connectionAttempts, 0);
    expect(find.textContaining('SHA-256:'), findsOneWidget);
    await tester.tap(find.text('Trust for this connection'));
    await tester.pumpAndSettle();
    expect(connectionAttempts, 4);
    expect((await database.loadSqlServerProfiles()).single.trustCertificateConfirmed, isTrue);

    await tester.enterText(find.widgetWithText(TextFormField, 'Server host'), 'other.example.test');
    await tester.tap(find.text('Test and save connection'));
    await tester.pumpAndSettle();
    expect(connectionAttempts, 4);
    expect(find.textContaining('Enter a password'), findsOneWidget);
  }, skip: !Platform.isWindows);

  testWidgets(
    'obscures password, persists non-secret profile, and classifies TLS failure',
    (tester) async {
      final vault = _MemoryCredentialVault();
      var rejectConnection = false;

      Future<SqlServerSession> openSession({
        required SqlServerConnectionProfile profile,
        required String password,
        required SqlServerConnectionPolicy policy,
        required Duration connectionTimeout,
        required Duration queryTimeout,
      }) async {
        if (rejectConnection) {
          throw const HandshakeException('TLS_RAW_SECRET_SENTINEL');
        }
        expect(policy.encrypt, isTrue);
        expect(policy.trustServerCertificate, isFalse);
        return _FakeSqlServerSession();
      }

      final directory = await Directory.systemTemp.createTemp(
        'dashboard_connection_widget_',
      );
      final databasePath = p.join(directory.path, 'workspace.sqlite3');
      final database = await LocalDashboardDatabase.open(
        databaseFactory: databaseFactoryFfiNoIsolate,
        databasePath: databasePath,
      );
      addTearDown(() async {
        await tester.pumpWidget(const SizedBox.shrink());
        await database.close();
        await directory.delete(recursive: true);
      });
      final connector = SqlServerConnector(
        credentialVault: vault,
        sessionFactory: openSession,
      );

      await tester.pumpWidget(MaterialApp(
        localizationsDelegates: const [
          AppLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        supportedLocales: AppLocalizations.supportedLocales,
        home: SqlServerConnectionPage(
          database: database,
          connector: connector,
          credentialVault: vault,
        ),
      ));
      await tester.pumpAndSettle();

      final textFields = find.byType(TextFormField);
      expect(tester.widget<TextFormField>(textFields.last).obscureText, isTrue);
      await tester.enterText(textFields.at(0), 'Test source');
      await tester.enterText(textFields.at(1), 'sql.example.test');
      await tester.enterText(textFields.at(2), '1433');
      await tester.enterText(find.widgetWithText(TextFormField, 'Username'), 'dashboard_reader');
      await tester.enterText(find.widgetWithText(TextFormField, 'Password'), 'synthetic-test-password');
      tester.testTextInput.hide();
      await tester.pump();
      await tester.tap(find.text('Test and save connection'));
      await tester.pumpAndSettle();

      final profiles = await database.loadSqlServerProfiles();
      expect(profiles, hasLength(1));
      final profile = profiles.single;
      expect(profile.database, 'master');
      expect(profile.host, 'sql.example.test');
      await tester.ensureVisible(find.text('Choose databases'));
      await tester.tap(find.text('Choose databases'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Analytics').last);
      await tester.tap(find.text('Other').last);
      await tester.tap(find.text('Apply selection'));
      await tester.pumpAndSettle();
      expect(await database.loadSelectedCatalogs(profile.id), ['Analytics', 'Other']);
      expect(await vault.readPassword(profileId: profile.id, securityFingerprint: profile.securityFingerprint),
          'synthetic-test-password');

      // Advanced security settings preserve a bounded timeout and optional
      // certificate identity override in the profile.
      await tester.tap(find.text('Advanced security settings'));
      await tester.pumpAndSettle();
      await tester.enterText(
        find.widgetWithText(TextFormField, 'Expected certificate host name (optional)'),
        'sql-certificate.example.test',
      );
      await tester.enterText(
        find.widgetWithText(TextFormField, 'Connection timeout (seconds)'),
        '25',
      );
      await tester.enterText(find.widgetWithText(TextFormField, 'Password'), 'synthetic-test-password');
      tester.testTextInput.hide();
      await tester.pump();
      await tester.tap(find.text('Test and save connection'));
      await tester.pumpAndSettle();
      final advancedProfile = (await database.loadSqlServerProfiles()).single;
      expect(advancedProfile.connectTimeoutSeconds, 25);
      expect(advancedProfile.certificateHostName, 'sql-certificate.example.test');
      expect(find.textContaining(Platform.isWindows
          ? 'On Windows, imported CA certificates'
          : 'Custom certificate authority import is not available yet'), findsOneWidget);

      // A saved password must not be reused against a different endpoint.
      await tester.enterText(textFields.at(1), 'different.example.test');
      await tester.ensureVisible(find.text('Test and save connection'));
      await tester.tap(find.text('Test and save connection'));
      await tester.pumpAndSettle();
      expect((await database.loadSqlServerProfiles()).single.host, 'sql.example.test');
      expect(await vault.readPassword(profileId: profile.id, securityFingerprint: profile.securityFingerprint), isNull);
      expect(await vault.readPassword(profileId: profile.id, securityFingerprint: advancedProfile.securityFingerprint), 'synthetic-test-password');
      await tester.enterText(textFields.at(1), 'sql.example.test');
      rejectConnection = true;
      await tester.enterText(find.widgetWithText(TextFormField, 'Password'), 'replacement-password');
      await tester.tap(find.text('Test and save connection'));
      await tester.pumpAndSettle();
      expect(find.text('Secure connection failed. Check the server TLS certificate, trusted certificate authority and matching server name. [DB-TLS]'),
          findsOneWidget);
      expect(find.textContaining('TLS_RAW_SECRET_SENTINEL'), findsNothing);
      expect(
        await vault.readPassword(
          profileId: profile.id,
          securityFingerprint: advancedProfile.securityFingerprint,
        ),
        'synthetic-test-password',
      );

      final inspection = await databaseFactoryFfiNoIsolate.openDatabase(
        databasePath,
      );
      var inspectionClosed = false;
      addTearDown(() async {
        if (!inspectionClosed) await inspection.close();
      });
      final columns = await inspection.rawQuery(
        'PRAGMA table_info(sqlserver_profiles)',
      );
      expect(columns.map((row) => row['name']), isNot(contains('password')));
      final storedRows = await inspection.query('sqlserver_profiles');
      expect(storedRows.single, isNot(contains('password')));
      await inspection.close();
      inspectionClosed = true;

      await tester.ensureVisible(find.text('Forget connection'));
      await tester.tap(find.text('Forget connection'));
      await tester.pumpAndSettle();
      expect(find.text('Forget this connection?'), findsOneWidget);
      await tester.tap(find.text('Cancel'));
      await tester.pumpAndSettle();
      expect(await database.loadSqlServerProfiles(), hasLength(1));
      await tester.ensureVisible(find.text('Forget connection'));
      await tester.tap(find.text('Forget connection'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Forget connection').last);
      await tester.pumpAndSettle();
      expect(await database.loadSqlServerProfiles(), isEmpty);
      expect(await vault.readPassword(profileId: profile.id, securityFingerprint: advancedProfile.securityFingerprint), isNull);
    },
  );
}

class _MemoryCredentialVault extends FlutterSecureCredentialVault {
  _MemoryCredentialVault() : super(storage: _MemorySecureKeyValueStore());
}

class _MemorySecureKeyValueStore implements SecureKeyValueStore {
  final Map<String, String> _values = {};

  @override
  Future<void> write({required String key, required String value}) async {
    _values[key] = value;
  }

  @override
  Future<String?> read({required String key}) async => _values[key];

  @override
  Future<void> delete({required String key}) async {
    _values.remove(key);
  }
}

class _FakeCertificateTrustStore extends CertificateTrustStore {
  static final metadata = TrustedCertificateMetadata(
    id: 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
    subject: 'CN=Test Internal CA',
    fingerprintSha256: 'b' * 64,
    notBefore: '2026-01-01T00:00:00.000Z',
    notAfter: '2027-01-01T00:00:00.000Z',
  );

  @override
  Future<String> resolvePath(String id, {required String? expectedFingerprintSha256}) async {
    if (id != metadata.id || expectedFingerprintSha256 != metadata.fingerprintSha256) {
      throw const FormatException('certificateTrustMaterialChanged');
    }
    return 'synthetic-trust-file-path';
  }

  @override
  Future<TrustedCertificateMetadata> metadataFor(String id) async => metadata;

  @override
  Future<void> delete(String id) async {}
}

class _FakeSqlServerSession implements SqlServerSession {
  @override
  Future<List<Map<String, Object?>>> query(
    String sql, {
    required Map<String, Object?> parameters,
    required Duration timeout,
  }) async {
    if (sql.contains('dashboard_connection_ok')) {
      return const [
        {'dashboard_connection_ok': 1},
      ];
    }
    if (sql.contains('sys.databases')) {
      return const [{'name': 'Analytics'}, {'name': 'Other'}];
    }
    if (sql.contains('INFORMATION_SCHEMA.TABLES')) {
      return const [
        {'TABLE_SCHEMA': 'dbo', 'TABLE_NAME': 'example'},
      ];
    }
    if (sql.contains('INFORMATION_SCHEMA.COLUMNS')) {
      return const [
        {'COLUMN_NAME': 'name', 'ORDINAL_POSITION': 1},
      ];
    }
    return const [];
  }

  @override
  Future<void> close() async {}
}
