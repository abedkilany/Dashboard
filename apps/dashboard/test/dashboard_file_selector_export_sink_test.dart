import 'dart:io';
import 'dart:typed_data';

import 'package:dashboard/screens/product_dashboard_page.dart';
import 'package:dashboard/services/dashboard_file_selector_export_sink.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('save dialog cancellation is a successful no-op', () async {
    final sink = FileSelectorDashboardExportSink(
      pickLocation: (_, __) async => null,
    );

    await sink.save(
      bytes: Uint8List.fromList([0, 255, 1]),
      filename: 'report.json',
      contentType: 'application/json',
    );
  });

  test('selected path receives the exact bytes and is never overwritten', () async {
    final directory = await Directory.systemTemp.createTemp('dashboard-export-test-');
    addTearDown(() => directory.delete(recursive: true));
    final path = '${directory.path}${Platform.pathSeparator}report.json';
    final expected = Uint8List.fromList([0, 255, 1, 128]);
    final sink = FileSelectorDashboardExportSink(
      pickLocation: (_, __) async => path,
    );

    await sink.save(
      bytes: expected,
      filename: '../report.json',
      contentType: 'application/json',
    );
    expect(await File(path).readAsBytes(), expected);

    await expectLater(
      sink.save(
        bytes: Uint8List.fromList([9]),
        filename: 'report.json',
        contentType: 'application/json',
      ),
      throwsA(isA<DashboardGatewayException>()),
    );
    expect(await File(path).readAsBytes(), expected);
  });
}
