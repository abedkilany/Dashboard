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
}
