import 'dart:io';
import 'dart:typed_data';

import 'package:file_selector/file_selector.dart';

import '../screens/product_dashboard_page.dart';
import 'dashboard_v1_gateway.dart';

typedef SaveLocationPicker = Future<String?> Function(String filename, String extension);

/// Windows native Save As adapter. Writes only the user-selected path and
/// opens it exclusively so an existing file is never silently replaced.
class FileSelectorDashboardExportSink implements DashboardExportSink {
  FileSelectorDashboardExportSink({SaveLocationPicker? pickLocation})
      : _pickLocation = pickLocation ?? _pickWithDialog;

  final SaveLocationPicker _pickLocation;

  static Future<String?> _pickWithDialog(String filename, String extension) async {
    final location = await getSaveLocation(
      suggestedName: filename,
      acceptedTypeGroups: [
        XTypeGroup(label: extension.toUpperCase(), extensions: [extension]),
      ],
    );
    return location?.path;
  }

  @override
  Future<void> save({
    required Uint8List bytes,
    required String filename,
    required String contentType,
  }) async {
    final safeName = _safeFilename(filename, contentType);
    final candidate = safeName.contains('.') ? safeName.split('.').last : '';
    final extension = candidate.isEmpty ? 'bin' : candidate;
    final path = await _pickLocation(safeName, extension);
    if (path == null) return; // Native chooser cancellation is a normal outcome.
    try {
      final file = File(path);
      await file.create(exclusive: true);
      await file.writeAsBytes(bytes, mode: FileMode.writeOnly, flush: true);
    } on FileSystemException {
      throw const DashboardGatewayException('dashboardExportUnavailable');
    }
  }

  static String _safeFilename(String value, String contentType) {
    final leaf = value.replaceAll('\\', '/').split('/').last;
    final safe = leaf
        .replaceAll(RegExp(r'[\u0000-\u001f\u007f<>:"|?*]'), '_')
        .replaceAll(RegExp(r'\.\.+'), '.')
        .replaceAll(RegExp(r'\.+$'), '')
        .trim();
    final fallbackExtension = contentType.toLowerCase().contains('json') ? 'json' : 'bin';
    if (safe.isEmpty || safe == '.' || safe == '..') return 'dashboard-export.$fallbackExtension';
    if (!safe.contains('.')) return '$safe.$fallbackExtension';
    return safe.length > 160 ? safe.substring(0, 160) : safe;
  }
}
