import 'dart:convert';
import 'dart:io';

import '../screens/product_dashboard_page.dart';
import 'dashboard_http_runtime.dart';
import 'dashboard_v1_gateway.dart';

/// In-memory bearer session for an explicitly provisioned pilot token.
/// The raw token is never persisted, returned to widgets, or logged.
class DashboardRuntimeSession
    implements DashboardAccessTokenProvider, DashboardSessionPolicy {
  DashboardRuntimeSession({HttpClient? client, DateTime Function()? utcNow})
      : _client = client ?? (HttpClient()..connectionTimeout = const Duration(seconds: 10)),
        _utcNow = utcNow ?? (() => DateTime.now().toUtc());

  final HttpClient _client;
  final DateTime Function() _utcNow;
  String? _origin;
  String? _token;
  DateTime? _expiresAt;

  String? get serverOrigin => _origin;
  DateTime? get expiresAt => _expiresAt;
  bool get isAuthenticated => _usableToken() != null;

  Future<void> signIn({required String serverOrigin, required String token}) async {
    final origin = _validateOrigin(serverOrigin);
    if (token.trim().isEmpty ||
        token.length > 4096 ||
        RegExp(r'\s').hasMatch(token)) {
      throw const DashboardGatewayException('sessionSignInDenied');
    }
    final request = await _client
        .openUrl('POST', origin.resolve('/api/v1/sessions'))
        .timeout(const Duration(seconds: 10));
    request.followRedirects = false;
    request.headers
      ..contentType = ContentType.json
      ..set(HttpHeaders.acceptHeader, 'application/json');
    request.add(utf8.encode(jsonEncode({'token': token})));
    final response = await request.close().timeout(const Duration(seconds: 20));
    final bytes = await _readBounded(response, 64 * 1024);
    if (response.statusCode != HttpStatus.ok &&
        response.statusCode != HttpStatus.created) {
      throw const DashboardGatewayException('sessionSignInDenied');
    }
    final decoded = jsonDecode(utf8.decode(bytes));
    if (decoded is! Map<String, dynamic> || decoded['expires_at'] is! String) {
      throw const DashboardGatewayException('sessionSignInDenied');
    }
    final expires = DateTime.tryParse(decoded['expires_at'] as String)?.toUtc();
    if (expires == null || !expires.isAfter(_utcNow().toUtc())) {
      throw const DashboardGatewayException('sessionSignInDenied');
    }
    _origin = origin.toString().replaceFirst(RegExp(r'/$'), '');
    _token = token;
    _expiresAt = expires;
  }

  /// Clears local credentials even when the revocation request fails.
  Future<void> signOut() async {
    final origin = _origin;
    final token = _usableToken();
    _clear();
    if (origin == null || token == null) return;
    try {
      final request = await _client.openUrl(
        'DELETE',
        Uri.parse(origin).resolve('/api/v1/sessions/current'),
      ).timeout(const Duration(seconds: 10));
      request.followRedirects = false;
      request.headers.set(HttpHeaders.authorizationHeader, 'Bearer $token');
      await request.close().timeout(const Duration(seconds: 10));
    } catch (_) {
      // Local logout remains complete when the server is unreachable.
    }
  }

  void invalidate() => _clear();

  @override
  Future<String?> accessToken() async => _usableToken();

  @override
  Future<void> requireAuthenticatedSession() async {
    if (_usableToken() == null) {
      throw const DashboardGatewayException('sessionSignInDenied');
    }
  }

  String? _usableToken() {
    final token = _token;
    final expires = _expiresAt;
    if (token == null || expires == null || !expires.isAfter(_utcNow().toUtc())) {
      _clear();
      return null;
    }
    return token;
  }

  void _clear() {
    _token = null;
    _origin = null;
    _expiresAt = null;
  }

  static Uri _validateOrigin(String value) {
    final uri = Uri.tryParse(value.trim());
    if (uri == null ||
        !uri.hasAuthority ||
        !{'http', 'https'}.contains(uri.scheme.toLowerCase()) ||
        uri.host.isEmpty ||
        uri.userInfo.isNotEmpty ||
        (uri.path.isNotEmpty && uri.path != '/') ||
        uri.hasQuery ||
        uri.hasFragment) {
      throw const DashboardGatewayException('sessionOriginInvalid');
    }
    final isLoopback = uri.host.toLowerCase() == 'localhost' ||
        (InternetAddress.tryParse(uri.host)?.isLoopback ?? false);
    if (uri.scheme.toLowerCase() == 'http' && !isLoopback) {
      throw const DashboardGatewayException('sessionOriginInvalid');
    }
    return uri.replace(path: '', query: null, fragment: null);
  }

  static Future<List<int>> _readBounded(HttpClientResponse response, int limit) async {
    if (response.contentLength > limit) {
      await response.listen((_) {}).cancel();
      throw const DashboardGatewayException('sessionSignInDenied');
    }
    final bytes = <int>[];
    await for (final chunk in response.timeout(const Duration(seconds: 20))) {
      if (bytes.length + chunk.length > limit) {
        throw const DashboardGatewayException('sessionSignInDenied');
      }
      bytes.addAll(chunk);
    }
    return bytes;
  }

  void close() => _client.close(force: true);
}
