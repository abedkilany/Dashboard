import 'dart:io';
import 'dart:convert';

import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';
import 'package:sqflite/sqflite.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import 'sql_server_connection_profile.dart';

/// Device-local storage for the standalone prototype.
///
/// This database stores dashboard preferences and synthetic demonstration
/// records only. Database passwords are deliberately kept out of SQLite.
class LocalDashboardDatabase {
  LocalDashboardDatabase._(this._database);

  static const databaseFileName = 'dashboard_v2.sqlite3';
  static const defaultWorkspaceName = '';
  static const _schemaVersion = 5;

  final Database _database;

  static Future<LocalDashboardDatabase> open({
    DatabaseFactory? databaseFactory,
    String? databasePath,
  }) async {
    final factory = databaseFactory ?? _platformDatabaseFactory();
    final resolvedPath = databasePath ?? p.join(
      (await getApplicationSupportDirectory()).path,
      databaseFileName,
    );
    if (resolvedPath != inMemoryDatabasePath) {
      await Directory(p.dirname(resolvedPath)).create(recursive: true);
    }
    final database = await factory.openDatabase(
      resolvedPath,
      options: OpenDatabaseOptions(
        version: _schemaVersion,
        onCreate: (database, version) async {
          await database.execute('''
            CREATE TABLE local_settings (
              setting_key TEXT PRIMARY KEY NOT NULL,
              setting_value TEXT NOT NULL
            )
          ''');
          await database.execute('''
            CREATE TABLE synthetic_records (
              id INTEGER PRIMARY KEY,
              category TEXT NOT NULL,
              amount INTEGER NOT NULL
            )
          ''');
          await _createConnectionProfiles(database);
          await database.insert('local_settings', {
            'setting_key': 'workspace_name',
            'setting_value': defaultWorkspaceName,
          });
          await database.insert('synthetic_records', {
            'id': 1,
            'category': 'North',
            'amount': 3,
          });
          await database.insert('synthetic_records', {
            'id': 2,
            'category': 'South',
            'amount': 2,
          });
          await database.insert('synthetic_records', {
            'id': 3,
            'category': 'North',
            'amount': 4,
          });
        },
        onUpgrade: (database, oldVersion, newVersion) async {
          if (oldVersion < 2) {
            await _createLegacyConnectionProfiles(database);
          }
          if (oldVersion < 3) {
            await database.execute('ALTER TABLE sqlserver_profiles ADD COLUMN connect_timeout_seconds INTEGER NOT NULL DEFAULT 12');
            await database.execute('ALTER TABLE sqlserver_profiles ADD COLUMN certificate_host_name TEXT');
            await database.execute('ALTER TABLE sqlserver_profiles ADD COLUMN trust_certificate_id TEXT');
            await database.execute('ALTER TABLE sqlserver_profiles ADD COLUMN trust_certificate_confirmed INTEGER NOT NULL DEFAULT 0');
            await database.execute('ALTER TABLE sqlserver_profiles ADD COLUMN security_fingerprint TEXT NOT NULL DEFAULT \'\'');
          }
          if (oldVersion < 4) {
            await database.execute('ALTER TABLE sqlserver_profiles ADD COLUMN trust_certificate_fingerprint TEXT');
            await database.execute('UPDATE sqlserver_profiles SET trust_certificate_confirmed = 0, security_fingerprint = \'\'');
          }
          if (oldVersion < 5) {
            await database.execute('ALTER TABLE sqlserver_profiles ADD COLUMN trust_server_certificate INTEGER NOT NULL DEFAULT 0');
            await database.execute("ALTER TABLE sqlserver_profiles ADD COLUMN selected_catalogs TEXT NOT NULL DEFAULT '[]'");
          }
        },
      ),
    );
    return LocalDashboardDatabase._(database);
  }

  static DatabaseFactory _platformDatabaseFactory() {
    if (Platform.isWindows) {
      sqfliteFfiInit();
      return databaseFactoryFfi;
    }
    if (Platform.isAndroid) {
      return databaseFactory;
    }
    throw UnsupportedError(
      'The standalone prototype supports Windows and Android only.',
    );
  }

  Future<String> loadWorkspaceName() async {
    final rows = await _database.query(
      'local_settings',
      columns: ['setting_value'],
      where: 'setting_key = ?',
      whereArgs: ['workspace_name'],
      limit: 1,
    );
    if (rows.isEmpty) return defaultWorkspaceName;
    return rows.single['setting_value'] as String;
  }

  Future<void> saveWorkspaceName(String name) async {
    final value = name.trim();
    if (value.isEmpty || value.length > 80) {
      throw ArgumentError.value(name, 'name', 'Workspace name must be 1–80 characters.');
    }
    await _database.update(
      'local_settings',
      {'setting_value': value},
      where: 'setting_key = ?',
      whereArgs: ['workspace_name'],
    );
  }

  Future<int> loadSyntheticRecordCount() async {
    final rows = await _database.rawQuery(
      'SELECT COUNT(*) AS record_count FROM synthetic_records',
    );
    return Sqflite.firstIntValue(rows) ?? 0;
  }

  Future<Map<String, int>> loadSyntheticTotalsByCategory() async {
    final rows = await _database.rawQuery('''
      SELECT category, SUM(amount) AS total
      FROM synthetic_records
      GROUP BY category
      ORDER BY category
    ''');
    return {
      for (final row in rows)
        row['category'] as String: row['total'] as int,
    };
  }

  Future<void> saveSqlServerProfile(SqlServerConnectionProfile profile) async {
    final validationError = profile.validationErrorCode();
    if (validationError != null) {
      throw ArgumentError.value(profile, 'profile', validationError);
    }
    final old = await _database.query('sqlserver_profiles', columns: ['security_fingerprint', 'selected_catalogs'], where: 'id = ?', whereArgs: [profile.id], limit: 1);
    final selected = old.isNotEmpty && old.single['security_fingerprint'] == profile.securityFingerprint
        ? old.single['selected_catalogs'] as String? ?? '[]' : '[]';
    await _database.insert(
      'sqlserver_profiles',
      {
        'id': profile.id,
        'name': profile.name.trim(),
        'host': profile.host.trim(),
        'port': profile.port,
        'database_name': profile.database,
        'username': profile.username,
        'connect_timeout_seconds': profile.connectTimeoutSeconds,
        'certificate_host_name': profile.certificateHostName?.trim(),
        'trust_certificate_id': profile.trustCertificateId,
        'trust_certificate_fingerprint': profile.trustCertificateFingerprint?.toLowerCase(),
        'trust_certificate_confirmed': profile.trustCertificateConfirmed ? 1 : 0,
        'security_fingerprint': profile.securityFingerprint,
        'trust_server_certificate': profile.trustServerCertificate ? 1 : 0,
        'selected_catalogs': selected,
      },
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  Future<List<SqlServerConnectionProfile>> loadSqlServerProfiles() async {
    final rows = await _database.query(
      'sqlserver_profiles',
      orderBy: 'name COLLATE NOCASE, id',
    );
    return List<SqlServerConnectionProfile>.unmodifiable(
      rows.map((row) {
        SqlServerConnectionProfile decode({required bool confirmed, bool compatibility = false}) =>
            SqlServerConnectionProfile(
          id: row['id'] as String,
          name: row['name'] as String,
          host: row['host'] as String,
          port: row['port'] as int,
          database: row['database_name'] as String,
          username: row['username'] as String,
          connectTimeoutSeconds: row['connect_timeout_seconds'] as int? ?? 12,
          certificateHostName: row['certificate_host_name'] as String?,
          trustCertificateId: row['trust_certificate_id'] as String?,
          trustCertificateFingerprint: row['trust_certificate_fingerprint'] as String?,
          trustCertificateConfirmed: confirmed,
          trustServerCertificate: compatibility,
        );
        final candidate = decode(confirmed: false, compatibility: (row['trust_server_certificate'] as int? ?? 0) == 1);
        final unconfirmed = candidate.trustServerCertificate &&
            (candidate.validationErrorCode() != null || row['security_fingerprint'] != candidate.securityFingerprint)
            ? decode(confirmed: false) : candidate;
        final validConsent =
            (row['trust_certificate_confirmed'] as int? ?? 0) == 1 &&
            unconfirmed.trustCertificateId != null &&
            unconfirmed.validationErrorCode() == null &&
            row['security_fingerprint'] == unconfirmed.securityFingerprint;
        return validConsent ? decode(confirmed: true) : unconfirmed;
      }),
    );
  }

  /// Returns whether persisted credentials/consent still belong to this
  /// endpoint and TLS policy. Empty legacy bindings intentionally fail closed.
  Future<bool> hasCurrentSqlServerSecurityBinding(
    SqlServerConnectionProfile profile,
  ) async {
    final rows = await _database.query(
      'sqlserver_profiles',
      columns: ['security_fingerprint'],
      where: 'id = ?',
      whereArgs: [profile.id],
      limit: 1,
    );
    return rows.isNotEmpty &&
        rows.single['security_fingerprint'] == profile.securityFingerprint;
  }

  Future<List<String>> loadSelectedCatalogs(String profileId) async {
    final rows = await _database.query('sqlserver_profiles', columns: ['selected_catalogs'], where: 'id = ?', whereArgs: [profileId], limit: 1);
    if (rows.isEmpty) return const [];
    final values = jsonDecode(rows.single['selected_catalogs'] as String);
    return List<String>.unmodifiable((values as List).whereType<String>());
  }

  Future<void> saveSelectedCatalogs(String profileId, List<String> catalogs) async {
    await _database.update('sqlserver_profiles', {'selected_catalogs': jsonEncode(catalogs.toSet().toList())}, where: 'id = ?', whereArgs: [profileId]);
  }

  Future<void> deleteSqlServerProfile(String profileId) => _database.delete(
        'sqlserver_profiles',
        where: 'id = ?',
        whereArgs: [profileId],
      );

  static Future<void> _createConnectionProfiles(Database database) =>
      database.execute('''
        CREATE TABLE sqlserver_profiles (
          id TEXT PRIMARY KEY NOT NULL,
          name TEXT NOT NULL,
          host TEXT NOT NULL,
          port INTEGER NOT NULL,
          database_name TEXT NOT NULL,
          username TEXT NOT NULL,
          connect_timeout_seconds INTEGER NOT NULL DEFAULT 12,
          certificate_host_name TEXT,
          trust_certificate_id TEXT,
          trust_certificate_fingerprint TEXT,
          trust_certificate_confirmed INTEGER NOT NULL DEFAULT 0,
          security_fingerprint TEXT NOT NULL DEFAULT '',
          trust_server_certificate INTEGER NOT NULL DEFAULT 0,
          selected_catalogs TEXT NOT NULL DEFAULT '[]'
        )
      ''');

  static Future<void> _createLegacyConnectionProfiles(Database database) =>
      database.execute('''
        CREATE TABLE sqlserver_profiles (
          id TEXT PRIMARY KEY NOT NULL,
          name TEXT NOT NULL,
          host TEXT NOT NULL,
          port INTEGER NOT NULL,
          database_name TEXT NOT NULL,
          username TEXT NOT NULL
        )
      ''');

  Future<void> close() => _database.close();
}
