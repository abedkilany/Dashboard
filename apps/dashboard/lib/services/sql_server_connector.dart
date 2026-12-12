import 'package:mssql_driver_with_native_tls/mssql_driver_with_native_tls.dart';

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

/// Fixed connector security options. App callers cannot disable TLS or
/// certificate validation through a saved profile.
class SqlServerConnectionPolicy {
  const SqlServerConnectionPolicy({
    this.encrypt = true,
    this.trustServerCertificate = false,
    this.readOnlyIntent = true,
  });

  final bool encrypt;
  final bool trustServerCertificate;

  /// ApplicationIntent=ReadOnly requests routing to a readable replica. The
  /// server does not treat this as an authorization policy.
  final bool readOnlyIntent;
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
    Duration connectionTimeout = const Duration(seconds: 12),
    Duration queryTimeout = const Duration(seconds: 20),
    SqlServerSessionFactory? sessionFactory,
  })  : _credentialVault = credentialVault,
        _connectionTimeout = connectionTimeout,
        _queryTimeout = queryTimeout,
        _sessionFactory = sessionFactory ?? _openMssqlSession;

  static const int maximumTableResults = 500;
  static const int maximumColumnResults = 256;
  static const int maximumPreviewRows = 100;
  static const int maximumPreviewColumns = 16;
  static const connectionPolicy = SqlServerConnectionPolicy();

  final CredentialVault _credentialVault;
  final Duration _connectionTimeout;
  final Duration _queryTimeout;
  final SqlServerSessionFactory _sessionFactory;

  /// Opens a TLS-validated connection and runs a constant read-only probe.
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

  /// Lists at most [maximumTableResults] base tables from INFORMATION_SCHEMA.
  Future<List<SqlServerTableReference>> discoverTables(
    SqlServerConnectionProfile profile,
  ) =>
      _withConnection(profile, (connection) async {
        final rows = await connection.query(
          'SELECT TOP (@rowLimit) TABLE_SCHEMA, TABLE_NAME '
          'FROM INFORMATION_SCHEMA.TABLES '
          'WHERE TABLE_TYPE = @tableType '
          'ORDER BY TABLE_SCHEMA, TABLE_NAME',
          parameters: const <String, Object?>{
            'tableType': 'BASE TABLE',
            'rowLimit': maximumTableResults,
          },
          timeout: _queryTimeout,
        );
        return List<SqlServerTableReference>.unmodifiable(
          rows.map(
            (row) => SqlServerTableReference(
              schema: row['TABLE_SCHEMA'] as String,
              name: row['TABLE_NAME'] as String,
            ),
          ),
        );
      });

  /// Lists at most [maximumColumnResults] columns using parameterized metadata.
  Future<List<SqlServerColumnReference>> discoverColumns(
    SqlServerConnectionProfile profile,
    SqlServerTableReference table,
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
            'rowLimit': maximumColumnResults,
          },
          timeout: _queryTimeout,
        );
        return List<SqlServerColumnReference>.unmodifiable(
          rows.map(
            (row) => SqlServerColumnReference(
              name: row['COLUMN_NAME'] as String,
              ordinal: row['ORDINAL_POSITION'] as int,
            ),
          ),
        );
      });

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
    });
  }

  Future<T> _withConnection<T>(
    SqlServerConnectionProfile profile,
    Future<T> Function(SqlServerSession connection) operation,
  ) async {
    final validationCode = profile.validationErrorCode();
    if (validationCode != null) {
      throw SqlServerConnectorException(validationCode);
    }
    late final String? password;
    try {
      password = await _credentialVault.readPassword(profileId: profile.id);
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
        policy: connectionPolicy,
        connectionTimeout: _connectionTimeout,
        queryTimeout: _queryTimeout,
      );
    } catch (_) {
      throw const SqlServerConnectorException('connectionFailed');
    }

    try {
      return await operation(connection);
    } on SqlServerConnectorException {
      rethrow;
    } catch (_) {
      throw const SqlServerConnectorException('queryFailed');
    } finally {
      try {
        await connection.close();
      } catch (_) {
        // Do not replace the operation outcome with driver cleanup details.
      }
    }
  }

  static Future<SqlServerSession> _openMssqlSession({
    required SqlServerConnectionProfile profile,
    required String password,
    required SqlServerConnectionPolicy policy,
    required Duration connectionTimeout,
    required Duration queryTimeout,
  }) async {
    final connection = await MssqlConnection.connect(
      host: profile.host.trim(),
      port: profile.port,
      user: profile.username,
      password: password,
      database: profile.database,
      encrypt: policy.encrypt,
      trustServerCertificate: policy.trustServerCertificate,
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
