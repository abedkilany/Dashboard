import 'dart:convert';
import 'dart:io';
import 'dart:math';
import 'dart:typed_data';

import 'package:flutter/services.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

/// Validated public certificate metadata shown before the user grants trust.
class TrustedCertificateMetadata {
  const TrustedCertificateMetadata({
    required this.id,
    required this.subject,
    required this.fingerprintSha256,
    required this.notBefore,
    required this.notAfter,
  });

  final String id;
  final String subject;
  final String fingerprintSha256;
  final String notBefore;
  final String notAfter;

  Map<String, Object?> toJson() => {
        'id': id,
        'subject': subject,
        'fingerprintSha256': fingerprintSha256,
        'notBefore': notBefore,
        'notAfter': notAfter,
      };

  factory TrustedCertificateMetadata.fromJson(Map<String, Object?> json) =>
      TrustedCertificateMetadata(
        id: json['id']! as String,
        subject: json['subject']! as String,
        fingerprintSha256: json['fingerprintSha256']! as String,
        notBefore: json['notBefore']! as String,
        notAfter: json['notAfter']! as String,
      );
}

/// Windows-only app-managed PEM trust material.
///
/// The selected PEM bytes are validated by the bundled Windows runner before
/// they are copied under application support. SQLite stores only [id].
class CertificateTrustStore {
  CertificateTrustStore({
    MethodChannel? channel,
    Future<Directory> Function()? supportDirectory,
    bool? windowsOverride,
  })  : _channel = channel ?? const MethodChannel('dashboard/certificate_trust'),
        _supportDirectory = supportDirectory,
        _windowsOverride = windowsOverride;

  static const maximumPemBytes = 64 * 1024;
  static final _idPattern = RegExp(r'^[a-f0-9]{32}$');
  final MethodChannel _channel;
  final Future<Directory> Function()? _supportDirectory;
  final bool? _windowsOverride;

  Future<TrustedCertificateMetadata> importPemBytes(Uint8List bytes) async {
    _requireWindows();
    if (bytes.isEmpty || bytes.length > maximumPemBytes) {
      throw const FormatException('certificateSizeInvalid');
    }
    final pem = ascii.decode(bytes, allowInvalid: false);
    if (!pem.startsWith('-----BEGIN CERTIFICATE-----') ||
        !pem.trimRight().endsWith('-----END CERTIFICATE-----') ||
        '-----BEGIN CERTIFICATE-----'.allMatches(pem).length != 1 ||
        '-----END CERTIFICATE-----'.allMatches(pem).length != 1) {
      throw const FormatException('certificatePemInvalid');
    }
    final validated = await _channel.invokeMapMethod<String, Object?>(
      'validatePem',
      bytes,
    );
    if (validated == null ||
        validated['subject'] is! String ||
        validated['fingerprintSha256'] is! String ||
        !RegExp(r'^[a-fA-F0-9]{64}
        validated['notBefore'] is! String ||
        validated['notAfter'] is! String) {
      throw const FormatException('certificateMetadataInvalid');
    }
    final notBefore = DateTime.tryParse(validated['notBefore']! as String);
    final notAfter = DateTime.tryParse(validated['notAfter']! as String);
    final now = DateTime.now().toUtc();
    if (notBefore == null || notAfter == null ||
        notBefore.toUtc().isAfter(now) || !notAfter.toUtc().isAfter(now)) {
      throw const FormatException('certificateValidityInvalid');
    }
    final id = _newId();
    final metadata = TrustedCertificateMetadata(
      id: id,
      subject: validated['subject']! as String,
      fingerprintSha256: (validated['fingerprintSha256']! as String).toLowerCase(),
      notBefore: notBefore.toUtc().toIso8601String(),
      notAfter: notAfter.toUtc().toIso8601String(),
    );
    final directory = await _directory();
    await directory.create(recursive: true);
    final certFile = File(p.join(directory.path, '$id.pem'));
    final metadataFile = File(p.join(directory.path, '$id.json'));
    try {
      await certFile.writeAsBytes(bytes, flush: true);
      await metadataFile.writeAsString(jsonEncode(metadata.toJson()), flush: true);
    } catch (_) {
      if (await certFile.exists()) await certFile.delete();
      if (await metadataFile.exists()) await metadataFile.delete();
      rethrow;
    }
    return metadata;
  }

  Future<String> resolvePath(
    String id, {
    required String? expectedFingerprintSha256,
  }) async {
    _requireWindows();
    if (!_idPattern.hasMatch(id)) throw const FormatException('certificateIdInvalid');
    if (expectedFingerprintSha256 == null ||
        !RegExp(r'^[a-fA-F0-9]{64}$').hasMatch(expectedFingerprintSha256)) {
      throw const FormatException('certificateFingerprintMissing');
    }
    final directory = await _directory();
    final file = File(p.join(directory.path, '$id.pem'));
    if (!await file.exists()) throw const FileSystemException('Trusted certificate unavailable');
    if (await file.length() > maximumPemBytes) {
      throw const FormatException('certificateSizeInvalid');
    }
    final metadata = await metadataFor(id);
    final builder = BytesBuilder(copy: false);
    await for (final chunk in file.openRead()) {
      if (builder.length + chunk.length > maximumPemBytes) {
        throw const FormatException('certificateSizeInvalid');
      }
      builder.add(chunk);
    }
    final current = await _channel.invokeMapMethod<String, Object?>(
      'validatePem',
      builder.takeBytes(),
    );
    final currentNotBefore = DateTime.tryParse(current?['notBefore'] as String? ?? '');
    final currentNotAfter = DateTime.tryParse(current?['notAfter'] as String? ?? '');
    final storedNotBefore = DateTime.tryParse(metadata.notBefore);
    final storedNotAfter = DateTime.tryParse(metadata.notAfter);
    final now = DateTime.now().toUtc();
    if (current == null ||
        (current['fingerprintSha256'] as String? ?? '').toLowerCase() !=
            expectedFingerprintSha256.toLowerCase() ||
        current['subject'] != metadata.subject ||
        (current['fingerprintSha256'] as String? ?? '').toLowerCase() != metadata.fingerprintSha256 ||
        currentNotBefore == null || currentNotAfter == null ||
        currentNotBefore.toUtc().isAfter(now) ||
        !currentNotAfter.toUtc().isAfter(now) ||
        storedNotBefore == null || storedNotAfter == null ||
        currentNotBefore.toUtc() != storedNotBefore.toUtc() ||
        currentNotAfter.toUtc() != storedNotAfter.toUtc()) {
      throw const FormatException('certificateTrustMaterialChanged');
    }
    return file.path;
  }

  Future<TrustedCertificateMetadata> metadataFor(String id) async {
    _requireWindows();
    if (!_idPattern.hasMatch(id)) throw const FormatException('certificateIdInvalid');
    final file = File(p.join((await _directory()).path, '$id.json'));
    final decoded = jsonDecode(await file.readAsString());
    if (decoded is! Map<String, Object?> || decoded['id'] != id) {
      throw const FormatException('certificateMetadataInvalid');
    }
    return TrustedCertificateMetadata.fromJson(decoded);
  }

  Future<void> delete(String id) async {
    _requireWindows();
    if (!_idPattern.hasMatch(id)) throw const FormatException('certificateIdInvalid');
    final dir = await _directory();
    for (final extension in const ['pem', 'json']) {
      final file = File(p.join(dir.path, '$id.$extension'));
      if (await file.exists()) await file.delete();
    }
  }

  Future<Directory> _directory() async {
    final support = _supportDirectory == null
        ? await getApplicationSupportDirectory()
        : await _supportDirectory();
    return Directory(p.join(support.path, 'certificate-trust'));
  }

  static String _newId() => List.generate(
        32,
        (_) => Random.secure().nextInt(16).toRadixString(16),
      ).join();

  void _requireWindows() {
    if (!(_windowsOverride ?? Platform.isWindows)) {
      throw UnsupportedError('Trusted PEM certificates are supported on Windows only.');
    }
  }
}
).hasMatch(
          validated['fingerprintSha256']! as String,
        ) ||
        validated['notBefore'] is! String ||
        validated['notAfter'] is! String) {
      throw const FormatException('certificateMetadataInvalid');
    }
    final notBefore = DateTime.tryParse(validated['notBefore']! as String);
    final notAfter = DateTime.tryParse(validated['notAfter']! as String);
    final now = DateTime.now().toUtc();
    if (notBefore == null || notAfter == null ||
        notBefore.toUtc().isAfter(now) || !notAfter.toUtc().isAfter(now)) {
      throw const FormatException('certificateValidityInvalid');
    }
    final id = _newId();
    final metadata = TrustedCertificateMetadata(
      id: id,
      subject: validated['subject']! as String,
      fingerprintSha256: validated['fingerprintSha256']! as String,
      notBefore: notBefore.toUtc().toIso8601String(),
      notAfter: notAfter.toUtc().toIso8601String(),
    );
    final directory = await _directory();
    await directory.create(recursive: true);
    final certFile = File(p.join(directory.path, '$id.pem'));
    final metadataFile = File(p.join(directory.path, '$id.json'));
    try {
      await certFile.writeAsBytes(bytes, flush: true);
      await metadataFile.writeAsString(jsonEncode(metadata.toJson()), flush: true);
    } catch (_) {
      if (await certFile.exists()) await certFile.delete();
      if (await metadataFile.exists()) await metadataFile.delete();
      rethrow;
    }
    return metadata;
  }

  Future<String> resolvePath(
    String id, {
    required String? expectedFingerprintSha256,
  }) async {
    _requireWindows();
    if (!_idPattern.hasMatch(id)) throw const FormatException('certificateIdInvalid');
    if (expectedFingerprintSha256 == null ||
        !RegExp(r'^[a-fA-F0-9]{64}$').hasMatch(expectedFingerprintSha256)) {
      throw const FormatException('certificateFingerprintMissing');
    }
    final directory = await _directory();
    final file = File(p.join(directory.path, '$id.pem'));
    if (!await file.exists()) throw const FileSystemException('Trusted certificate unavailable');
    if (await file.length() > maximumPemBytes) {
      throw const FormatException('certificateSizeInvalid');
    }
    final metadata = await metadataFor(id);
    final current = await _channel.invokeMapMethod<String, Object?>(
      'validatePem',
      await file.readAsBytes(),
    );
    final currentNotBefore = DateTime.tryParse(current?['notBefore'] as String? ?? '');
    final currentNotAfter = DateTime.tryParse(current?['notAfter'] as String? ?? '');
    final storedNotBefore = DateTime.tryParse(metadata.notBefore);
    final storedNotAfter = DateTime.tryParse(metadata.notAfter);
    if (current == null ||
        (current['fingerprintSha256'] as String? ?? '').toLowerCase() !=
            expectedFingerprintSha256.toLowerCase() ||
        current['subject'] != metadata.subject ||
        current['fingerprintSha256'] != metadata.fingerprintSha256 ||
        currentNotBefore == null || currentNotAfter == null ||
        storedNotBefore == null || storedNotAfter == null ||
        currentNotBefore.toUtc() != storedNotBefore.toUtc() ||
        currentNotAfter.toUtc() != storedNotAfter.toUtc()) {
      throw const FormatException('certificateTrustMaterialChanged');
    }
    return file.path;
  }

  Future<TrustedCertificateMetadata> metadataFor(String id) async {
    _requireWindows();
    if (!_idPattern.hasMatch(id)) throw const FormatException('certificateIdInvalid');
    final file = File(p.join((await _directory()).path, '$id.json'));
    final decoded = jsonDecode(await file.readAsString());
    if (decoded is! Map<String, Object?> || decoded['id'] != id) {
      throw const FormatException('certificateMetadataInvalid');
    }
    return TrustedCertificateMetadata.fromJson(decoded);
  }

  Future<void> delete(String id) async {
    _requireWindows();
    if (!_idPattern.hasMatch(id)) throw const FormatException('certificateIdInvalid');
    final dir = await _directory();
    for (final extension in const ['pem', 'json']) {
      final file = File(p.join(dir.path, '$id.$extension'));
      if (await file.exists()) await file.delete();
    }
  }

  Future<Directory> _directory() async {
    final support = _supportDirectory == null
        ? await getApplicationSupportDirectory()
        : await _supportDirectory();
    return Directory(p.join(support.path, 'certificate-trust'));
  }

  static String _newId() => List.generate(
        32,
        (_) => Random.secure().nextInt(16).toRadixString(16),
      ).join();

  void _requireWindows() {
    if (!(_windowsOverride ?? Platform.isWindows)) {
      throw UnsupportedError('Trusted PEM certificates are supported on Windows only.');
    }
  }
}
