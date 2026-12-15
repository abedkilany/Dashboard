import 'dart:io';
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;

import '../lib/services/certificate_trust_store.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('resolvePath revalidates file fingerprint against stored metadata', () async {
    final root = await Directory.systemTemp.createTemp('certificate_store_');
    final channel = const MethodChannel('test/certificate_trust');
    final binding = TestDefaultBinaryMessengerBinding.instance;
    binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, (call) async {
      final bytes = call.arguments! as Uint8List;
      final changed = String.fromCharCodes(bytes).contains('REPLACED');
      return <String, Object?>{
        'subject': 'CN=Test Root',
        'fingerprintSha256': changed
            ? List.filled(64, 'b').join()
            : List.filled(64, 'a').join(),
        'notBefore': '2026-01-01T00:00:00Z',
        'notAfter': '2035-01-01T00:00:00Z',
      };
    });
    addTearDown(() async {
      binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, null);
      await root.delete(recursive: true);
    });
    final store = CertificateTrustStore(
      channel: channel,
      supportDirectory: () async => root,
      windowsOverride: true,
    );
    const pem = '-----BEGIN CERTIFICATE-----\nTEST\n-----END CERTIFICATE-----\n';
    final metadata = await store.importPemBytes(Uint8List.fromList(pem.codeUnits));
    final pemPath = await store.resolvePath(
      metadata.id,
      expectedFingerprintSha256: metadata.fingerprintSha256,
    );
    expect(await File(pemPath).exists(), isTrue);
    await File(p.join(root.path, 'certificate-trust', '${metadata.id}.pem'))
        .writeAsString('-----BEGIN CERTIFICATE-----\nREPLACED\n-----END CERTIFICATE-----\n');
    final metadataPath = File(p.join(root.path, 'certificate-trust', '${metadata.id}.json'));
    final replacedMetadata = metadata.toJson()..['fingerprintSha256'] = List.filled(64, 'b').join();
    await metadataPath.writeAsString(jsonEncode(replacedMetadata));
    await expectLater(
      store.resolvePath(metadata.id, expectedFingerprintSha256: metadata.fingerprintSha256),
      throwsFormatException,
    );
  });

  // Covers Dart-side PEM envelope enforcement before native parsing.
  test('rejects invalid PEM before invoking the native parser', () async {
    final root = await Directory.systemTemp.createTemp('certificate_store_bad_pem_');
    final channel = const MethodChannel('test/certificate_bad_pem');
    var nativeCalls = 0;
    final binding = TestDefaultBinaryMessengerBinding.instance;
    binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, (call) async {
      nativeCalls++;
      return _validNativeMetadata();
    });
    addTearDown(() async {
      binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, null);
      await root.delete(recursive: true);
    });
    final store = _store(root, channel);
    await expectLater(
      store.importPemBytes(Uint8List.fromList('-----BEGIN PRIVATE KEY-----x'.codeUnits)),
      throwsFormatException,
    );
    expect(nativeCalls, 0);
  });

  // Covers expired and not-yet-valid certificates reported by CryptoAPI.
  for (final validityCase in [
    ('expired', '2000-01-01T00:00:00Z', '2001-01-01T00:00:00Z'),
    ('not yet valid', '2998-01-01T00:00:00Z', '2999-01-01T00:00:00Z'),
  ]) {
    test('rejects ${validityCase.$1} native certificate metadata', () async {
      final root = await Directory.systemTemp.createTemp('certificate_store_time_');
      final channel = MethodChannel('test/certificate_time_${validityCase.$1}');
      final binding = TestDefaultBinaryMessengerBinding.instance;
      binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, (call) async =>
          _validNativeMetadata(
            notBefore: validityCase.$2,
            notAfter: validityCase.$3,
          ));
      addTearDown(() async {
        binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, null);
        await root.delete(recursive: true);
      });
      await expectLater(
        _store(root, channel).importPemBytes(_validPemBytes()),
        throwsFormatException,
      );
    });
  }

  // Covers the native CA constraint rejection surfaced as a platform error.
  test('rejects a non-CA certificate response from native validation', () async {
    final root = await Directory.systemTemp.createTemp('certificate_store_non_ca_');
    final channel = const MethodChannel('test/certificate_non_ca');
    final binding = TestDefaultBinaryMessengerBinding.instance;
    binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, (call) async {
      throw PlatformException(code: 'certificateNotCa');
    });
    addTearDown(() async {
      binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, null);
      await root.delete(recursive: true);
    });
    await expectLater(
      _store(root, channel).importPemBytes(_validPemBytes()),
      throwsA(isA<PlatformException>().having((error) => error.code, 'code', 'certificateNotCa')),
    );
  });

  // Covers malformed native metadata without allowing a partial trust record.
  test('rejects malformed native metadata', () async {
    final root = await Directory.systemTemp.createTemp('certificate_store_bad_metadata_');
    final channel = const MethodChannel('test/certificate_bad_metadata');
    final binding = TestDefaultBinaryMessengerBinding.instance;
    binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, (call) async => {
      'subject': 'CN=Test Root',
      'notBefore': '2026-01-01T00:00:00Z',
      'notAfter': '2035-01-01T00:00:00Z',
    });
    addTearDown(() async {
      binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, null);
      await root.delete(recursive: true);
    });
    await expectLater(
      _store(root, channel).importPemBytes(_validPemBytes()),
      throwsFormatException,
    );
  });

  test('rejects an oversized managed certificate before invoking native parser', () async {
    final root = await Directory.systemTemp.createTemp('certificate_store_oversized_');
    final channel = const MethodChannel('test/certificate_oversized');
    final binding = TestDefaultBinaryMessengerBinding.instance;
    var calls = 0;
    binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, (call) async {
      calls++;
      return _validNativeMetadata();
    });
    addTearDown(() async {
      binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, null);
      await root.delete(recursive: true);
    });
    final store = _store(root, channel);
    final metadata = await store.importPemBytes(_validPemBytes());
    final path = p.join(root.path, 'certificate-trust', '${metadata.id}.pem');
    await File(path).writeAsBytes(Uint8List(CertificateTrustStore.maximumPemBytes + 1));
    await expectLater(store.resolvePath(metadata.id,
        expectedFingerprintSha256: metadata.fingerprintSha256), throwsFormatException);
    expect(calls, 1);
  });

  test('rejects a malformed native SHA-256 fingerprint during import', () async {
    final root = await Directory.systemTemp.createTemp('certificate_bad_fingerprint_');
    const channel = MethodChannel('test/certificate_bad_fingerprint');
    final binding = TestDefaultBinaryMessengerBinding.instance;
    binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, (call) async =>
        _validNativeMetadata()..['fingerprintSha256'] = 'not-a-sha256');
    addTearDown(() async {
      binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, null);
      await root.delete(recursive: true);
    });
    await expectLater(_store(root, channel).importPemBytes(_validPemBytes()),
        throwsFormatException);
    expect(await Directory(p.join(root.path, 'certificate-trust')).exists(), isFalse);
  });

  // Covers a missing profile-bound SHA-256 value before any disk lookup.
  test('fails closed when expected profile fingerprint is missing', () async {
    final root = await Directory.systemTemp.createTemp('certificate_store_missing_fp_');
    addTearDown(() => root.delete(recursive: true));
    await expectLater(
      _store(root, const MethodChannel('test/certificate_missing_fp')).resolvePath(
        List.filled(32, 'a').join(),
        expectedFingerprintSha256: null,
      ),
      throwsFormatException,
    );
  });

  // Covers a changed profile-bound SHA-256 value even when stored metadata is intact.
  test('rejects a changed expected fingerprint', () async {
    final root = await Directory.systemTemp.createTemp('certificate_store_changed_fp_');
    final channel = const MethodChannel('test/certificate_changed_fp');
    final binding = TestDefaultBinaryMessengerBinding.instance;
    binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, (call) async => _validNativeMetadata());
    addTearDown(() async {
      binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, null);
      await root.delete(recursive: true);
    });
    final store = _store(root, channel);
    final metadata = await store.importPemBytes(_validPemBytes());
    await expectLater(
      store.resolvePath(
        metadata.id,
        expectedFingerprintSha256: List.filled(64, 'b').join(),
      ),
      throwsFormatException,
    );
  });
}

CertificateTrustStore _store(Directory root, MethodChannel channel) =>
    CertificateTrustStore(
      channel: channel,
      supportDirectory: () async => root,
      windowsOverride: true,
    );

Uint8List _validPemBytes() => Uint8List.fromList(
      '-----BEGIN CERTIFICATE-----\nTEST\n-----END CERTIFICATE-----\n'.codeUnits,
    );

Map<String, Object?> _validNativeMetadata({
  String notBefore = '2026-01-01T00:00:00Z',
  String notAfter = '2035-01-01T00:00:00Z',
}) => {
      'subject': 'CN=Test Root',
      'fingerprintSha256': List.filled(64, 'a').join(),
      'notBefore': notBefore,
      'notAfter': notAfter,
    };
