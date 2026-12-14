import 'dart:io';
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
    final pemPath = await store.resolvePath(metadata.id);
    expect(await File(pemPath).exists(), isTrue);
    await File(p.join(root.path, 'certificate-trust', '${metadata.id}.pem'))
        .writeAsString('-----BEGIN CERTIFICATE-----\nREPLACED\n-----END CERTIFICATE-----\n');
    await expectLater(store.resolvePath(metadata.id), throwsFormatException);
  });
}
