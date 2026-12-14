import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';

import '../lib/services/credential_vault.dart';
import '../lib/services/sql_server_connection_profile.dart';

void main() {
  test('secure envelope returns a password only for its exact fingerprint', () async {
    final storage = _MemorySecureStore();
    final vault = FlutterSecureCredentialVault(storage: storage);
    await vault.savePassword(
      profileId: 'profile-a',
      securityFingerprint: 'endpoint-A',
      password: 'secret-A',
    );

    expect(await vault.readPassword(
      profileId: 'profile-a',
      securityFingerprint: 'endpoint-A',
    ), 'secret-A');
    expect(await vault.readPassword(
      profileId: 'profile-a',
      securityFingerprint: 'endpoint-B',
    ), isNull);
    final stored = jsonDecode(storage.values.values.single) as Map<String, Object?>;
    expect(stored['v'], 2);
    expect(stored['fingerprint'], 'endpoint-A');
    expect(stored['password'], 'secret-A');
  });

  test('legacy plaintext value is rejected and left intact until replacement', () async {
    final storage = _MemorySecureStore()..values['dashboard.sqlserver.password.profile-a'] = 'legacy-secret';
    final vault = FlutterSecureCredentialVault(storage: storage);

    expect(await vault.readPassword(
      profileId: 'profile-a',
      securityFingerprint: 'current-binding',
    ), isNull);
    expect(storage.values['dashboard.sqlserver.password.profile-a'], 'legacy-secret');
    await vault.savePassword(
      profileId: 'profile-a',
      securityFingerprint: 'current-binding',
      password: 'new-secret',
    );
    expect(await vault.readPassword(
      profileId: 'profile-a',
      securityFingerprint: 'current-binding',
    ), 'new-secret');
  });

  test('opaque snapshot restores a legacy secure-store value without exposing it', () async {
    final storage = _MemorySecureStore()
      ..values['dashboard.sqlserver.password.profile-a'] = 'legacy-secret';
    final vault = FlutterSecureCredentialVault(storage: storage);
    final snapshot = await vault.captureSnapshot(profileId: 'profile-a');
    expect(snapshot.toString(), isNot(contains('legacy-secret')));
    await vault.savePassword(
      profileId: 'profile-a',
      securityFingerprint: 'new-binding',
      password: 'new-secret',
    );
    await vault.restoreSnapshot(profileId: 'profile-a', snapshot: snapshot);
    expect(storage.values['dashboard.sqlserver.password.profile-a'], 'legacy-secret');
    expect(await vault.readPassword(
      profileId: 'profile-a',
      securityFingerprint: 'new-binding',
    ), isNull);
  });

  test('opaque empty snapshot deletes a failed first credential save', () async {
    final storage = _MemorySecureStore();
    final vault = FlutterSecureCredentialVault(storage: storage);
    final snapshot = await vault.captureSnapshot(profileId: 'profile-a');
    await vault.savePassword(
      profileId: 'profile-a',
      securityFingerprint: 'new-binding',
      password: 'new-secret',
    );
    await vault.restoreSnapshot(profileId: 'profile-a', snapshot: snapshot);
    expect(storage.values, isEmpty);
  });

  test('snapshot cannot restore a value into a different profile key', () async {
    final storage = _MemorySecureStore()
      ..values['dashboard.sqlserver.password.profile-b'] = 'sentinel';
    final vault = FlutterSecureCredentialVault(storage: storage);
    await vault.savePassword(
      profileId: 'profile-a',
      securityFingerprint: 'binding-a',
      password: 'secret-a',
    );
    final snapshot = await vault.captureSnapshot(profileId: 'profile-a');
    await expectLater(
      vault.restoreSnapshot(profileId: 'profile-b', snapshot: snapshot),
      throwsArgumentError,
    );
    expect(storage.values['dashboard.sqlserver.password.profile-b'], 'sentinel');
  });

  test('targeted delete with a stale binding leaves current envelope intact', () async {
    final storage = _MemorySecureStore();
    final vault = FlutterSecureCredentialVault(storage: storage);
    await vault.savePassword(
      profileId: 'profile-a',
      securityFingerprint: 'old-binding',
      password: 'old-secret',
    );
    await vault.savePassword(
      profileId: 'profile-a',
      securityFingerprint: 'new-binding',
      password: 'new-secret',
    );
    await vault.deletePassword(
      profileId: 'profile-a',
      securityFingerprint: 'old-binding',
    );
    expect(await vault.readPassword(
      profileId: 'profile-a',
      securityFingerprint: 'new-binding',
    ), 'new-secret');
    await vault.deletePassword(
      profileId: 'profile-a',
      securityFingerprint: 'new-binding',
    );
    expect(storage.values, isEmpty);
  });

  test('mismatched fingerprint read does not delete the current envelope', () async {
    final storage = _MemorySecureStore();
    final vault = FlutterSecureCredentialVault(storage: storage);
    await vault.savePassword(
      profileId: 'profile-a',
      securityFingerprint: 'current-binding',
      password: 'current-secret',
    );
    expect(await vault.readPassword(
      profileId: 'profile-a',
      securityFingerprint: 'stale-binding',
    ), isNull);
    expect(await vault.readPassword(
      profileId: 'profile-a',
      securityFingerprint: 'current-binding',
    ), 'current-secret');
  });

  test('caller can restore a captured prior binding after failed profile save', () async {
    final storage = _MemorySecureStore();
    final vault = FlutterSecureCredentialVault(storage: storage);
    await vault.savePassword(
      profileId: 'profile-a',
      securityFingerprint: 'old-binding',
      password: 'old-secret',
    );
    final priorPassword = await vault.readPassword(
      profileId: 'profile-a',
      securityFingerprint: 'old-binding',
    );
    await vault.savePassword(
      profileId: 'profile-a',
      securityFingerprint: 'new-binding',
      password: 'new-secret',
    );
    // UI save rollback holds this snapshot in memory only.
    await vault.savePassword(
      profileId: 'profile-a',
      securityFingerprint: 'old-binding',
      password: priorPassword!,
    );
    expect(await vault.readPassword(
      profileId: 'profile-a',
      securityFingerprint: 'old-binding',
    ), 'old-secret');
    expect(await vault.readPassword(
      profileId: 'profile-a',
      securityFingerprint: 'new-binding',
    ), isNull);
  });

  test('security fingerprint is collision-safe and preserves DB/user case', () {
    const first = SqlServerConnectionProfile(
      id: 'profile-a', name: 'A', host: 'SQL.EXAMPLE.TEST',
      database: 'Db', username: 'User',
    );
    const hostCaseVariant = SqlServerConnectionProfile(
      id: 'profile-a', name: 'A', host: 'sql.example.test',
      database: 'Db', username: 'User',
    );
    const changedDatabaseCase = SqlServerConnectionProfile(
      id: 'profile-a', name: 'A', host: 'sql.example.test',
      database: 'db', username: 'User',
    );
    const delimiterA = SqlServerConnectionProfile(
      id: 'profile-a', name: 'A', host: 'host',
      database: 'a:b', username: 'c',
    );
    const delimiterB = SqlServerConnectionProfile(
      id: 'profile-a', name: 'A', host: 'host',
      database: 'a', username: 'b:c',
    );

    expect(first.securityFingerprint, hostCaseVariant.securityFingerprint);
    expect(first.securityFingerprint, isNot(changedDatabaseCase.securityFingerprint));
    expect(delimiterA.securityFingerprint, isNot(delimiterB.securityFingerprint));
  });
}

class _MemorySecureStore implements SecureKeyValueStore {
  final Map<String, String> values = {};

  @override
  Future<void> write({required String key, required String value}) async {
    values[key] = value;
  }

  @override
  Future<String?> read({required String key}) async => values[key];

  @override
  Future<void> delete({required String key}) async {
    values.remove(key);
  }
}
