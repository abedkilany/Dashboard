import 'dart:async';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

import '../lib/services/certificate_trust_store.dart';
import '../lib/services/credential_vault.dart';
import '../lib/services/sql_server_connection_profile.dart';
import '../lib/services/sql_server_connector.dart';

void main() {
  group('SQL Server connection profiles', () {
    test('rejects invalid identifiers, host, port, and empty credentials fields',
        () {
      expect(
        _profile(id: 'profile with spaces').validationErrorCode(),
        'profileIdInvalid',
      );
      expect(_profile(host: 'tcp://server').validationErrorCode(), 'hostInvalid');
      expect(_profile(port: 65536).validationErrorCode(), 'portInvalid');
      expect(_profile(database: '').validationErrorCode(), 'databaseInvalid');
      expect(_profile(username: '').validationErrorCode(), 'usernameInvalid');
      expect(_profile().validationErrorCode(), isNull);
      expect(
        _profile(trustCertificateId: '0123456789abcdef0123456789abcdef')
            .validationErrorCode(),
        'certificateFingerprintMissing',
      );
      expect(
        _profile(
          trustCertificateId: '0123456789abcdef0123456789abcdef',
          trustCertificateFingerprint: 'invalid',
        ).validationErrorCode(),
        'certificateFingerprintInvalid',
      );
    });

    test('fails closed when selected certificate trust lacks consent',
        () async {
      var sessionFactoryCalled = false;
      final connector = SqlServerConnector(
        credentialVault: _FakeCredentialVault({'profile-1': 'secret'}),
        sessionFactory: ({
          required profile,
          required password,
          required policy,
          required connectionTimeout,
          required queryTimeout,
        }) async {
          sessionFactoryCalled = true;
          return _FakeSqlServerSession();
        },
      );

      await expectLater(
        connector.testConnection(_profile(
          trustCertificateId: '0123456789abcdef0123456789abcdef',
          trustCertificateFingerprint: _certificateFingerprint,
        )),
        throwsA(isA<SqlServerConnectorException>().having(
          (error) => error.code,
          'code',
          'certificateTrustConfirmationRequired',
        )),
      );
      expect(sessionFactoryCalled, isFalse);
    });

    test('fails closed when resolved CA fingerprint mismatches consent',
        () async {
      var sessionFactoryCalled = false;
      String? receivedFingerprint;
      final connector = SqlServerConnector(
        credentialVault: _FakeCredentialVault({'profile-1': 'secret'}),
        certificateTrustStore: _FakeCertificateTrustStore(
          onResolve: (id, {required expectedFingerprintSha256}) async {
            receivedFingerprint = expectedFingerprintSha256;
            throw const FormatException('certificateTrustMaterialChanged');
          },
        ),
        sessionFactory: ({
          required profile,
          required password,
          required policy,
          required connectionTimeout,
          required queryTimeout,
        }) async {
          sessionFactoryCalled = true;
          return _FakeSqlServerSession();
        },
      );

      await expectLater(
        connector.testConnection(_profile(
          trustCertificateId: '0123456789abcdef0123456789abcdef',
          trustCertificateFingerprint: _certificateFingerprint,
          trustCertificateConfirmed: true,
        )),
        throwsA(isA<SqlServerConnectorException>().having(
          (error) => error.code,
          'code',
          'certificateTrustUnavailable',
        )),
      );
      expect(sessionFactoryCalled, isFalse);
      expect(receivedFingerprint, _certificateFingerprint);
    });

    if (Platform.isWindows) {
      test('passes confirmed managed CA path to the TLS driver policy',
          () async {
        final session = _FakeSqlServerSession();
        SqlServerConnectionPolicy? openedPolicy;
        final connector = SqlServerConnector(
          credentialVault: _FakeCredentialVault({'profile-1': 'secret'}),
          certificateTrustStore: _FakeCertificateTrustStore(
            onResolve: (id, {required expectedFingerprintSha256}) async =>
                r'C:\app-support\certificate-trust\ca.pem',
          ),
          sessionFactory: ({
            required profile,
            required password,
            required policy,
            required connectionTimeout,
            required queryTimeout,
          }) async {
            openedPolicy = policy;
            return session;
          },
        );

        await connector.testConnection(_profile(
          trustCertificateId: '0123456789abcdef0123456789abcdef',
          trustCertificateFingerprint: _certificateFingerprint,
          trustCertificateConfirmed: true,
        ));

        expect(openedPolicy?.trustedCertificateFile,
            r'C:\app-support\certificate-trust\ca.pem');
        expect(openedPolicy?.encrypt, isTrue);
        expect(openedPolicy?.trustServerCertificate, isFalse);
      });
    }
  });

  group('credential vault key isolation', () {
    test('stores and deletes each profile password under a separate key', () async {
      final backingStore = _FakeSecureKeyValueStore();
      final vault = FlutterSecureCredentialVault(storage: backingStore);

      await vault.savePassword(
        profileId: 'profile-a',
        securityFingerprint: 'profile-a-fingerprint',
        password: 'secret-a',
      );
      await vault.savePassword(
        profileId: 'profile-b',
        securityFingerprint: 'profile-b-fingerprint',
        password: 'secret-b',
      );

      expect(backingStore.values, hasLength(2));
      expect(await vault.readPassword(
        profileId: 'profile-a',
        securityFingerprint: 'profile-a-fingerprint',
      ), 'secret-a');
      expect(await vault.readPassword(
        profileId: 'profile-b',
        securityFingerprint: 'profile-b-fingerprint',
      ), 'secret-b');

      await vault.deletePassword(
        profileId: 'profile-a',
        securityFingerprint: 'profile-a-fingerprint',
      );
      expect(await vault.readPassword(
        profileId: 'profile-a',
        securityFingerprint: 'profile-a-fingerprint',
      ), isNull);
      expect(await vault.readPassword(
        profileId: 'profile-b',
        securityFingerprint: 'profile-b-fingerprint',
      ), 'secret-b');
      expect(backingStore.values.keys.toSet(), {
        'dashboard.sqlserver.password.profile-b',
      });
    });

    test('rejects malformed profile ids before touching secure storage', () async {
      final backingStore = _FakeSecureKeyValueStore();
      final vault = FlutterSecureCredentialVault(storage: backingStore);

      await expectLater(
        vault.savePassword(
          profileId: '../other',
          securityFingerprint: 'valid-fingerprint',
          password: 'secret',
        ),
        throwsArgumentError,
      );
      expect(backingStore.values, isEmpty);
    });

    test('changed profile fingerprint cannot retrieve password or open session',
        () async {
      final backingStore = _FakeSecureKeyValueStore();
      final vault = FlutterSecureCredentialVault(storage: backingStore);
      final originalProfile = _profile();
      await vault.savePassword(
        profileId: originalProfile.id,
        securityFingerprint: originalProfile.securityFingerprint,
        password: 'secret',
      );
      final changedProfile = _profile(host: 'other.example.test');
      var sessionFactoryCalled = false;
      final connector = SqlServerConnector(
        credentialVault: vault,
        sessionFactory: ({
          required profile,
          required password,
          required policy,
          required connectionTimeout,
          required queryTimeout,
        }) async {
          sessionFactoryCalled = true;
          return _FakeSqlServerSession();
        },
      );

      await expectLater(
        connector.testConnection(changedProfile),
        throwsA(isA<SqlServerConnectorException>().having(
          (error) => error.code,
          'code',
          'credentialMissing',
        )),
      );
      expect(
        await vault.readPassword(
          profileId: changedProfile.id,
          securityFingerprint: changedProfile.securityFingerprint,
        ),
        isNull,
      );
      expect(sessionFactoryCalled, isFalse);
    });
  });

  group('safe connection diagnostics', () {
    final cases = <(Object, String)>[
      (const SocketException('SECRET_NETWORK_SENTINEL'), 'networkFailed'),
      (TimeoutException('SECRET_TIMEOUT_SENTINEL'), 'connectionTimeout'),
      (const HandshakeException('SECRET_TLS_SENTINEL'), 'tlsFailed'),
      (ArgumentError('SECRET_NATIVE_SENTINEL'), 'connectionFailed'),
      (const MssqlException('SECRET_DRIVER_SENTINEL'), 'connectionFailed'),
      (Exception('SECRET_UNKNOWN_SENTINEL'), 'connectionFailed'),
    ];
    for (final (failure, expectedCode) in cases) {
      test('maps $expectedCode without exposing driver contents', () async {
        final connector = SqlServerConnector(
          credentialVault: _FakeCredentialVault({'profile-1': 'secret'}),
          sessionFactory: ({
            required profile,
            required password,
            required policy,
            required connectionTimeout,
            required queryTimeout,
          }) async => throw failure,
        );
        await expectLater(
          connector.testConnection(_profile()),
          throwsA(isA<SqlServerConnectorException>()
              .having((error) => error.code, 'code', expectedCode)
              .having((error) => error.toString(), 'safe text',
                  isNot(contains('SECRET_')))),
        );
      });
    }
  });

  group('SQL Server connector query boundary', () {
    test('compatibility consent changes credential binding and policy', () async {
      final secure = _profile();
      const compatibility = SqlServerConnectionProfile(id: 'profile-1', name: 'Example', host: 'sql.example.test', database: 'reporting', username: 'dashboard_reader', trustServerCertificate: true);
      expect(compatibility.securityFingerprint, isNot(secure.securityFingerprint));
      SqlServerConnectionPolicy? opened;
      final connector = SqlServerConnector(
        credentialVault: _FakeCredentialVault({'profile-1': 'secret'}),
        sessionFactory: ({required profile, required password, required policy, required connectionTimeout, required queryTimeout}) async {
          opened = policy;
          return _FakeSqlServerSession();
        },
      );
      await connector.testConnection(compatibility);
      expect(opened?.encrypt, isTrue);
      expect(opened?.trustServerCertificate, isTrue);
    });

    test('catalog override does not change saved profile credential binding', () async {
      final session = _FakeSqlServerSession();
      SqlServerConnectionPolicy? opened;
      final connector = SqlServerConnector(
        credentialVault: _FakeCredentialVault({'profile-1': 'secret'}),
        sessionFactory: ({required profile, required password, required policy, required connectionTimeout, required queryTimeout}) async {
          expect(profile.database, 'reporting');
          opened = policy;
          return session;
        },
      );
      await connector.discoverTables(_profile(), catalog: 'other_database');
      expect(opened?.catalog, 'other_database');
    });

    test('uses TLS validation and emits only bounded SELECT statements',
        () async {
      final session = _FakeSqlServerSession();
      SqlServerConnectionPolicy? openedPolicy;
      final connector = SqlServerConnector(
        credentialVault: _FakeCredentialVault({'profile-1': 'secret'}),
        sessionFactory: ({
          required profile,
          required password,
          required policy,
          required connectionTimeout,
          required queryTimeout,
        }) async {
          expect(password, 'secret');
          openedPolicy = policy;
          return session;
        },
      );
      final profile = _profile();

      await connector.testConnection(profile);
      final tables = await connector.discoverTables(profile);
      final columns = await connector.discoverColumns(profile, tables.single);
      final preview = await connector.readPreview(
        profile,
        table: tables.single,
        columns: [columns.single.name],
        rowLimit: 10,
      );

      expect(preview, [<String, Object?>{'amount': 42}]);
      expect(openedPolicy?.encrypt, isTrue);
      expect(openedPolicy?.trustServerCertificate, isFalse);
      expect(openedPolicy?.readOnlyIntent, isTrue);
      expect(session.calls, hasLength(4));
      expect(
        session.calls.every((call) => call.sql.startsWith('SELECT')),
        isTrue,
      );
      expect(
        session.calls.map((call) => call.sql),
        everyElement(isNot(contains(' INSERT '))),
      );
      expect(session.calls.last.parameters['rowLimit'], 10);
      expect(session.closed, isTrue);
    });

    test('uses profile connection timeout and certificate hostname', () async {
      final session = _FakeSqlServerSession();
      SqlServerConnectionPolicy? openedPolicy;
      Duration? openedTimeout;
      final connector = SqlServerConnector(
        credentialVault: _FakeCredentialVault({'profile-1': 'secret'}),
        sessionFactory: ({
          required profile,
          required password,
          required policy,
          required connectionTimeout,
          required queryTimeout,
        }) async {
          openedPolicy = policy;
          openedTimeout = connectionTimeout;
          return session;
        },
      );

      await connector.testConnection(_profile(
        connectTimeoutSeconds: 37,
        certificateHostName: 'sql.internal.example',
      ));
      expect(openedPolicy?.hostNameInCertificate, 'sql.internal.example');
      expect(openedPolicy?.trustedCertificateFile, isNull);
      expect(openedTimeout, const Duration(seconds: 37));
      expect(openedPolicy?.encrypt, isTrue);
      expect(openedPolicy?.trustServerCertificate, isFalse);
    });

    test('escapes SQL Server identifiers and bounds preview rows', () async {
      final session = _FakeSqlServerSession();
      final connector = _connector(session);
      const unsafeTable = SqlServerTableReference(
        schema: 'dbo]; DROP TABLE Customers;--',
        name: 'Orders',
      );

      await connector.readPreview(
        _profile(),
        table: unsafeTable,
        columns: const ['Amount]; DELETE FROM Orders;--'],
        rowLimit: SqlServerConnector.maximumPreviewRows,
      );

      final statement = session.calls.single.sql;
      expect(statement, startsWith('SELECT TOP (@rowLimit) '));
      expect(
        statement,
        equals(
          'SELECT TOP (@rowLimit) [Amount]]; DELETE FROM Orders;--] '
          'FROM [dbo]]; DROP TABLE Customers;--].[Orders]',
        ),
      );
      expect(session.calls.single.parameters['rowLimit'],
          SqlServerConnector.maximumPreviewRows);
    });

    test('rejects a preview row limit above the connector cap', () async {
      final session = _FakeSqlServerSession();
      final connector = _connector(session);

      expect(
        () => connector.readPreview(
          _profile(),
          table: const SqlServerTableReference(schema: 'dbo', name: 'Orders'),
          columns: const ['Amount'],
          rowLimit: SqlServerConnector.maximumPreviewRows + 1,
        ),
        throwsA(isA<SqlServerConnectorException>().having(
          (error) => error.code,
          'code',
          'rowLimitInvalid',
        )),
      );
      expect(session.calls, isEmpty);
    });

    test('caps metadata discovery parameters', () async {
      final session = _FakeSqlServerSession();
      final connector = _connector(session);

      await connector.discoverTables(_profile());
      await connector.discoverColumns(
        _profile(),
        const SqlServerTableReference(schema: 'dbo', name: 'Orders'),
      );

      expect(
        session.calls[0].parameters['rowLimit'],
        SqlServerConnector.maximumTableResults + 1,
      );
      expect(
        session.calls[1].parameters['rowLimit'],
        SqlServerConnector.maximumColumnResults + 1,
      );
    });
  });
}

SqlServerConnectionProfile _profile({
  String id = 'profile-1',
  String host = 'sql.example.test',
  int port = 1433,
  String database = 'reporting',
  String username = 'dashboard_reader',
  int connectTimeoutSeconds = 12,
  String? certificateHostName,
  String? trustCertificateId,
  String? trustCertificateFingerprint,
  bool trustCertificateConfirmed = false,
}) =>
    SqlServerConnectionProfile(
      id: id,
      name: 'Reporting',
      host: host,
      port: port,
      database: database,
      username: username,
      connectTimeoutSeconds: connectTimeoutSeconds,
      certificateHostName: certificateHostName,
      trustCertificateId: trustCertificateId,
      trustCertificateFingerprint: trustCertificateFingerprint,
      trustCertificateConfirmed: trustCertificateConfirmed,
    );

const _certificateFingerprint =
    '0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef';

class _FakeCertificateTrustStore extends CertificateTrustStore {
  _FakeCertificateTrustStore({required this.onResolve});

  final Future<String> Function(
    String id, {
    required String? expectedFingerprintSha256,
  }) onResolve;

  @override
  Future<String> resolvePath(
    String id, {
    required String? expectedFingerprintSha256,
  }) =>
      onResolve(id, expectedFingerprintSha256: expectedFingerprintSha256);
}

SqlServerConnector _connector(_FakeSqlServerSession session) => SqlServerConnector(
      credentialVault: _FakeCredentialVault({'profile-1': 'secret'}),
      sessionFactory: ({
        required profile,
        required password,
        required policy,
        required connectionTimeout,
        required queryTimeout,
      }) async => session,
    );

class _FakeCredentialVault implements CredentialVault {
  _FakeCredentialVault(this.passwords);

  final Map<String, String> passwords;

  @override
  Future<void> deletePassword({
    required String profileId,
    String? securityFingerprint,
  }) async {
    passwords.remove(profileId);
  }

  @override
  Future<String?> readPassword({
    required String profileId,
    required String securityFingerprint,
  }) async =>
      passwords[profileId];

  @override
  Future<void> savePassword({
    required String profileId,
    required String securityFingerprint,
    required String password,
  }) async {
    passwords[profileId] = password;
  }
}

class _FakeSecureKeyValueStore implements SecureKeyValueStore {
  final Map<String, String> values = {};

  @override
  Future<void> delete({required String key}) async {
    values.remove(key);
  }

  @override
  Future<String?> read({required String key}) async => values[key];

  @override
  Future<void> write({required String key, required String value}) async {
    values[key] = value;
  }
}

class _FakeQueryCall {
  const _FakeQueryCall(this.sql, this.parameters);

  final String sql;
  final Map<String, Object?> parameters;
}

class _FakeSqlServerSession implements SqlServerSession {
  final List<_FakeQueryCall> calls = [];
  bool closed = false;

  @override
  Future<void> close() async {
    closed = true;
  }

  @override
  Future<List<Map<String, Object?>>> query(
    String sql, {
    required Map<String, Object?> parameters,
    required Duration timeout,
  }) async {
    calls.add(_FakeQueryCall(sql, Map.of(parameters)));
    if (sql.contains('dashboard_connection_ok')) {
      return [<String, Object?>{'dashboard_connection_ok': 1}];
    }
    if (sql.contains('INFORMATION_SCHEMA.TABLES')) {
      return [<String, Object?>{'TABLE_SCHEMA': 'dbo', 'TABLE_NAME': 'Orders'}];
    }
    if (sql.contains('INFORMATION_SCHEMA.COLUMNS')) {
      return [<String, Object?>{'COLUMN_NAME': 'amount', 'ORDINAL_POSITION': 1}];
    }
    return [<String, Object?>{'amount': 42}];
  }
}
