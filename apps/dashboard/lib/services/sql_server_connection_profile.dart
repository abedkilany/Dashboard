/// Non-secret SQL Server connection settings stored in the local profile DB.
///
/// The password is intentionally not part of this value object. Store it via
/// [CredentialVault] so SQLite backups and data exports cannot contain it.
class SqlServerConnectionProfile {
  const SqlServerConnectionProfile({
    required this.id,
    required this.name,
    required this.host,
    required this.database,
    required this.username,
    this.port = 1433,
  });

  final String id;
  final String name;
  final String host;
  final int port;
  final String database;
  final String username;

  /// Returns a stable validation code; connection errors never include the
  /// profile password or raw connection string.
  String? validationErrorCode() {
    if (!RegExp(r'^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$').hasMatch(id)) {
      return 'profileIdInvalid';
    }
    if (name.trim().isEmpty || name.length > 100) return 'profileNameInvalid';
    if (host.trim().isEmpty ||
        host.length > 253 ||
        RegExp(r'[\s/\\@]').hasMatch(host)) {
      return 'hostInvalid';
    }
    if (port < 1 || port > 65535) return 'portInvalid';
    if (database.trim().isEmpty || database.length > 128) {
      return 'databaseInvalid';
    }
    if (username.trim().isEmpty || username.length > 128) {
      return 'usernameInvalid';
    }
    return null;
  }
}
