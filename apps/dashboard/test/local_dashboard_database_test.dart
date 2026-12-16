import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import '../lib/services/local_dashboard_database.dart';
import '../lib/services/sql_server_connection_profile.dart';

void main() {
  setUpAll(sqfliteFfiInit);

  test('persists workspace preferences and reads local synthetic aggregates',
      () async {
    final directory = await Directory.systemTemp.createTemp('dashboard_local_');
    final databasePath = p.join(directory.path, 'workspace.sqlite3');
    final firstOpen = await LocalDashboardDatabase.open(
      databaseFactory: databaseFactoryFfiNoIsolate,
      databasePath: databasePath,
    );

    expect(await firstOpen.loadSyntheticRecordCount(), 3);
    expect(await firstOpen.loadSyntheticTotalsByCategory(), {
      'North': 7,
      'South': 2,
    });
    await firstOpen.saveWorkspaceName('Operations');
    const profile = SqlServerConnectionProfile(
      id: 'p_sample_01',
      name: 'Office SQL Server',
      host: 'db.example.test',
      database: 'Operations',
      username: 'dashboard_reader',
    );
    await firstOpen.saveSqlServerProfile(profile);
    await firstOpen.saveSelectedCatalogs(profile.id, ['Analytics', 'Archive']);
    expect(await firstOpen.hasCurrentSqlServerSecurityBinding(profile), isTrue);
    await firstOpen.close();

    final reopened = await LocalDashboardDatabase.open(
      databaseFactory: databaseFactoryFfiNoIsolate,
      databasePath: databasePath,
    );
    expect(await reopened.loadWorkspaceName(), 'Operations');
    final profiles = await reopened.loadSqlServerProfiles();
    expect(profiles, hasLength(1));
    expect(profiles.single.host, 'db.example.test');
    expect(profiles.single.username, 'dashboard_reader');
    expect(await reopened.loadSelectedCatalogs(profile.id), ['Analytics', 'Archive']);
    expect(profiles.single.trustServerCertificate, isFalse);
    expect(await reopened.hasCurrentSqlServerSecurityBinding(profiles.single), isTrue);
    await reopened.close();
    await directory.delete(recursive: true);
  });

  test('rejects empty and oversized workspace names', () async {
    final database = await LocalDashboardDatabase.open(
      databaseFactory: databaseFactoryFfiNoIsolate,
      databasePath: inMemoryDatabasePath,
    );
    await expectLater(database.saveWorkspaceName('  '), throwsArgumentError);
    await expectLater(
      database.saveWorkspaceName(List.filled(81, 'x').join()),
      throwsArgumentError,
    );
    await database.close();
  });

  test('migrates v2 profiles with required TLS defaults', () async {
    final directory = await Directory.systemTemp.createTemp('dashboard_v2_');
    final databasePath = p.join(directory.path, 'workspace.sqlite3');
    final old = await databaseFactoryFfiNoIsolate.openDatabase(
      databasePath,
      options: OpenDatabaseOptions(version: 2, onCreate: (db, version) async {
        await db.execute('CREATE TABLE local_settings (setting_key TEXT PRIMARY KEY NOT NULL, setting_value TEXT NOT NULL)');
        await db.execute('CREATE TABLE synthetic_records (id INTEGER PRIMARY KEY, category TEXT NOT NULL, amount INTEGER NOT NULL)');
        await db.execute('CREATE TABLE sqlserver_profiles (id TEXT PRIMARY KEY NOT NULL, name TEXT NOT NULL, host TEXT NOT NULL, port INTEGER NOT NULL, database_name TEXT NOT NULL, username TEXT NOT NULL)');
        await db.insert('local_settings', {'setting_key': 'workspace_name', 'setting_value': 'Legacy'});
        await db.insert('sqlserver_profiles', {'id':'p_legacy', 'name':'Legacy', 'host':'db.example.test', 'port':1433, 'database_name':'Analytics', 'username':'reader'});
      }),
    );
    await old.close();
    final migrated = await LocalDashboardDatabase.open(
      databaseFactory: databaseFactoryFfiNoIsolate,
      databasePath: databasePath,
    );
    final profile = (await migrated.loadSqlServerProfiles()).single;
    expect(profile.connectTimeoutSeconds, 12);
    expect(profile.certificateHostName, isNull);
    expect(profile.trustCertificateId, isNull);
    expect(profile.trustCertificateConfirmed, isFalse);
    expect(profile.securityFingerprint, contains('tls-required-v1'));
    expect(await migrated.hasCurrentSqlServerSecurityBinding(profile), isFalse);
    await migrated.close();
    await directory.delete(recursive: true);
  });

  test('migrates v1 database without profile table to v3', () async {
    final directory = await Directory.systemTemp.createTemp('dashboard_v1_');
    final databasePath = p.join(directory.path, 'workspace.sqlite3');
    final old = await databaseFactoryFfiNoIsolate.openDatabase(
      databasePath,
      options: OpenDatabaseOptions(version: 1, onCreate: (db, version) async {
        await db.execute('CREATE TABLE local_settings (setting_key TEXT PRIMARY KEY NOT NULL, setting_value TEXT NOT NULL)');
        await db.execute('CREATE TABLE synthetic_records (id INTEGER PRIMARY KEY, category TEXT NOT NULL, amount INTEGER NOT NULL)');
        await db.insert('local_settings', {'setting_key': 'workspace_name', 'setting_value': 'Legacy'});
      }),
    );
    await old.close();
    final migrated = await LocalDashboardDatabase.open(
      databaseFactory: databaseFactoryFfiNoIsolate,
      databasePath: databasePath,
    );
    expect(await migrated.loadSqlServerProfiles(), isEmpty);
    await migrated.close();
    await directory.delete(recursive: true);
  });

  test('v3 migration clears certificate identity binding for legacy profiles', () async {
    final directory = await Directory.systemTemp.createTemp('dashboard_v3_');
    final databasePath = p.join(directory.path, 'workspace.sqlite3');
    final old = await databaseFactoryFfiNoIsolate.openDatabase(
      databasePath,
      options: OpenDatabaseOptions(version: 3, onCreate: (db, version) async {
        await db.execute('CREATE TABLE local_settings (setting_key TEXT PRIMARY KEY NOT NULL, setting_value TEXT NOT NULL)');
        await db.execute('CREATE TABLE synthetic_records (id INTEGER PRIMARY KEY, category TEXT NOT NULL, amount INTEGER NOT NULL)');
        await db.execute('''CREATE TABLE sqlserver_profiles (
          id TEXT PRIMARY KEY NOT NULL, name TEXT NOT NULL, host TEXT NOT NULL,
          port INTEGER NOT NULL, database_name TEXT NOT NULL, username TEXT NOT NULL,
          connect_timeout_seconds INTEGER NOT NULL DEFAULT 12, certificate_host_name TEXT,
          trust_certificate_id TEXT, trust_certificate_confirmed INTEGER NOT NULL DEFAULT 0,
          security_fingerprint TEXT NOT NULL DEFAULT '')''');
        await db.insert('local_settings', {'setting_key': 'workspace_name', 'setting_value': 'Legacy'});
        await db.insert('sqlserver_profiles', {'id':'p_v3', 'name':'Legacy', 'host':'db.example.test', 'port':1433, 'database_name':'Analytics', 'username':'reader', 'trust_certificate_id':'0123456789abcdef0123456789abcdef'});
      }),
    );
    await old.close();
    final migrated = await LocalDashboardDatabase.open(
      databaseFactory: databaseFactoryFfiNoIsolate,
      databasePath: databasePath,
    );
    final profile = (await migrated.loadSqlServerProfiles()).single;
    expect(profile.trustCertificateId, '0123456789abcdef0123456789abcdef');
    expect(profile.trustCertificateFingerprint, isNull);
    expect(profile.trustCertificateConfirmed, isFalse);
    expect(await migrated.hasCurrentSqlServerSecurityBinding(profile), isFalse);
    await migrated.close();
    await directory.delete(recursive: true);
  });

  test('inconsistent persisted security binding revokes saved CA consent', () async {
    final directory = await Directory.systemTemp.createTemp('dashboard_binding_');
    final path = p.join(directory.path, 'workspace.sqlite3');
    final database = await LocalDashboardDatabase.open(
      databaseFactory: databaseFactoryFfiNoIsolate, databasePath: path,
    );
    final profile = SqlServerConnectionProfile(
      id: 'p_bound', name: 'Synthetic', host: 'sql.example.test',
      database: 'Analytics', username: 'reader',
      trustCertificateId: 'a' * 32, trustCertificateFingerprint: 'b' * 64,
      trustCertificateConfirmed: true,
    );
    await database.saveSqlServerProfile(profile);
    expect((await database.loadSqlServerProfiles()).single.trustCertificateConfirmed, isTrue);
    await database.close();
    final raw = await databaseFactoryFfiNoIsolate.openDatabase(path);
    await raw.update('sqlserver_profiles', {'host': 'changed.example.test'},
        where: 'id = ?', whereArgs: [profile.id]);
    await raw.close();
    final reopened = await LocalDashboardDatabase.open(
      databaseFactory: databaseFactoryFfiNoIsolate, databasePath: path,
    );
    final restored = (await reopened.loadSqlServerProfiles()).single;
    expect(restored.trustCertificateConfirmed, isFalse);
    expect(await reopened.hasCurrentSqlServerSecurityBinding(restored), isFalse);
    await reopened.close();
    await directory.delete(recursive: true);
  });

  test('security binding changes with endpoint and certificate policy', () {
    const base = SqlServerConnectionProfile(
      id: 'p_sample',
      name: 'Sample',
      host: 'db.example.test',
      database: 'Analytics',
      username: 'reader',
    );
    const changedEndpoint = SqlServerConnectionProfile(
      id: 'p_sample',
      name: 'Sample',
      host: 'other.example.test',
      database: 'Analytics',
      username: 'reader',
    );
    final changedCertificate = SqlServerConnectionProfile(
      id: 'p_sample',
      name: 'Sample',
      host: 'db.example.test',
      database: 'Analytics',
      username: 'reader',
      certificateHostName: 'sql.example.test',
      trustCertificateId: '0123456789abcdef0123456789abcdef',
      trustCertificateFingerprint: List.filled(64, 'a').join(),
    );
    expect(changedEndpoint.securityFingerprint, isNot(base.securityFingerprint));
    expect(changedCertificate.securityFingerprint, isNot(base.securityFingerprint));
    expect(base.validationErrorCode(), isNull);
    expect(const SqlServerConnectionProfile(
      id: 'p_sample',
      name: 'Sample',
      host: 'db.example.test',
      database: 'Analytics',
      username: 'reader',
      connectTimeoutSeconds: 61,
    ).validationErrorCode(), 'connectTimeoutInvalid');
  });
}
