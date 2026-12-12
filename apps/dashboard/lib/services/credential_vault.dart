import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Credential storage boundary. Secret values must never be written to SQLite,
/// logs, diagnostics, or connection-profile serialization.
abstract interface class CredentialVault {
  Future<void> savePassword({required String profileId, required String password});

  Future<String?> readPassword({required String profileId});

  Future<void> deletePassword({required String profileId});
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
    required String password,
  }) async {
    if (password.isEmpty) throw ArgumentError('Password must not be empty.');
    await _storage.write(key: _keyFor(profileId), value: password);
  }

  @override
  Future<String?> readPassword({required String profileId}) =>
      _storage.read(key: _keyFor(profileId));

  @override
  Future<void> deletePassword({required String profileId}) =>
      _storage.delete(key: _keyFor(profileId));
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
