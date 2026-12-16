import 'dart:async';
import 'dart:convert';
import 'package:path/path.dart' as p;
import 'dart:io';

import 'package:mssql_driver_with_native_tls/mssql_driver_with_native_tls.dart';

import 'certificate_trust_store.dart';
import 'credential_vault.dart';
import 'sql_server_connection_profile.dart';

/// Stable failure code safe to show in the UI. It never exposes driver text,
/// host credentials, SQL values, or server response contents.
class SqlServerConnectorException implements Exception {
  const SqlServerConnectorException(this.code);

  final String code;

  @override
  String toString() => 'SqlServerConnectorException($code)';
}

class SqlServerTableReference {
  const SqlServerTableReference({required this.schema, required this.name});

  final String schema;
  final String name;
}

class SqlServerColumnReference {
  const SqlServerColumnReference({required this.name, required this.ordinal});

  final String name;
  final int ordinal;
}

/// Driver-independent session surface. This permits query generation to be
/// tested without a live SQL Server.
abstract interface class SqlServerSession {
  Future<List<Map<String, Object?>>> query(
    String sql, {
    required Map<String, Object?> parameters,
    required Duration timeout,
  });

  Future<void> close();
}

typedef SqlServerSessionFactory = Future<SqlServerSession> Function({
  required SqlServerConnectionProfile profile,
  required String password,
  required SqlServerConnectionPolicy policy,
  required Duration connectionTimeout,
  required Duration queryTimeout,
});

/// TLS encryption is always required. Explicit profile consent can enable
/// server-certificate compatibility mode without automatic downgrade.
class SqlServerConnectionPolicy {
  const SqlServerConnectionPolicy({
    this.encrypt = true,
    this.trustServerCertificate = false,
    this.readOnlyIntent = true,
    this.hostNameInCertificate,
    this.trustedCertificateFile,
    this.catalog,
  });

  final bool encrypt;
  final bool trustServerCertificate;

  /// ApplicationIntent=ReadOnly requests routing to a readable replica. The
  /// server does not treat this as an authorization policy.
  final bool readOnlyIntent;

  /// Optional DNS name used for TLS SNI and certificate hostname validation.
  /// When absent, the profile host is used.
  final String? hostNameInCertificate;

  /// Optional PEM CA file for native OpenSSL verification. The driver uses
  /// this in place of OpenSSL default trust paths when supplied.
  final String? trustedCertificateFile;
  final String? catalog;
}

/// SQL Server connector limited to metadata discovery and bounded table reads.
///
/// There is deliberately no API for submitting arbitrary SQL. All generated
/// SQL is a fixed SELECT, values are passed as parameters, and identifiers are
/// quoted by this service. A customer-side read-only DB principal is still
/// required: the TDS ApplicationIntent flag is not an authorization boundary.
class SqlServerConnector {
  SqlServerConnector({
    required CredentialVault credentialVault,
    CertificateTrustStore? certificateTrustStore,
    Duration? connectionTimeout,
    Duration queryTimeout = const Duration(seconds: 20),
    SqlServerSessionFactory? sessionFactory,
  })  : _credentialVault = credentialVault,
        _certificateTrustStore =
            certificateTrustStore ?? CertificateTrustStore(),
        _connectionTimeout = connectionTimeout,
        _queryTimeout = queryTimeout,
        _sessionFactory = sessionFactory ?? _openMssqlSession;

  static const int maximumTableResults = 10000;
  static const int maximumColumnResults = 1024;
  static const int maximumPreviewRows = 100;
  static const int maximumPreviewColumns = 16;
  static const connectionPolicy = SqlServerConnectionPolicy();

  final CredentialVault _credentialVault;
  final CertificateTrustStore _certificateTrustStore;
  final Duration? _connectionTimeout;
  final Duration _queryTimeout;
  final SqlServerSessionFactory _sessionFactory;

  /// Opens an encrypted connection under the selected certificate policy and runs a constant read-only probe.
  Future<void> testConnection(SqlServerConnectionProfile profile) async {
    await _withConnection<void>(profile, (connection) async {
      final rows = await connection.query(
        'SELECT CAST(1 AS int) AS dashboard_connection_ok',
        parameters: const <String, Object?>{},
        timeout: _queryTimeout,
      );
      if (rows.length != 1 || rows.single['dashboard_connection_ok'] != 1) {
        throw const SqlServerConnectorException('connectionCheckFailed');
      }
    });
  }

  /// Enumerates visible, online databases accessible by this SQL login.
  Future<List<String>> discoverDatabases(SqlServerConnectionProfile profile) =>
      _withConnection(profile, (connection) async {
        final rows = await connection.query(
          'SELECT TOP (@rowLimit) name FROM sys.databases WHERE state = 0 AND HAS_DBACCESS(name) = 1 ORDER BY name',
          parameters: const <String, Object?>{'rowLimit': maximumTableResults + 1},
          timeout: _queryTimeout,
        );
        if (rows.length > maximumTableResults) {
          throw const SqlServerConnectorException('catalogLimitExceeded');
        }
        return List<String>.unmodifiable(rows.map((row) => row['name'] as String));
      }, catalog: 'master');

  /// Enumerates base tables. Explicitly fails rather than silently truncating.
  Future<List<SqlServerTableReference>> discoverTables(
    SqlServerConnectionProfile profile, {String? catalog}
  ) =>
      _withConnection(profile, (connection) async {
        final rows = await connection.query(
          'SELECT TOP (@rowLimit) TABLE_SCHEMA, TABLE_NAME '
          'FROM INFORMATION_SCHEMA.TABLES '
          'WHERE TABLE_TYPE = @tableType '
          'ORDER BY TABLE_SCHEMA, TABLE_NAME',
          parameters: const <String, Object?>{
            'tableType': 'BASE TABLE',
            'rowLimit': maximumTableResults + 1,
          },
          timeout: _queryTimeout,
        );
        if (rows.length > maximumTableResults) {
          throw const SqlServerConnectorException('catalogLimitExceeded');
        }
        return List<SqlServerTableReference>.unmodifiable(
          rows.map(
            (row) => SqlServerTableReference(
              schema: row['TABLE_SCHEMA'] as String,
              name: row['TABLE_NAME'] as String,
            ),
          ),
        );
      }, catalog: catalog);

  /// Lists columns using parameterized metadata.
  Future<List<SqlServerColumnReference>> discoverColumns(
    SqlServerConnectionProfile profile,
    SqlServerTableReference table, {String? catalog}
  ) =>
      _withConnection(profile, (connection) async {
        final rows = await connection.query(
          'SELECT TOP (@rowLimit) COLUMN_NAME, ORDINAL_POSITION '
          'FROM INFORMATION_SCHEMA.COLUMNS '
          'WHERE TABLE_SCHEMA = @schema AND TABLE_NAME = @table '
          'ORDER BY ORDINAL_POSITION',
          parameters: <String, Object?>{
            'schema': table.schema,
            'table': table.name,
            'rowLimit': maximumColumnResults + 1,
          },
          timeout: _queryTimeout,
        );
        if (rows.length > maximumColumnResults) {
          throw const SqlServerConnectorException('catalogLimitExceeded');
        }
        return List<SqlServerColumnReference>.unmodifiable(
          rows.map(
            (row) => SqlServerColumnReference(
              name: row['COLUMN_NAME'] as String,
              ordinal: row['ORDINAL_POSITION'] as int,
            ),
          ),
        );
      }, catalog: catalog);

  /// Reads a small preview from a selected table and column list.
  ///
  /// This method creates a SELECT with hard row and response-size caps. It
  /// accepts identifiers only, not free-form SQL, filters, joins, or DML. Caps
  /// are prototype safeguards, not reviewed product performance budgets.
  Future<List<Map<String, Object?>>> readPreview(
    SqlServerConnectionProfile profile, {
    required SqlServerTableReference table,
    required List<String> columns,
    int rowLimit = 100,
    String? catalog,
  }) {
    if (rowLimit < 1 || rowLimit > maximumPreviewRows) {
      throw const SqlServerConnectorException('rowLimitInvalid');
    }
    if (columns.isEmpty || columns.length > maximumPreviewColumns) {
      throw const SqlServerConnectorException('columnSelectionInvalid');
    }
    if (columns.toSet().length != columns.length) {
      throw const SqlServerConnectorException('columnSelectionInvalid');
    }
    final projection = columns.map(_quoteIdentifier).join(', ');
    final qualifiedTable =
        '${_quoteIdentifier(table.schema)}.${_quoteIdentifier(table.name)}';
    final sql = 'SELECT TOP (@rowLimit) $projection FROM $qualifiedTable';
    return _withConnection(profile, (connection) async {
      final rows = await connection.query(
        sql,
        parameters: <String, Object?>{'rowLimit': rowLimit},
        timeout: _queryTimeout,
      );
      return List<Map<String, Object?>>.unmodifiable(
        rows.map((row) => Map<String, Object?>.unmodifiable(row)),
      );
    }, catalog: catalog);
  }

  Future<T> _withConnection<T>(
    SqlServerConnectionProfile profile,
    Future<T> Function(SqlServerSession connection) operation, {
    String? catalog,
  }) async {
    final validationCode = profile.validationErrorCode();
    if (validationCode != null) {
      throw SqlServerConnectorException(validationCode);
    }
    if (catalog != null && (catalog.isEmpty || catalog.length > 128)) {
      throw const SqlServerConnectorException('databaseInvalid');
    }
    String? trustedCertificateFile;
    final trustCertificateId = profile.trustCertificateId;
    if (trustCertificateId != null) {
      if (!profile.trustCertificateConfirmed) {
        throw const SqlServerConnectorException(
          'certificateTrustConfirmationRequired',
        );
      }
      if (!Platform.isWindows) {
        throw const SqlServerConnectorException('certificateTrustUnavailable');
      }
      try {
        trustedCertificateFile =
            await _certificateTrustStore.resolvePath(
          trustCertificateId,
          expectedFingerprintSha256: profile.trustCertificateFingerprint,
        );
      } catch (_) {
        throw const SqlServerConnectorException('certificateTrustUnavailable');
      }
    }
    late final String? password;
    try {
      password = await _credentialVault.readPassword(
        profileId: profile.id,
        securityFingerprint: profile.securityFingerprint,
      );
    } catch (_) {
      throw const SqlServerConnectorException('credentialUnavailable');
    }
    if (password == null || password.isEmpty) {
      throw const SqlServerConnectorException('credentialMissing');
    }

    late final SqlServerSession connection;
    try {
      connection = await _sessionFactory(
        profile: profile,
        password: password,
        policy: SqlServerConnectionPolicy(
          catalog: catalog,
          trustServerCertificate: profile.trustServerCertificate,
          hostNameInCertificate: profile.certificateHostName?.trim(),
          trustedCertificateFile: trustedCertificateFile,
        ),
        connectionTimeout: _connectionTimeout ??
            Duration(seconds: profile.connectTimeoutSeconds),
        queryTimeout: _queryTimeout,
      );
    } on SqlServerConnectorException {
      rethrow;
    } catch (error) {
      throw SqlServerConnectorException(_failureCode(error, opening: true));
    }

    try {
      return await operation(connection);
    } on SqlServerConnectorException {
      rethrow;
    } catch (error) {
      throw SqlServerConnectorException(_failureCode(error, opening: false));
    } finally {
      try {
        await connection.close();
      } catch (_) {
        // Do not replace the operation outcome with driver cleanup details.
      }
    }
  }

  // Translate only recognized driver/OS signals into fixed, non-secret codes.
  // Never expose arbitrary exception strings, host names or server replies.
  static String _failureCode(Object error, {required bool opening}) {
    if (error is TimeoutException) {
      return opening ? 'connectionTimeout' : 'queryTimeout';
    }
    if (error is HandshakeException || error is TlsException) {
      return 'tlsFailed';
    }
    if (error is SocketException) {
      final osCode = error.osError?.errorCode;
      if (osCode == 10060 || osCode == 110 || osCode == 60) {
        return opening ? 'connectionTimeout' : 'queryTimeout';
      }
      return 'networkFailed';
    }
    if (error is MssqlException) {
      final code = error.errorCode;
      if (const {18452, 18456, 18470, 18487, 18488}.contains(code)) {
        return 'loginRejected';
      }
      if (const {4060, 916, 942, 945}.contains(code)) {
        return 'databaseUnavailable';
      }
      if (const {229, 230, 262, 297}.contains(code)) {
        return 'permissionDenied';
      }
      // A nonzero unrecognized server error can contain arbitrary text;
      // do not infer a category from that message.
      if (code != null && code != 0) {
        return opening ? 'connectionFailed' : 'queryFailed';
      }
    }
    return opening ? 'connectionFailed' : 'queryFailed';
  }

  static Future<SqlServerSession> _openMssqlSession({
    required SqlServerConnectionProfile profile,
    required String password,
    required SqlServerConnectionPolicy policy,
    required Duration connectionTimeout,
    required Duration queryTimeout,
  }) async {
    // Windows standard path uses the same in-box System.Data.SqlClient provider
    // proven by the owner's PowerShell trial. The existing custom-CA path is
    // retained only when explicitly configured; never silently downgrade.
    if (policy.trustServerCertificate && !Platform.isWindows) {
      throw const SqlServerConnectorException('nativeTlsUnavailable');
    }
    if (Platform.isWindows && policy.trustedCertificateFile == null &&
        policy.hostNameInCertificate == null) {
      return _WindowsSqlServerSession(profile, password, policy, connectionTimeout);
    }
    final connection = await MssqlConnection.connect(
      host: profile.host.trim(),
      port: profile.port,
      user: profile.username,
      password: password,
      database: policy.catalog ?? profile.database,
      encrypt: policy.encrypt,
      trustServerCertificate: policy.trustServerCertificate,
      trustedCertificateFile: policy.trustedCertificateFile,
      hostNameInCertificate:
          policy.hostNameInCertificate ?? profile.host.trim(),
      timeout: connectionTimeout,
      queryTimeout: queryTimeout,
      readOnlyIntent: policy.readOnlyIntent,
      protocolLimits: const MssqlProtocolLimits(
        maximumTokenBytes: 1024 * 1024,
        maximumValueBytes: 16 * 1024,
        maximumPlpChunkBytes: 16 * 1024,
        maximumColumns: maximumPreviewColumns,
        maximumResultSets: 1,
      ),
    );
    return _MssqlSqlServerSession(connection);
  }

  static String _quoteIdentifier(String value) {
    if (value.isEmpty || value.length > 128) {
      throw const SqlServerConnectorException('identifierInvalid');
    }
    // SQL Server bracket quoting escapes a closing bracket by doubling it.
    return '[${value.replaceAll(']', ']]')}]';
  }
}

class _MssqlSqlServerSession implements SqlServerSession {
  const _MssqlSqlServerSession(this._connection);

  final MssqlConnection _connection;

  @override
  Future<List<Map<String, Object?>>> query(
    String sql, {
    required Map<String, Object?> parameters,
    required Duration timeout,
  }) async {
    final result = await _connection.query(sql, parameters, timeout);
    return List<Map<String, Object?>>.unmodifiable(
      result.rows.map((row) => Map<String, Object?>.unmodifiable({
            for (var i = 0; i < row.columnNames.length; i++)
              row.columnNames[i]: row.valueAt(i),
          })),
    );
  }

  @override
  Future<void> close() => _connection.close();
}

 
/// One bounded, private redirected-pipe invocation per query. The helper
/// closes its connection on every invocation. No secret in argv, environment,
/// temporary files, logs or connection-string persistence.
class _WindowsSqlServerSession implements SqlServerSession {
  _WindowsSqlServerSession(this.profile, this.password, this.policy, this.connectTimeout);
  final SqlServerConnectionProfile profile;
  final String password;
  final SqlServerConnectionPolicy policy;
  final Duration connectTimeout;

  @override
  Future<List<Map<String, Object?>>> query(
    String sql, {
    required Map<String, Object?> parameters,
    required Duration timeout,
  }) async {
    final executable = p.join(p.dirname(Platform.resolvedExecutable), 'dashboard_sqlserver_bridge.exe');
    if (!await File(executable).exists()) {
      throw const SqlServerConnectorException('nativeTlsUnavailable');
    }
    Process? child;
    try {
      final proc = await Process.start(executable, const [], runInShell: false);
      child = proc;
      final output = proc.stdout.transform(utf8.decoder).join();
      final errors = proc.stderr.drain<void>();
      final result = Future.wait<dynamic>([output, errors, proc.exitCode]);
      proc.stdin.add(utf8.encode(jsonEncode({
        'host': profile.host.trim(),
        'port': profile.port,
        'database': policy.catalog ?? profile.database,
        'username': profile.username,
        'password': password,
        'trustServerCertificate': policy.trustServerCertificate,
        'connectTimeout': connectTimeout.inSeconds,
        'queryTimeout': timeout.inSeconds,
        'sql': sql,
        'parameters': parameters,
      })));
      await proc.stdin.close();
      final parts = await result.timeout(connectTimeout + timeout + const Duration(seconds: 5));
      if (parts[2] != 0) {
        throw const SqlServerConnectorException('nativeTlsUnavailable');
      }
      final message = jsonDecode(parts[0] as String) as Map<String, dynamic>;
      if (message['ok'] != true) {
        final code = message['code'];
        const allowed = {'tlsFailed', 'networkFailed', 'connectionTimeout',
          'queryTimeout', 'loginRejected', 'databaseUnavailable', 'permissionDenied',
          'connectionFailed', 'queryFailed', 'catalogLimitExceeded'};
        throw SqlServerConnectorException(allowed.contains(code) ? code as String : 'queryFailed');
      }
      return List<Map<String, Object?>>.unmodifiable(
        (message['rows'] as List).map((row) => Map<String, Object?>.unmodifiable(row as Map)),
      );
    } on TimeoutException {
      throw const SqlServerConnectorException('queryTimeout');
    } on SqlServerConnectorException {
      rethrow;
    } catch (_) {
      throw const SqlServerConnectorException('nativeTlsUnavailable');
    } finally {
      child?.kill();
    }
  }

  @override
  Future<void> close() async {}
}
