import 'dart:convert';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Credential storage boundary. Secret values must never be written to SQLite,
/// logs, diagnostics, or connection-profile serialization.
abstract interface class CredentialVault {
  Future<CredentialVaultSnapshot> captureSnapshot({required String profileId});

  Future<void> restoreSnapshot({
    required String profileId,
    required CredentialVaultSnapshot snapshot,
  });

  Future<void> savePassword({
    required String profileId,
    required String securityFingerprint,
    required String password,
  });

  Future<String?> readPassword({
    required String profileId,
    required String securityFingerprint,
  });

  Future<void> deletePassword({
    required String profileId,
    String? securityFingerprint,
  });
}

/// Opaque rollback handle. It intentionally exposes no raw value or secret
/// representation; callers may retain it only for the duration of one save.
final class CredentialVaultSnapshot {
  const CredentialVaultSnapshot._(this._profileId, this._rawValue);

  final String _profileId;
  final String? _rawValue;

  @override
  String toString() => 'CredentialVaultSnapshot(<opaque>)';
}

/// Small injectable storage boundary used to verify per-profile key isolation.
abstract interface class SecureKeyValueStore {
  Future<void> write({required String key, required String value});

  Future<String?> read({required String key});

  Future<void> delete({required String key});
}

/// Platform-backed credential storage for the Windows and Android prototype.
///
/// `flutter_secure_storage` uses Android encrypted storage (RSA-OAEP/AES-GCM by
/// default) and a Windows Credential Manager key with AES-GCM encrypted files.
/// Android app backup exclusions remain a packaging responsibility.
class FlutterSecureCredentialVault implements CredentialVault {
  FlutterSecureCredentialVault({SecureKeyValueStore? storage})
      : _storage = storage ?? _FlutterSecureKeyValueStore();

  final SecureKeyValueStore _storage;

  static String _keyFor(String profileId) {
    if (!RegExp(r'^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$').hasMatch(profileId)) {
      throw ArgumentError.value(profileId, 'profileId', 'Invalid profile id');
    }
    return 'dashboard.sqlserver.password.$profileId';
  }

  @override
  Future<void> savePassword({
    required String profileId,
    required String securityFingerprint,
    required String password,
  }) async {
    if (password.isEmpty) throw ArgumentError('Password must not be empty.');
    _validateFingerprint(securityFingerprint);
    final key = _keyFor(profileId);
    await _storage.write(
      key: key,
      value: jsonEncode({
        'v': 2,
        'fingerprint': securityFingerprint,
        'password': password,
      }),
    );
  }

  @override
  Future<String?> readPassword({
    required String profileId,
    required String securityFingerprint,
  }) async {
    _validateFingerprint(securityFingerprint);
    final raw = await _storage.read(key: _keyFor(profileId));
    final envelope = _decodeEnvelope(raw);
    if (envelope == null || envelope['fingerprint'] != securityFingerprint) {
      return null;
    }
    return envelope['password'] as String;
  }

  @override
  Future<void> deletePassword({
    required String profileId,
    String? securityFingerprint,
  }) async {
    final key = _keyFor(profileId);
    if (securityFingerprint == null) {
      await _storage.delete(key: key);
      return;
    }
    _validateFingerprint(securityFingerprint);
    final raw = await _storage.read(key: key);
    final envelope = _decodeEnvelope(raw);
    if (envelope == null || envelope['fingerprint'] != securityFingerprint) return;
    await _storage.delete(key: key);
  }

  @override
  Future<CredentialVaultSnapshot> captureSnapshot({
    required String profileId,
  }) async => CredentialVaultSnapshot._(
        profileId,
        await _storage.read(key: _keyFor(profileId)),
      );

  @override
  Future<void> restoreSnapshot({
    required String profileId,
    required CredentialVaultSnapshot snapshot,
  }) async {
    if (snapshot._profileId != profileId) {
      throw ArgumentError.value(profileId, 'profileId', 'Snapshot belongs to another profile');
    }
    final key = _keyFor(profileId);
    final rawValue = snapshot._rawValue;
    if (rawValue == null) {
      await _storage.delete(key: key);
    } else {
      await _storage.write(key: key, value: rawValue);
    }
  }

  static Map<String, Object?>? _decodeEnvelope(String? raw) {
    if (raw == null) return null;
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! Map<String, dynamic> || decoded['v'] != 2 ||
          decoded['fingerprint'] is! String ||
          decoded['password'] is! String ||
          (decoded['password'] as String).isEmpty) {
        // Legacy plaintext entries are deliberately not exposed as credentials.
        return null;
      }
      return <String, Object?>{
        'fingerprint': decoded['fingerprint'] as String,
        'password': decoded['password'] as String,
      };
    } on FormatException {
      return null;
    }
  }

  static void _validateFingerprint(String fingerprint) {
    if (fingerprint.isEmpty || fingerprint.length > 4096) {
      throw ArgumentError.value(fingerprint, 'securityFingerprint', 'Invalid security fingerprint');
    }
  }
}

class _FlutterSecureKeyValueStore implements SecureKeyValueStore {
  const _FlutterSecureKeyValueStore();

  static const FlutterSecureStorage _storage = FlutterSecureStorage();

  @override
  Future<void> write({required String key, required String value}) =>
      _storage.write(key: key, value: value);

  @override
  Future<String?> read({required String key}) => _storage.read(key: key);

  @override
  Future<void> delete({required String key}) => _storage.delete(key: key);
}

