import 'dart:convert';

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
    this.connectTimeoutSeconds = 12,
    this.certificateHostName,
    this.trustCertificateId,
    this.trustCertificateFingerprint,
    this.trustCertificateConfirmed = false,
    this.trustServerCertificate = false,
  });

  final String id;
  final String name;
  final String host;
  final int port;
  final String database;
  final String username;
  final int connectTimeoutSeconds;
  final String? certificateHostName;
  final String? trustCertificateId;
  final String? trustCertificateFingerprint;
  final bool trustCertificateConfirmed;
  /// Explicitly approved compatibility mode: encrypted but server identity unverified.
  final bool trustServerCertificate;

  /// Stable non-secret binding used to invalidate credentials/consent after a
  /// connection or TLS policy change. It is stored beside the profile only.
  String get securityFingerprint {
    final values = <String>[
      host.trim().toLowerCase(),
      port.toString(),
      database, // Preserve exact bytes, including case and whitespace.
      username, // Preserve exact bytes for case-sensitive installations.
      trustServerCertificate ? 'tls-unverified-v1' : 'tls-required-v1',
      connectTimeoutSeconds.toString(),
      certificateHostName?.trim().toLowerCase() ?? '',
      trustCertificateId ?? '',
      trustCertificateFingerprint?.toLowerCase() ?? '',
    ];
    // Length prefixes make the tuple unambiguous even when fields contain
    // punctuation or Unicode. Byte lengths make encoding canonical.
    return values.map((value) => '${utf8.encode(value).length}:$value').join();
  }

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
    if (connectTimeoutSeconds < 1 || connectTimeoutSeconds > 60) {
      return 'connectTimeoutInvalid';
    }
    if (trustServerCertificate && (trustCertificateId != null || certificateHostName != null)) {
      return 'certificateTrustModeConflict';
    }
    final certificateHostNameValue = certificateHostName?.trim();
    if (certificateHostNameValue != null &&
        (certificateHostNameValue.isEmpty ||
            certificateHostNameValue.length > 253 ||
            RegExp(r'[\s/\\@]').hasMatch(certificateHostNameValue))) {
      return 'certificateHostNameInvalid';
    }
    final certificateFingerprint = trustCertificateFingerprint;
    if (certificateFingerprint != null &&
        !RegExp(r'^[a-fA-F0-9]{64}$').hasMatch(certificateFingerprint)) {
      return 'certificateFingerprintInvalid';
    }
    if (trustCertificateId == null && certificateFingerprint != null) {
      return 'certificateFingerprintInvalid';
    }
    if (trustCertificateId != null && certificateFingerprint == null) {
      return 'certificateFingerprintMissing';
    }
    if (trustCertificateConfirmed && trustCertificateId == null) {
      return 'certificateConsentInvalid';
    }
    return null;
  }
}
